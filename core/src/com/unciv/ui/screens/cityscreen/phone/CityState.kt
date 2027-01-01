package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.unciv.logic.battle.CityCombatant
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.stats.Stat
import com.unciv.ui.theme.PanelStyle
import com.unciv.view.CityView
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

internal fun CityView.canAfford(price: Int) = viewingCiv().hasStatToBuy(Stat.Gold, price)

/** Small print in a narrow place: gets as small as it must, and is never cut off */
internal fun PanelStyle.shrunk(text: String, size: Int, width: Float, color: Color = Color.WHITE): Label {
    val label = text(text, size, color, hideIcons = true)
    if (label.prefWidth > width) label.setFontScale(label.fontScaleX * width / label.prefWidth * 0.99f)
    return label
}
