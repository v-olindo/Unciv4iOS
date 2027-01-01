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
import java.io.EOFException
import java.util.concurrent.FutureTask
import java.util.zip.InflaterInputStream
import kotlin.concurrent.thread
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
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
    val plants: List<Plant>,
    /** Where each level of detail begins in the file. Packed they are 300 KB for each wonder, and read again only when one comes near. */
    private val starts: IntArray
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
    private fun task(level: Int): FutureTask<Level> = levels[level] ?: FutureTask { read(level) }.also { levels[level] = it }

    private fun read(level: Int): Level = DataInputStream(BufferedInputStream(fileOf(name).read(), 16384)).use {
        it.skipAll(starts[level])
        unpack(ByteArray(it.readInt()).also(it::readFully))
    }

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
        /** Of the file before the heights: [MAGIC], seven numbers, and a byte for how many heights there are on each side */
        private const val HEADER_BYTES = 4 + 7 * 4 + 1
        private const val PLANT_BYTES = 1 + 3 * 2 + 1
        private val known = HashMap<String, Landmark?>()

        /** `null` for those that have none, like all of mods */
        fun of(name: String): Landmark? = known.getOrPut(name) {
            val file = fileOf(name)
            if (!file.exists()) return@getOrPut null
            try {
                DataInputStream(BufferedInputStream(file.read(), 16384)).use { it.readLandmark(name, file.length()) }
            } catch (ex: Exception) {
                Log.error("Could not read the model of $name", ex)
                null
            }
        }

        private fun fileOf(name: String) = Gdx.files.internal("$FOLDER/${name.replace("'", "")}.bin")

        private fun DataInputStream.skipAll(count: Int) {
            var left = count
            while (left > 0) {
                val skipped = skipBytes(left)
                if (skipped <= 0) throw EOFException()
                left -= skipped
            }
        }

        private fun DataInputStream.readLandmark(name: String, fileLength: Long): Landmark {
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
            var at = HEADER_BYTES + heights.size + 2 + plants.size * PLANT_BYTES
            val starts = IntArray(LEVELS)
            for (level in 0 until LEVELS) {
                starts[level] = at
                val length = readInt()
                at += 4 + length
                // Better to do without it from the start than to fail in the middle of a game
                require(length >= 0 && at <= fileLength) { "Not all of it is there" }
                skipAll(length)
            }
            return Landmark(name, radius, top, look, wallAlong, wallUp, reach, size, heights, plants, starts)
        }

        private fun unpack(packed: ByteArray) = DataInputStream(BufferedInputStream(InflaterInputStream(ByteArrayInputStream(packed)), 16384)).use {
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
                // The wind bends all of them equally far, which would lay small ones flat
                fun calm(paint: Paint) = Paint(paint.r, paint.g, paint.b, paint.sway * min(1f, s * 3.5f), isLeafy = true)
                when (plant.kind) {
                    0 -> props.conifer(x, y, z, s, calm(Flora.PINE), turn)
                    1 -> props.conifer(x, y, z, s, calm(Flora.COLD_PINE), turn)
                    2 -> props.poplar(x, y, z, s, calm(ASPEN), turn, random)
                    3 -> props.poplar(x, y, z, s, calm(GOLDEN_ASPEN), turn, random)
                    4 -> props.broadleaf(x, y, z, s, calm(Flora.OAK), turn, random)
                    5 -> props.broadleaf(x, y, z, s, calm(if (site.chance(0.3f)) Flora.JUNGLE_LIGHT else Flora.JUNGLE), turn, random)
                    6 -> details.bush(x, y, z, s, calm(SCRUB), random)
                    7 -> props.umbrellaPine(x, y, z, s, calm(DESERT_OAK), turn, random)
                    8 -> details.tuft(x, y, z, s, calm(SPINIFEX), null, random)
                    9 -> props.palm(x, y, z, s, turn)
                    10 -> props.broadleaf(x, y, z, s, calm(CHERRY), turn, random)
                    11 -> details.boulder(x, y, z, s, Flora.STONE, random)
                    18 -> details.boulder(x, y, z, s, RED_STONE.shade(site.between(0.85f, 1.15f)), random)
                    19 -> details.boulder(x, y, z, s, PALE_STONE.shade(site.between(0.85f, 1.1f)), random)
                    12 -> details.reeds(x, y, z, s, calm(Flora.REED))
                    13 -> details.tuft(x, y, z, s, calm(Flora.LIME), null, random)
                    14 -> shrine(props, x, y, z, s)
                    15 -> {
                        // The mouth of a mine, in a frame of timber
                        details.box(x, y - s * 0.6f, z + s * 0.15f, s * 1.1f, s * 1.35f, s * 0.5f, 0f, CityBuilder.TIMBER)
                        details.box(x, y - s * 0.6f, z + s * 0.42f, s * 0.72f, s * 1.05f, s * 0.04f, 0f, DARK)
                    }
                    16 -> monastery(props, x, y, z, s)
                    20 -> raft(props, details, x, y, z, s)
                    21 -> {
                        // Round, of wattle, with a high roof of straw
                        props.cone(x, y - 0.01f, z, s * 0.40f, s * 0.40f, s * 0.42f, 9, Paint(0.66f, 0.52f, 0.34f), 0f)
                        props.cone(x, y + s * 0.34f, z, s * 0.62f, 0f, s * 0.72f, 9, CityBuilder.THATCH, 0.6f)
                        details.box(x, y, z + s * 0.39f, s * 0.18f, s * 0.28f, s * 0.03f, 0f, DARK)
                        props.blob(x, y + s * 1.02f, z, s * 0.05f, s * 0.10f, 5, GOLD)
                    }
                    22 -> {
                        props.box(x, y - 0.01f, z, s * 0.50f, s * 0.30f, s * 0.42f, 0f, Paint(0.60f, 0.55f, 0.47f))
                        golden(props, x, y + s * 0.26f, z, s * 0.95f)
                    }
                    23 -> details.tuft(x, y, z, s, calm(Flora.LIME), FLOWERS[random.nextInt(FLOWERS.size)], random)
                    17 -> props.house(x, y, z, s, site.between(-0.25f, 0.25f), WHITEWASH.shade(site.between(0.90f, 1.02f)), CityBuilder.TERRACOTTA.shade(site.between(0.85f, 1.1f)))
                }
            }
        }

        /** A figure of gold: body, head and a crown like a fan */
        private fun golden(props: PropBuilder, x: Float, y: Float, z: Float, size: Float) {
            props.cone(x, y, z, size * 0.17f, size * 0.12f, size * 0.55f, 6, GOLD.shade(0.9f), 0.2f)
            props.blob(x, y + size * 0.52f, z, size * 0.11f, size * 0.20f, 6, GOLD)
            props.box(x, y + size * 0.62f, z - size * 0.03f, size * 0.40f, size * 0.22f, size * 0.03f, 0f, GOLD.shade(1.15f))
        }

        /** The raft of the Muisca: the one who is to rule, covered in gold, among priests and oarsmen */
        private fun raft(props: PropBuilder, details: PropBuilder, x: Float, y: Float, z: Float, size: Float) {
            for (i in -3..3) {
                val half = size * 0.60f * sqrt(1f - (i / 4.2f) * (i / 4.2f))
                props.tube(x - half, y + 0.004f, z + i * size * 0.105f, size * 0.055f, x + half, y + 0.004f, z + i * size * 0.105f, size * 0.055f, 5, GOLD.shade(if (i % 2 == 0) 0.78f else 0.92f))
            }
            props.cast(x, z, size * 0.5f, size * 0.15f)
            golden(props, x - size * 0.08f, y + size * 0.05f, z, size * 0.62f)
            for (i in 0 until 9) {
                val angle = i * 0.698f
                golden(details, x + cos(angle) * size * 0.42f, y + size * 0.05f, z + sin(angle) * size * 0.27f, size * 0.26f)
            }
            for (side in intArrayOf(-1, 1)) props.cone(x + side * size * 0.52f, y + size * 0.04f, z, size * 0.02f, size * 0.05f, size * 0.24f, 5, Paint(1f, 0.60f, 0.16f))
        }

        /** A small white temple on a walled terrace */
        private fun shrine(props: PropBuilder, x: Float, y: Float, z: Float, size: Float) {
            for (side in intArrayOf(-1, 1)) {
                props.box(x, y, z + side * size * 0.56f, size * 1.15f, size * 0.12f, size * 0.05f, 0f, WHITEWASH)
                props.box(x + side * size * 0.56f, y, z, size * 0.05f, size * 0.12f, size * 1.15f, 0f, WHITEWASH)
            }
            props.box(x, y, z, size * 0.55f, size * 0.36f, size * 0.45f, 0f, WHITEWASH)
            props.box(x, y, z + size * 0.23f, size * 0.14f, size * 0.24f, size * 0.01f, 0f, DARK)
            props.frustum(x, y + size * 0.36f, z, size * 0.80f, size * 0.68f, size * 0.16f, size * 0.10f, size * 0.30f, 0f, Paint(0.66f, 0.30f, 0.19f))
            props.cone(x, y + size * 0.64f, z, size * 0.03f, 0f, size * 0.22f, 5, CityBuilder.GOLD)
        }

        /** A court behind high walls, with a church, a tower and cypresses */
        private fun monastery(props: PropBuilder, x: Float, y: Float, z: Float, size: Float) {
            val stone = Paint(0.78f, 0.62f, 0.46f)
            for (side in intArrayOf(-1, 1)) {
                props.box(x, y - 0.04f, z + side * size * 0.70f, size * 2f, size * 0.55f + 0.04f, size * 0.12f, 0f, stone)
                props.box(x + side * size * 0.95f, y - 0.04f, z, size * 0.12f, size * 0.55f + 0.04f, size * 1.4f, 0f, stone.shade(0.95f))
            }
            props.house(x - size * 0.15f, y, z, size * 0.95f, 0f, stone.shade(1.1f), CityBuilder.TERRACOTTA)
            props.box(x + size * 0.58f, y, z - size * 0.25f, size * 0.26f, size * 1.25f, size * 0.26f, 0f, stone.shade(1.14f))
            props.frustum(x + size * 0.58f, y + size * 1.25f, z - size * 0.25f, size * 0.30f, size * 0.30f, 0f, 0f, size * 0.20f, 0f, CityBuilder.TERRACOTTA)
            for (i in 0..3) props.conifer(x - size * (1.25f + 0.28f * (i % 2)), y - 0.005f, z + size * (0.45f - 0.34f * i), size * 1.0f, Flora.PINE, i.toFloat())
        }

        private const val SHADOW_POSTS = 11
        private val GOLD = Paint(0.96f, 0.74f, 0.26f)
        private val FLOWERS = arrayOf(Paint(0.95f, 0.93f, 0.86f), Paint(0.94f, 0.80f, 0.24f), Paint(0.80f, 0.26f, 0.22f))
        private val RED_STONE = Paint(0.60f, 0.42f, 0.32f)
        private val PALE_STONE = Paint(0.74f, 0.69f, 0.60f)
        private val WHITEWASH = Paint(0.90f, 0.87f, 0.80f)
        private val DARK = Paint(0.09f, 0.07f, 0.06f)
        private val ASPEN = Paint(0.40f, 0.50f, 0.20f, 0.8f, isLeafy = true)
        private val GOLDEN_ASPEN = Paint(0.72f, 0.58f, 0.16f, 0.8f, isLeafy = true)
        private val DESERT_OAK = Paint(0.32f, 0.36f, 0.23f, 0.7f, isLeafy = true)
        private val SCRUB = Paint(0.36f, 0.39f, 0.23f, 0.5f, isLeafy = true)
        private val SPINIFEX = Paint(0.62f, 0.58f, 0.34f, 0.5f)
        private val CHERRY = Paint(0.92f, 0.62f, 0.70f, 0.8f, isLeafy = true)
    }
}
