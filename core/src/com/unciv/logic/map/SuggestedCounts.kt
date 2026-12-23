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

    /** The choice beside the map size */
    const val standardDensity = "Standard"
    const val crowdedDensity = "Crowded"
    val densities = listOf(standardDensity, crowdedDensity)

    private val crowded = mapOf(
        MapSize.Predefined.Tiny to Counts(6, 10),
        MapSize.Predefined.Small to Counts(9, 14),
        MapSize.Predefined.Medium to Counts(12, 18),
        MapSize.Predefined.Large to Counts(16, 24),
        MapSize.Predefined.Huge to Counts(20, 30),
    )

    private val bySize = mapOf(
        MapSize.Predefined.Tiny to Counts(4, 8),
        MapSize.Predefined.Small to Counts(6, 12),
        MapSize.Predefined.Medium to Counts(8, 16),
        MapSize.Predefined.Large to Counts(10, 20),
        MapSize.Predefined.Huge to Counts(12, 24),
    )

    fun of(size: MapSize.Predefined, isCrowded: Boolean = false) = (if (isCrowded) crowded else bySize).getValue(size)

    /**
     *  Sets the players and city-states of [parameters] to what suits [size], as far as [ruleset] has nations for it.
     *  Humans and civilizations picked by name stay, only random AI players come and go.
     */
    fun apply(parameters: GameParameters, size: MapSize.Predefined, ruleset: Ruleset, isCrowded: Boolean = false) {
        val counts = of(size, isCrowded)
        val civilizations = counts.civilizations.coerceAtMost(majorCivs(ruleset))
        val players = parameters.players
        while (players.size > civilizations) {
            val index = players.indexOfLast { it.playerType == PlayerType.AI && it.chosenCiv == Constants.random }
            if (index < 0) break
            players.removeAt(index)
        }
        while (players.size < civilizations) players.add(Player())
        parameters.numberOfCityStates = counts.cityStates.coerceAtMost(cityStates(ruleset))
        // With a random number of players too, the size says how many there are
        parameters.maxNumberOfPlayers = civilizations
        parameters.minNumberOfPlayers = civilizations
        parameters.maxNumberOfCityStates = parameters.numberOfCityStates
        parameters.minNumberOfCityStates = parameters.numberOfCityStates
    }

    @Readonly
    private fun majorCivs(ruleset: Ruleset) =
        ruleset.nations.values.count { it.isMajorCiv && !it.hasUnique(UniqueType.WillNotBeChosenForNewGames) }

    @Readonly
    private fun cityStates(ruleset: Ruleset) =
        ruleset.nations.values.count { it.isCityState && !it.hasUnique(UniqueType.WillNotBeChosenForNewGames) }
}
