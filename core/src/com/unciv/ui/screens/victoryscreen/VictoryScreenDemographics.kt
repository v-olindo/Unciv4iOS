package com.unciv.ui.screens.victoryscreen

import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.Constants
import com.unciv.logic.civilization.Civilization
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.toLabel
import com.unciv.utils.Display
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import kotlin.math.roundToInt
import yairm210.purity.annotations.Readonly

class VictoryScreenDemographics(
    worldScreen: WorldScreen
) : Table(BaseScreen.skin) {
    private val playerCiv = worldScreen.selectedGameView.civView.getCiv()

    private enum class RankLabels { Rank, Value, Best, Average, Worst }

    init {
        defaults().pad(5f)
        val majorCivs = worldScreen.gameInfo.civilizations.filter { it.isMajorCiv() }

        if (Display.isPhoneSized()) {
            background = PanelStyle(true).card()
            buildPhoneTable(majorCivs)
        }
        else buildWideTable(majorCivs)
    }

    /** A phone has no room for a column per category, so the categories are the rows */
    private fun buildPhoneTable(majorCivs: List<Civilization>) {
        defaults().pad(6f, 4f, 6f, 4f)
        add("Demographic".toLabel()).left()
        val ownStats = !playerCiv.isDefeated() && playerCiv.isMajorCiv()
        for (rankLabel in RankLabels.entries)
            if (ownStats || rankLabel != RankLabels.Value) add(rankLabel.name.toLabel())
        row()
        addSeparator()

        for (category in RankingType.filteredEntries(playerCiv.gameInfo.gameParameters)) {
            val sorted = sortedByStat(majorCivs, category)
            val name = Table()
            category.getImage()?.let { name.add(it).size(Constants.defaultFontSize * 0.75f).padRight(4f) }
            val label = category.label.toLabel()
            label.wrap = true
            name.add(label).width(PHONE_NAME_WIDTH).left()
            add(name).left()

            add((sorted.indexOfFirst { it.civ == playerCiv } + 1).toLabel())
            if (ownStats) add(sorted.first { it.civ == playerCiv }.value.toLabel())
            addPortraitAndValue(sorted.first())
            add((sorted.sumOf { it.value }.toFloat() / sorted.size).roundToInt().toLabel())
            addPortraitAndValue(sorted.last())
            row()
        }
    }

    private fun addPortraitAndValue(civEntry: VictoryScreen.CivWithStat) {
        val cell = Table()
        cell.add(VictoryScreenCivGroup.getCivImageAndColors(civEntry.civ, playerCiv,
            VictoryScreenCivGroup.DefeatedPlayerStyle.GREYED_OUT).first).size(30f).padRight(4f)
        if (!civEntry.civ.isDefeated()) cell.add(civEntry.value.toLabel())
        add(cell).left()
    }

    // Use turn-start snapshots so mid-turn army/economy changes cannot be used to
    // probe Best/Worst values of other civilizations (see linked issue).
    private fun sortedByStat(majorCivs: List<Civilization>, category: RankingType) =
        majorCivs.filter { it.isAlive() || it == playerCiv }
            .map { VictoryScreen.CivWithStat(it, VictoryScreen.statToShow(it, category)) }
            .sortedByDescending { it.value }

    private fun buildWideTable(majorCivs: List<Civilization>) {
        buildDemographicsHeaders()

        for (rankLabel in RankLabels.entries)   {
            if (rankLabel == RankLabels.Value) {
                // playerCiv is not necessarily alive nor major, and the `first` below would throw
                if (playerCiv.isDefeated() || !playerCiv.isMajorCiv()) continue
            }
            row()
            add(rankLabel.name.toLabel())

            for (category in RankingType.filteredEntries(playerCiv.gameInfo.gameParameters)) {
                val aliveMajorCivsSorted = sortedByStat(majorCivs, category)

                fun addRankCivGroup(civEntry: VictoryScreen.CivWithStat) {
                    add(VictoryScreenCivGroup(civEntry, playerCiv)).fillX()
                }

                @Suppress("NON_EXHAUSTIVE_WHEN") // RankLabels.Demographic treated above
                when (rankLabel) {
                    RankLabels.Rank -> add((aliveMajorCivsSorted.indexOfFirst { it.civ == playerCiv } + 1).toLabel())
                    RankLabels.Value -> addRankCivGroup(aliveMajorCivsSorted.first { it.civ == playerCiv })
                    RankLabels.Best -> addRankCivGroup(aliveMajorCivsSorted.first())
                    RankLabels.Average -> add((aliveMajorCivsSorted.sumOf { it.value }.toFloat() / aliveMajorCivsSorted.size).roundToInt().toLabel())
                    RankLabels.Worst -> addRankCivGroup(aliveMajorCivsSorted.last())
                }
            }
        }
    }

    private fun buildDemographicsHeaders() {
        val demoLabel = Table().apply { defaults().pad(5f) }

        demoLabel.add("Demographic".toLabel()).row()
        demoLabel.addSeparator().fillX()
        add(demoLabel)

        for (category in RankingType.filteredEntries(playerCiv.gameInfo.gameParameters)) {
            val headers = Table().apply { defaults().pad(5f) }
            val textAndIcon = Table().apply { defaults() }
            val columnImage = category.getImage()
            if (columnImage != null)
                textAndIcon.add(columnImage).center()
                    .size(Constants.defaultFontSize.toFloat() * 0.75f)
                    .padRight(2f).padTop(-2f)
            textAndIcon.add(category.label.toLabel()).row()
            headers.add(textAndIcon)
            headers.addSeparator()
            add(headers)
        }
    }

    private companion object {
        const val PHONE_NAME_WIDTH = 138f
    }
}
