package com.unciv.ui.screens.victoryscreen

import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.images.ImageGetter
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.Victory
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen

class VictoryScreenOurVictory(
    worldScreen: WorldScreen,
    stage: Stage
) : Table(BaseScreen.skin) {
    private val isStacked = stage.height > stage.width * 0.75f
    private val style = PanelStyle(isStacked)

    init {
        align(Align.top)
        defaults().pad(6f).top()

        val civView = worldScreen.selectedGameView.civView
        val victoriesToShow = civView.getVictoriesShownInVictoryScreen()

        // A card for each way to win: one below the other upright, beside each other sideways
        val cardWidth = if (isStacked) stage.width - 24f
            else (stage.width / victoriesToShow.size.coerceAtLeast(1) - 14f).coerceAtLeast(280f)
        for (victory in victoriesToShow) {
            val card = getCard(victory, civView.getCiv(), cardWidth - 28f)
            add(card).width(cardWidth).fillY()
            if (isStacked) row()
        }
    }

    private fun getCard(victory: Victory, playerCiv: Civilization, width: Float): Table {
        val card = Table()
        card.background = style.card()
        card.pad(10f, 14f, 12f, 14f)
        card.top().defaults().left()
        card.add(style.text("[${victory.name}] Victory", 24, ThemeStyles.headingColor, hideIcons = true)).padBottom(6f).row()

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
            // The first is the goal, any further ones are its steps
            for ((index, button) in milestone.getVictoryScreenButtons(completionStatus, playerCiv).withIndex()) {
                val isDone = button.userObject == true
                val isNow = index == 0 && completionStatus == Victory.CompletionStatus.Partially
                val indent = if (index == 0) 0f else 22f
                val row = Table()
                val mark = if (isDone) ImageGetter.getImage("OtherIcons/Checkmark").apply { color = style.good }
                    else ImageGetter.getCircle(if (isNow) style.accent else Color.GRAY, 10f)
                row.add(mark).size(if (isDone) 18f else 10f).width(18f).padRight(8f).top().padTop(4f)
                val color = if (isDone || isNow) Color.WHITE else style.muted
                val label = style.wrapped("", if (index == 0) style.body else style.small, color)
                label.setText(button.text)
                row.add(label).width(width - indent - 26f).left()
                card.add(row).padLeft(indent).padTop(3f).row()
            }
        }
        card.add(style.wrapped(victory.victoryScreenHeader, style.small, style.muted))
            .width(width).padTop(8f).row()
        return card
    }
}
