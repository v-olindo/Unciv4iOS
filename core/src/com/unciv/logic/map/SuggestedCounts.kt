package com.unciv.logic.map

import com.unciv.Constants
import com.unciv.logic.civilization.PlayerType
import com.unciv.models.metadata.GameParameters
import com.unciv.models.metadata.Player
import com.unciv.models.ruleset.Ruleset
import com.unciv.models.ruleset.unique.UniqueType
import yairm210.purity.annotations.Readonly

/**
 *  How many civilizations and city-states a map of each size is made for, as in Civ V.
 *  Suggested when the player changes the size, and theirs to change afterwards.
 */
object SuggestedCounts {
    class Counts(val civilizations: Int, val cityStates: Int)

    private val bySize = mapOf(
        MapSize.Predefined.Tiny to Counts(4, 8),
        MapSize.Predefined.Small to Counts(6, 12),
        MapSize.Predefined.Medium to Counts(8, 16),
        MapSize.Predefined.Large to Counts(10, 20),
        MapSize.Predefined.Huge to Counts(12, 24),
    )

    fun of(size: MapSize.Predefined) = bySize.getValue(size)

    /**
     *  Sets the players and city-states of [parameters] to what suits [size], as far as [ruleset] has nations for it.
     *  Humans and civilizations picked by name stay, only random AI players come and go.
     */
    fun apply(parameters: GameParameters, size: MapSize.Predefined, ruleset: Ruleset) {
        val counts = of(size)
        val civilizations = counts.civilizations.coerceAtMost(majorCivs(ruleset))
        val players = parameters.players
        while (players.size > civilizations) {
            val index = players.indexOfLast { it.playerType == PlayerType.AI && it.chosenCiv == Constants.random }
            if (index < 0) break
            players.removeAt(index)
        }
        while (players.size < civilizations) players.add(Player())
        parameters.numberOfCityStates = counts.cityStates.coerceAtMost(cityStates(ruleset))
        parameters.maxNumberOfPlayers = civilizations
        parameters.minNumberOfPlayers = parameters.minNumberOfPlayers.coerceAtMost(civilizations)
        parameters.maxNumberOfCityStates = parameters.numberOfCityStates
        parameters.minNumberOfCityStates = parameters.minNumberOfCityStates.coerceAtMost(parameters.numberOfCityStates)
    }

    @Readonly
    private fun majorCivs(ruleset: Ruleset) =
        ruleset.nations.values.count { it.isMajorCiv && !it.hasUnique(UniqueType.WillNotBeChosenForNewGames) }

    @Readonly
    private fun cityStates(ruleset: Ruleset) =
        ruleset.nations.values.count { it.isCityState && !it.hasUnique(UniqueType.WillNotBeChosenForNewGames) }
}
