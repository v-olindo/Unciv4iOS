package com.unciv.ui.screens.victoryscreen

import com.unciv.Constants
import com.unciv.utils.Display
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
    worldScreen: WorldScreen
) : Table(BaseScreen.skin), TabbedPager.IPageExtensions {
    private val header = Table()

    private val isStacked = Display.isPhoneSized() && worldScreen.isNarrowerThan4to3()

    init {
        align(Align.top)

        val majorCivs = worldScreen.gameInfo.civilizations.asSequence().filter { it.isMajorCiv() }
        val civView = worldScreen.selectedGameView.civView
        val victoriesToShow = civView.getVictoriesShownInVictoryScreen()

        defaults().pad(10f)
        // Columns get an equal share of the screen - longer texts wrap
        val columnWidth = (worldScreen.stage.width / victoriesToShow.size.coerceAtLeast(1) - 20f).coerceAtLeast(180f)
        if (isStacked) {
            val blockWidth = worldScreen.stage.width / 2 - 20f
            for ((index, victory) in victoriesToShow.withIndex()) {
                val block = Table()
                block.add("[${victory.name}] Victory".toLabel(fontSize = Constants.headingFontSize)).row()
                block.add(getColumn(majorCivs, victory, civView.getCiv(), blockWidth))
                add(block).width(blockWidth).top()
                if (index % 2 == 1) row()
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
