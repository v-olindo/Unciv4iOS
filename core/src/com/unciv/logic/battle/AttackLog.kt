package com.unciv.logic.battle

import com.unciv.logic.battle.Battle.DamageDealt
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.ui.components.UnitMovementMemoryType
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
        /** `null` for a unit */
        val cityBefore: CityBefore? = (defender as? CityCombatant)?.let { CityBefore(it.city) }
        /** What the defenders see, before the attack */
        private val sight: Set<Int> = if (defender == null) emptySet()
            else sightOf(targetTile.getUnits().filter { it.civ == defender.getCivInfo() }) + cityBefore?.sight.orEmpty()
        /** Tiles that whoever was attacked may see no longer, as they have died, left or lost their city */
        val lostSight get() = if (defenderDies || withdrew || takesCity) sight else emptySet()
        val isRanged = attacker.isRanged()
        var damageToAttacker = 0
            private set
        var damageToDefender = 0
            private set
        var attackerDies = false
            private set
        var defenderDies = false
            private set
        /** The defender slipped away before the blow: nobody was hurt */
        var withdrew = false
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
            withdrew = defender is MapUnitCombatant && !defenderDies && defender.getTile().position != target
                && defender.unit.mostRecentMoveType == UnitMovementMemoryType.UnitWithdrew
        }
    }

    /** A nuclear strike. [weapon] has been destroyed by now. */
    class Strike internal constructor(
        val weapon: MapUnit, val from: HexCoord, val target: HexCoord, val radius: Int, private val witnesses: Set<String>,
        /** What is in its reach, before it goes off */
        tiles: List<Tile>
    ) {
        /** One that was there, as it was before */
        class Hit internal constructor(val unit: MapUnit, val place: HexCoord, val health: Int)

        /** Those in reach, as they were before it went off */
        val cities: List<CityBefore> = tiles.filter { it.isCityCenter() }.mapNotNull { it.getCity() }.map { CityBefore(it) }
        /** Not the aircraft and what else is carried */
        var fallen = emptyList<Hit>()
            private set
        /** Those who have survived it, but not unharmed */
        var wounded = emptyList<Hit>()
            private set
        /** Land that has lost an improvement altogether, or the city it belonged to */
        var razed = emptySet<HexCoord>()
            private set

        /** Tiles that whoever has lost units or a city may see no longer */
        var lostSight = emptySet<Int>()
            private set

        /** Wiped out */
        var lostCities = emptyList<CityBefore>()
            private set

        private val improved = tiles.filter { it.improvement != null }
        private val sights = tiles.flatMap { it.getUnits() }.filter { it.civ.isHuman() }.associateWith { sightOf(sequenceOf(it)) }
        private val units = tiles.flatMap { tile -> tile.getUnits().filter { it !== weapon && !it.baseUnit.isAirUnit() && !it.isTransported }.map { Hit(it, tile.position, it.health) } }

        fun isWitnessedBy(civ: Civilization) = civ.civID in witnesses

        /** To be called after it */
        internal fun settle() {
            fallen = units.filter { it.unit.isDestroyed }
            wounded = units.filter { !it.unit.isDestroyed && it.unit.health < it.health }
            val lost = HashSet<HexCoord>()
            improved.filter { it.improvement == null }.mapTo(lost) { it.position }
            lostCities = cities.filter { !it.city.getCenterTile().isCityCenter() }
            for (city in lostCities) lost.addAll(city.lands)
            razed = lost
            lostSight = lostCities.flatMapTo(HashSet()) { it.sight } + sights.filterKeys { it.isDestroyed }.values.flatten()
        }
    }

    private val entries = ArrayList<Entry>()
    private val strikes = ArrayList<Strike>()

    /** To be called before the strike. @return `null` if nobody needs to be told */
    internal fun beginStrike(weapon: MapUnit, target: Tile): Strike? {
        if (weapon.civ.isHuman() || strikes.size >= MAX_STRIKES) return null
        val witnesses = weapon.civ.gameInfo.civilizations.filter { it.isHuman() && target in it.viewableTiles }
        return if (witnesses.isEmpty()) null
            else Strike(weapon, weapon.getTile().position, target.position, weapon.getNukeBlastRadius(), witnesses.mapTo(HashSet()) { it.civID },
                target.getTilesInDistance(weapon.getNukeBlastRadius()).toList())
    }

    internal fun addStrike(strike: Strike) {
        strike.settle()
        strikes.add(strike)
    }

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
        /** Nobody else watches */
        fun sightOf(units: Sequence<MapUnit>): Set<Int> = units.filter { it.civ.isHuman() }.flatMap { it.viewableTiles }.mapTo(HashSet()) { it.zeroBasedIndex }
        /** Long automated games have no use for more */
        const val MAX_ENTRIES = 40
        const val MAX_STRIKES = 4
    }
}
