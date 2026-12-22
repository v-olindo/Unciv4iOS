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

class VictoryScreenOurVictory(
    worldScreen: WorldScreen
) : Table(BaseScreen.skin), TabbedPager.IPageExtensions {
    private val header = Table()
    private val stageWidth = worldScreen.stage.width
    private val isStacked = Display.isPhoneSized() && worldScreen.isNarrowerThan4to3()

    init {
        align(Align.top)

        val civView = worldScreen.selectedGameView.civView
        val victoriesToShow = civView.getVictoriesShownInVictoryScreen()

        defaults().pad(10f)
        if (isStacked) {
            // Portrait phones: two to a row, each with its own heading
            val blockWidth = stageWidth / 2 - 20f
            for ((index, victory) in victoriesToShow.withIndex()) {
                val block = Table()
                block.add("[${victory.name}] Victory".toLabel(fontSize = Constants.headingFontSize)).padBottom(8f).row()
                block.add(getColumn(victory, civView.getCiv(), blockWidth)).row()
                val description = victory.victoryScreenHeader.toLabel()
                description.wrap = true
                description.setAlignment(Align.center)
                block.add(description).width(blockWidth).padTop(8f)
                add(block).width(blockWidth).top()
                if (index % 2 == 1) row()
            }
        } else {
        // Columns get an equal share of the screen - longer button texts wrap
        val columnWidth = (stageWidth / victoriesToShow.size.coerceAtLeast(1) - 20f).coerceAtLeast(180f)
        for (victory in victoriesToShow) {
            header.add("[${victory.name}] Victory".toLabel()).pad(10f)
            add(getColumn(victory, civView.getCiv(), columnWidth)).top()
        }

        row()
        for (victory in victoriesToShow) {
            val victoryScreenHeaderLabel = victory.victoryScreenHeader.toLabel()
            victoryScreenHeaderLabel.wrap = true
            add(victoryScreenHeaderLabel).width(columnWidth)
        }

        header.addSeparator(Color.GRAY)
        }
    }

    private fun getColumn(victory: Victory, playerCiv: Civilization, maxWidth: Float): Table {
        val table = Table()
        table.defaults().space(10f)
        var firstIncomplete = true
        for (milestone in victory.milestoneObjects) {
            val completionStatus = when {
                milestone.hasBeenCompletedBy(playerCiv) -> Victory.CompletionStatus.Completed
                firstIncomplete -> {
                    firstIncomplete = false
                    Victory.CompletionStatus.Partially
                }
                else -> Victory.CompletionStatus.Incomplete
            }
            for (button in milestone.getVictoryScreenButtons(completionStatus, playerCiv)) {
                val cell = table.add(button)
                if (button.prefWidth > maxWidth) {
                    button.label.wrap = true
                    cell.width(maxWidth)
                }
                cell.row()
            }
        }
        return table
    }

    override fun activated(index: Int, caption: String, pager: TabbedPager) {
        if (!isStacked) equalizeColumns(header, this)
    }

    override fun getFixedContent() = if (isStacked) null else header
}
