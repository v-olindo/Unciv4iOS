package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  Builds the ground mesh for a group of tiles.
 *
 *  Each tile is a hexagon cut from a triangular lattice with [detail] steps from centre to corner. The indices for the full lattice come first in
 *  the mesh, followed by those using every other point, for zoomed-out views, and a mixture for the usual distance: all points where the ground needs
 *  them ([TerrainField.needsAllPoints]), elsewhere every other point except along the edge, so that neighbours meet without gaps.
 *
 *  @param detail Must be even for the coarse indices to reach the corners
 *  @param isPlain Only has the mixture. For chunks that are never seen from near. */
internal class TerrainChunkBuilder(private val grid: HexGrid3D, private val field: TerrainField, private val detail: Int, val isPlain: Boolean = false) {
    val verticesPerTile = 3 * detail * detail + 3 * detail + 1
    val indicesPerTile = 6 * detail * detail * 3
    /** The same with every other point */
    val coarseIndicesPerTile = indicesPerTile / 4
    private val sample = TerrainField.Sample()
    private val slope = TerrainField.Sample()

    /**
     *  @param hexagons How many there are of each kind of [TerrainField.Ground], in this order
     *  @param mixedStart Where the mixed indices of each kind begin, and in the end where the last ones stop
     */
    class Result(val mesh: Mesh, val hexagons: IntArray, val mixedStart: IntArray)

    /** Without shade. For the first picture, which is to be there soon. */
    private var isRough = false

    /** A tile at a time: each step gives null, the last one the ground. Only one chunk at a time. */
    fun work(tiles: IntArray, isRough: Boolean = false): Iterator<Result?> = iterator {
        this@TerrainChunkBuilder.isRough = isRough
        val writer = MeshWriter(FLOATS_PER_VERTEX)
        val hexagons = IntArray(TerrainField.Ground.entries.size)
        val isDetailed = ArrayList<Boolean>()
        for (ground in TerrainField.Ground.entries) {
            val before = writer.vertexCount
            for (tile in tiles) if (field.groundOf(tile) == ground) {
                writeTile(writer, tile, grid.x[tile], grid.z[tile], isBeyond = false)
                isDetailed.add(if (isPlain) field.needsAllPointsFromAfar(tile) else field.needsAllPoints(tile))
                yield(null)
            }
            // What lies beyond the map's edge can be anything
            if (ground == TerrainField.Ground.Shore) for (tile in tiles) for (k in grid.aprons[tile] ?: continue) {
                writeTile(writer, tile, grid.x[tile] + HexGrid3D.NEIGHBOR_X[k], grid.z[tile] + HexGrid3D.NEIGHBOR_Z[k], isBeyond = true)
                isDetailed.add(true)
            }
            hexagons[ground.ordinal] = (writer.vertexCount - before) / verticesPerTile
        }
        yield(null)
        val count = writer.vertexCount / verticesPerTile
        if (!isPlain) for (first in 0 until count) writeIndices(writer, first * verticesPerTile, 1)
        if (!isPlain) for (first in 0 until count) writeIndices(writer, first * verticesPerTile, 2)
        val mixedStart = IntArray(hexagons.size + 1)
        var next = 0
        for (kind in hexagons.indices) {
            mixedStart[kind] = writer.indexCount
            repeat(hexagons[kind]) {
                if (isDetailed[next]) writeIndices(writer, next * verticesPerTile, 1) else writeGentleIndices(writer, next * verticesPerTile)
                next++
            }
        }
        mixedStart[hexagons.size] = writer.indexCount
        yield(null)
        val mesh = writer.toMesh(*attributes())!!
        writer.release()
        yield(Result(mesh, hexagons, mixedStart))
    }

    /** @param isBeyond This is not the tile itself but a hexagon next to it, beyond the map's edge */
    private fun writeTile(writer: MeshWriter, tile: Int, centerX: Float, centerZ: Float, isBeyond: Boolean) {
        fun sample(x: Float, z: Float, out: TerrainField.Sample, heightOnly: Boolean = false) {
            if (!isBeyond || !field.sampleBeyond(x, z, out, heightOnly)) field.sample(tile, x, z, out, heightOnly)
        }
        // Two small unsigned shorts in the space of one float
        val shadeSteps = if (isBeyond || isRough) 0 else shadeSteps(tile)
        // Beyond the map there is nothing to paint on
        val tileCoord = Float.fromBits(if (isBeyond) grid.rows shl 16 else (grid.row[tile] shl 16) or grid.column[tile])
        val works = field.groundworks?.takeIf { !isBeyond && it.isNear(tile) }
        forEachPoint { a, b ->
            var x = centerX + (a + b * 0.5f) / detail
            var z = centerZ - b * HexGrid3D.HALF_ROW / detail
            if (works != null) {
                works.nudge(tile, x - centerX, z - centerZ, field.naturalHeight(tile, x, z, sample), 0.5f / detail, shift)
                // Along the edge only, or there would be a gap to the next tile; and corners stay
                if (edgeDistance(a, b) == detail) keepOnEdge(a, b)
                x += shift[0]
                z += shift[1]
            }
            sample(x, z, sample)
            sample(x + SLOPE_STEP, z, slope, heightOnly = true)
            val slopeX = (visibleHeight(slope) - visibleHeight(sample)) / SLOPE_STEP
            sample(x, z + SLOPE_STEP, slope, heightOnly = true)
            val slopeZ = (visibleHeight(slope) - visibleHeight(sample)) / SLOPE_STEP
            val length = sqrt(slopeX * slopeX + slopeZ * slopeZ + 1)

            writer.put(x)
            writer.put(sample.height)
            writer.put(z)
            writer.put(MeshWriter.packBytes(0.5f - slopeX / length / 2, 0.5f - slopeZ / length / 2, sample.river, edgeDistance(a, b) / detail.toFloat()))
            writer.put(MeshWriter.packBytes(sample.r, sample.g, sample.b, light(sample, x, z, shadeSteps)))
            writer.put(MeshWriter.packBytes(sample.grass, sample.sand, sample.rock, sample.snow))
            writer.put(tileCoord)
        }
    }

    private val shift = FloatArray(2)

    private fun keepOnEdge(a: Int, b: Int) {
        for (side in 0 until 6) {
            val dx = CORNER_A[(side + 1) % 6] - CORNER_A[side]
            val dz = CORNER_B[(side + 1) % 6] - CORNER_B[side]
            for (along in 1 until detail) if (CORNER_A[side] * detail + dx * along == a && CORNER_B[side] * detail + dz * along == b) {
                val x = dx + dz * 0.5f
                val z = -dz * HexGrid3D.HALF_ROW
                val length = shift[0] * x + shift[1] * z
                shift[0] = x * length
                shift[1] = z * length
                return
            }
        }
        shift.fill(0f)
    }

    /** On land how sunny it is; under water how ruffled the surface is */
    private fun light(sample: TerrainField.Sample, x: Float, z: Float, shadeSteps: Int) = when {
        sample.height < -0.03f -> mix(1f, field.wind(x, z), smoothStep(-0.03f, -0.12f, sample.height))
        shadeSteps > 0 -> sunlight(x, z, visibleHeight(sample), shadeSteps)
        else -> 1f
    }

    /** How many of [SHADE_STEPS] towards the sun can matter: hills only shade what is close to them */
    private fun shadeSteps(tile: Int): Int {
        if (field.isMountain(tile)) return SHADE_STEPS.size
        var steps = if (field.isHill(tile)) 3 else 0
        for (k in SUNWARD) {
            val neighbor = grid.neighbors[tile * 6 + k]
            if (neighbor < 0) continue
            if (field.isMountain(neighbor) || SUNWARD.any { grid.neighbors[neighbor * 6 + it].let { next -> next >= 0 && field.isMountain(next) } }) return SHADE_STEPS.size
            if (field.isHill(neighbor)) steps = 3
        }
        return steps
    }

    /** How much of the sun reaches this point past the land around it: 1 all, 0 nothing */
    private fun sunlight(x: Float, z: Float, height: Float, steps: Int): Float {
        var shade = 0f
        for (step in 0 until steps) {
            val distance = SHADE_STEPS[step]
            val atX = x - ShadowCasters.DIRECTION_X * distance
            val atZ = z - ShadowCasters.DIRECTION_Z * distance
            val tile = grid.tileAt(atX, atZ)
            if (tile < 0) continue
            val ray = height + distance / ShadowCasters.LENGTH
            if (ray > Map3DCamera.MAX_TERRAIN_HEIGHT) break
            shade = max(shade, (field.surfaceHeight(tile, grid.wrapNear(atX, grid.x[tile]), atZ, slope) - ray) / (0.08f + 0.12f * distance))
        }
        return 1 - min(1f, shade)
    }

    private fun visibleHeight(sample: TerrainField.Sample) = max(0f, sample.height)

    private fun writeGentleIndices(writer: MeshWriter, firstVertex: Int) {
        writeIndices(writer, firstVertex, 2, reach = detail - 2)
        // The rim: from all points on the edge to every other one two steps further in
        val inner = detail - 2
        for (side in 0 until 6) {
            val a0 = CORNER_A[side]
            val b0 = CORNER_B[side]
            val towardsA = CORNER_A[(side + 1) % 6] - a0
            val towardsB = CORNER_B[(side + 1) % 6] - b0
            fun at(ring: Int, along: Int) = firstVertex + pointIndex(a0 * ring + towardsA * along, b0 * ring + towardsB * along)
            var outerAt = 0
            var innerAt = 0
            while (outerAt < detail || innerAt < inner) {
                val isOuterNext = innerAt == inner || outerAt < detail && (outerAt + 1) * inner <= (innerAt + 2) * detail
                if (isOuterNext) writer.triangle(at(detail, outerAt), at(detail, ++outerAt), at(inner, innerAt))
                else {
                    writer.triangle(at(detail, outerAt), at(inner, innerAt + 2), at(inner, innerAt))
                    innerAt += 2
                }
            }
        }
    }

    /** @param reach Leaves out what is farther from the middle */
    private fun writeIndices(writer: MeshWriter, firstVertex: Int, step: Int, reach: Int = detail) {
        fun inside(a: Int, b: Int) = edgeDistance(a, b) <= reach
        for (b in -reach until reach step step) for (a in -reach..reach step step) {
            if (inside(a, b) && inside(a + step, b) && inside(a, b + step))
                writer.triangle(firstVertex + pointIndex(a, b), firstVertex + pointIndex(a + step, b), firstVertex + pointIndex(a, b + step))
            if (inside(a, b + step) && inside(a + step, b) && inside(a + step, b + step))
                writer.triangle(firstVertex + pointIndex(a, b + step), firstVertex + pointIndex(a + step, b), firstVertex + pointIndex(a + step, b + step))
        }
    }

    private fun Iterator<Result?>.last(): Result {
        while (true) next()?.let { return it }
    }

    private fun edgeDistance(a: Int, b: Int) = max(max(abs(a), abs(b)), abs(a + b))

    private inline fun forEachPoint(action: (a: Int, b: Int) -> Unit) {
        for (b in -detail..detail)
            for (a in max(-detail, -detail - b)..min(detail, detail - b))
                action(a, b)
    }

    private val pointIndices = IntArray((2 * detail + 1) * (2 * detail + 1)).also {
        var next = 0
        forEachPoint { a, b -> it[(b + detail) * (2 * detail + 1) + a + detail] = next++ }
    }
    private fun pointIndex(a: Int, b: Int) = pointIndices[(b + detail) * (2 * detail + 1) + a + detail]

    companion object {
        fun attributes() = arrayOf(
            MeshWriter.position(), MeshWriter.bytes("a_shape"), MeshWriter.bytes("a_color"), MeshWriter.bytes("a_material"),
            VertexAttribute(Usage.Generic, 2, GL20.GL_UNSIGNED_SHORT, false, "a_tile")
        )

        private const val FLOATS_PER_VERTEX = 7
        /** The hexagon's corners on the lattice, one after the other */
        private val CORNER_A = intArrayOf(1, 0, -1, -1, 0, 1)
        private val CORNER_B = intArrayOf(0, 1, 1, 0, -1, -1)
        private const val SLOPE_STEP = 0.06f
        /** Neighbours towards the sun: above, upper left, lower left */
        private val SUNWARD = intArrayOf(1, 2, 3)
        private val SHADE_STEPS = floatArrayOf(0.18f, 0.4f, 0.7f, 1.1f, 1.6f)
    }
}
