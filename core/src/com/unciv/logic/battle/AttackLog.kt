package com.unciv.logic.battle

import com.unciv.logic.battle.Battle.DamageDealt
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile

/**
 *  Attacks made by computer players that a human player could see, in the order they happened.
 *
 *  Turns are played out of sight and only their result is shown. This is what the map needs to show how it came about.
 *  It is not saved, and since every turn is played on a fresh copy of the game, it never holds more than one round.
 */
class AttackLog {
    /**
     *  Someone who struck at an aircraft on its way to its target, or met it in an air sweep.
     *  @property damage Is a part of what the attack has cost the aircraft
     *  @property damageToInterceptor Only in a sweep
     */
    class Interception internal constructor(val interceptor: MapUnit, val damage: Int, val damageToInterceptor: Int = 0)

    /** Of the last attack anyone made, if there was one */
    var lastInterception: Interception? = null
        internal set

    /** @param defender `null` for an air sweep over [target] */
    class Entry internal constructor(attacker: ICombatant, defender: ICombatant?, targetTile: Tile, private val witnesses: MutableSet<String>) {
        val isSweep = defender == null
        /** `null` for a city. May have been destroyed by now. */
        val attacker: MapUnit? = (attacker as? MapUnitCombatant)?.unit
        /** `null` for a city. May have been destroyed by now. */
        val defender: MapUnit? = (defender as? MapUnitCombatant)?.unit
        /** Of a city, whoever it belonged to before the attack */
        var defenderCiv: Civilization = (defender ?: attacker).getCivInfo()
            private set
        val from: HexCoord = attacker.getTile().position
        val target: HexCoord = targetTile.position
        val attackerHealth = attacker.getHealth()
        val defenderHealth = defender?.getHealth() ?: 0
        val isRanged = attacker.isRanged()
        var damageToAttacker = 0
            private set
        var damageToDefender = 0
            private set
        var attackerDies = false
            private set
        var defenderDies = false
            private set
        /** Whether the attacker took the place of the defender */
        var advances = false
            private set
        /** Whether the city that was attacked changed hands */
        var takesCity = false
            private set
        var interception: Interception? = null
            private set

        fun isWitnessedBy(civ: Civilization) = civ.civID in witnesses

        internal val hasWitnesses get() = witnesses.isNotEmpty()
        internal fun addWitness(civ: Civilization) { if (civ.isHuman()) witnesses.add(civ.civID) }

        /** What came of a sweep. The one that was found is its victim. */
        internal fun settleSweep(attacker: ICombatant, meeting: Interception) {
            interception = meeting
            defenderCiv = meeting.interceptor.civ
            damageToAttacker = meeting.damage
            attackerDies = attacker.isDefeated()
        }

        internal fun settle(attacker: ICombatant, defender: ICombatant, damage: DamageDealt, interception: Interception?) {
            this.interception = interception
            damageToAttacker = damage.defenderDealt
            damageToDefender = damage.attackerDealt
            attackerDies = attacker.isDefeated()
            defenderDies = defender.isDefeated()
            advances = attacker is MapUnitCombatant && !attackerDies && attacker.getTile().position == target
            takesCity = defender is CityCombatant && defender.city.civ != defenderCiv
        }
    }

    /** A tile as it was before a strike, for the map to show until the bomb is there */
    class TileBefore internal constructor(tile: Tile) {
        val features: List<String> = tile.terrainFeatures.toList()
        val isImprovementPillaged = tile.improvementIsPillaged
        val isRoadPillaged = tile.roadIsPillaged
        /** Of the city in the middle of the tile, if there was one */
        val cityHealth: Int? = if (tile.isCityCenter()) tile.getCity()?.health else null
        val units: List<MapUnit> = tile.getUnits().toList()
    }

    /** A nuclear strike. [weapon] has been destroyed by now. */
    class Strike internal constructor(val weapon: MapUnit, val from: HexCoord, val target: HexCoord, val radius: Int, private val witnesses: Set<String>,
                                      val before: Map<HexCoord, TileBefore>) {
        fun isWitnessedBy(civ: Civilization) = civ.civID in witnesses
    }

    private val entries = ArrayList<Entry>()
    private val strikes = ArrayList<Strike>()

    /** To be called before the strike. @return `null` if nobody needs to be told */
    internal fun beginStrike(weapon: MapUnit, target: Tile): Strike? {
        if (weapon.civ.isHuman() || strikes.size >= MAX_STRIKES) return null
        val witnesses = weapon.civ.gameInfo.civilizations.filter { it.isHuman() && target in it.viewableTiles }
        return if (witnesses.isEmpty()) null
            else Strike(weapon, weapon.getTile().position, target.position, weapon.getNukeBlastRadius(), witnesses.mapTo(HashSet()) { it.civID },
                target.getTilesInDistance(weapon.getNukeBlastRadius()).associate { it.position to TileBefore(it) })
    }

    internal fun addStrike(strike: Strike) { strikes.add(strike) }

    /** The strikes [takeStrikes] would hand over */
    fun peekStrikes(civ: Civilization): List<Strike> = strikes.filter { it.isWitnessedBy(civ) }

    /** Like [take], for nuclear strikes */
    fun takeStrikes(civ: Civilization): List<Strike> {
        val seen = strikes.filter { it.isWitnessedBy(civ) }
        strikes.removeAll(seen.toSet())
        return seen
    }

    /** To be called before the attack. @return `null` if nobody needs to be told */
    internal fun begin(attacker: ICombatant, defender: ICombatant): Entry? {
        // The loss of a player's city is never one too many, however long the war was before
        if (attacker.getCivInfo().isHuman() || entries.size >= MAX_ENTRIES && !(defender is CityCombatant && defender.getCivInfo().isHuman())) return null
        val witnesses = attacker.getCivInfo().gameInfo.civilizations.filter { it.isHuman() && it.canSee(attacker, defender) }
        return if (witnesses.isEmpty()) null else Entry(attacker, defender, defender.getTile(), witnesses.mapTo(HashSet()) { it.civID })
    }

    /** Adds an air sweep by a computer player in which someone was met. [entry]: from [beginSweep] */
    internal fun addSweep(entry: Entry, attacker: MapUnitCombatant) {
        val meeting = lastInterception ?: return
        entry.settleSweep(attacker, meeting)
        // Whoever was met is told in any case
        entry.addWitness(meeting.interceptor.civ)
        if (entry.hasWitnesses && entries.size < MAX_ENTRIES) entries.add(entry)
    }

    /** To be called before it. @return `null` if nobody needs to be told */
    internal fun beginSweep(attacker: MapUnitCombatant, target: Tile): Entry? {
        if (attacker.getCivInfo().isHuman()) return null
        return Entry(attacker, null, target, attacker.getCivInfo().gameInfo.civilizations.filter { it.isHuman() && target in it.viewableTiles }.mapTo(HashSet()) { it.civID })
    }

    internal fun add(entry: Entry) { entries.add(entry) }

    /** Hands over what [civ] has seen. Each attack is told once. */
    fun take(civ: Civilization): List<Entry> {
        val seen = entries.filter { it.isWitnessedBy(civ) }
        entries.removeAll(seen.toSet())
        return seen
    }

    private fun Civilization.canSee(attacker: ICombatant, defender: ICombatant): Boolean {
        if (defender.getTile() !in viewableTiles) return false
        // The victim is told who it was and where from, as in the notification
        if (defender.getCivInfo() == this) return true
        return attacker.getTile() in viewableTiles && listOf(attacker, defender).all { it !is MapUnitCombatant || it.unit.isVisibleTo(this) }
    }

    private companion object {
        /** Long automated games have no use for more */
        const val MAX_ENTRIES = 40
        const val MAX_STRIKES = 4
    }
}
