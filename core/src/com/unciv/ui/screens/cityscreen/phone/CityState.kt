package com.unciv.ui.screens.cityscreen.phone

import com.unciv.logic.battle.CityCombatant
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.view.CityView
import com.unciv.ui.screens.cityscreen.panels.getTurnsToNextTile
import kotlin.math.max
import kotlin.math.min

/** What the header and the card say about a city, without any UI */
internal class ConstructionState(cityView: CityView) {
    val name: String? = cityView.constructions.constructionQueue.firstOrNull()?.takeIf { it.isNotEmpty() }
    val construction: IConstruction? = name?.let { cityView.constructions.getConstruction(it) }
    /** Not something endless like turning production into gold */
    val hasEnd = construction is INonPerpetualConstruction
    val cost = if (construction is INonPerpetualConstruction) cityView.getConstructionProductionCost(construction).coerceAtLeast(1) else 1
    val workDone = if (hasEnd) cityView.constructions.getWorkDone(name!!) else 0
    val turns: Int? = if (hasEnd) cityView.constructions.turnsToConstruction(name!!) else null
    val share = min(1f, workDone / cost.toFloat())
    /** After this turn */
    val nextShare = min(1f, (workDone + max(0f, cityView.getCurrentCityStats().production)) / cost)
    val waiting: List<String> = cityView.constructions.constructionQueue.drop(1)
}

internal fun CityView.getDefence() = CityCombatant(getCity()).getDefendingStrength()

internal fun CityView.getHealthShare() = getCity().health / getCity().getMaxHealth().toFloat()

internal fun CityView.getGrowthShare() = getFoodStored() / getFoodToNextPopulation().coerceAtLeast(1).toFloat()

internal fun CityView.getBorderShare() = getCultureStored() / getCultureToNextTile().coerceAtLeast(1).toFloat()

/** Until the city changes by itself: positive for a new citizen, negative for one lost, `null` for neither */
internal fun CityView.getPopulationTurns(): Int? = when {
    isStarving() -> getNumTurnsToStarvation()?.let { -it }
    isGrowing() -> getNumTurnsToNewPopulation()
    else -> null
}

/** The tile that costs least, and what it costs */
internal fun CityView.getCheapestTilePrice(): Int? =
    getCity().tilesInRange.filter { getCity().expansion.canBuyTile(it) }.minOfOrNull { getCity().expansion.getGoldCostOfTile(it) }

/** Translated. In words, because a number beside an hourglass was not understood */
internal fun turnsLeft(turns: Int) = (if (turns <= 1) "Ready next turn" else "[$turns] turns left").tr()

internal fun CityView.canAfford(price: Int) = viewingCiv().hasStatToBuy(Stat.Gold, price)
