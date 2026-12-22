package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.Gdx
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import java.io.BufferedInputStream
import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.util.zip.InflaterInputStream

/** A building, ready to be copied into a mesh. Front towards +z, standing on y = 0. */
internal class Prefab(val name: String, val minX: Float, val maxX: Float, val minZ: Float, val maxZ: Float, val height: Float, private val packed: ByteArray) {
    private val shapes by lazy { Prefabs.unpack(packed) }
    val near get() = shapes.first
    val far get() = shapes.second
    val width get() = maxX - minX
    val depth get() = maxZ - minZ

    /** One level of detail, component by component. See `pack` in tools/buildings3d/build.py for the units. */
    class Shape(
        val x: ShortArray, val y: ShortArray, val z: ShortArray, val normalX: ByteArray, val normalY: ByteArray, val normalZ: ByteArray,
        /** Texture coordinates as the vertex buffer has them */
        val uv: IntArray,
        val red: ByteArray, val green: ByteArray, val blue: ByteArray, val occlusion: ByteArray,
        /** Which colour of the [Tints] applies */
        val slot: ByteArray,
        val indices: ShortArray
    )

    companion object {
        const val UNIT = 1 / 20000f
    }
}

/** Everything built that has a model, by name: "culture/plan". Written by tools/buildings3d. */
internal object Prefabs {
    private const val MAGIC = 0x424C4432 // "BLD2"

    /** Lower and upper edge of a material in the texture atlas */
    class Strip(val top: Float, val bottom: Float)

    private val strips = HashMap<String, Strip>()
    private val models = HashMap<String, Prefab>()

    operator fun get(name: String): Prefab? {
        load()
        return models[name]
    }

    fun strip(name: String): Strip {
        load()
        return strips.getValue(name)
    }

    fun names(): Set<String> {
        load()
        return models.keys
    }

    private fun load() {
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
        val red = bytes()
        val green = bytes()
        val blue = bytes()
        val occlusion = bytes()
        val slot = bytes()
        var last = 0
        val indices = ShortArray(triangles * 3) {
            last += readShort()
            last.toShort()
        }
        return Prefab.Shape(x, y, z, normalX, normalY, normalZ, uv, red, green, blue, occlusion, slot, indices)
    }
}
