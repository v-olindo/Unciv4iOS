package com.unciv.ui.screens.victoryscreen

import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.PanelStyle
import com.unciv.utils.Display
import com.badlogic.gdx.scenes.scene2d.Stage
import com.unciv.Constants
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.Victory
import com.unciv.ui.components.widgets.TabbedPager
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.equalizeColumns
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen

class VictoryScreenGlobalVictory(
    worldScreen: WorldScreen,
    stage: Stage
) : Table(BaseScreen.skin), TabbedPager.IPageExtensions {
    private val header = Table()

    /** Each victory on a card of its own, with its title: on phones, and wherever the screen is upright */
    private val isStacked = Display.isPhoneSized() || stage.height > stage.width * 0.75f

    init {
        align(Align.top)

        val majorCivs = worldScreen.gameInfo.civilizations.asSequence().filter { it.isMajorCiv() }
        val civView = worldScreen.selectedGameView.civView
        val victoriesToShow = civView.getVictoriesShownInVictoryScreen()

        defaults().pad(10f)
        // Columns get an equal share of the screen - longer texts wrap
        val columnWidth = (stage.width / victoriesToShow.size.coerceAtLeast(1) - 42f).coerceAtLeast(180f)
        if (isStacked) {
            val style = PanelStyle(true)
            // Two beside each other upright, all of them across
            val perRow = if (stage.height > stage.width * 0.75f) 2 else victoriesToShow.size.coerceIn(1, 4)
            val blockWidth = stage.width / perRow - 14f
            for ((index, victory) in victoriesToShow.withIndex()) {
                val block = Table()
                block.background = style.card()
                block.top().pad(8f)
                block.add(style.wrapped("[${victory.name}] Victory", 22, ThemeStyles.headingColor, hideIcons = true)
                    .apply { setAlignment(Align.center) }).width(blockWidth - 16f).row()
                block.add(getColumn(majorCivs, victory, civView.getCiv(), blockWidth - 16f))
                defaults().pad(5f)
                add(block).width(blockWidth).fillY().top()
                if (index % perRow == perRow - 1) row()
            }
        } else {
            for (victory in victoriesToShow) {
                header.add("[${victory.name}] Victory".toLabel()).pad(10f)
                add(getColumn(majorCivs, victory, civView.getCiv(), columnWidth))
            }
            header.addSeparator(Color.GRAY)
        }
    }

    private fun getColumn(
        majorCivs: Sequence<Civilization>,
        victory: Victory,
        playerCiv: Civilization,
        maxWidth: Float
    ) = Table().apply {
        defaults().pad(10f, 0f, 10f, 0f)
        val sortedCivs = majorCivs.filter { victory in it.victoryManager.getAvailableVictories() }.sortedWith(
            compareBy<Civilization> { it.isDefeated() }
            .thenBy { it.victoryManager.amountMilestonesCompleted(victory) }
        )
        for (civ in sortedCivs) {
            val buttonText = civ.victoryManager.getNextMilestone(victory)
                ?.getVictoryScreenButtonHeaderText(false, civ)
                ?: "Done!"
            val group = VictoryScreenCivGroup(civ, buttonText, playerCiv)
            val cell = add(group).fillX()
            if (group.prefWidth > maxWidth) {
                group.wrapToWidth(maxWidth)
                cell.width(maxWidth)
            }
            cell.row()
        }
    }

    override fun activated(index: Int, caption: String, pager: TabbedPager) {
        if (!isStacked) equalizeColumns(header, this)
    }

    override fun getFixedContent() = if (isStacked) null else header
}
