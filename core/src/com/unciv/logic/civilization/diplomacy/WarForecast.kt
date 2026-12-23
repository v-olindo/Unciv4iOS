package com.unciv.logic.civilization.diplomacy

import com.unciv.logic.civilization.Civilization
import yairm210.purity.annotations.Readonly

/**
 *  Who would take sides if [aggressor] declared war on [target]. Changes nothing.
 *
 *  Follows what [DeclareWar] does: the defensive pacts of the target are called in, and the city-states
 *  allied to whoever enters the war follow them. Keep the two alike.
 */
class WarForecast(val against: List<Civilization>, val withUs: List<Civilization>) {
    companion object {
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
