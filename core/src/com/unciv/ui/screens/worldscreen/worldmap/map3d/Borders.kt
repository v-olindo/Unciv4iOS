package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  Borders as a slim painted line on the ground, with a wash of its colour fading inwards.
 *
 *  The line follows the edges between the tiles, but smoothed over several of them: hexagons in rows would give it one lobe each. It wanders a little
 *  too. All of this depends only on the place and on who owns what there, so that what neighbouring tiles and neighbouring nations draw fits together.
 *
 *  @param ownerOf Whose a tile is as far as the player knows: a name, "" for nobody, `null` if unexplored
 */
internal class Borders(private val grid: HexGrid3D, private val field: TerrainField, private val ownerOf: (tile: Int) -> String?) {
    // Corners along the border, from REACH before the edge in question to REACH after it, relative to the tile
    private val cornersX = FloatArray(2 * REACH + 2)
    private val cornersZ = FloatArray(2 * REACH + 2)
    private val smoothX = FloatArray(cornersX.size)
    private val smoothZ = FloatArray(cornersX.size)
    /** Where three owners meet, or knowledge ends: there the line has to stay where it is */
    private val isPinned = BooleanArray(cornersX.size)

    private val x = FloatArray(STEPS + 1)
    private val z = FloatArray(STEPS + 1)
    private val colors = FloatArray(OFFSETS.size)

    fun add(tile: Int, outer: Color, inner: Color, decals: DecalBuilder) {
        val owner = ownerOf(tile) ?: return
        var isFirst = true
        for (k in 0 until 6) {
            if (!isBorder(tile, k, owner)) continue
            if (isFirst) mixColors(outer, inner)
            isFirst = false
            follow(tile, k, owner)
            smooth(STRETCH)
            smooth(SPREAD)
            half(tile, decals, REACH + 1, REACH, REACH - 1, -1f)
            half(tile, decals, REACH, REACH + 1, REACH + 2, 1f)
        }
    }

    /** Changes when the borders of a tile look different */
    fun signature(tile: Int): Int {
        val owner = ownerOf(tile) ?: return 0
        var hash = 1
        for (k in 0 until 6) {
            if (!isBorder(tile, k, owner)) continue
            follow(tile, k, owner)
            hash = hash * 31 + k
            for (i in cornersX.indices) hash = ((hash * 31 + (cornersX[i] * 8).toInt()) * 31 + (cornersZ[i] * 8).toInt()) * 2 + (if (isPinned[i]) 1 else 0)
        }
        return hash
    }

    private fun neighbor(tile: Int, k: Int) = grid.neighbors[tile * 6 + (k + 6) % 6]
    private fun isBorder(tile: Int, k: Int, owner: String): Boolean {
        val other = neighbor(tile, k)
        return other >= 0 && ownerOf(other).let { it != null && it != owner }
    }

    /** Finds the corners before and after edge [k] of [tile] */
    private fun follow(tile: Int, k: Int, owner: String) {
        isPinned.fill(false)
        cornersX[REACH] = CORNER_X[k]
        cornersZ[REACH] = CORNER_Z[k]
        cornersX[REACH + 1] = CORNER_X[(k + 1) % 6]
        cornersZ[REACH + 1] = CORNER_Z[(k + 1) % 6]
        for (step in intArrayOf(-1, 1)) {
            var at = tile
            var edge = k
            var x = 0f
            var z = 0f
            var index = if (step < 0) REACH else REACH + 1
            while (index + step in cornersX.indices) {
                // At this corner meet our tile, the one across the edge and a third one
                val side = (edge + step + 6) % 6
                val third = neighbor(at, side)
                val across = neighbor(at, edge)
                val thirdOwner = if (third < 0) null else ownerOf(third)
                if (thirdOwner == null) {
                    // Straight on into the unknown
                    while (index + step in cornersX.indices) {
                        isPinned[index] = true
                        cornersX[index + step] = 2 * cornersX[index] - cornersX[index - step]
                        cornersZ[index + step] = 2 * cornersZ[index] - cornersZ[index - step]
                        index += step
                    }
                    isPinned[index] = true
                    break
                }
                if (thirdOwner == owner) {
                    x += NEIGHBOR_X[side]
                    z += NEIGHBOR_Z[side]
                    at = third
                    edge = (edge - step + 6) % 6
                } else {
                    if (thirdOwner != ownerOf(across)) isPinned[index] = true
                    edge = side
                }
                val corner = if (step < 0) edge else (edge + 1) % 6
                index += step
                cornersX[index] = x + CORNER_X[corner]
                cornersZ[index] = z + CORNER_Z[corner]
            }
        }
    }

    /** Moves each corner towards the middle of those beside it, or away from it if [amount] is negative. The outermost ones stay. */
    private fun smooth(amount: Float) {
        for (i in cornersX.indices) {
            val isFixed = isPinned[i] || i == 0 || i == cornersX.size - 1
            smoothX[i] = if (isFixed) cornersX[i] else mix(cornersX[i], (cornersX[i - 1] + cornersX[i + 1]) / 2, amount)
            smoothZ[i] = if (isFixed) cornersZ[i] else mix(cornersZ[i], (cornersZ[i - 1] + cornersZ[i + 1]) / 2, amount)
        }
        smoothX.copyInto(cornersX)
        smoothZ.copyInto(cornersZ)
    }

    /** From the middle of an edge, which starts at the corner [behind], half way around the next [corner], in the direction of the one [ahead]
     *  @param inward On which side of the way there we are */
    private fun half(tile: Int, decals: DecalBuilder, behind: Int, corner: Int, ahead: Int, inward: Float) {
        val cornerX = cornersX[corner]
        val cornerZ = cornersZ[corner]
        val fromX = (cornersX[behind] + cornerX) / 2
        val fromZ = (cornersZ[behind] + cornerZ) / 2
        val toX = (cornersX[ahead] + cornerX) / 2
        val toZ = (cornersZ[ahead] + cornerZ) / 2
        for (i in 0..STEPS) {
            // The first half of a curve that leaves along this edge and arrives along the other
            val t = 0.5f * i / STEPS
            val a = (1 - t) * (1 - t)
            val b = 2 * t * (1 - t)
            val c = t * t
            x[i] = a * fromX + b * cornerX + c * toX
            z[i] = a * fromZ + b * cornerZ + c * toZ
        }
        decals.band(tile, STEPS + 1, OFFSETS.size, colors, farStep = 2, farColumns = FAR_COLUMNS) { i, column, place ->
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
        val isOuterFit = isOuterFit(outer, inner)
        val other = if (isOuterFit) inner else outer
        mapColor(outer, inner, mapColor)
        val r = mapColor.r
        val g = mapColor.g
        val b = mapColor.b
        // A blue line on land would be taken for a stream: pale then, with the blue beside it
        val isWatery = b > r * 1.25f && g > r * 1.05f && b > 0.8f * g
        val pale = if (isWatery) 0.66f else 0f
        val edge = mix(0.55f, 0.85f, smoothStep(0.05f, 0.30f, lightness(other)))
        for (i in colors.indices) colors[i] = when {
            i < EDGE_COLUMNS && isWatery -> MeshWriter.packBytes(r * 0.6f, g * 0.6f, b * 0.6f, ALPHAS[i])
            i < EDGE_COLUMNS -> MeshWriter.packBytes(other.r, other.g, other.b, ALPHAS[i] * edge)
            i < WASH_COLUMN -> MeshWriter.packBytes(mix(r, 1f, pale), mix(g, 1f, pale), mix(b, 1f, pale), ALPHAS[i])
            else -> MeshWriter.packBytes(r, g, b, ALPHAS[i])
        }
    }

    private val mapColor = Color()

    companion object {
        private fun lightness(color: Color) = 0.30f * color.r + 0.59f * color.g + 0.11f * color.b
        private fun brightest(color: Color) = max(color.r, max(color.g, color.b))
        private fun isOuterFit(outer: Color, inner: Color) = brightest(outer) >= BLACKISH || brightest(outer) >= brightest(inner)

        /** The one of a nation's two colours it is painted with on the map, as bright as it has to be */
        fun mapColor(outer: Color, inner: Color, out: Color): Color {
            val main = if (isOuterFit(outer, inner)) outer else inner
            // First stronger, and if that is not enough paler
            val light = lightness(main)
            val gain = if (light >= FIT_LIGHTNESS) 1f else min(FIT_LIGHTNESS / max(light, 0.01f), 0.90f / max(brightest(main), 0.01f)).coerceAtLeast(1f)
            val lift = max(0f, (FIT_LIGHTNESS - light * gain) / (1 - light * gain))
            return out.set(mix(main.r * gain, 1f, lift), mix(main.g * gain, 1f, lift), mix(main.b * gain, 1f, lift), 1f)
        }

        private const val STEPS = 4
        /** How far the line may stray from the exact border. Half a tile is 0.87. */
        private const val WANDER = 0.09f
        private const val FIT_LIGHTNESS = 0.34f
        private const val BLACKISH = 0.32f
        /** Across the line, from the exact border inwards */
        private val OFFSETS = floatArrayOf(0.002f, 0.012f, 0.022f, 0.030f, 0.066f, 0.084f, 0.17f, 0.32f)
        private val ALPHAS = floatArrayOf(0f, 1f, 1f, 0.88f, 0.88f, 0.34f, 0.15f, 0f)
        private val FAR_COLUMNS = intArrayOf(1, 4, 5, 7)
        private const val EDGE_COLUMNS = 3
        private const val WASH_COLUMN = 5
        /** How many edges away what the border does still matters: two rounds of smoothing, and the corner after the next */
        private const val REACH = 3
        // The second round widens what the first has shrunk, except for the short waves
        private const val STRETCH = 0.62f
        private const val SPREAD = -0.35f
    }
}
