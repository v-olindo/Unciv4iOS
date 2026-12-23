package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField

/**
 *  Where canals lead through level land: from some places inland the shortest way to the next river or coast, straight as long as possible.
 *  Ways that meet go on as one, so that they form trees with their roots in the water. Found once for the whole map; only farms that need water dig their part.
 */
internal class Irrigation(private val grid: HexGrid3D, private val field: TerrainField) {
    /** From ([x0], [z0]) to ([x1], [z1]), relative to the middle of the tile. [half] of the width of the water. */
    class Ditch(val x0: Float, val z0: Float, val x1: Float, val z1: Float, val half: Float) {
        val isMain get() = half == CANAL
    }

    /** Side of the tile on which the way to the water goes on; -1 where there is none */
    private val way = IntArray(grid.size) { -1 }
    private val isCanal = BooleanArray(grid.size)

    init {
        val distance = IntArray(grid.size) { -1 }
        var edge = ArrayList<Int>()
        for (tile in 0 until grid.size) if (isLevel(tile)) {
            val sides = (0 until 6).filter { k -> field.hasRiverOn(tile, k) || grid.neighbors[tile * 6 + k].let { it >= 0 && field.isWater(it) } }
            if (sides.isEmpty()) continue
            distance[tile] = 0
            way[tile] = sides[(Noise3D.hash(tile, 0, 281) * sides.size).toInt()]
            edge.add(tile)
        }
        for (step in 1..LONGEST) {
            val next = ArrayList<Int>()
            for (from in edge) for (k in 0 until 6) {
                val tile = grid.neighbors[from * 6 + k]
                if (tile < 0 || distance[tile] >= 0 || !isLevel(tile)) continue
                distance[tile] = step
                next.add(tile)
            }
            for (tile in next) {
                val sides = (0 until 6).filter { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && distance[it] == step - 1 } }
                // Straight on if possible
                way[tile] = sides.maxByOrNull { k -> (if (way[grid.neighbors[tile * 6 + k]] == k) 1f else 0f) + 0.5f * Noise3D.hash(tile, k, 282) }!!
            }
            edge = next
        }
        for (tile in 0 until grid.size) if (distance[tile] >= 2 && Noise3D.hash(tile, 0, 283) < SHARE) {
            var at = tile
            while (!isCanal[at]) {
                isCanal[at] = true
                if (distance[at] > 0) at = grid.neighbors[at * 6 + way[at]]
            }
        }
    }

    private fun isLevel(tile: Int) = !field.isWater(tile) && !field.isHill(tile) && !field.isMountain(tile)

    /** Its canal, what flows into it from the next tiles, and one short feeder */
    fun ditches(tile: Int): List<Ditch> {
        if (!isCanal[tile]) return emptyList()
        val found = ArrayList<Ditch>()
        val out = way[tile]
        found.add(Ditch(0f, 0f, NEIGHBOR_X[out] / 2, NEIGHBOR_Z[out] / 2, CANAL))
        for (k in 0 until 6) {
            val from = grid.neighbors[tile * 6 + k]
            if (from >= 0 && isCanal[from] && way[from] == (k + 3) % 6 && k != out) found.add(Ditch(NEIGHBOR_X[k] / 2, NEIGHBOR_Z[k] / 2, 0f, 0f, CANAL))
        }
        if (Noise3D.hash(tile, 0, 284) < 0.6f) {
            // At a right angle, from half way
            val side = if (Noise3D.hash(tile, 0, 285) < 0.5f) 0.36f else -0.36f
            val x = NEIGHBOR_X[out] * 0.25f
            val z = NEIGHBOR_Z[out] * 0.25f
            found.add(Ditch(x, z, x - NEIGHBOR_Z[out] * side, z + NEIGHBOR_X[out] * side, FEEDER))
        }
        return found
    }

    companion object {
        /** In tiles from the water */
        private const val LONGEST = 6
        /** Of all tiles from which a canal starts */
        private const val SHARE = 0.10f
        private const val CANAL = 0.015f
        private const val FEEDER = 0.009f
    }
}
