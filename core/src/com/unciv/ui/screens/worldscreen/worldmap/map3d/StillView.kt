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
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.utils.Log
import kotlin.math.max
import kotlin.math.min

/**
 *  A picture of the 3D world around one tile, for screens on top of the world screen.
 *
 *  It is drawn once, into the buffer that the world screen fills anew for each of its own frames, so it needs no memory of its own.
 *  After that every frame only copies it. Nothing moves in it, and it has no units.
 *  All of these share that buffer: whichever becomes visible after another one needs [invalidate].
 */
class StillView private constructor(
    private val scene: Map3DScene, private val tileIndex: Int,
    /** From high up at several tiles and with the borders, instead of from low down at one. See [project] for how to put things on them. */
    private val looksDown: Boolean
) : Actor() {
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

    /** Looking down, these have to be in the picture: all that a city can work, unless told otherwise */
    private var shownTiles: Set<Int> = if (looksDown) tilesAround(tileIndex, 3) else emptySet()
    /** Called when what [project] says has changed */
    var onAimed: () -> Unit = {}

    /** @param tiles For a view that looks down: as large as possible with all of these inside of the area, by index */
    fun centerIn(area: Rectangle, tiles: Collection<Int>? = null) {
        val wanted = tiles?.takeIf { it.isNotEmpty() }?.toSet() ?: shownTiles
        if (area == focus && wanted == shownTiles) return
        focus.set(area)
        shownTiles = wanted
        aimAnew()
    }

    override fun sizeChanged() = aimAnew()
    override fun positionChanged() = aimAnew()

    private fun aimAnew() {
        invalidate()
        if (focus.width <= 0f || focus.height <= 0f || width <= 0f || height <= 0f) return
        if (looksDown) aimAtAll() else aim()
        isAimed = true
        onAimed()
    }
    private var isAimed = false

    private fun tilesAround(tile: Int, distance: Int): Set<Int> {
        val found = hashSetOf(tile)
        repeat(distance) { for (from in found.toList()) for (edge in 0 until 6) neighborOf(from, edge).let { if (it >= 0) found.add(it) } }
        return found
    }

    /** Draws it anew, for when the contents of the buffer may be lost */
    fun invalidate() {
        picture = null
        shownIn = null // The buffer may be the same one again
        framesNeeded = 0
        retakes = 0
        nanosNeeded = 0L
        Gdx.graphics.requestRendering()
    }

    /** Whether there is a model of this building */
    fun canShow(building: String) = Wonders.canBeShown(building) || shows(building)

    /** Has a building of the city shown that is not on the picture yet. The old picture stays until the new one is ready. */
    fun show(building: String) {
        if (hasFailed || !scene.wish(tileIndex, building)) return
        isOutdated = true
        Gdx.graphics.requestRendering()
    }
    private var isOutdated = false
    /** Of the same view. Where memory is short, something may never come. */
    private var retakes = 0

    /** Whether the picture is there. Until then only what lies below this actor is seen. */
    val isReady get() = picture != null

    private val sample = TerrainField.Sample()
    private val ground = Vector3()

    /** The tile across an edge, numbered as in [HexGrid3D], or -1 where the map ends */
    fun neighborOf(tile: Int, edge: Int) = scene.grid.neighbors[tile * 6 + edge]

    /**
     *  Where a place on the ground is seen, in this actor's own coordinates.
     *  @param offsetX,offsetZ From the tile's middle in world units: x to the right, z towards the viewer. Corners are at [HexGrid3D.CORNER_X] and [HexGrid3D.CORNER_Z].
     *  @return `false` as long as nobody has said where to look
     */
    fun project(tile: Int, offsetX: Float, offsetZ: Float, out: Vector2): Boolean {
        if (!isAimed) return false
        projectNow(tile, offsetX, offsetZ, out)
        return true
    }

    private fun projectNow(tile: Int, offsetX: Float, offsetZ: Float, out: Vector2) {
        val grid = scene.grid
        val z = grid.z[tile] + offsetZ
        val height = if (scene.isExplored(tile)) scene.field.surfaceHeight(tile, grid.x[tile] + offsetX, z, sample) else 0f
        // The copy of the world that is next to the city
        camera.project(grid.wrapNear(grid.x[tile], grid.x[tileIndex]) + offsetX, height, z, out)
    }

    /** What of the city's buildings has a model of its own, and may be named. Nothing until the picture is there. */
    private fun knownPlaces(): Map<String, BuildingPlace> {
        if (!isAimed || !isReady || scene.isDisposed) return emptyMap()
        return BuildingNames.known(scene.cityAt(tileIndex) ?: return emptyMap(), scene.buildingPlaces(tileIndex) ?: return emptyMap())
    }

    private var shown = emptySet<String>()
    private var shownIn: FrameBuffer? = null
    /** Whether a building can be seen in the picture, or could in the last one. A city shows its latest wonders and some of its public buildings. */
    fun shows(building: String): Boolean {
        if (picture != null && picture !== shownIn) {
            shownIn = picture
            shown = knownPlaces().keys.toSet()
        }
        return building in shown
    }

    /** The names of what one building at a place in this actor's own coordinates stands for */
    fun buildingsAt(atX: Float, atY: Float): List<String> =
        BuildingNames.at(atX, atY, knownPlaces(), if (scene.isDisposed) null else scene.allThatStandsAt(tileIndex), unitLength(), projection)

    /** All that the same model stands for as this building does */
    fun namesBeside(building: String): List<String> {
        val places = knownPlaces()
        val place = places[building] ?: return emptyList()
        return places.filterValues { it.isSame(place) }.keys.toList()
    }

    /** Where a building and the top of its roof are seen, in this actor's own coordinates. @return `false` if it cannot be */
    fun findBuilding(building: String, bounds: Rectangle, roof: Vector2): Boolean {
        val place = knownPlaces()[building] ?: return false
        place.boundsIn(projection, bounds)
        camera.project(place.x, place.roof, place.z, roof)
        return true
    }

    /** Where the other buildings that may be named are seen, in this actor's own coordinates */
    fun buildingsAround(building: String): List<Rectangle> {
        val places = knownPlaces()
        val place = places[building] ?: return emptyList()
        return places.values.filter { !it.isSame(place) }.map { it.boundsIn(projection, Rectangle()) }
    }

    /** Of a world unit in the city, on this actor */
    private fun unitLength(): Float {
        val from = Vector2()
        val to = Vector2()
        projectNow(tileIndex, -0.5f, 0f, from)
        projectNow(tileIndex, 0.5f, 0f, to)
        return to.x - from.x
    }

    private val projection: Projection = { x, y, z, out -> camera.project(x, y, z, out) }

    /** The tile seen at a place in this actor's own coordinates, or -1 */
    fun tileAt(atX: Float, atY: Float): Int {
        if (!isAimed) return -1
        val grid = scene.grid
        camera.pick(atX, atY, ground) { worldX, worldZ ->
            val tile = grid.tileAt(worldX, worldZ)
            if (tile < 0 || !scene.isExplored(tile)) 0f else scene.field.surfaceHeight(tile, grid.wrapNear(worldX, grid.x[tile]), worldZ, sample)
        }
        return grid.tileAt(ground.x, ground.z)
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        if (scene.isDisposed || hasFailed || stage == null || !isAimed) return
        batch.end()
        try {
            if (isOutdated && picture != null) {
                if (scene.prepare(camera, isCoarse = false, isMoving = false, drawModels = null, isBare = true)) Gdx.graphics.requestRendering()
                else picture = null
            }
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

    /** Whether the picture is there, or never will be. For the benchmark. */
    internal val isDone get() = hasFailed || scene.isDisposed || isAimed && picture != null && !isOutdated

    private fun restoreViewport() {
        val viewport = stage.viewport
        HdpiUtils.glViewport(viewport.screenX, viewport.screenY, viewport.screenWidth, viewport.screenHeight)
    }

    private fun make() {
        val start = System.nanoTime()
        // Builds for as long as a frame can spare
        scene.isAwaited = true
        val isUnfinished = try {
            scene.prepare(camera, isCoarse = false, isMoving = false, drawModels = null, isBare = true)
        } finally {
            scene.isAwaited = false
        }
        framesNeeded++
        if (!isUnfinished) {
            val area = findScreenArea()
            val scale = if (isEconomical()) ECONOMY_SCALE else 1f
            val buffer = scene.obtainSmallBuffer(
                (HdpiUtils.toBackBufferX(area.width.toInt()) * scale).toInt(),
                (HdpiUtils.toBackBufferY(area.height.toInt()) * scale).toInt()
            )
            kindle()
            buffer.begin()
            try {
                scene.draw(camera, 0f, 0f, buffer.width.toFloat(), buffer.height.toFloat(), time = 0f, isCoarse = false, drawModels = null, isBare = true, hasBorders = looksDown, fires = fires, soot = soot)
            } finally {
                buffer.end() // Or all that follows would be drawn into it
            }
            picture = buffer
            // What the map had given up to be seen from afar is missed only now: this picture will do until it is there again
            isOutdated = scene.isAnythingLacking && retakes++ < MOST_RETAKES
            shownIn = null
        }
        nanosNeeded += System.nanoTime() - start
        if (picture == null || isOutdated) Gdx.graphics.requestRendering()
        if (picture != null) Log.debug("Still 3D view: %s x %s after %s frames, %s ms", picture!!.width, picture!!.height, framesNeeded, nanosNeeded / 1_000_000)
    }

    /** Where a city burns on the map, it burns here too, but without moving */
    private fun kindle() {
        val burning = ArrayList<Triple<CityLife, Float, Float>>()
        scene.forEachCityInView { life, offset ->
            val city = scene.cityAt(life.tile)
            val lost = if (city == null || !scene.isInView(life.tile)) 0f else 1f - city.getHealth().toFloat() / city.getMaxHealth()
            if (lost >= SMOKE_FROM) burning.add(Triple(life, offset, lost))
        }
        if (burning.isEmpty()) return douse()
        val flames = fires ?: BillboardBatch(isRefilled = true).also { fires = it }
        val stains = soot ?: BillboardBatch(isRefilled = true).also { soot = it }
        flames.begin()
        stains.begin()
        for ((life, offset, lost) in burning) {
            val x = scene.grid.x[life.tile] + offset
            val z = scene.grid.z[life.tile]
            val y = scene.groundHeight(life.tile, sample)
            Hit.smolder(flames, scene.softSpot, scene.puff, scene.flames, x, y, z, STILL_MOMENT, lost, life.tile, isEconomical(), size = FIRE_SIZE, height = SMOKE_HEIGHT, burnt = life.burnt)
            stains.addFlat(scene.softSpot, x, y + 0.03f, z, 2.9f, 2.6f, Color(0.05f, 0.04f, 0.03f, 0.25f + 0.40f * smoothStep(SMOKE_FROM, 0.9f, lost)))
        }
        flames.finish()
        stains.finish()
    }

    private var fires: BillboardBatch? = null
    private var soot: BillboardBatch? = null
    private fun douse() {
        fires?.dispose()
        soot?.dispose()
        fires = null
        soot = null
    }

    /** Off its screen it needs no memory. If it comes back, the picture is made anew. */
    override fun setStage(stage: com.badlogic.gdx.scenes.scene2d.Stage?) {
        super.setStage(stage)
        if (stage == null) douse()
    }

    private fun isEconomical() = UncivGame.Current.settings.map3dQuality == GameSettings.Map3DQuality.Economy

    private fun aim() {
        val tileX = scene.grid.x[tileIndex]
        val tileZ = scene.grid.z[tileIndex]
        val units = min(focus.width / TILES_ACROSS / HexGrid3D.COLUMN_ADVANCE, focus.height / LAND_IN_DEPTH)
        val viewX = focus.x + focus.width / 2 - x
        val viewY = focus.y + focus.height * 0.45f - y // Buildings rise above their tile
        var targetX = tileX
        var targetZ = tileZ
        val ground = scene.groundHeight(tileIndex, TerrainField.Sample())
        val point = Vector3()
        // The camera only knows what to look at, and that is not in the middle of the focus. The perspective makes this a little inexact.
        repeat(4) {
            camera.update(targetX, targetZ, width, height, units, closeUp = LOWERED)
            camera.pointAtHeight(viewX, viewY, ground, point)
            targetX += tileX - point.x
            targetZ += tileZ - point.z
        }
        camera.update(targetX, targetZ, width, height, units, closeUp = LOWERED)
    }

    /** Moves nearer or farther until all of [shownTiles] just fit into the focus */
    private fun aimAtAll() {
        val grid = scene.grid
        val area = min(focus.width / NEAREST_ACROSS, focus.height / NEAREST_DEPTH)
        var units = area / 2
        var targetX = grid.x[tileIndex]
        var targetZ = grid.z[tileIndex]
        val point = Vector2()
        // Each round corrects what the perspective has made of the last one
        for (round in 0..AIMING_ROUNDS) {
            camera.update(targetX, targetZ, width, height, units, overview = 1f)
            if (round == AIMING_ROUNDS) break
            var left = Float.MAX_VALUE
            var right = -Float.MAX_VALUE
            var bottom = Float.MAX_VALUE
            var top = -Float.MAX_VALUE
            for (tile in shownTiles) for (k in 0 until 6) {
                projectNow(tile, HexGrid3D.CORNER_X[k], HexGrid3D.CORNER_Z[k], point)
                left = min(left, point.x)
                right = max(right, point.x)
                bottom = min(bottom, point.y)
                top = max(top, point.y)
            }
            camera.pointAtHeight((left + right) / 2, (bottom + top) / 2, 0f, ground)
            val middleX = ground.x
            val middleZ = ground.z
            camera.pointAtHeight(focus.x + focus.width / 2 - x, focus.y + focus.height / 2 - y, 0f, ground)
            targetX += middleX - ground.x
            targetZ += middleZ - ground.z
            units = min(area, units * FILLED * min(focus.width / (right - left), focus.height / (top - bottom)))
        }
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
        private const val MOST_RETAKES = 2
        /** As on the map, see `addCitySmoke` */
        private const val SMOKE_FROM = 0.25f
        private const val STILL_MOMENT = 3f
        private const val FIRE_SIZE = 0.9f
        private const val SMOKE_HEIGHT = 1.7f
        // Looking down: never nearer than four tiles, in world units
        private const val NEAREST_ACROSS = 6.5f
        private const val NEAREST_DEPTH = 6.2f
        private const val AIMING_ROUNDS = 8
        /** The rest is margin */
        private const val FILLED = 0.96f

        /** `null` unless the world screen below shows the same game in 3D */
        fun createOrNull(gameInfo: GameInfo, tile: Tile, looksDown: Boolean = false): StillView? {
            if (!UncivGame.Current.settings.map3d) return null
            val scene = Map3DScene.peek(gameInfo) ?: return null
            return StillView(scene, tile.zeroBasedIndex, looksDown)
        }
    }
}
