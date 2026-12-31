package com.unciv.ui.screens.worldscreen.status

import com.unciv.ui.components.extensions.surroundWithCircle
import com.badlogic.gdx.graphics.Color
import com.unciv.ui.components.extensions.setFontSize
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.badlogic.gdx.scenes.scene2d.ui.Cell
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.unciv.logic.civilization.managers.TurnManager
import com.unciv.models.ruleset.nation.Nation
import com.unciv.models.translations.tr
import com.unciv.ui.components.UncivTooltip.Companion.addTooltip
import com.unciv.ui.components.UncivTooltip.Companion.removeTooltips
import com.unciv.ui.components.extensions.isEnabled
import com.unciv.ui.components.extensions.setSize
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.images.IconTextButton
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.AnimatedMenuPopup.Companion.addContextMenu
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.utils.Haptics
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.status.NextTurnAction.Default
import com.unciv.utils.withGLContext
import yairm210.purity.annotations.Readonly

class NextTurnButton(
    private val worldScreen: WorldScreen
) : IconTextButton("", null, 30) {
    private var nextTurnAction = Default
    private val textSizes = intArrayOf(20, 18, 16, 14, 12)
    private val unitsDueLabel = Label("", BaseScreen.skin)
    private val unitsDueCell: Cell<Label>
    private val isTouch = GUI.isTouchPlatform
    private val isCompact = isTouch && worldScreen.game.settings.compactTurnButton
    private val iconSize = if (isCompact) 30f else 44f
    private val sidePad = 16f
    private val verticalPad = 9f
    private val iconGap = 8f
    /** While there is nothing to tap, a dark panel with the brass frame, in place of the flat one of a disabled button */
    private val waitingFrame = if (GUI.isTouchPlatform) BaseScreen.skinStrings.getUiBackground("WorldScreen/NextTurn/Button") else null

    /** Pending things besides the one the button shows, filled in by [update] on touch devices */
    var badges: List<NextTurnAction> = emptyList()
        private set

    init {
        // The one button of the touch layout is the primary, brass, button
        ThemeStyles.setBackground(this, if (isTouch) "MainMenuScreen/MenuButtonPrimary" else "WorldScreen/NextTurn/Button")
        if (isTouch) ThemeStyles.removeHover(this)
        if (isCompact) {
            // Inside the frame of the art, with the icon and the text clear of it
            pad(verticalPad, sidePad, verticalPad, sidePad)
            iconCell.padRight(iconGap)
            labelCell.padTop(0f)
        } else pad(15f)
        onActivation {
            if (nextTurnAction == NextTurnAction.NextTurn) Haptics.medium() else Haptics.light()
            nextTurnAction.action(worldScreen)
        }
        addContextMenu { NextTurnMenu(stage, this, worldScreen) }
        keyShortcuts.add(KeyboardBinding.NextTurn)
        keyShortcuts.add(KeyboardBinding.NextTurnAlternate)
        labelCell.row()
        unitsDueCell = add(unitsDueLabel).padTop(if (isCompact) 0f else 6f).colspan(2).center()
    }

    fun update() {
        nextTurnAction = getNextTurnAction(worldScreen)
        updateButton(nextTurnAction)
        val autoPlay = worldScreen.autoPlay
        if (autoPlay.shouldContinueAutoPlaying() && worldScreen.isPlayersTurn
            && !worldScreen.waitingForAutosave && !worldScreen.isNextTurnUpdateRunning()) {
            autoPlay.runAutoPlayJobInNewThread("MultiturnAutoPlay", worldScreen, false) {
                TurnManager(worldScreen.selectedGameView.civView.getCiv()).automateTurn()
                withGLContext { worldScreen.nextTurn(fromAutoPlay = true) }
                autoPlay.endTurnMultiturnAutoPlay()
            }
        }

        isEnabled = nextTurnAction.getText(worldScreen) == "AutoPlay"
            || ((worldScreen.isPlayersTurn || worldScreen.failedUpload) && !worldScreen.waitingForAutosave && !worldScreen.isNextTurnUpdateRunning())
        if (isEnabled) {
            addTooltip(KeyboardBinding.NextTurn)
        } else {
            removeTooltips()
        }

        if (!isTouch) worldScreen.smallUnitButton.update() // Touch: skip and wait are in the action bar and long-press
    }

    private class Playing(val title: String, val count: String?, val nation: Nation?)
    private var playing: Playing? = null

    /** While the others play: whose turn it is, how far along that is, and the face of one we know */
    internal fun showPlaying(title: String, count: String?, nation: Nation?) {
        playing = Playing(title, count, nation)
        updateButton(NextTurnAction.Working)
        worldScreen.turnCluster.update()
    }

    internal fun updateButton(nextTurnAction: NextTurnAction) {
        val isWaiting = nextTurnAction == NextTurnAction.Working || nextTurnAction == NextTurnAction.Waiting
        if (!isWaiting) playing = null
        val thinking = playing
        // The text on the brass button is dark, which would turn a unit's colored icon in it into a black blot
        label.setText(thinking?.title?.tr(hideIcons = true) ?: nextTurnAction.getText(worldScreen).tr(hideIcons = isTouch))
        // Text on brass is dark, the meaning of the action color is carried by the badge and icon elsewhere.
        // While the others play the button is disabled and dark itself
        val textColor = if (!isTouch) nextTurnAction.color
            else if (isWaiting) BaseScreen.skinStrings.getNamedColor("brass-200", Color.WHITE)
            else BaseScreen.skinStrings.getNamedColor("text-on-brass", nextTurnAction.color)
        label.color = textColor
        if (isTouch) {
            label.setFontSize(if (thinking == null) 24 else 20)
            label.wrap = true
            label.setAlignment(Align.center)
            labelCell.width(TurnCluster.width - 70f)
            unitsDueLabel.color = textColor
        }
        if (thinking?.nation != null)
            iconCell.setActor(ImageGetter.getNationPortrait(thinking.nation, iconSize)).size(iconSize)
        else if (isTouch && nextTurnAction.icon != null)
            // Icons are made for dark backgrounds, so they get a dark disc on the brass button
            iconCell.setActor(worldScreen.turnCluster.getIcon(nextTurnAction, iconSize - if (isCompact) 12f else 16f)
                // The grey of the waiting states would be lost on the dark disc
                .also { if (isWaiting) it.color = textColor }
                .surroundWithCircle(iconSize, false, worldScreen.turnCluster.getDiscColor(nextTurnAction))).size(iconSize)
        else if (nextTurnAction.icon != null && ImageGetter.imageExists(nextTurnAction.icon!!))
            iconCell.setActor(ImageGetter.getImage(nextTurnAction.icon).apply {
                setSize(30f)
                color = textColor
            })
        else
            iconCell.clearActor()

        (if (thinking != null) thinking.count else nextTurnAction.getSubText(worldScreen))?.let {
            unitsDueLabel.setText(it.tr(hideIcons = isTouch))
            unitsDueCell.setActor(unitsDueLabel)
        } ?: unitsDueCell.clearActor()

        if (isCompact) fitText()
        pack()
    }

    /** The small button has a set size: the text gets smaller until it fits, whatever the language or font size. A very long one has the icon's room too. */
    private fun fitText() {
        val inner = TurnCluster.width - 2 * sidePad
        val text = label.text.toString()
        val icon = iconCell.actor
        labelCell.maxHeight(textRoom())
        if (icon != null) {
            iconCell.size(iconSize).padRight(iconGap)
            if (fitText(text, inner - iconSize - iconGap, inner)) return
            iconCell.setActor(null).size(0f).padRight(0f)
        }
        if (fitText(text, inner, inner)) return
        label.setEllipsis(true)
        labelCell.maxHeight(textRoom() - subTextHeight())
    }

    private fun textRoom() = TurnCluster.buttonHeight - 2 * verticalPad

    private fun subTextHeight() = if (unitsDueCell.actor == null) 0f else unitsDueLabel.prefHeight

    /** @return whether some size of the text fits [width], each word whole, above the line under it */
    private fun fitText(text: String, width: Float, inner: Float): Boolean {
        labelCell.width(width)
        for (size in textSizes) {
            // The line below stays the smaller of the two
            if (unitsDueCell.actor != null) fitSubText(inner, minOf(15, size - 3).coerceAtLeast(11))
            label.setFontSize(size)
            label.wrap = false
            label.setEllipsis(false)
            // A word wider than the button would be broken in two
            val longestWord = text.split(' ', '\n').maxOf { label.setText(it); label.prefWidth }
            label.setText(text)
            label.wrap = true
            label.width = width
            label.invalidate()
            if (longestWord <= width && label.prefHeight <= textRoom() - subTextHeight()) return true
        }
        return false
    }

    private fun fitSubText(inner: Float, size: Int) {
        unitsDueLabel.setFontSize(size)
        unitsDueLabel.setEllipsis(false)
        val wanted = unitsDueLabel.prefWidth
        if (wanted > inner) unitsDueLabel.setFontScale(unitsDueLabel.fontScaleX * maxOf(inner / wanted, 0.75f))
        val width = minOf(unitsDueLabel.prefWidth, inner)
        unitsDueLabel.setEllipsis(unitsDueLabel.prefWidth > inner)
        unitsDueCell.width(width).minWidth(0f)
        unitsDueLabel.setAlignment(Align.center)
    }

    override fun getBackgroundDrawable(): Drawable? =
        if (isDisabled && waitingFrame != null) waitingFrame else super.getBackgroundDrawable()

    private fun getNextTurnAction(worldScreen: WorldScreen): NextTurnAction {
        if (!isTouch)
            // Guaranteed to return a non-null NextTurnAction because the last isChoice always returns true
            return NextTurnAction.entries.first { it.isChoice(worldScreen) }
        val items = TurnAttention.of({ it.isPostponed(worldScreen) }) { it.isChoice(worldScreen) }
        badges = items.badges
        return items.main
    }

    @Readonly fun isNextUnitAction(): Boolean = nextTurnAction == NextTurnAction.NextUnit
    @Readonly fun isPromotionAction(): Boolean = nextTurnAction == NextTurnAction.PickPromotion

}
