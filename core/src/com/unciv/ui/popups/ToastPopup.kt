package com.unciv.ui.popups

import com.unciv.ui.screens.worldscreen.WorldScreen
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.addRoundCloseButton
import com.unciv.ui.components.input.ActivationTypes
import com.unciv.ui.components.input.clearActivationActions
import com.unciv.ui.components.widgets.ColorMarkupLabel
import com.unciv.ui.components.input.onClick
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.utils.Concurrency
import com.unciv.utils.launchOnGLThread
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay

/**
 * This is an unobtrusive popup which will close itself after a given amount of time.
 * - Will show on top of other Popups, but not on top of other ToastPopups
 * - Several calls in a short time will be shown sequentially, each "waiting their turn"
 * - The user can close a Toast by clicking it
 * - Supports color markup via [ColorMarkupLabel], using «» instead of Gdx's [].
 * @param time Duration in milliseconds, defaults to 2 seconds
 */
class ToastPopup (message: String, stageToShowOn: Stage, val time: Long = 2000) : Popup(stageToShowOn) {

    constructor(message: String, screen: BaseScreen, time: Long = 2000) : this(message, screen.stage, time)

    private companion object {
        /** Still easy to hit */
        const val shortestWidth = 200f
    }

    private var timerJob: Job? = null

    init {
        //Make this popup unobtrusive
        setFillParent(false)
        onClick(::stayVisible) // or `touchable = Touchable.disabled` so you can operate what's behind

        val skinStrings = BaseScreen.skinStrings
        innerTable.background = skinStrings.getUiBackground("General/ToastPopup", tintColor = skinStrings.skinConfig.baseColor.darken(0.5f))

        val label = ColorMarkupLabel(message, ThemeStyles.textColorOn("General/ToastPopup"))
        // Only as wide as the text needs, so that a short word doesn't cover half a phone's screen
        val widest = stageToShowOn.width / 2
        val width = if (GUI.isTouchPlatform) (label.prefWidth + 1f).coerceIn(minOf(shortestWidth, widest), widest) else widest
        label.wrap = true
        label.setAlignment(Align.center)
        add(label).width(width)

        open(force = stageToShowOn.actors.none { it is ToastPopup })
        // Room for a notch is for popups that fill the screen. This one is as large as its text, which would be pushed out of it.
        pad(0f)
        pack()

        // move it to the top so its not in the middle of the screen
        // has to be done after open() because open() centers the popup
        // On a touch world screen it goes below the chip row instead of covering it
        val worldScreen = if (GUI.isTouchPlatform) GUI.getWorldScreenIfActive()?.takeIf { it.stage === stageToShowOn } else null
        if (worldScreen == null) y = stageToShowOn.height - (height + 20f)
        else {
            // The popup itself is as large as its content here, place what shows
            innerTable.pack()
            place(worldScreen)
        }
    }

    private var cardsThen: List<Rectangle> = emptyList()

    private fun place(worldScreen: WorldScreen) {
        cardsThen = worldScreen.getOpenCardRects()
        val position = worldScreen.getToastPosition(innerTable.width, innerTable.height)
        x += position.x - (x + innerTable.x)
        y += position.y - (y + innerTable.y)
    }

    /** A card may open just after the message, as for an enemy out of range: it moves out of the way */
    override fun act(delta: Float) {
        super.act(delta)
        val worldScreen = if (GUI.isTouchPlatform) GUI.getWorldScreenIfActive()?.takeIf { it.stage === stage } else null
        if (worldScreen != null && worldScreen.getOpenCardRects() != cardsThen) place(worldScreen)
    }

    private fun startTimer() {
        timerJob = Concurrency.run("ResponsePopup") {
            delay(time)
            timerJob = null
            launchOnGLThread { this@ToastPopup.close() }
        }
    }
    private fun stopTimer() {
        timerJob?.cancel()
        timerJob = null
    }

    /** It has its place, and no padding, see above */
    override fun onVisibleAreaChanged(visibleArea: Rectangle) = Unit

    override fun close() {
        stopTimer()
        super.close()
    }

    override fun setVisible(visible: Boolean) {
        if (visible)
            startTimer()
        super.setVisible(visible)
    }

    private fun stayVisible() {
        stopTimer()
        clearActivationActions(ActivationTypes.Tap, false)
        onClick(::close)
        addRoundCloseButton(this, ::close)
    }
}
