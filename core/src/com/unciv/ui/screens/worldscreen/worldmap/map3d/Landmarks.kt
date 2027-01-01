package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.unciv.utils.Log
import com.unciv.view.TileView
import java.io.BufferedInputStream
import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.util.concurrent.FutureTask
import java.util.zip.InflaterInputStream
import kotlin.concurrent.thread
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** The model of a natural wonder, made by tools/landmarks3d. Positions are relative to the middle of its tile. */
internal class Landmark private constructor(
    val name: String,
    /** How far it reaches from there, and how high */
    val radius: Float, val top: Float,
    /** From where it looks best, in radians from due south: there the camera comes to rest */
    val look: Float,
    val wallAlong: Float, val wallUp: Float,
    private val reach: Float, private val size: Int, private val heights: ByteArray,
    val plants: List<Plant>, private val packed: List<ByteArray>
) {
    class Plant(val kind: Int, val x: Float, val y: Float, val z: Float, val size: Float)

    /** One level of detail, component by component. See `pack_level` in tools/landmarks3d/build.py. */
    class Level(val x: ShortArray, val y: ShortArray, val z: ShortArray, val normals: Array<ByteArray>, val colors: Array<ByteArray>, val matter: Array<ByteArray>, val indices: ShortArray)

    /** How high it is at a place, without the land it stands on */
    fun heightAt(localX: Float, localZ: Float): Float {
        val column = (localX + reach) / (2 * reach) * (size - 1)
        val row = (localZ + reach) / (2 * reach) * (size - 1)
        if (column < 0f || row < 0f || column > size - 1f || row > size - 1f) return 0f
        val c = min(column.toInt(), size - 2)
        val r = min(row.toInt(), size - 2)
        fun at(c: Int, r: Int) = (heights[r * size + c].toInt() and 0xFF) / 255f * top
        return mix(mix(at(c, r), at(c + 1, r), column - c), mix(at(c, r + 1), at(c + 1, r + 1), column - c), row - r)
    }

    private val levels = arrayOfNulls<FutureTask<Level>>(LEVELS)
    private fun task(level: Int): FutureTask<Level> = levels[level] ?: FutureTask { read(packed[level]) }.also { levels[level] = it }

    fun level(level: Int): Level = task(level).let { it.run(); it.get() }

    /** Unpacks it on a thread of its own, as that would be felt in the middle of a flight there. @return `null` until it is done */
    fun levelSoon(level: Int): Level? {
        val known = levels[level]
        if (known != null) return if (known.isDone) known.get() else null
        val task = task(level)
        thread(name = "Landmark", isDaemon = true) {
            task.run()
            Gdx.app.postRunnable { Gdx.graphics.requestRendering() }
        }
        return null
    }

    fun forget(level: Int) { levels[level] = null }

    companion object {
        const val FOLDER = "Models3D/Landmarks"
        const val LEVELS = 3
        const val UNIT = 1 / 20000f
        private const val MAGIC = 0x4C4E4431 // "LND1"
        private val known = HashMap<String, Landmark?>()

        /** `null` for those that have none, like all of mods */
        fun of(name: String): Landmark? = known.getOrPut(name) {
            val file = Gdx.files.internal("$FOLDER/${name.replace("'", "")}.bin")
            if (!file.exists()) return@getOrPut null
            try {
                DataInputStream(BufferedInputStream(file.read(), 16384)).use { it.readLandmark(name) }
            } catch (ex: Exception) {
                Log.error("Could not read the model of $name", ex)
                null
            }
        }

        private fun DataInputStream.readLandmark(name: String): Landmark {
            require(readInt() == MAGIC) { "Not a landmark" }
            val radius = readFloat()
            val top = readFloat()
            val look = readFloat()
            readFloat() // not used yet
            val wallAlong = readFloat()
            val wallUp = readFloat()
            val reach = readFloat()
            val size = readUnsignedByte()
            val heights = ByteArray(size * size).also { readFully(it) }
            val plants = List(readUnsignedShort()) { Plant(readUnsignedByte(), readShort() * UNIT, readShort() * UNIT, readShort() * UNIT, readUnsignedByte() / 500f) }
            return Landmark(name, radius, top, look, wallAlong, wallUp, reach, size, heights, plants, List(LEVELS) { ByteArray(readInt()).also { readFully(it) } })
        }

        private fun read(packed: ByteArray) = DataInputStream(BufferedInputStream(InflaterInputStream(ByteArrayInputStream(packed)), 16384)).use {
            val vertices = it.readUnsignedShort()
            val triangles = it.readUnsignedShort()
            fun differences(count: Int): ShortArray {
                var last = 0
                return ShortArray(count) { _ -> last += it.readShort(); last.toShort() }
            }
            fun bytes() = ByteArray(vertices).also { bytes -> it.readFully(bytes) }
            val x = differences(vertices)
            val y = differences(vertices)
            val z = differences(vertices)
            Level(x, y, z, Array(3) { bytes() }, Array(4) { bytes() }, Array(4) { bytes() }, differences(triangles * 3))
        }
    }
}

/**
 *  The natural wonders on the map that have a [Landmark]. Each stands on its own tile, with its edge laid over the land and fading into it.
 *
 *  The two simpler levels of detail stay as long as the tile is known. The one for seeing it from close by, which is five times as much, only comes for that and goes again.
 */
internal class Landmarks(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    class Placed(val tile: Int, val model: Landmark) {
        /** By level */
        internal val meshes = arrayOfNulls<MapMesh>(Landmark.LEVELS)
        internal var framesUnused = 0
        /** The shape of the land when it was laid over it */
        internal var land = -1
    }

    private val sample = TerrainField.Sample()
    var placed: List<Placed> = emptyList()
        private set
    val bytes get() = placed.sumOf { it.meshes.sumOf { mesh -> mesh?.bytes ?: 0L } }

    /** To be called after each change of the map */
    fun update(views: List<TileView>, isKnown: (Int) -> Boolean) {
        val before = placed
        var now: ArrayList<Placed>? = null
        for (tile in views.indices) {
            val name = views[tile].naturalWonder ?: continue
            if (!isKnown(tile)) continue
            val model = Landmark.of(name) ?: continue
            if (now == null) now = ArrayList()
            now.add(before.firstOrNull { it.tile == tile && it.model === model } ?: Placed(tile, model))
        }
        placed = now ?: emptyList()
        for (old in before) if (old !in placed) release(old)
        for (it in placed) if (it.land != field.versionAt(it.tile)) {
            release(it)
            it.land = field.versionAt(it.tile)
        }
    }

    /** They are made again when next seen */
    fun trim() { for (it in placed) release(it) }

    private fun release(it: Placed) {
        for (level in it.meshes.indices) {
            it.meshes[level]?.dispose()
            it.meshes[level] = null
        }
    }

    /** @param points How large a world unit is on the screen, in points
     *  @return what to draw there */
    fun mesh(it: Placed, points: Float): MapMesh {
        val wanted = if (points >= CLOSE_POINTS) 0 else if (points >= USUAL_POINTS) 1 else 2
        if (wanted == 0) it.framesUnused = 0
        else if (it.meshes[0] != null && ++it.framesUnused > KEPT_FRAMES) {
            it.meshes[0]?.dispose()
            it.meshes[0] = null
        }
        it.meshes[wanted]?.let { mesh -> return mesh }
        if (wanted == 0) {
            val shape = it.model.levelSoon(0) ?: return it.meshes[1] ?: make(it, 1, it.model.level(1))
            it.model.forget(0)
            return make(it, 0, shape)
        }
        return make(it, wanted, it.model.level(wanted)).also { _ -> it.model.forget(wanted) }
    }

    private fun make(at: Placed, level: Int, shape: Landmark.Level): MapMesh {
        val land = landAround(at.tile)
        val count = shape.x.size
        val vertices = FloatArray(count * FLOATS_PER_VERTEX)
        val centerX = grid.x[at.tile]
        val centerZ = grid.z[at.tile]
        fun share(bytes: ByteArray, i: Int) = (bytes[i].toInt() and 0xFF) / 255f
        var to = 0
        for (i in 0 until count) {
            val x = shape.x[i] * Landmark.UNIT
            val y = shape.y[i] * Landmark.UNIT
            val z = shape.z[i] * Landmark.UNIT
            vertices[to++] = centerX + x
            // The ground between its points is not exactly where it should be
            vertices[to++] = y + heightOf(land, x, z) + LIFT * smoothStep(0.05f, 0.01f, y)
            vertices[to++] = centerZ + z
            vertices[to++] = MeshWriter.packBytes(shape.normals[0][i] / 254f + 0.5f, shape.normals[1][i] / 254f + 0.5f, shape.normals[2][i] / 254f + 0.5f, 0f)
            vertices[to++] = MeshWriter.packBytes(share(shape.colors[0], i), share(shape.colors[1], i), share(shape.colors[2], i), share(shape.colors[3], i))
            vertices[to++] = MeshWriter.packBytes(share(shape.matter[0], i), share(shape.matter[1], i), share(shape.matter[2], i), share(shape.matter[3], i))
        }
        val mesh = MapMesh(count, shape.indices.size, MeshWriter.position(), MeshWriter.bytes("a_normal"), MeshWriter.bytes("a_color"), MeshWriter.bytes("a_matter"))
        mesh.setVertices(vertices)
        mesh.setIndices(shape.indices)
        at.meshes[level] = mesh
        return mesh
    }

    /** Heights of the land around the middle of a tile, in rows */
    private fun landAround(tile: Int) = FloatArray(LAND * LAND) { i ->
        val x = grid.x[tile] + (i % LAND / (LAND - 1f) * 2 - 1) * LAND_REACH
        val z = grid.z[tile] + (i / LAND / (LAND - 1f) * 2 - 1) * LAND_REACH
        val at = grid.tileAt(x, z).let { if (it < 0) tile else it }
        field.surfaceHeight(at, grid.wrapNear(x, grid.x[at]), z, sample)
    }

    private fun heightOf(land: FloatArray, x: Float, z: Float): Float {
        val column = ((x / LAND_REACH + 1) / 2 * (LAND - 1)).coerceIn(0f, LAND - 1.001f)
        val row = ((z / LAND_REACH + 1) / 2 * (LAND - 1)).coerceIn(0f, LAND - 1.001f)
        val c = column.toInt()
        val r = row.toInt()
        return mix(mix(land[r * LAND + c], land[r * LAND + c + 1], column - c), mix(land[(r + 1) * LAND + c], land[(r + 1) * LAND + c + 1], column - c), row - r)
    }

    /** Before anything else is drawn over the land. Blending is only for their edges. */
    fun begin(shader: ShaderProgram) {
        shader.set("u_ground", 7)
        shader.set("u_detail", 2)
        Gdx.gl.glEnable(GL20.GL_BLEND)
        Gdx.gl.glBlendFunc(GL20.GL_SRC_ALPHA, GL20.GL_ONE_MINUS_SRC_ALPHA)
        Gdx.gl.glEnable(GL20.GL_CULL_FACE)
    }

    fun end() {
        Gdx.gl.glDisable(GL20.GL_CULL_FACE)
        Gdx.gl.glDisable(GL20.GL_BLEND)
    }

    override fun dispose() {
        for (it in placed) release(it)
        placed = emptyList()
    }

    companion object {
        private const val FLOATS_PER_VERTEX = 6
        /** From how many points per world unit on each level is used. The usual view (zoom 1) lies between 11 and 20, one twice as near between 20 and 45, the card that tells of a wonder above 45. */
        private const val CLOSE_POINTS = 45f
        private const val USUAL_POINTS = 11f
        private const val KEPT_FRAMES = 600
        private const val LAND = 25
        private const val LAND_REACH = 1.14f
        private const val LIFT = 0.010f

        /** Trees, bushes and stones that belong to it, and its shadow */
        fun furnish(model: Landmark, site: Site, props: PropBuilder, details: PropBuilder) {
            val random = site.random
            val size = SHADOW_POSTS
            for (row in 0 until size) for (column in 0 until size) {
                val x = ((column + 0.5f) / size * 2 - 1) * model.radius
                val z = ((row + 0.5f) / size * 2 - 1) * model.radius
                val height = model.heightAt(x, z)
                if (height > 0.03f) props.cast(site.x + x, site.z + z, model.radius / size, height)
            }
            for (plant in model.plants) {
                val x = site.x + plant.x
                val z = site.z + plant.z
                val y = max(0f, site.ground(plant.x, plant.z)) + plant.y
                val turn = site.angle()
                val s = plant.size
                when (plant.kind) {
                    0 -> props.conifer(x, y, z, s, Flora.PINE, turn)
                    1 -> props.conifer(x, y, z, s, Flora.COLD_PINE, turn)
                    2 -> props.poplar(x, y, z, s, ASPEN, turn, random)
                    3 -> props.poplar(x, y, z, s, GOLDEN_ASPEN, turn, random)
                    4 -> props.broadleaf(x, y, z, s, Flora.OAK, turn, random)
                    5 -> props.broadleaf(x, y, z, s, if (site.chance(0.3f)) Flora.JUNGLE_LIGHT else Flora.JUNGLE, turn, random)
                    6 -> details.bush(x, y, z, s, SCRUB, random)
                    7 -> props.umbrellaPine(x, y, z, s, DESERT_OAK, turn, random)
                    8 -> details.tuft(x, y, z, s, SPINIFEX, null, random)
                    9 -> props.palm(x, y, z, s, turn)
                    10 -> props.broadleaf(x, y, z, s, CHERRY, turn, random)
                    11 -> details.boulder(x, y, z, s, Flora.STONE, random)
                    12 -> details.reeds(x, y, z, s, Flora.REED)
                    13 -> details.tuft(x, y, z, s, Flora.LIME, null, random)
                }
            }
        }

        private const val SHADOW_POSTS = 11
        private val ASPEN = Paint(0.40f, 0.50f, 0.20f, 0.8f, isLeafy = true)
        private val GOLDEN_ASPEN = Paint(0.72f, 0.58f, 0.16f, 0.8f, isLeafy = true)
        private val DESERT_OAK = Paint(0.32f, 0.36f, 0.23f, 0.7f, isLeafy = true)
        private val SCRUB = Paint(0.36f, 0.39f, 0.23f, 0.5f, isLeafy = true)
        private val SPINIFEX = Paint(0.62f, 0.58f, 0.34f, 0.5f)
        private val CHERRY = Paint(0.92f, 0.62f, 0.70f, 0.8f, isLeafy = true)
    }
}
