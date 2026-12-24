package com.unciv.ui.screens.victoryscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.ui.components.widgets.TabbedPager
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.equalizeColumns
import com.unciv.ui.components.extensions.toLabel
import com.unciv.models.translations.tr
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.PanelStyle
import com.unciv.utils.Display
import com.unciv.ui.screens.worldscreen.WorldScreen

class VictoryScreenCivRankings(
    worldScreen: WorldScreen
) : Table(BaseScreen.skin), TabbedPager.IPageExtensions {
    private val header = Table()
    private companion object {
        /** More civilizations than fit on a phone */
        const val pinnedFrom = 6
    }

    init {
        align(Align.topLeft)
        header.align(Align.topLeft)
        defaults().pad(10f)

        val viewingCiv = worldScreen.selectedGameView.civView.getCiv()
        val majorCivs = worldScreen.gameInfo.civilizations
            .filter { it.isMajorCiv() }
            .filter { targetCiv -> VictoryScreen.canViewCivStats(worldScreen.gameInfo, viewingCiv, targetCiv) }
        // Among many, the player's own entry stays in view under each title, with its place
        val isPinned = majorCivs.size > pinnedFrom && viewingCiv in majorCivs
        val own = ArrayList<VictoryScreenCivGroup>()

        for (category in RankingType.filteredEntries(worldScreen.gameInfo.gameParameters)) {
            val textAndIcon = Table()
            val columnImage = category.getImage()
            if (columnImage != null)
                textAndIcon.add(columnImage).size(Constants.defaultFontSize.toFloat() * 0.75f)
                    .padRight(2f).padTop(-2f)
            textAndIcon.add(category.label.toLabel()).row()
            header.add(textAndIcon).pad(10f)

            val column = Table().apply { defaults().space(10f) }
            if (Display.isPhoneSized()) {
                column.background = PanelStyle(true).card()
                column.pad(8f)
            }
            val civData = majorCivs
                .map { VictoryScreen.CivWithStat(it, VictoryScreen.statToShow(it, category)) }
                .sortedBy { it.civ.civName }
                .sortedByDescending { if(it.civ.isDefeated()) Int.MIN_VALUE else it.value }
            for (civEntry in civData) {
                column.add(VictoryScreenCivGroup(civEntry, viewingCiv)).fillX().row()
            }
            add(column).top()
            if (isPinned) {
                val place = civData.indexOfFirst { it.civ == viewingCiv } + 1
                val value = if (viewingCiv.isDefeated()) "" else civData[place - 1].value.tr() + " "
                own.add(VictoryScreenCivGroup(viewingCiv, ": ", "$value(#${place.tr()})", viewingCiv,
                    VictoryScreenCivGroup.DefeatedPlayerStyle.GREYED_OUT))
            }
        }
        if (isPinned) {
            header.row()
            for (entry in own) header.add(entry).pad(0f, 10f, 4f, 10f)
        }
        header.addSeparator(Color.GRAY)
    }

    override fun activated(index: Int, caption: String, pager: TabbedPager) {
        equalizeColumns(header, this)
    }

    override fun getFixedContent() = header
}
