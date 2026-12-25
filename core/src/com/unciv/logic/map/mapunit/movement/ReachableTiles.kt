package com.unciv.logic.map.mapunit.movement

import com.badlogic.gdx.utils.IntFloatMap
import com.unciv.Constants
import com.unciv.logic.map.HexMath
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.utils.getOrPut
import yairm210.purity.annotations.Readonly
import java.util.BitSet

/**
 *  The same search as [UnitMovement.getMovementToTilesAtPosition] without zones of control, for when only the tiles are wanted and not the way to them.
 *  [UnitMovement.getShortestPath] does it for every tile at the edge of what it has reached so far, thousands of times each turn, and that one makes
 *  several objects for each tile. This one uses the same arrays again and again.
 */
internal class ReachableTiles private constructor(private val numbers: Numbers) {
    /** Only numbers are kept for the next time. A single tile would keep all of its game in memory, for as long as the thread lives. */
    private class Numbers(tileCount: Int) {
        /** Movement needed to get there, by [Tile.zeroBasedIndex]. Only valid where [searchOf] is the current [search]. */
        val needed = FloatArray(tileCount)
        val searchOf = IntArray(tileCount)
        var search = 0
    }
    private val found = ArrayList<Tile>()
    private var toCheck = ArrayList<Tile>()
    private var updated = ArrayList<Tile>()

    /** @return in the order in which they were first reached, beginning with [from]. Only until the next call. */
    @Readonly @Suppress("purity") // only its own memory and the caches that are passed
    fun collect(unit: MapUnit, from: Tile, unitMovement: Float, tilesToIgnore: BitSet, canPassThroughCache: ArrayList<Boolean?>, movementCostCache: IntFloatMap): List<Tile> {
        val needed = numbers.needed
        val searchOf = numbers.searchOf
        val search = ++numbers.search
        found.clear()
        found.add(from)
        searchOf[from.zeroBasedIndex] = search
        needed[from.zeroBasedIndex] = 0f

        if (unitMovement == 0f || unit.cache.cannotMove) return found
        val escort = if (unit.isEscorting()) unit.getOtherEscortUnit() else null
        if (escort?.currentMovement == 0f) return found
        val usableMovement = if (escort != null) minOf(unitMovement, escort.currentMovement) else unitMovement

        toCheck.clear()
        toCheck.add(from)
        while (toCheck.isNotEmpty()) {
            updated.clear()
            for (at in toCheck.indices) {
                val tile = toCheck[at]
                val neededSoFar = needed[tile.zeroBasedIndex]
                val neighbors = tile.neighborList
                for (i in neighbors.indices) {
                    val neighbor = neighbors[i]
                    val index = neighbor.zeroBasedIndex
                    if (tilesToIgnore.get(index)) continue
                    var total = when {
                        !neighbor.isExplored(unit.civ) -> neededSoFar + 1f
                        !canPassThroughCache.getOrPut(index) { unit.movement.canPassThrough(neighbor) } -> unitMovement
                        else -> {
                            val key = HexMath.tilesAndNeighborUniqueIndex(tile, neighbor)
                            var cost = movementCostCache.get(key, Float.NaN)
                            if (cost.isNaN()) {
                                cost = MovementCost.getMovementCostBetweenAdjacentTilesEscort(unit, tile, neighbor, false, true)
                                movementCostCache.put(key, cost)
                            }
                            neededSoFar + cost
                        }
                    }
                    val isNew = searchOf[index] != search
                    if (!isNew && needed[index] <= total) continue
                    if (total < usableMovement - Constants.minimumMovementEpsilon) updated.add(neighbor)
                    else total = usableMovement
                    needed[index] = total
                    if (isNew) {
                        searchOf[index] = search
                        found.add(neighbor)
                    }
                }
            }
            val checked = toCheck
            toCheck = updated
            updated = checked
        }
        return found
    }

    companion object {
        /** One for each thread, as turns are worked out on one and shown on another */
        private val last = ThreadLocal<Numbers>()

        /** Nobody else on this thread may be using it */
        @Readonly @Suppress("purity")
        fun obtain(tileCount: Int): ReachableTiles {
            val numbers = last.get()?.takeIf { it.needed.size == tileCount } ?: Numbers(tileCount).also(last::set)
            return ReachableTiles(numbers)
        }
    }
}
