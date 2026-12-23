package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  Borders as a slim painted line on the ground, with a wash of its colour fading inwards.
 *
 *  The line runs through the middles of the edges between the tiles and rounds the corners in between. It wanders a little, by an amount that depends
 *  only on the place, so that what neighbouring tiles and neighbouring nations draw fits together.
 */
internal class Borders(private val grid: HexGrid3D, private val field: TerrainField, private val decals: DecalBuilder) {
    enum class Side { Ours, Foreign, /** Unexplored, or beyond the map */ Unknown }

    private val x = FloatArray(STEPS + 1)
    private val z = FloatArray(STEPS + 1)
    private val colors = FloatArray(OFFSETS.size)

    /** @param sides Whose the six neighbours are */
    fun add(tile: Int, sides: Array<Side>, outer: Color, inner: Color) {
        mixColors(outer, inner)
        for (k in 0 until 6) {
            if (sides[k] != Side.Foreign) continue
            half(tile, k, k, sides[(k + 5) % 6], -1f)
            half(tile, k, (k + 1) % 6, sides[(k + 1) % 6], 1f)
        }
    }

    /** From the middle of an edge to the rounding of one of its [corner]s
     *  @param beyond Whose the other tile at this corner is
     *  @param inward On which side of the way there we are */
    private fun half(tile: Int, edge: Int, corner: Int, beyond: Side, inward: Float) {
        val next = (edge + 1) % 6
        val fromX = (CORNER_X[edge] + CORNER_X[next]) / 2
        val fromZ = (CORNER_Z[edge] + CORNER_Z[next]) / 2
        val cornerX = CORNER_X[corner]
        val cornerZ = CORNER_Z[corner]
        val toX: Float
        val toZ: Float
        when (beyond) {
            // Between that tile and the foreign one
            Side.Ours -> { toX = cornerX * 1.5f; toZ = cornerZ * 1.5f }
            // Along our own next edge
            Side.Foreign -> {
                val other = if (corner == edge) (edge + 5) % 6 else (next + 1) % 6
                toX = (cornerX + CORNER_X[other]) / 2
                toZ = (cornerZ + CORNER_Z[other]) / 2
            }
            Side.Unknown -> { toX = 2 * cornerX - fromX; toZ = 2 * cornerZ - fromZ }
        }
        for (i in 0..STEPS) {
            // The first half of a curve that leaves along this edge and arrives along the other
            val t = 0.5f * i / STEPS
            val a = (1 - t) * (1 - t)
            val b = 2 * t * (1 - t)
            val c = t * t
            x[i] = a * fromX + b * cornerX + c * toX
            z[i] = a * fromZ + b * cornerZ + c * toZ
        }
        decals.band(tile, STEPS + 1, OFFSETS.size, colors) { i, column, place ->
            // Direction of the curve here, and across it
            val t = 0.5f * i / STEPS
            val alongX = (1 - t) * (cornerX - fromX) + t * (toX - cornerX)
            val alongZ = (1 - t) * (cornerZ - fromZ) + t * (toZ - cornerZ)
            val scale = inward * OFFSETS[column] / sqrt(alongX * alongX + alongZ * alongZ)
            val worldX = grid.x[tile] + x[i]
            val worldZ = grid.z[tile] + z[i]
            place[0] = x[i] + alongZ * scale + field.wander(worldX, worldZ, 0) * WANDER
            place[1] = z[i] - alongX * scale + field.wander(worldX, worldZ, 1) * WANDER
        }
    }

    /**
     *  A dark line on the ground reads as a ditch and a dark wash as a pit. So where people know a nation by black or nearly so, its other colour is the
     *  line and the dark one only a hairline along the outside; a colour that is merely deep is made as bright as it needs to be.
     */
    private fun mixColors(outer: Color, inner: Color) {
        val isOuterFit = brightest(outer) >= BLACKISH || brightest(outer) >= brightest(inner)
        val main = if (isOuterFit) outer else inner
        val other = if (isOuterFit) inner else outer
        // First stronger, and if that is not enough paler
        val light = lightness(main)
        val gain = if (light >= FIT_LIGHTNESS) 1f else min(FIT_LIGHTNESS / max(light, 0.01f), 0.90f / max(brightest(main), 0.01f)).coerceAtLeast(1f)
        val lift = max(0f, (FIT_LIGHTNESS - light * gain) / (1 - light * gain))
        val r = mix(main.r * gain, 1f, lift)
        val g = mix(main.g * gain, 1f, lift)
        val b = mix(main.b * gain, 1f, lift)
        val edge = mix(0.55f, 0.85f, smoothStep(0.05f, 0.30f, lightness(other)))
        for (i in colors.indices)
            colors[i] = if (i < EDGE_COLUMNS) MeshWriter.packBytes(other.r, other.g, other.b, ALPHAS[i] * edge) else MeshWriter.packBytes(r, g, b, ALPHAS[i])
    }

    private fun lightness(color: Color) = 0.30f * color.r + 0.59f * color.g + 0.11f * color.b
    private fun brightest(color: Color) = max(color.r, max(color.g, color.b))

    companion object {
        private const val STEPS = 4
        /** How far the line may stray from the exact border. Half a tile is 0.87. */
        private const val WANDER = 0.09f
        private const val FIT_LIGHTNESS = 0.34f
        private const val BLACKISH = 0.32f
        /** Across the line, from the exact border inwards */
        private val OFFSETS = floatArrayOf(0.002f, 0.012f, 0.022f, 0.030f, 0.066f, 0.084f, 0.17f, 0.32f)
        private val ALPHAS = floatArrayOf(0f, 1f, 1f, 0.88f, 0.88f, 0.34f, 0.15f, 0f)
        private const val EDGE_COLUMNS = 3
    }
}
