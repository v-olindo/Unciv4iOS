package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.Gdx
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import java.io.BufferedInputStream
import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.io.File
import java.io.FilterInputStream
import java.io.InputStream
import java.io.RandomAccessFile
import java.util.concurrent.atomic.AtomicLong
import java.util.zip.InflaterInputStream
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.roundToInt

/** A building, ready to be copied into a mesh. Front towards +z, standing on y = 0.
 *  @param remake What is done to each of its shapes once it is unpacked */
internal class Prefab(val name: String, val minX: Float, val maxX: Float, val minZ: Float, val maxZ: Float, val height: Float, private val packed: Packed, private val remake: ((Shape) -> Shape)? = null) {
    private var unpacked: Pair<Shape, Shape>? = null
    private val shapes: Pair<Shape, Shape> get() {
        lastUse = Prefabs.nextUse()
        unpacked?.let { return it }
        val fresh = Prefabs.unpack(packed.bytes()).let { if (remake == null) it else Pair(remake.invoke(it.first), remake.invoke(it.second)) }
        unpacked = fresh
        Prefabs.hasUnpacked(this, fresh.first.bytes + fresh.second.bytes)
        return fresh
    }
    /** Counts up with each use of any of them */
    var lastUse = 0L
        private set
    /** Whoever still works with its shapes keeps them */
    fun packAway() { unpacked = null }
    private val resurfaced = HashMap<Prefabs.Strip, Prefab>()
    /** The same with what is made of the strip [from] made of the material [to] instead: the deck of a bridge, which is paved like the road that leads to it */
    fun resurfaced(from: Prefabs.Strip, to: Prefabs.Strip) =
        if (from === to) this else resurfaced.getOrPut(to) { Prefab(name, minX, maxX, minZ, maxZ, height, packed) { it.resurfaced(from, to) } }
    val near get() = shapes.first
    val far get() = shapes.second
    /** From high above, where it is a few pixels wide: only the largest faces of [far] */
    val distant get() = reduced ?: shapes.second.reduced().also { reduced = it }
    private var reduced: Shape? = null
    /** It is unpacked anew when it is needed again */
    fun forget() {
        unpacked = null
        reduced = null
        resurfaced.clear()
    }
    val width get() = maxX - minX
    val depth get() = maxZ - minZ

    /** One level of detail, component by component. See `pack` in tools/buildings3d/build.py for the units. */
    class Shape(
        val x: ShortArray, val y: ShortArray, val z: ShortArray, val normalX: ByteArray, val normalY: ByteArray, val normalZ: ByteArray,
        /** Texture coordinates as the vertex buffer has them */
        val uv: IntArray,
        val red: ByteArray, val green: ByteArray, val blue: ByteArray, val occlusion: ByteArray,
        /** Which material, see [Materials]: how rough, and whether metal. 0 for none. */
        val matter: ByteArray,
        /** Which colour of the [Tints] applies */
        val slot: ByteArray,
        val indices: ShortArray
    ) {
        /** In memory: what each corner and each triangle takes in the arrays above */
        val bytes get() = x.size * 19 + indices.size * 2

        fun resurfaced(from: Prefabs.Strip, to: Prefabs.Strip): Shape {
            val other = uv.copyOf()
            val colors = arrayOf(red.copyOf(), green.copyOf(), blue.copyOf())
            val kinds = matter.copyOf()
            // The material's own colour, and not what the strip was painted with: as GroundBatch does it for roads
            val tint = to.tint?.let { floatArrayOf(it.r, it.g, it.b) }
            for (i in uv.indices) {
                val share = ((uv[i] ushr 16) / V_UNITS - from.top) / (from.bottom - from.top)
                if (matter[i].toInt() != 0 || share < -0.01f || share > 1.01f) continue
                other[i] = ((to.top + share.coerceIn(0f, 1f) * (to.bottom - to.top)) * V_UNITS).roundToInt().shl(16) or (uv[i] and 0xFFFF)
                if (tint != null) for (c in 0..2) colors[c][i] = (tint[c] * COLOR_UNITS).roundToInt().coerceAtMost(255).toByte()
                kinds[i] = to.matter.toByte()
            }
            return Shape(x, y, z, normalX, normalY, normalZ, other, colors[0], colors[1], colors[2], occlusion, kinds, slot, indices)
        }

        /** The faces that make up most of what is seen from above and in front, whichever way it is turned */
        fun reduced(): Shape {
            val count = indices.size / 3
            if (count <= FEWEST_FACES) return this
            fun corner(face: Int, k: Int) = indices[face * 3 + k].toInt() and 0xFFFF
            val weights = FloatArray(count) { face ->
                val a = corner(face, 0)
                val b = corner(face, 1)
                val c = corner(face, 2)
                val abX = (x[b] - x[a]).toFloat(); val abY = (y[b] - y[a]).toFloat(); val abZ = (z[b] - z[a]).toFloat()
                val acX = (x[c] - x[a]).toFloat(); val acY = (y[c] - y[a]).toFloat(); val acZ = (z[c] - z[a]).toFloat()
                val upwards = abZ * acX - abX * acZ
                val sideways = hypot(abY * acZ - abZ * acY, abX * acY - abY * acX)
                max(0f, upwards) * 0.66f + sideways * 0.24f
            }
            val order = weights.indices.sortedByDescending { weights[it] }
            val whole = weights.sum()
            var share = 0f
            val kept = ArrayList<Int>()
            for (face in order) {
                if (kept.size >= MOST_FACES || kept.size >= FEWEST_FACES && share > ENOUGH * whole) break
                kept.add(face)
                share += weights[face]
            }
            val places = LinkedHashMap<Int, Int>()
            val faces = ShortArray(kept.size * 3) { places.getOrPut(corner(kept[it / 3], it % 3)) { places.size }.toShort() }
            val from = places.keys.toIntArray()
            fun shorts(of: ShortArray) = ShortArray(from.size) { of[from[it]] }
            fun bytes(of: ByteArray) = ByteArray(from.size) { of[from[it]] }
            return Shape(shorts(x), shorts(y), shorts(z), bytes(normalX), bytes(normalY), bytes(normalZ), IntArray(from.size) { uv[from[it]] }, bytes(red), bytes(green), bytes(blue), bytes(occlusion), bytes(matter), bytes(slot), faces)
        }
    }

    companion object {
        const val UNIT = 1 / 20000f
        private const val V_UNITS = 32767f
        private const val COLOR_UNITS = 127.5f
        private const val FEWEST_FACES = 6
        private const val MOST_FACES = 34
        private const val ENOUGH = 0.92f
    }
}

/** A packed model: left where it is in its [file] until it is needed, as all of them together would take 31 MB. [held]: where there is no file to go back to, as in a jar. */
internal class Packed(private val file: File?, private val from: Long, private val size: Int, private val held: ByteArray?) {
    fun bytes(): ByteArray {
        if (held != null) return held
        val access = RandomAccessFile(file!!, "r")
        try {
            access.seek(from)
            return ByteArray(size).also { access.readFully(it) }
        } finally {
            access.close()
        }
    }
}

/** Knows how far it has been read */
private class Counting(stream: InputStream) : FilterInputStream(stream) {
    var position = 0L
        private set

    override fun read() = super.read().also { if (it >= 0) position++ }
    override fun read(bytes: ByteArray, offset: Int, length: Int) = super.read(bytes, offset, length).also { if (it > 0) position += it }
    override fun skip(count: Long) = super.skip(count).also { position += it }
}

/** Everything built that has a model, by name: "culture/plan". Written by tools/buildings3d. */
internal object Prefabs {
    private const val MAGIC = 0x424C4433 // "BLD3"
    /** The buildings of one people in one age take 2 MB */
    internal const val MOST_UNPACKED = 12 * 1024 * 1024

    /** Lower and upper edge of a material in the texture atlas */
    /** @param tint Of a material with a colour of its own, as the vertices need it
     *  @param matter See [Shape.matter][Prefab.Shape.matter] */
    class Strip(val top: Float, val bottom: Float, val tint: com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint? = null, val matter: Int = 0)

    private val strips = HashMap<String, Strip>()
    private val models = HashMap<String, Prefab>()

    operator fun get(name: String): Prefab? {
        load()
        return models[name]
    }

    fun strip(name: String): Strip {
        load()
        return (if (Materials.isOn) Materials.strip(name) else null) ?: strips.getValue(name)
    }

    /** When other materials are wanted from now on */
    fun forget() {
        for (model in models.values) model.forget()
        synchronized(unpacked) {
            unpacked.clear()
            unpackedBytes = 0
        }
    }

    private val unpacked = ArrayList<Pair<Prefab, Int>>()
    var unpackedBytes = 0
        private set
    private val uses = AtomicLong()
    fun nextUse() = uses.incrementAndGet()
    /** All of them together would take some 70 MB, and every people and age the player meets adds to it. So those that have not been needed for longest are packed again. */
    fun hasUnpacked(model: Prefab, bytes: Int) = synchronized(unpacked) {
        unpacked.add(model to bytes)
        unpackedBytes += bytes
        if (unpackedBytes > MOST_UNPACKED) {
            val order = unpacked.sortedByDescending { it.first.lastUse }
            unpacked.clear()
            unpackedBytes = 0
            for (it in order) if (unpackedBytes + it.second <= MOST_UNPACKED * 2 / 3) {
                unpacked.add(it)
                unpackedBytes += it.second
            } else it.first.packAway()
        }
    }

    fun names(): Set<String> {
        load()
        return models.keys
    }

    /** Also called ahead of time by [MapPreloader][com.unciv.ui.screens.worldscreen.worldmap.map3d.MapPreloader], on another thread */
    @Synchronized
    fun load() {
        if (models.isNotEmpty()) return
        read("Buildings.bin")
        // Improvements of the land are made by themselves
        read("Works.bin")
        // Made in Blender by tools/tracks3d. Some take the place of older ones.
        read("Tracks.bin")
        // Likewise by tools/ways3d: bridges
        read("Ways.bin")
    }

    private fun read(pack: String) {
        val handle = Gdx.files.internal("${UnitModels.FOLDER}/$pack")
        val onDisk = handle.file().takeIf { it.isFile }
        val counting = Counting(BufferedInputStream(handle.read(), 16384))
        DataInputStream(counting).use { file ->
            require(file.readInt() == MAGIC) { "Not a pack of buildings" }
            val stripCount = file.readUnsignedShort()
            val modelCount = file.readUnsignedShort()
            for (i in 0 until stripCount) strips[file.readUTF()] = Strip(file.readFloat(), file.readFloat())
            for (i in 0 until modelCount) {
                val name = file.readUTF()
                val minX = file.readFloat()
                val maxX = file.readFloat()
                val minZ = file.readFloat()
                val maxZ = file.readFloat()
                val height = file.readFloat()
                val size = file.readInt()
                val from = counting.position
                val packed = if (onDisk == null) Packed(null, 0, size, ByteArray(size).also { file.readFully(it) })
                    else Packed(onDisk, from, size, null).also { var left = size; while (left > 0) left -= file.skipBytes(left).also { done -> check(done > 0) { "$pack ends too soon" } } }
                models[name] = Prefab(name, minX, maxX, minZ, maxZ, height, packed)
            }
        }
    }

    /** Models stay packed until one is needed, see [hasUnpacked]
     *  @return near and far */
    fun unpack(packed: ByteArray): Pair<Prefab.Shape, Prefab.Shape> =
        DataInputStream(BufferedInputStream(InflaterInputStream(ByteArrayInputStream(packed)), 16384)).use { it.readShape() to it.readShape() }

    private fun DataInputStream.readShape(): Prefab.Shape {
        val vertices = readUnsignedShort()
        val triangles = readUnsignedShort()
        fun shorts() = ShortArray(vertices) { readShort() }
        fun bytes() = ByteArray(vertices).also { readFully(it) }
        val x = shorts()
        val y = shorts()
        val z = shorts()
        val normalX = bytes()
        val normalY = bytes()
        val normalZ = bytes()
        val u = shorts()
        val v = shorts()
        val uv = IntArray(vertices) { (v[it].toInt() shl 16) or (u[it].toInt() and 0xFFFF) }
        var red = bytes()
        var green = bytes()
        var blue = bytes()
        val occlusion = bytes()
        var slot = bytes()
        // The same with physical materials: another place in another atlas, and other colours
        val isPhysical = Materials.isOn
        val otherV = shorts()
        val otherColors = Array(3) { bytes() }
        val otherSlot = bytes()
        var matter = bytes()
        if (isPhysical) {
            for (i in uv.indices) uv[i] = (otherV[i].toInt() shl 16) or (u[i].toInt() and 0xFFFF)
            red = otherColors[0]
            green = otherColors[1]
            blue = otherColors[2]
            slot = otherSlot
        } else matter = ByteArray(vertices)
        var last = 0
        val indices = ShortArray(triangles * 3) {
            last += readShort()
            last.toShort()
        }
        return Prefab.Shape(x, y, z, normalX, normalY, normalZ, uv, red, green, blue, occlusion, matter, slot, indices)
    }
}
