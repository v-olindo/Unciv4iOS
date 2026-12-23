package com.unciv.ui.screens.worldscreen.status

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.utils.Timer
import com.unciv.models.translations.tr
import com.unciv.ui.components.YearTextUtil
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.theme.ThemeStyles

/** "Turn 12 · 3600 BC", shown briefly when a new turn begins. Taps go through it. */
class TurnRibbon private constructor(text: String) : Table(BaseScreen.skin) {
    init {
        touchable = Touchable.disabled
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/TurnRibbon",
            BaseScreen.skinStrings.roundedEdgeRectangleShape,
            BaseScreen.skinStrings.skinConfig.baseColor
        )
        add(text.toLabel(ThemeStyles.textColorOn("WorldScreen/TurnRibbon"), 26, Align.center, hideIcons = true))
            .pad(8f, 28f, 8f, 28f)
        pack()
    }

    companion object {
        private const val secondsShown = 1.4f
        private const val fadeSeconds = 0.25f

        fun show(worldScreen: WorldScreen) {
            val gameInfo = worldScreen.gameInfo
            val year = YearTextUtil.toYearText(gameInfo.getYear(), worldScreen.selectedCiv.isLongCountDisplay())
            val ribbon = TurnRibbon("Turn".tr() + " ${gameInfo.turns.tr()}  ·  $year")
            val stage = worldScreen.stage
            ribbon.setPosition((stage.width - ribbon.width) / 2, stage.height * 0.68f)
            ribbon.color = Color(1f, 1f, 1f, 0f)
            stage.addActor(ribbon)
            ribbon.addAction(Actions.fadeIn(fadeSeconds))
            // A Timer for the wait: an action waiting would keep the screen drawing
            Timer.schedule(object : Timer.Task() {
                override fun run() {
                    ribbon.addAction(Actions.sequence(Actions.fadeOut(fadeSeconds), Actions.removeActor()))
                }
            }, secondsShown)
        }
    }
}
