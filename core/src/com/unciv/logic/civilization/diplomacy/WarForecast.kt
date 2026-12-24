package com.unciv.logic.civilization.diplomacy

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.tile.Tile
import yairm210.purity.annotations.Readonly

/**
 *  Who would take sides if [aggressor] declared war on [target]. Changes nothing.
 *
 *  Follows what [DeclareWar] does: the defensive pacts of the target are called in, and the city-states
 *  allied to whoever enters the war follow them. Keep the two alike.
 */
class WarForecast(val against: List<Civilization>, val withUs: List<Civilization>) {
    companion object {
        /**
         *  Everyone who would be at war with [attacker] after a nuclear strike on [target], as far as it can see.
         *  Follows [com.unciv.logic.battle.Nuke]: owners of the tiles within reach and of the units there, and
         *  whoever they call in. Major civilizations come first.
         */
        @Readonly
        fun ofNuke(attacker: Civilization, target: Tile, blastRadius: Int): List<Civilization> {
            val tiles = target.getTilesInDistance(blastRadius).toList()
            val hit = tiles.filter { it.isExplored(attacker) }.mapNotNull { it.getOwner() } +
                tiles.filter { it in attacker.viewableTiles }.flatMap { tile -> tile.getUnits().map { it.civ }.toList() }
            // War is declared on one after the other. Who is in already by then is passed over, and with them their
            // partners, whom only a declaration on them would have called in.
            val enemies = LinkedHashSet<Civilization>()
            for (civ in hit.distinct()) {
                if (civ == attacker || civ.isDefeated() || !civ.knows(attacker) || civ.isAtWarWith(attacker) || civ in enemies) continue
                enemies.add(civ)
                enemies.addAll(of(attacker, civ).against)
            }
            return enemies.sortedBy { it.isCityState }
        }

        @Readonly
        fun of(aggressor: Civilization, target: Civilization): WarForecast {
            val partners = if (target.isCityState) emptyList() else target.diplomacy.values.filter {
                it.diplomaticStatus == DiplomaticStatus.DefensivePact && it.otherCiv != aggressor
                    && !it.otherCiv.isDefeated() && !it.otherCiv.isAtWarWith(aggressor)
            }.map { it.otherCiv }

            @Readonly
            fun cityStatesOf(civ: Civilization, enemy: Civilization) = if (!civ.isMajorCiv()) emptyList()
                else civ.getKnownCivs().filter { it.isCityState && it.allyCiv == civ && !it.isAtWarWith(enemy) }.toList()

            val enemies = listOf(target) + partners
            val against = partners + enemies.flatMap { cityStatesOf(it, aggressor) }
            return WarForecast(against.filter { it != target }.distinct(),
                cityStatesOf(aggressor, target).filter { it != target && it !in against })
        }
    }
}
