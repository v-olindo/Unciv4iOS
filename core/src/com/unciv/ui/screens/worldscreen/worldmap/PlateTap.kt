package com.unciv.ui.screens.worldscreen.worldmap

import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.utils.Log

/**
 *  Whether a tap on a city's name plate, which hangs over [under], is meant for that tile: [unit] could move there
 *  this turn. Asked on every touch of the map, so it never throws.
 */
fun isPlateTapMeantForTile(unit: MapUnit, under: Tile): Boolean {
    // Aircraft and missiles have no ground to walk: asking for their path throws
    if (unit.baseUnit.isAirUnit() || unit.isPreparingParadrop()) return false
    return try {
        unit.movement.canReachInCurrentTurn(under) && unit.movement.canMoveTo(under)
    } catch (ex: Exception) {
        Log.error("Could not tell whether a tap under a city plate is a move", ex)
        false
    }
}
