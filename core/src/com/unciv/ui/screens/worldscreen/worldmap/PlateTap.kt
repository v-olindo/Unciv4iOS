package com.unciv.ui.screens.worldscreen.worldmap

import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.battle.TargetHelper
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.utils.Log

/**
 *  Whether a tap on a city's name plate, which hangs over [under], is meant for that tile: there is something
 *  there that [unit] can attack this turn. A plain move does not count, the plate selects its city.
 *  Asked on every touch of the map, so it never throws.
 */
fun isPlateTapMeantForTile(unit: MapUnit, under: Tile): Boolean = try {
    when {
        !unit.canAttack() -> false
        // Aircraft and missiles have no ground to walk: asking for their paths throws
        unit.baseUnit.isAirUnit() -> under.aerialDistanceTo(unit.getTile()) <= unit.getRange()
            && TargetHelper.containsAttackableEnemy(under, MapUnitCombatant(unit))
        else -> TargetHelper.getAttackableEnemies(unit, unit.movement.getDistanceToTiles(), listOf(under)).isNotEmpty()
    }
} catch (ex: Exception) {
    Log.error("Could not tell whether a tap under a city plate is an attack", ex)
    false
}

/** Whether the aircraft [unit] can move to the city on [tile] now: what is marked as a place to rebase to */
fun isRebaseCity(unit: MapUnit, tile: Tile): Boolean = unit.baseUnit.isAirUnit() && unit.hasMovement()
    && !unit.isPreparingAirSweep()
    && tile.isCityCenter() && tile.getCity()!!.civ == unit.civ && tile != unit.currentTile
    && tile.aerialDistanceTo(unit.currentTile) <= unit.getMaxMovementForAirUnits()
    && unit.movement.canMoveTo(tile)
