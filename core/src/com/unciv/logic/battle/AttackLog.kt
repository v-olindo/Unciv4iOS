package com.unciv.logic.battle

import com.unciv.logic.battle.Battle.DamageDealt
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.mapunit.MapUnit

/**
 *  Attacks made by computer players that a human player could see, in the order they happened.
 *
 *  Turns are played out of sight and only their result is shown. This is what the map needs to show how it came about.
 *  It is not saved, and since every turn is played on a fresh copy of the game, it never holds more than one round.
 */
class AttackLog {
    class Entry internal constructor(attacker: ICombatant, defender: ICombatant, private val witnesses: Set<String>) {
        /** `null` for a city. May have been destroyed by now. */
        val attacker: MapUnit? = (attacker as? MapUnitCombatant)?.unit
        /** `null` for a city. May have been destroyed by now. */
        val defender: MapUnit? = (defender as? MapUnitCombatant)?.unit
        val from: HexCoord = attacker.getTile().position
        val target: HexCoord = defender.getTile().position
        val attackerHealth = attacker.getHealth()
        val defenderHealth = defender.getHealth()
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

        fun isWitnessedBy(civ: Civilization) = civ.civID in witnesses

        internal fun settle(attacker: ICombatant, defender: ICombatant, damage: DamageDealt) {
            damageToAttacker = damage.defenderDealt
            damageToDefender = damage.attackerDealt
            attackerDies = attacker.isDefeated()
            defenderDies = defender.isDefeated()
            advances = attacker is MapUnitCombatant && !attackerDies && attacker.getTile().position == target
        }
    }

    private val entries = ArrayList<Entry>()

    /** To be called before the attack. @return `null` if nobody needs to be told */
    internal fun begin(attacker: ICombatant, defender: ICombatant): Entry? {
        if (attacker.getCivInfo().isHuman() || entries.size >= MAX_ENTRIES) return null
        val witnesses = attacker.getCivInfo().gameInfo.civilizations.filter { it.isHuman() && it.canSee(attacker, defender) }
        return if (witnesses.isEmpty()) null else Entry(attacker, defender, witnesses.mapTo(HashSet()) { it.civID })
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
    }
}
