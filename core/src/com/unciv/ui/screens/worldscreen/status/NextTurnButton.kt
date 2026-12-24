package com.unciv.ui.screens.worldscreen.status

import com.unciv.ui.components.extensions.surroundWithCircle
import com.badlogic.gdx.graphics.Color
import com.unciv.ui.components.extensions.setFontSize
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.badlogic.gdx.scenes.scene2d.ui.Cell
import com.badlogic.gdx.scenes.scene2d.ui.Label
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
    private val unitsDueLabel = Label("", BaseScreen.skin)
    private val unitsDueCell: Cell<Label>
    private val isTouch = GUI.isTouchPlatform

    /** Pending things besides the one the button shows, filled in by [update] on touch devices */
    var badges: List<NextTurnAction> = emptyList()
        private set

    init {
        // The one button of the touch layout is the primary, brass, button
        ThemeStyles.setBackground(this, if (isTouch) "MainMenuScreen/MenuButtonPrimary" else "WorldScreen/NextTurn/Button")
        if (isTouch) ThemeStyles.removeHover(this)
        pad(15f)
        onActivation {
            if (nextTurnAction == NextTurnAction.NextTurn) Haptics.medium() else Haptics.light()
            nextTurnAction.action(worldScreen)
        }
        addContextMenu { NextTurnMenu(stage, this, worldScreen) }
        keyShortcuts.add(KeyboardBinding.NextTurn)
        keyShortcuts.add(KeyboardBinding.NextTurnAlternate)
        labelCell.row()
        unitsDueCell = add(unitsDueLabel).padTop(6f).colspan(2).center()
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
            else if (isWaiting) Color.WHITE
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
            iconCell.setActor(ImageGetter.getNationPortrait(thinking.nation, 44f)).size(44f)
        else if (isTouch && nextTurnAction.icon != null)
            // Icons are made for dark backgrounds, so they get a dark disc on the brass button
            iconCell.setActor(worldScreen.turnCluster.getIcon(nextTurnAction, 28f).surroundWithCircle(44f, false,
                worldScreen.turnCluster.getDiscColor(nextTurnAction))).size(44f)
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

        pack()
    }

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
