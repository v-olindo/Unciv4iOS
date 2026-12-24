package com.unciv.logic.civilization.managers

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import yairm210.purity.annotations.Readonly

/**
 *  Which unit that needs orders comes next on a touch screen: always one close to what is in view, so that the
 *  player is not thrown across the world and back. Among those equally close, soldiers facing an enemy come
 *  first and civilians last.
 */
object DueUnitOrder {
    /** Distances are compared in steps of this many tiles; within one step the role decides */
    private const val STEP = 8
    /** An enemy in sight this close makes a front */
    private const val FRONT = 5

    /**
     *  @param from What is in view
     *  @param visited Units already shown in this round, cleared here once all have been
     *  @param current The one shown now, never the answer while there is another
     */
    fun next(civ: Civilization, from: Tile, visited: MutableSet<Int>, current: MapUnit? = null): MapUnit? {
        val due = civ.units.getDueUnits().toList()
        if (due.none { it != current && it.id !in visited }) visited.clear()
        current?.let { visited.add(it.id) }
        val choice = due.filter { it.id !in visited }.minWithOrNull(order(civ, from))
            ?: due.firstOrNull()
        choice?.let { visited.add(it.id) }
        return choice
    }

    @Readonly
    private fun order(civ: Civilization, from: Tile): Comparator<MapUnit> =
        compareBy<MapUnit> { it.currentTile.aerialDistanceTo(from) / STEP }
            .thenBy { roleOf(civ, it) }
            .thenBy { it.currentTile.aerialDistanceTo(from) }
            .thenBy { it.id }

    /** 0 for a soldier at a front, 1 for other soldiers, 2 for civilians */
    @Readonly
    private fun roleOf(civ: Civilization, unit: MapUnit): Int {
        if (unit.isCivilian()) return 2
        val isAtFront = unit.currentTile.getTilesInDistance(FRONT).any { tile ->
            tile in civ.viewableTiles && tile.militaryUnit?.civ?.let { it.isAtWarWith(civ) } == true
        }
        return if (isAtFront) 0 else 1
    }
}
