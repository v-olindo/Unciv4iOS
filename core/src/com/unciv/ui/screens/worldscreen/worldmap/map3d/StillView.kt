package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.glutils.FrameBuffer
import com.badlogic.gdx.graphics.glutils.HdpiUtils
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.scenes.scene2d.Actor
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.GameSettings
import com.unciv.utils.Log
import kotlin.math.max
import kotlin.math.min

/**
 *  A picture of the 3D world around one tile, for screens on top of the world screen.
 *
 *  It is drawn once, into the buffer that the world screen fills anew for each of its own frames, so it needs no memory of its own.
 *  After that every frame only copies it. Nothing moves in it, and it has no units.
 */
class StillView private constructor(private val scene: Map3DScene, private val tileIndex: Int, aim: Aim) : Actor() {
    /** To show the same city in another way, change this instead of using a second [StillView]: they would share one buffer */
    var aim = aim
        set(value) {
            if (field == value) return
            field = value
            invalidate()
        }

    /**
     *  @param width World units across that have to fit into the focus
     *  @param depth The same from its lower to its upper edge, as seen from the camera
     *  @param height Of the focus, where the tile's middle goes
     *  @param closeUp How far the camera has gone down to look along the ground, see [Map3DCamera.update]
     *  @param overview How far it has gone up instead
     */
    enum class Aim(internal val width: Float, internal val depth: Float, internal val height: Float, internal val closeUp: Float, internal val overview: Float, internal val hasBorders: Boolean) {
        /** One city and what is right beside it, from low down */
        City(2.3f * HexGrid3D.COLUMN_ADVANCE, 2.7f, 0.45f, 0.6f, 0f, false),
        /** All that a city can work: three tiles in every direction, from high up, with borders. See [positionOf] for how to put things on the tiles. */
        WorkArea(11.8f, 11.9f, 0.49f, 0f, 1f, true)
    }

    /** The part of this actor in whose middle the tile should be, in the coordinates of its parent */
    private val focus = Rectangle()
    private val camera = Map3DCamera()
    private var picture: FrameBuffer? = null
    /** Then something else has to be shown. Otherwise the picture is there after the few frames it takes to build the land. */
    var hasFailed = false
        private set
    /** Called while drawing */
    var onFailure: () -> Unit = {}

    private var framesNeeded = 0
    private var nanosNeeded = 0L

    /** If there are any, these have to fill the focus instead of what [aim] says */
    private var tilesToFit: List<Tile> = emptyList()

    /** @param tiles Zooms and moves until these just fit in, but not closer than [MIN_TILES_ACROSS] */
    fun centerIn(area: Rectangle, tiles: List<Tile> = emptyList()) {
        if (area == focus && tiles == tilesToFit) return
        focus.set(area)
        tilesToFit = tiles
        invalidate()
    }

    /** Draws it anew, for when the contents of the buffer may be lost */
    fun invalidate() {
        picture = null
        framesNeeded = 0
        nanosNeeded = 0L
        isAimed = false
        Gdx.graphics.requestRendering()
    }

    override fun sizeChanged() = invalidate()
    override fun positionChanged() = invalidate()

    /** Whether the picture is there. Until then only what lies below this actor is seen. */
    val isReady get() = picture != null
    private var isAimed = false
    private val sample = TerrainField.Sample()
    private val ground = Vector3()

    private fun aimOnce() {
        if (isAimed) return
        aim()
        isAimed = true
    }

    /**
     *  Where the middle of a tile's ground is seen, in the coordinates of this actor's parent. Right as soon as [centerIn] and the size are set.
     *  @return How many of these units a world unit measures there. A tile is 2 world units wide; those farther away are seen smaller.
     */
    fun positionOf(tile: Tile, out: Vector2): Float {
        aimOnce()
        val index = tile.zeroBasedIndex
        val worldX = scene.grid.wrapNear(scene.grid.x[index], camera.targetX)
        val height = scene.groundHeight(index, sample)
        camera.project(worldX + 0.5f, height, scene.grid.z[index], out)
        val right = out.x
        camera.project(worldX - 0.5f, height, scene.grid.z[index], out)
        val scale = right - out.x
        out.add(x + scale / 2, y)
        return scale
    }

    /** Where a point of the ground is seen, given as an offset from a tile's middle in world units. Otherwise like [positionOf]. */
    fun positionOf(tile: Tile, offsetX: Float, offsetZ: Float, out: Vector2): Vector2 {
        aimOnce()
        return project(tile.zeroBasedIndex, offsetX, offsetZ, out).add(x, y)
    }

    private fun project(tile: Int, offsetX: Float, offsetZ: Float, out: Vector2): Vector2 {
        val grid = scene.grid
        val worldZ = grid.z[tile] + offsetZ
        val height = if (scene.isExplored(tile)) scene.field.surfaceHeight(tile, grid.x[tile] + offsetX, worldZ, sample) else 0f
        return camera.project(grid.wrapNear(grid.x[tile], grid.x[tileIndex]) + offsetX, height, worldZ, out)
    }

    /** The tile seen at a place, given in the coordinates of this actor's parent */
    fun tileAt(atX: Float, atY: Float): Tile? {
        aimOnce()
        val grid = scene.grid
        camera.pick(atX - x, atY - y, ground) { worldX, worldZ ->
            val tile = grid.tileAt(worldX, worldZ)
            if (tile < 0 || !scene.isExplored(tile)) 0f else scene.field.surfaceHeight(tile, grid.wrapNear(worldX, grid.x[tile]), worldZ, sample)
        }
        val tile = grid.tileAt(ground.x, ground.z)
        return if (tile < 0) null else grid.tileMap.tileList[tile]
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        if (scene.isDisposed || hasFailed || stage == null) return
        batch.end()
        try {
            if (picture == null) make()
            restoreViewport() // Drawing into a buffer changes it
            picture?.let { show(it, batch) }
        } catch (ex: Throwable) {
            Log.error("Cannot draw the still 3D view", ex)
            hasFailed = true
            picture = null
            if (batch.isDrawing) batch.end()
            batch.enableBlending()
            Gdx.gl.glDepthMask(true)
            Gdx.gl.glDisable(GL20.GL_DEPTH_TEST)
            Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
            onFailure()
        }
        restoreViewport()
        batch.begin()
    }

    private fun restoreViewport() {
        val viewport = stage.viewport
        HdpiUtils.glViewport(viewport.screenX, viewport.screenY, viewport.screenWidth, viewport.screenHeight)
    }

    private fun make() {
        val start = System.nanoTime()
        aimOnce()
        // Builds for as long as a frame can spare
        val isUnfinished = scene.prepare(camera, isCoarse = false, isMoving = false, drawModels = {}, isBare = true)
        framesNeeded++
        if (!isUnfinished) {
            val area = findScreenArea()
            val scale = if (isEconomical()) ECONOMY_SCALE else 1f
            val buffer = scene.obtainSmallBuffer(
                (HdpiUtils.toBackBufferX(area.width.toInt()) * scale).toInt(),
                (HdpiUtils.toBackBufferY(area.height.toInt()) * scale).toInt()
            )
            buffer.begin()
            try {
                scene.draw(camera, 0f, 0f, buffer.width.toFloat(), buffer.height.toFloat(), time = 0f, isCoarse = false, drawModels = {}, isBare = true, hasBorders = aim.hasBorders)
            } finally {
                buffer.end() // Or all that follows would be drawn into it
            }
            picture = buffer
        }
        nanosNeeded += System.nanoTime() - start
        if (picture == null) Gdx.graphics.requestRendering()
        else Log.debug("Still 3D view: %s x %s after %s frames, %s ms", picture!!.width, picture!!.height, framesNeeded, nanosNeeded / 1_000_000)
    }

    private fun isEconomical() = UncivGame.Current.settings.map3dQuality == GameSettings.Map3DQuality.Economy

    private fun aimAtTiles() {
        val point = Vector2()
        val from = Vector3()
        val to = Vector3()
        var units = min(focus.width / aim.width, focus.height / aim.depth)
        var targetX = scene.grid.x[tileIndex]
        var targetZ = scene.grid.z[tileIndex]
        fun update() = camera.update(targetX, targetZ, width, height, units, closeUp = aim.closeUp, overview = aim.overview)
        // Changing the distance changes the perspective a little, so approach it
        repeat(5) {
            update()
            var left = Float.MAX_VALUE
            var right = -Float.MAX_VALUE
            var bottom = Float.MAX_VALUE
            var top = -Float.MAX_VALUE
            for (tile in tilesToFit) for (corner in 0 until 6) {
                project(tile.zeroBasedIndex, HexGrid3D.CORNER_X[corner], HexGrid3D.CORNER_Z[corner], point)
                left = min(left, point.x)
                right = max(right, point.x)
                bottom = min(bottom, point.y)
                top = max(top, point.y)
            }
            camera.pointAtHeight((left + right) / 2, (bottom + top) / 2, 0f, from)
            units = min(units * FILLED * min(focus.width / (right - left), focus.height / (top - bottom)),
                focus.width / (MIN_TILES_ACROSS * HexGrid3D.COLUMN_ADVANCE))
            update()
            camera.pointAtHeight(focus.x + focus.width / 2 - x, focus.y + focus.height / 2 - y, 0f, to)
            targetX += from.x - to.x
            targetZ += from.z - to.z
        }
        update()
    }

    private fun aim() {
        if (tilesToFit.isNotEmpty()) return aimAtTiles()
        val tileX = scene.grid.x[tileIndex]
        val tileZ = scene.grid.z[tileIndex]
        val units = min(focus.width / aim.width, focus.height / aim.depth)
        val viewX = focus.x + focus.width / 2 - x
        val viewY = focus.y + focus.height * aim.height - y // Buildings rise above their tile
        var targetX = tileX
        var targetZ = tileZ
        val ground = scene.groundHeight(tileIndex, TerrainField.Sample())
        val point = Vector3()
        // The camera only knows what to look at, and that is not in the middle of the focus. The perspective makes this a little inexact.
        repeat(4) {
            camera.update(targetX, targetZ, width, height, units, closeUp = aim.closeUp, overview = aim.overview)
            camera.pointAtHeight(viewX, viewY, ground, point)
            targetX += tileX - point.x
            targetZ += tileZ - point.z
        }
        camera.update(targetX, targetZ, width, height, units, closeUp = aim.closeUp, overview = aim.overview)
    }

    private fun show(image: FrameBuffer, batch: Batch) {
        if (!isEconomical()) {
            val area = findScreenArea()
            HdpiUtils.glViewport(area.x.toInt(), area.y.toInt(), area.width.toInt(), area.height.toInt())
            scene.present(image)
            return
        }
        batch.begin()
        batch.disableBlending()
        batch.color = Color.WHITE
        batch.draw(image.colorBufferTexture, x, y, width, height, 0f, 0f, 1f, 1f) // Frame buffers are upside down
        batch.end()
        batch.enableBlending()
    }

    private val corner = Vector2()
    private fun findScreenArea(): Rectangle {
        stage.viewport.project(corner.set(x, y))
        val left = corner.x
        val bottom = corner.y
        stage.viewport.project(corner.set(x + width, y + height))
        return Rectangle(
            MathUtils.round(left).toFloat(), MathUtils.round(bottom).toFloat(),
            MathUtils.round(corner.x - left).toFloat(), MathUtils.round(corner.y - bottom).toFloat()
        )
    }

    companion object {
        private const val ECONOMY_SCALE = 0.75f
        private const val MIN_TILES_ACROSS = 4f
        /** How much of the focus the tiles fill */
        private const val FILLED = 0.96f

        /** `null` unless the world screen below shows the same game in 3D */
        fun createOrNull(gameInfo: GameInfo, tile: Tile, aim: Aim = Aim.City): StillView? {
            if (!UncivGame.Current.settings.map3d) return null
            val scene = Map3DScene.peek(gameInfo) ?: return null
            return StillView(scene, tile.zeroBasedIndex, aim)
        }
    }
}
