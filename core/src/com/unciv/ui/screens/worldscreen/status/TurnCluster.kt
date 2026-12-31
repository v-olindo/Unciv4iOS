package com.unciv.ui.screens.worldscreen.status

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen

/**
 *  Bottom right corner on touch devices: the one turn button, with a row of badges above it
 *  for everything else that is waiting for the player.
 */
class TurnCluster(private val worldScreen: WorldScreen) : Table() {
    companion object {
        private val isCompact get() = UncivGame.Current.settings.compactTurnButton
        /** Fixed, so that the button and whatever sits beside it don't move when the text changes. Small: 126x53pt on a phone. */
        val width get() = if (isCompact) 188f else 230f
        private const val badgeSize = 72f // 44pt
        private const val badgesPerRow = 3
        val buttonHeight get() = if (isCompact) 80f else 96f
        private const val margin = 4f
        /** How far up from the safe area's bottom the turn button reaches */
        val buttonTop get() = margin + buttonHeight
        /** Between "Skip all" and the turn button, so that a tap meant for one does not land on the other: 14pt */
        private const val shortcutGap = 24f
    }

    init {
        touchable = Touchable.childrenOnly
    }

    fun update() {
        val button = worldScreen.nextTurnButton
        clearChildren()
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        // In portrait the action bar reaches into this column, so badges go above it. Above where it would be
        // while there is none, too: they stay put when a unit is selected.
        val isPortrait = worldScreen.stage.height > worldScreen.stage.width
        val badgeLift = if (!isPortrait) 0f
            else (worldScreen.getReservedBottomLeftTop() - (safeArea.y + margin + buttonHeight)).coerceAtLeast(0f)
        val badges = button.badges
        // Upright, whatever stands above the button has to be above the action bar too, which may be wide enough to reach it
        val shortcut = getShortcut()
        if (badges.isNotEmpty()) {
            val badgeTable = Table()
            for (row in badges.chunked(badgesPerRow).asReversed()) {
                val rowTable = Table()
                for (action in row) rowTable.add(getBadge(action)).padLeft(4f)
                badgeTable.add(rowTable).right().padBottom(4f).row()
            }
            add(badgeTable).right().padBottom(if (shortcut == null) badgeLift else 0f).row()
        }
        shortcut?.let { add(it).right().height(badgeSize).padBottom(maxOf(shortcutGap, badgeLift)).row() }
        add(button).width(Companion.width).height(buttonHeight)
        pack()
        setPosition(safeArea.x + safeArea.width - getWidth() - margin, safeArea.y + margin)
    }

    /** One tap for what would otherwise be a tap for every unit */
    private fun getShortcut(): TextButton? {
        if (!worldScreen.canChangeState) return null
        val civ = worldScreen.selectedGameView.civView.getCiv()
        val button = when {
            worldScreen.nextTurnButton.isNextUnitAction() && civ.units.getDueUnits().drop(3).any() -> "Skip all".toTextButton().apply {
                onClick { askToSkipAll() }
            }
            worldScreen.nextTurnButton.isPromotionAction() -> "Later".toTextButton().apply {
                onClick { NextTurnAction.postponePromotions(worldScreen) }
            }
            else -> return null
        }
        button.pad(4f, 20f, 4f, 20f)
        return button
    }

    private fun askToSkipAll() {
        val civ = worldScreen.selectedGameView.civView.getCiv()
        val count = civ.units.getDueUnits().count()
        ConfirmPopup(worldScreen, "Skip all [$count] units that still need orders this turn?", "Skip all") {
            for (unit in civ.units.getDueUnits().toList()) unit.due = false
            worldScreen.bottomUnitTable.selectUnit()
            worldScreen.shouldUpdate = true
        }.open()
    }

    /** The action's icon in its own color, for use on a dark circle */
    fun getIcon(action: NextTurnAction, size: Float): Image {
        val name = action.icon?.takeIf { ImageGetter.imageExists(it) } ?: "OtherIcons/ArrowRight"
        StatArt.painted(name)?.let { return it.apply { setSize(size, size) } }
        return ImageGetter.getImage(name).apply {
            color = action.color
            setSize(size, size)
        }
    }

    /** The disc behind the icon of [action] */
    fun getDiscColor(action: NextTurnAction): Color =
        if (action.hasDarkIcon && StatArt.painted(action.icon) == null) BaseScreen.skinStrings.getNamedColor("brass-200", Color.WHITE)
        else BaseScreen.skinStrings.getNamedColor("teal-600", Color.DARK_GRAY)

    private fun getBadge(action: NextTurnAction): Table {
        val background = getDiscColor(action)
        val rim = BaseScreen.skinStrings.getNamedColor("brass-400", Color.WHITE)
        val badge = getIcon(action, badgeSize - 36f)
            .surroundWithCircle(badgeSize - 24f, false, background)
            .surroundWithCircle(badgeSize - 18f, false, rim)
        // How many units wait, when the button itself is about something else
        if (action == NextTurnAction.NextUnit) {
            val count = worldScreen.selectedGameView.civView.getCiv().units.getDueUnits().count()
            val label = count.tr().toLabel(Color.WHITE, 14, Align.center)
                .surroundWithCircle(24f, color = ImageGetter.CHARCOAL)
            badge.addActor(label)
            label.setPosition(badge.width, badge.height, Align.center)
        }
        return Table().apply {
            add(badge).size(badgeSize - 18f).pad(9f)
            touchable = Touchable.enabled
            onClick {
                if (worldScreen.canChangeState) action.action(worldScreen)
            }
        }
    }
}
