package com.unciv.ui.screens.cityscreen.panels

import com.unciv.logic.city.City
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.view.CityView
import kotlin.math.ceil
import kotlin.math.roundToInt

/** Turns until the borders grow, or `null` if they don't */
internal fun CityView.getTurnsToNextTile(): Int? {
    if (!hasChoosableTiles()) return null
    return getTurnsToNextTile(getCultureStored(), getCultureToNextTile(), getCurrentCityStats().culture)
}

fun getTurnsToNextTile(stored: Int, needed: Int, perTurn: Float): Int? {
    if (perTurn <= 0f) return null
    return ceil((needed - stored) / perTurn).toInt().coerceAtLeast(1)
}

/** Such things have no meaningful production cost or time */
internal fun CityView.isOnlyForPurchase(construction: INonPerpetualConstruction) =
    construction.getMatchingUniques(UniqueType.Unbuildable).any { it.conditionalsApply(getState()) }

/** Translated */
internal fun CityView.getGrowthText(): String {
    val current = getRuleset().units[currentConstructionName()]
    return when {
        isStarving() -> "[${getNumTurnsToStarvation()}] turns to lose population"
        current != null && current.hasUnique(UniqueType.ConvertFoodToProductionWhenConstructed) -> "Food converts to production"
        isGrowing() -> "[${getNumTurnsToNewPopulation()}] turns to new population"
        else -> "Stopped population growth"
    }.tr()
}

/** Translated */
internal fun CityView.getExpansionText(): String {
    val turns = getTurnsToNextTile() ?: return "Stopped expansion".tr()
    return "[$turns] turns to expansion".tr()
}

/**
 *  How the civilization's happiness changes when the puppet [city] is annexed. All of that is in the city's own list:
 *  more unhappiness from the city and its citizens until it has a courthouse.
 */
fun getAnnexHappinessChange(city: City): Int {
    fun getHappiness(isPuppet: Boolean): Float {
        val copy = city.clone()
        copy.isPuppet = isPuppet
        copy.setTransients(city.civ, claimTiles = false)
        copy.cityStats.update(updateCivStats = false)
        return copy.cityStats.happinessList.values.sum()
    }
    val before = getHappiness(true)
    val others = city.civ.stats.getHappinessBreakdown().values.sum() - before
    // Rounded like the total that is shown
    return (others + getHappiness(false)).roundToInt() - (others + before).roundToInt()
}
