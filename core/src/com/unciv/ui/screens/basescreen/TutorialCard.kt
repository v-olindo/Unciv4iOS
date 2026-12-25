package com.unciv.ui.screens.basescreen

import com.unciv.ui.screens.worldscreen.AlertToast
import com.badlogic.gdx.math.Rectangle
import com.unciv.utils.Display
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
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
    private val onDismiss: () -> Unit,
    /** Called once, on the first frame the card is really there to be read */
    private var onSeen: (() -> Unit)? = null
) : Table(BaseScreen.skin) {
    companion object {
        private const val secondsShown = 15f
        /** Longer than this gets smaller print and a wider card: a sentence is never cut */
        const val longHeadline = 150

        /** Up to the first full stop that ends a sentence, not one after "Mt" or the like */
        fun firstSentence(text: String) = sentenceEnd.find(text)?.let { text.substring(0, it.range.last + 1) } ?: text

        private val sentenceEnd = Regex("(?<!\\b(?:Mt|St|Dr|vs|etc|e\\.g|i\\.e))[.!?。！？](?=\\s|$)")
    }

    init {
        background = BaseScreen.skinStrings.getUiBackground(
            "General/TutorialCard",
            BaseScreen.skinStrings.roundedEdgeRectangleShape,
            BaseScreen.skinStrings.skinConfig.baseColor
        )
        touchable = Touchable.enabled
        pad(10f)

        // The first sentence as a whole, the card grows to hold it
        val headline = firstSentence(firstStep.tr().substringBefore('\n'))
        val isLong = headline.length > longHeadline
        val label = headline.toLabel(fontSize = if (isLong) 16 else Constants.defaultFontSize)
        label.wrap = true
        label.setAlignment(Align.center)
        // Clear of the close button in the top right corner
        val isPortrait = screen.stage.height > screen.stage.width
        val learnMore = "Learn more".toTextButton()
        learnMore.onClick {
            remove()
            onLearnMore()
        }
        // Across there is little height above the middle of the map: the button goes beside the text
        val isBeside = !isPortrait && screen is WorldScreen
        if (screen is WorldScreen) {
            val width = screen.getTutorialCardWidth()
            if (isBeside) {
                add(label).width(width - learnMore.prefWidth - 76f).pad(4f, 12f, 4f, 12f)
                add(learnMore).minHeight(60f).padRight(20f)
            } else {
                add(label).width(width - 52f).pad(8f, 16f, 0f, 16f).row()
                add(learnMore).minHeight(50f).padTop(8f)
            }
        } else {
            val widthShare = if (isPortrait) 0.52f else if (isLong) 0.38f else 0.28f
            add(label).width(screen.stage.width * widthShare).pad(8f, 16f, 0f, 16f).row()
            add(learnMore).minHeight(50f).padTop(8f)
        }
        pack()
        val closeButton = addRoundCloseButton(this) { dismiss() }
        closeButton.keyShortcuts.clear() // Escape / Back belong to the screen

        // On the map it sits next to the unit panel, clear of the tile info. Other screens have buttons at the bottom.
        if (screen is WorldScreen) screen.getTutorialCardPosition(width, height).let { setPosition(it.x, it.y) }
        else setPosition((screen.stage.width - width) / 2, screen.stage.height - height - 10f)

    }

    // Not an Action: a waiting action makes the screen redraw all the time, and rendering is on demand.
    // A Timer costs no frames until it fires.
    private val countdown = ScreenTimer({ screen.game.screen === screen }) {
        when {
            screen.game.screen !== screen -> null // left behind: see act
            // Don't run out while hidden, try again later
            screen.hasOpenPopups() || !isVisible -> secondsShown
            else -> {
                dismiss()
                null
            }
        }
    }

    /** The screen was replaced */
    fun dispose() = countdown.dispose()

    override fun setStage(stage: Stage?) {
        super.setStage(stage)
        countdown.cancel()
        if (stage != null) countdown.schedule(secondsShown)
    }

    /** Follows what's around it, on whatever frames are drawn anyway */
    override fun act(delta: Float) {
        super.act(delta)
        countdown.schedule(secondsShown) // back from another screen
        if (screen !is WorldScreen) return seen()
        val wasHidden = !isVisible
        // The action bar comes and goes with the selection
        screen.getTutorialCardPosition(width, height).let { setPosition(it.x, it.y) }
        // It gives way to what the player asked for in the same corner, and to the banner on small screens
        isVisible = !screen.tileInspectionCard.isVisible && !screen.battleTable.isVisible
            // On a phone the banner gives way instead, see WorldScreen.showTaskBanner
            && (Display.isPhoneSized() || !screen.isUnderTutorialBanner(this))
            && isFirstCard()
            // Nor beside a message that is up, which has the same place and goes away by itself
            && stage.actors.none { it is AlertToast && it.isVisible }
            // Panned under it, the selected unit is what the player wants to see
            && !screen.coversSelection(Rectangle(x, y, width, height))
        // Back in view it has its full time again
        if (wasHidden && isVisible) {
            countdown.cancel()
            countdown.schedule(secondsShown)
        }
        seen()
    }

    /** One card at a time: a later one waits its turn, its countdown not running */
    private fun isFirstCard() = stage.actors.firstOrNull { it is TutorialCard } === this

    private fun seen() {
        if (!isVisible || screen.hasOpenPopups()) return
        onSeen?.invoke()
        onSeen = null
    }

    internal fun dismiss() {
        remove()
        onDismiss()
    }

    fun show() {
        val popup = screen.stage.actors.firstOrNull { it is Popup }
        if (popup == null) screen.stage.addActor(this)
        else screen.stage.root.addActorBefore(popup, this) // never on top of a popup
    }
}
