package com.unciv.ui.screens.basescreen

import com.badlogic.gdx.scenes.scene2d.Action
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addRoundCloseButton
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.hasOpenPopups
import com.unciv.ui.screens.worldscreen.WorldScreen

/**
 * The touch device version of a triggered tutorial: a card that doesn't block play.
 * It shows the headline, offers the full text, and goes away by itself.
 */
class TutorialCard(
    private val screen: BaseScreen,
    firstStep: String,
    onLearnMore: () -> Unit,
    private val onDismiss: () -> Unit
) : Table(BaseScreen.skin) {
    private companion object {
        const val secondsShown = 15f
        const val maxHeadlineLength = 70
    }

    init {
        background = BaseScreen.skinStrings.getUiBackground(
            "General/TutorialCard",
            BaseScreen.skinStrings.roundedEdgeRectangleShape,
            BaseScreen.skinStrings.skinConfig.baseColor
        )
        touchable = Touchable.enabled
        pad(10f)

        var headline = firstStep.tr().substringBefore('\n')
        if (headline.length > maxHeadlineLength)
            headline = headline.take(maxHeadlineLength).substringBeforeLast(' ') + "..."
        val label = headline.toLabel()
        label.wrap = true
        label.setAlignment(Align.center)
        add(label).width(screen.stage.width * 0.22f).row()

        val learnMore = "Learn more".toTextButton()
        learnMore.onClick {
            remove()
            onLearnMore()
        }
        add(learnMore).minHeight(50f).padTop(8f)
        pack()
        val closeButton = addRoundCloseButton(this) { dismiss() }
        closeButton.keyShortcuts.clear() // Escape / Back belong to the screen

        // On the map it sits next to the unit panel, clear of the tile info. Other screens have buttons at the bottom.
        if (screen is WorldScreen) screen.getTutorialCardPosition().let { setPosition(it.x, it.y) }
        else setPosition((screen.stage.width - width) / 2, screen.stage.height - height - 10f)

        addAction(object : Action() {
            var seconds = 0f
            override fun act(delta: Float): Boolean {
                // A tile card the player asked for uses the same corner
                isVisible = !(screen is WorldScreen && screen.tileInspectionCard.isVisible)
                // The action bar comes and goes with the selection
                if (screen is WorldScreen) screen.getTutorialCardPosition().let { setPosition(it.x, it.y) }
                if (screen.hasOpenPopups() || !isVisible) return false // don't run out while hidden
                seconds += delta
                if (seconds < secondsShown) return false
                dismiss()
                return true
            }
        })
    }

    private fun dismiss() {
        remove()
        onDismiss()
    }

    fun show() {
        val popup = screen.stage.actors.firstOrNull { it is Popup }
        if (popup == null) screen.stage.addActor(this)
        else screen.stage.root.addActorBefore(popup, this) // never on top of a popup
    }
}
