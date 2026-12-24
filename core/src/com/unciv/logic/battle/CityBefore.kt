package com.unciv.logic.battle

import com.unciv.logic.city.City
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord

/** What a city was like before it was attacked. The game goes on at once, but the player sees the attack later, and nothing may tell how it ends before. */
class CityBefore internal constructor(val city: City) {
    val place: HexCoord = city.location
    val owner: Civilization = city.civ
    val health = city.health
    val population = city.population.population
    val isCapital = city.isCapital()
    val defendingStrength = CityCombatant(city).getDefendingStrength()
    val attackingStrength = CityCombatant(city).getAttackingStrength()
    /** The tiles that belonged to it */
    val lands: Set<HexCoord> = city.tiles.mapTo(HashSet()) { it.toHexCoord() }
    /** What its owner sees by it: [com.unciv.logic.map.tile.Tile.zeroBasedIndex]. Only for those who watch. */
    val sight: Set<Int> = if (!owner.isHuman()) emptySet() else city.getTiles().flatMap { it.getTilesInDistance(1) }.mapTo(HashSet()) { it.zeroBasedIndex }
}
