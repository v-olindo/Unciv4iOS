package com.unciv.logic.automation.unit

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.utils.Log

/**
 *  Keeps one unit's failure from taking the whole turn with it. Upstream lets it through to the crash screen,
 *  and the turn is lost; here it is logged and that unit does nothing more.
 */
object AutomationGuard {
    /** How many failures were caught, for headless runs that look for them */
    var failures = 0
        private set

    fun run(civ: Civilization, unit: MapUnit, what: String, action: () -> Unit) {
        try {
            action()
        } catch (ex: Exception) {
            failures++
            Log.error("$what failed for ${unit.name} of ${civ.civID}, the unit is skipped", ex)
            putBack(civ)
        }
    }

    /** A move broken off half way can leave a unit off its tile, which would break the game later on.
     *  Each is put back, next to where it was if that is taken, or given up if there is no room at all. */
    fun putBack(civ: Civilization) {
        for (unit in civ.units.getCivUnits().toList()) {
            if (!unit.hasTile()) continue
            val tile = unit.getTile()
            if (unit in tile.getUnits()) continue
            val free = tile.getTilesInDistance(3).firstOrNull { unit.movement.canMoveTo(it) }
            if (free != null) unit.putInTile(free)
            else civ.units.removeUnit(unit) // Not destroy(), which would clear a tile it is not on
        }
    }
}
