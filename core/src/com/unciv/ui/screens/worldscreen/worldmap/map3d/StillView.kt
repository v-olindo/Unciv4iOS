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
import kotlin.math.min

/**
 *  A picture of the 3D world around one tile, for screens on top of the world screen.
 *
 *  It is drawn once, into the buffer that the world screen fills anew for each of its own frames, so it needs no memory of its own.
 *  After that every frame only copies it. Nothing moves in it, and it has no units.
 */
class StillView private constructor(private val scene: Map3DScene, private val tileIndex: Int, private val looksDown: Boolean) : Actor() {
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

    fun centerIn(area: Rectangle) {
        if (area == focus) return
        focus.set(area)
        invalidate()
        aim()
        onAimed()
    }

    /** Draws it anew, for when the contents of the buffer may be lost */
    fun invalidate() {
        picture = null
        framesNeeded = 0
        nanosNeeded = 0L
        Gdx.graphics.requestRendering()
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
        aim()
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
                scene.draw(camera, 0f, 0f, buffer.width.toFloat(), buffer.height.toFloat(), time = 0f, isCoarse = false, drawModels = {}, isBare = true)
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

    val isReady get() = picture != null
    var onAimed: () -> Unit = {}
    private val sample = TerrainField.Sample()
    fun neighborOf(tile: Int, edge: Int) = scene.grid.neighbors[tile * 6 + edge]
    fun project(tile: Int, dx: Float, dz: Float, out: Vector2): Boolean {
        if (focus.width == 0f) return false
        val wx = scene.grid.wrapNear(scene.grid.x[tile], scene.grid.x[tileIndex])
        val o = scene.grid.x[tile] - wx
        camera.project(wx + dx, if (scene.isExplored(tile)) scene.field.surfaceHeight(tile, wx + dx + o, scene.grid.z[tile] + dz, sample) else 0f, scene.grid.z[tile] + dz, out)
        return true
    }
    fun tileAt(px: Float, py: Float): Int {
        val p = Vector3()
        camera.pointAtHeight(px, py, scene.groundHeight(tileIndex, sample), p)
        return scene.grid.tileAt(p.x, p.z)
    }

    private fun aim() {
        val tileX = scene.grid.x[tileIndex]
        val tileZ = scene.grid.z[tileIndex]
        val units = if (looksDown) min(focus.width / 11.2f, focus.height / 11f) else min(focus.width / TILES_ACROSS / HexGrid3D.COLUMN_ADVANCE, focus.height / LAND_IN_DEPTH)
        val viewX = focus.x + focus.width / 2 - x
        val viewY = focus.y + focus.height * (if (looksDown) 0.5f else 0.45f) - y // Buildings rise above their tile
        var targetX = tileX
        var targetZ = tileZ
        val ground = scene.groundHeight(tileIndex, TerrainField.Sample())
        val point = Vector3()
        // The camera only knows what to look at, and that is not in the middle of the focus. The perspective makes this a little inexact.
        repeat(4) {
            camera.update(targetX, targetZ, width, height, units, closeUp = if (looksDown) 0f else LOWERED)
            camera.pointAtHeight(viewX, viewY, ground, point)
            targetX += tileX - point.x
            targetZ += tileZ - point.z
        }
        camera.update(targetX, targetZ, width, height, units, closeUp = if (looksDown) 0f else LOWERED)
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
        /** How much of the land fits into the focus */
        private const val TILES_ACROSS = 2.3f
        private const val LAND_IN_DEPTH = 2.7f
        /** How far the camera has gone down to look along the ground, see [Map3DCamera.update] */
        private const val LOWERED = 0.6f

        /** `null` unless the world screen below shows the same game in 3D */
        fun createOrNull(gameInfo: GameInfo, tile: Tile, looksDown: Boolean = false): StillView? {
            if (!UncivGame.Current.settings.map3d) return null
            val scene = Map3DScene.peek(gameInfo) ?: return null
            return StillView(scene, tile.zeroBasedIndex, looksDown)
        }
    }
}
