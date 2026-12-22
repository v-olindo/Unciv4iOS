package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowCasters
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** Colours of one particular building. The order is that of the slots in tools/buildings3d/mesh.py. */
internal class Tints(wall: Paint, roof: Paint, nation1: Paint, nation2: Paint) {
    val paints = arrayOf(Paint(1f, 1f, 1f), wall, roof, nation1, nation2)

    companion object {
        val PLAIN = Paint(1f, 1f, 1f).let { Tints(it, it, it, it) }
    }
}

/** Copies buildings into meshes: one draw call for all of a chunk, in two levels of detail. */
internal class BuildingBatch(private val shadows: ShadowCasters) {
    private val near = Output()
    private val far = Output()
    /** How burnt everything added from now on looks, 0 to 1 */
    var charring = 0f

    /**
     *  @param turn Counterclockwise from above, in radians
     *  @param scaleX,scaleY,scaleZ Along the building's own width, height and depth
     *  @param isSmall Not worth drawing from afar
     */
    fun add(prefab: Prefab, x: Float, y: Float, z: Float, turn: Float, tints: Tints, scaleX: Float = 1f, scaleY: Float = scaleX, scaleZ: Float = scaleX, isSmall: Boolean = false, isCasting: Boolean = true) {
        near.copy(prefab.near, x, y, z, turn, tints, scaleX, scaleY, scaleZ)
        if (!isSmall) far.copy(prefab.far, x, y, z, turn, tints, scaleX, scaleY, scaleZ)
        if (isCasting) cast(prefab, x, z, turn, scaleX, scaleY, scaleZ)
    }

    /** As one or two posts along its longer side */
    private fun cast(prefab: Prefab, x: Float, z: Float, turn: Float, scaleX: Float, scaleY: Float, scaleZ: Float) {
        val width = prefab.width * scaleX
        val depth = prefab.depth * scaleZ
        val radius = min(width, depth) * 0.42f
        val count = (max(width, depth) / min(width, depth) + 0.4f).toInt().coerceIn(1, 4)
        val reach = max(width, depth) - min(width, depth)
        val middleX = (prefab.minX + prefab.maxX) / 2 * scaleX
        val middleZ = (prefab.minZ + prefab.maxZ) / 2 * scaleZ
        for (i in 0 until count) {
            val along = if (count == 1) 0f else (i / (count - 1f) - 0.5f) * reach
            val localX = middleX + (if (width > depth) along else 0f)
            val localZ = middleZ + (if (width > depth) 0f else along)
            shadows.add(x + localX * cos(turn) + localZ * sin(turn), z - localX * sin(turn) + localZ * cos(turn), radius, prefab.height * scaleY * 0.85f)
        }
    }

    fun toMeshes() = near.toMeshes()
    fun toFarMeshes() = far.toMeshes()

    private inner class Output {
        private var writer = MeshWriter(FLOATS_PER_VERTEX)
        private val full = ArrayList<MeshWriter>()

        fun copy(shape: Prefab.Shape, x: Float, y: Float, z: Float, turn: Float, tints: Tints, scaleX: Float, scaleY: Float, scaleZ: Float) {
            if (!writer.hasRoomFor(shape.x.size)) {
                full.add(writer)
                writer = MeshWriter(FLOATS_PER_VERTEX)
            }
            val c = cos(turn)
            val s = sin(turn)
            val first = writer.vertexCount
            for (i in shape.x.indices) {
                val localX = shape.x[i] * Prefab.UNIT * scaleX
                val localZ = shape.z[i] * Prefab.UNIT * scaleZ
                writer.put(x + localX * c + localZ * s)
                writer.put(y + shape.y[i] * Prefab.UNIT * scaleY)
                writer.put(z - localX * s + localZ * c)
                val nx = shape.normalX[i] / 254f
                val nz = shape.normalZ[i] / 254f
                writer.put(MeshWriter.packBytes(nx * c + nz * s + 0.5f, shape.normalY[i] / 254f + 0.5f, -nx * s + nz * c + 0.5f, 0f))
                // The upper half stays far below 0x7F80, so this is never read as "not a number", which some hardware would alter
                writer.put(Float.fromBits(shape.uv[i]))
                val tint = tints.paints[shape.slot[i].toInt()]
                val bright = (1 - 0.72f * charring) / 127.5f / COLOR_RANGE
                writer.put(MeshWriter.packBytes(
                    (shape.red[i].toInt() and 0xFF) * bright * tint.r, (shape.green[i].toInt() and 0xFF) * bright * tint.g, (shape.blue[i].toInt() and 0xFF) * bright * tint.b,
                    (shape.occlusion[i].toInt() and 0xFF) / 255f
                ))
            }
            for (index in shape.indices) writer.index(first + index)
        }

        fun toMeshes(): List<Mesh> = (full + writer).mapNotNull { it.toMesh(*attributes()) }
    }

    companion object {
        internal const val FLOATS_PER_VERTEX = 6
        /** Colours up to this bright fit into a byte. Also in the shader. */
        const val COLOR_RANGE = 1.25f

        fun attributes() = arrayOf(
            MeshWriter.position(), MeshWriter.bytes("a_normal"), VertexAttribute(Usage.Generic, 2, GL20.GL_UNSIGNED_SHORT, true, "a_texCoord0"), MeshWriter.bytes("a_color")
        )

        /** The atlas repeats 16 times over the range of a coordinate; the other one uses half of its range */
        fun packCoordinates(u: Float, v: Float) = Float.fromBits(((v * 32767).toInt() shl 16) or ((u / 16 * 65535).toInt().coerceIn(0, 65535)))
    }
}

/** Textured patches and ribbons lying on the ground: pavements, roads, fields. They follow the relief and can fade out at their edges. */
internal class GroundBatch(private val field: TerrainField, private val grid: HexGrid3D) {
    private val writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX)
    private val sample = TerrainField.Sample()

    fun toMesh(): Mesh? = writer.toMesh(*BuildingBatch.attributes())
    fun hasRoomFor(vertices: Int) = writer.hasRoomFor(vertices)

    /** @param v 0 to 1 across the strip
     *  @param u in repeats of the atlas */
    fun vertex(tile: Int, localX: Float, localZ: Float, strip: Prefabs.Strip, u: Float, v: Float, paint: Paint, alpha: Float, lift: Float = 0f): Int {
        val x = grid.x[tile] + localX
        val z = grid.z[tile] + localZ
        writer.put(x)
        writer.put(field.surfaceHeight(tile, x, z, sample) + 0.010f + lift)
        writer.put(z)
        writer.put(UP)
        writer.put(BuildingBatch.packCoordinates(u, strip.bottom + (strip.top - strip.bottom) * v))
        writer.put(MeshWriter.packBytes(paint.r / BuildingBatch.COLOR_RANGE, paint.g / BuildingBatch.COLOR_RANGE, paint.b / BuildingBatch.COLOR_RANGE, alpha))
        return writer.vertexCount - 1
    }

    fun triangle(a: Int, b: Int, c: Int) = writer.triangle(a, b, c)

    companion object {
        private val UP = MeshWriter.packBytes(0.5f, 1f, 0.5f, 0f)
        /** How often the atlas repeats per world unit, when a strip of 48 pixels is as wide as this */
        fun repeatsPerUnit(stripWidth: Float) = 48f / 512f / stripWidth
    }
}
