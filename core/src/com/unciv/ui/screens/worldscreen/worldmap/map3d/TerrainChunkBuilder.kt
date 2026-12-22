package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.sqrt

/**
 *  Builds the ground mesh for a group of tiles.
 *
 *  Each tile is a hexagon cut from a triangular lattice with [DETAIL] steps from centre to corner. The indices for the full lattice come first in
 *  the mesh, followed by those using every other point, for zoomed-out views.
 */
internal class TerrainChunkBuilder(private val grid: HexGrid3D, private val field: TerrainField) {
    private val sample = TerrainField.Sample()
    private val slope = TerrainField.Sample()

    fun build(tiles: IntArray): Mesh {
        val writer = MeshWriter(FLOATS_PER_VERTEX)
        for (tile in tiles) writeTile(writer, tile)
        for (first in 0 until tiles.size) writeIndices(writer, first * VERTICES_PER_TILE, 1)
        for (first in 0 until tiles.size) writeIndices(writer, first * VERTICES_PER_TILE, 2)
        return writer.toMesh(
            MeshWriter.position(), MeshWriter.bytes("a_shape"), MeshWriter.bytes("a_color"), MeshWriter.bytes("a_material"),
            VertexAttribute(Usage.Generic, 2, GL20.GL_UNSIGNED_SHORT, false, "a_tile")
        )!!
    }

    private fun writeTile(writer: MeshWriter, tile: Int) {
        val centerX = grid.x[tile]
        val centerZ = grid.z[tile]
        // Two small unsigned shorts in the space of one float
        val tileCoord = Float.fromBits((grid.row[tile] shl 16) or grid.column[tile])
        forEachPoint { a, b ->
            val x = centerX + (a + b * 0.5f) / DETAIL
            val z = centerZ - b * HexGrid3D.HALF_ROW / DETAIL
            field.sample(tile, x, z, sample)
            field.sample(tile, x + SLOPE_STEP, z, slope, heightOnly = true)
            val slopeX = (visibleHeight(slope) - visibleHeight(sample)) / SLOPE_STEP
            field.sample(tile, x, z + SLOPE_STEP, slope, heightOnly = true)
            val slopeZ = (visibleHeight(slope) - visibleHeight(sample)) / SLOPE_STEP
            val length = sqrt(slopeX * slopeX + slopeZ * slopeZ + 1)

            writer.put(x)
            writer.put(sample.height)
            writer.put(z)
            writer.put(MeshWriter.packBytes(0.5f - slopeX / length / 2, 0.5f - slopeZ / length / 2, sample.river, edgeDistance(a, b) / DETAIL.toFloat()))
            writer.put(MeshWriter.packBytes(sample.r, sample.g, sample.b, 1f))
            writer.put(MeshWriter.packBytes(sample.grass, sample.sand, sample.rock, sample.snow))
            writer.put(tileCoord)
        }
    }

    private fun visibleHeight(sample: TerrainField.Sample) = max(0f, sample.height)

    private fun writeIndices(writer: MeshWriter, firstVertex: Int, step: Int) {
        for (b in -DETAIL until DETAIL step step) for (a in -DETAIL..DETAIL step step) {
            if (inside(a, b) && inside(a + step, b) && inside(a, b + step))
                writer.triangle(firstVertex + pointIndex(a, b), firstVertex + pointIndex(a + step, b), firstVertex + pointIndex(a, b + step))
            if (inside(a, b + step) && inside(a + step, b) && inside(a + step, b + step))
                writer.triangle(firstVertex + pointIndex(a, b + step), firstVertex + pointIndex(a + step, b), firstVertex + pointIndex(a + step, b + step))
        }
    }

    companion object {
        /** Must be even for the coarse indices to reach the corners */
        const val DETAIL = 6
        const val VERTICES_PER_TILE = 3 * DETAIL * DETAIL + 3 * DETAIL + 1
        const val INDICES_PER_TILE = 6 * DETAIL * DETAIL * 3
        const val COARSE_INDICES_PER_TILE = INDICES_PER_TILE / 4
        private const val FLOATS_PER_VERTEX = 7
        private const val SLOPE_STEP = 0.06f

        private fun edgeDistance(a: Int, b: Int) = max(max(abs(a), abs(b)), abs(a + b))
        private fun inside(a: Int, b: Int) = edgeDistance(a, b) <= DETAIL

        private inline fun forEachPoint(action: (a: Int, b: Int) -> Unit) {
            for (b in -DETAIL..DETAIL)
                for (a in max(-DETAIL, -DETAIL - b)..kotlin.math.min(DETAIL, DETAIL - b))
                    action(a, b)
        }

        private val POINT_INDEX = IntArray((2 * DETAIL + 1) * (2 * DETAIL + 1)).also {
            var next = 0
            forEachPoint { a, b -> it[(b + DETAIL) * (2 * DETAIL + 1) + a + DETAIL] = next++ }
        }
        private fun pointIndex(a: Int, b: Int) = POINT_INDEX[(b + DETAIL) * (2 * DETAIL + 1) + a + DETAIL]
    }
}
