package com.unciv.ui.screens.overviewscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.setFontSize
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toStringSigned
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.pickerscreens.policytree.PolicyTreeScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.view.CityView
import com.unciv.view.CivView
import kotlin.math.ceil
import kotlin.math.roundToInt

/** "Empire at a glance" for phones: what needs attention, the yields with where they come from, and the cities */
class EmpireGlanceTab(
    viewingPlayer: CivView,
    overviewScreen: EmpireOverviewScreen
) : EmpireOverviewTab(viewingPlayer, overviewScreen) {
    private companion object {
        const val rowHeight = 72f
        const val gap = 12f
        const val sources = 4
    }

    private val civ = viewingPlayer.getCiv()
    private val isPortrait = overviewScreen.isNarrowerThan4to3()
    private val columnCount = if (isPortrait) 1 else 3
    private val cardWidth = (overviewScreen.stage.width - gap * (columnCount + 1)) / columnCount

    init {
        top()
        val columns = List(columnCount) { Table().apply { top(); defaults().width(cardWidth).padBottom(gap) } }
        val cards = listOf(alerts(), cities(), gold(), science(), culture(), happiness(), faith()).filterNotNull()
        // Alerts and cities lead, the yields fill the other columns
        for ((index, card) in cards.withIndex()) {
            val column = when {
                columnCount == 1 -> 0
                index < 2 -> 0
                else -> 1 + (index - 2) % 2
            }
            columns[column].add(card).row()
        }
        for (column in columns) add(column).top().pad(0f, gap / 2, 0f, gap / 2)
    }

    private fun card(title: String, icon: Actor?, value: String = "", color: Color = Color.WHITE, onTap: (() -> Unit)? = null): Table {
        val card = Table()
        card.background = BaseScreen.skinStrings.getUiBackground("OverviewScreen/Empire/Card", tintColor = Color(0.1f, 0.16f, 0.2f, 1f))
        card.top().pad(10f)
        val header = Table()
        if (icon != null) header.add(icon).size(32f).padRight(8f)
        // Not toLabel: it translates again and puts the stat symbol back next to our icon
        header.add(Label(title.tr(hideIcons = true, hideStats = true), BaseScreen.skin).apply { setFontSize(24) }).left().expandX()
        if (value.isNotEmpty()) header.add(value.toLabel(color, 28))
        if (onTap != null) {
            header.touchable = Touchable.enabled
            header.onClick(action = onTap)
            header.add(ImageGetter.getImage("OtherIcons/ForwardArrow")).size(20f).padLeft(8f)
        }
        card.add(header).growX().minHeight(if (onTap == null) 44f else rowHeight).row()
        card.addSeparator(Color.GRAY, height = 1f)
        return card
    }

    private fun Table.line(text: String, value: String = "", color: Color = Color.WHITE, onTap: (() -> Unit)? = null) {
        val row = Table()
        val label = text.toLabel(color, 18, hideIcons = true)
        label.wrap = true
        row.add(label).growX().minWidth(0f).left()
        if (value.isNotEmpty()) row.add(value.toLabel(color, 18, Align.right)).right().padLeft(8f)
        if (onTap != null) {
            row.touchable = Touchable.enabled
            row.onClick(action = onTap)
            add(row).growX().minHeight(rowHeight).row()
            addSeparator(Color.DARK_GRAY, height = 1f)
        } else add(row).growX().pad(3f, 0f, 3f, 0f).row()
    }

    /** The largest sources of a yield, the rest summed up */
    private fun Table.breakdown(values: List<Pair<String, Float>>) {
        val sorted = values.filter { it.second.roundToInt() != 0 }.sortedByDescending { kotlin.math.abs(it.second) }
        for ((source, value) in sorted.take(sources)) line(source, value.roundToInt().toStringSigned())
        val rest = sorted.drop(sources).sumOf { it.second.toDouble() }.roundToInt()
        if (rest != 0) line("Other", rest.toStringSigned())
    }

    private fun statSources(stat: Stat) =
        viewingPlayer.getStatMapForNextTurn().map { (source, stats) -> source to stats[stat] }

    private fun perTurn(stat: Stat) = statSources(stat).sumOf { it.second.toDouble() }.roundToInt()

    private fun openCity(city: CityView) = overviewScreen.game.pushScreen { CityScreen(city) }
    private fun openCity(city: com.unciv.logic.city.City) =
        openCity(GUI.getWorldScreen().selectedGameView.getCityView(city))

    private fun openTechPicker() = overviewScreen.game.pushScreen { TechTreeScreen.create(civ) }
    private fun openPolicies() = overviewScreen.game.pushScreen {
        PolicyTreeScreen.create(civ, GUI.getWorldScreen().canChangeState)
    }
    private fun openTab(category: EmpireOverviewCategories) = overviewScreen.select(category, "")

    private fun alerts(): Table {
        val card = card("Needs attention", StatArt.warning())
        var count = 0
        fun alert(text: String, onTap: (() -> Unit)?) {
            card.line(text, onTap = onTap)
            count++
        }
        for (city in civ.cities) {
            if (!city.isPuppet && city.cityConstructions.isLeftIdle())
                alert("[${city.name}] has nothing to build") { openCity(city) }
            if (city.isInResistance()) alert("[${city.name}] is in resistance") { openCity(city) }
            if (city.isBeingRazed) alert("[${city.name}] is being razed") { openCity(city) }
        }
        if (civ.cities.isNotEmpty() && viewingPlayer.currentTechnologyName() == null && viewingPlayer.canResearchTech())
            alert("Pick a tech") { openTechPicker() }
        if (viewingPlayer.canAdoptPolicy()) alert("Pick a policy") { openPolicies() }
        if (civ.getHappiness() < 0) alert("Your empire is unhappy", null)
        val deficit = civ.stats.getUnitSupplyDeficit()
        if (deficit > 0) alert("[$deficit] units over the supply limit") { openTab(EmpireOverviewCategories.Units) }
        val idle = viewingPlayer.dueUnitsCount()
        if (idle > 0) alert(if (idle == 1) "[$idle] unit idle" else "[$idle] units idle") { openTab(EmpireOverviewCategories.Units) }
        if (count == 0) card.line("Nothing needs your attention")
        return card
    }

    private fun cities(): Table {
        val card = card("Cities", StatArt.paintedOr("OtherIcons/Cities", Color.WHITE), civ.cities.size.tr()) {
            openTab(EmpireOverviewCategories.Cities)
        }
        for (city in civ.cities.sortedByDescending { it.population.population }) {
            val construction = city.cityConstructions.currentConstructionName()
            val name = "${city.name.tr(hideIcons = true)} (${city.population.population.tr()})"
            val detail = if (construction.isEmpty()) "" else
                "\n" + construction.tr(hideIcons = true) +
                    if (construction in PerpetualConstruction.perpetualConstructionsMap) ""
                    else " - " + city.cityConstructions.turnsToConstruction(construction).tr() + "\u2009" + Fonts.turn
            card.line(name + detail) { openCity(city) }
        }
        if (civ.cities.isEmpty()) card.line("No cities yet")
        return card
    }

    private fun gold(): Table {
        val card = card("Gold", ImageGetter.getStatIcon("Gold"), "${civ.gold.tr()} (${perTurn(Stat.Gold).toStringSigned()})") {
            openTab(EmpireOverviewCategories.Stats)
        }
        card.breakdown(statSources(Stat.Gold))
        return card
    }

    private fun science(): Table {
        val card = card("Science", ImageGetter.getStatIcon("Science"), perTurn(Stat.Science).toStringSigned()) { openTechPicker() }
        val tech = viewingPlayer.currentTechnologyName()
        if (tech != null) card.line(tech, viewingPlayer.turnsToTech(tech) + "\u2009" + Fonts.turn)
        card.breakdown(statSources(Stat.Science))
        return card
    }

    private fun culture(): Table {
        val perTurn = perTurn(Stat.Culture)
        val card = card("Culture", ImageGetter.getStatIcon("Culture"), perTurn.toStringSigned()) { openPolicies() }
        val needed = civ.policies.getCultureNeededForNextPolicy()
        val stored = civ.policies.storedCulture
        val turns = if (perTurn <= 0) "" else
            ceil(((needed - stored).coerceAtLeast(0)) / perTurn.toFloat()).toInt().tr() + "\u2009" + Fonts.turn
        card.line("Next policy", "${stored.tr()}/${needed.tr()}  $turns")
        card.breakdown(statSources(Stat.Culture))
        return card
    }

    private fun happiness(): Table {
        val happiness = civ.getHappiness()
        val card = card("Happiness", ImageGetter.getStatIcon(StatArt.happinessIcon(happiness, civ.goldenAges.isGoldenAge())), happiness.tr()) {
            openTab(EmpireOverviewCategories.Resources)
        }
        val goldenAges = civ.goldenAges
        if (goldenAges.isGoldenAge()) card.line("Golden Age", goldenAges.turnsLeftForCurrentGoldenAge.tr() + "\u2009" + Fonts.turn)
        else card.line("Golden Age", "${goldenAges.storedHappiness.tr()}/${goldenAges.happinessRequiredForNextGoldenAge().tr()}")
        card.breakdown(viewingPlayer.getHappinessBreakdown().map { it.key to it.value })
        return card
    }

    private fun faith(): Table? {
        if (!viewingPlayer.isReligionEnabled()) return null
        val card = card("Faith", ImageGetter.getStatIcon("Faith"),
            "${civ.religionManager.storedFaith.tr()} (${perTurn(Stat.Faith).toStringSigned()})") {
            openTab(EmpireOverviewCategories.Religion)
        }
        card.breakdown(statSources(Stat.Faith))
        return card
    }
}
