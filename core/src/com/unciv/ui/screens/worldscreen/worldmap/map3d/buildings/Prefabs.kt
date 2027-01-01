package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.Gdx
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import java.io.BufferedInputStream
import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.util.zip.InflaterInputStream
import kotlin.math.hypot
import kotlin.math.max

/** A building, ready to be copied into a mesh. Front towards +z, standing on y = 0. */
internal class Prefab(val name: String, val minX: Float, val maxX: Float, val minZ: Float, val maxZ: Float, val height: Float, private val packed: ByteArray) {
    private var unpacked: Pair<Shape, Shape>? = null
    private val shapes get() = unpacked ?: Prefabs.unpack(packed).also { unpacked = it }
    val near get() = shapes.first
    val far get() = shapes.second
    /** From high above, where it is a few pixels wide: only the largest faces of [far] */
    val distant get() = reduced ?: shapes.second.reduced().also { reduced = it }
    private var reduced: Shape? = null
    /** It is unpacked anew when it is needed again */
    fun forget() {
        unpacked = null
        reduced = null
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
        private const val FEWEST_FACES = 6
        private const val MOST_FACES = 34
        private const val ENOUGH = 0.92f
    }
}

/** Everything built that has a model, by name: "culture/plan". Written by tools/buildings3d. */
internal object Prefabs {
    private const val MAGIC = 0x424C4433 // "BLD3"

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
    fun forget() { for (model in models.values) model.forget() }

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
    }

    private fun read(pack: String) {
        DataInputStream(BufferedInputStream(Gdx.files.internal("${UnitModels.FOLDER}/$pack").read(), 16384)).use { file ->
            require(file.readInt() == MAGIC) { "Not a pack of buildings" }
            val stripCount = file.readUnsignedShort()
            val modelCount = file.readUnsignedShort()
            for (i in 0 until stripCount) strips[file.readUTF()] = Strip(file.readFloat(), file.readFloat())
            for (i in 0 until modelCount) {
                val name = file.readUTF()
                models[name] = Prefab(name, file.readFloat(), file.readFloat(), file.readFloat(), file.readFloat(), file.readFloat(), ByteArray(file.readInt()).also { file.readFully(it) })
            }
        }
    }

    /** Models stay packed until one is needed: all of them would take 8 MB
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
