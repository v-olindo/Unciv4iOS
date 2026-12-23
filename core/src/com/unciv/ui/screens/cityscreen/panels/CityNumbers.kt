package com.unciv.ui.screens.cityscreen.panels

import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.view.CityView
import kotlin.math.ceil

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
        isGrowing() -> turnsToNewPopulation(getNumTurnsToNewPopulation())
        else -> "Stopped population growth"
    }.tr()
}

/** Translated */
internal fun CityView.getExpansionText(): String {
    val turns = getTurnsToNextTile() ?: return "Stopped expansion".tr()
    return turnsToExpansion(turns)
}

/** Translated, with the singular where it is one turn */
internal fun turnsToExpansion(turns: Int) =
    (if (turns == 1) "1 turn to expansion" else "[$turns] turns to expansion").tr()

/** Not translated */
internal fun turnsToNewPopulation(turns: Int?) =
    if (turns == 1) "1 turn to new population" else "[$turns] turns to new population"
