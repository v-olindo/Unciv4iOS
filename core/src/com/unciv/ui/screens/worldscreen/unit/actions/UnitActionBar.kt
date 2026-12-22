package com.unciv.ui.screens.worldscreen.unit.actions

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.models.UpgradeUnitAction
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.images.IconTextButton
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.AnimatedMenuPopup.Companion.addContextMenu
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.popups.UnitUpgradeMenu
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.theme.ThemeStyles

/**
 *  The unit actions on touch devices: a row of [ActionSlots] on top of the unit panel, plus a "More" sheet.
 *  See docs/ios-port/Turn-flow.md.
 */
class UnitActionBar(private val worldScreen: WorldScreen) : Table() {
    private companion object {
        /** A bit more than 44pt */
        const val slotWidth = 76f
        const val slotHeight = 80f
        const val slotPad = 1f
        const val iconSize = 32f
        const val fontSize = 13
        const val sheetColumns = 3
    }

    init {
        // Don't let taps between the slots reach the map
        touchable = Touchable.enabled
        defaults().size(slotWidth, slotHeight).pad(slotPad)
    }

    fun update(unit: MapUnit?) {
        clearChildren()
        keyShortcuts.clear()
        if (unit == null || !worldScreen.canChangeState) {
            setSize(0f, 0f)
            return
        }

        val actions = UnitActions.getUnitActions(unit).sortedByDescending { it.useFrequency }.toList()
        val slots = ActionSlots.of(actions, unit.cache.hasUniqueToBuildImprovements) {
            UnitActions.getActionDefaultPage(unit, it)
        }
        for (slot in ActionSlots.Slot.entries) {
            val action = slots[slot]
            if (action == null) add(getEmptySlot())
            // The highlight also says "you can do this now", and its dark text is unreadable when disabled
            else if (isNothingToBuild(unit, action)) add(getNothingToBuildButton(action))
            else add(getSlotButton(unit, action, isPrimary = slot == ActionSlots.Slot.Signature && action.action != null))
        }
        add(getMoreButton(unit, slots))

        // Keys keep working for actions that are only in the sheet
        for (action in slots.more + slots.destructive) {
            if (action.action == null) continue
            keyShortcuts.add(action.type.binding) { performUnitAction(worldScreen, unit, action) }
        }
        pack()
    }

    private fun getEmptySlot() = Table().apply {
        background = BaseScreen.skinStrings.getUiBackground("WorldScreen/UnitTable", tintColor = Color.DARK_GRAY)
        color.a = 0.35f
    }

    private fun getButton(icon: Actor, text: String, isPrimary: Boolean): Button {
        val button = Button(BaseScreen.skin)
        if (isPrimary) {
            ThemeStyles.setBackground(button, "MainMenuScreen/MenuButtonPrimary")
            ThemeStyles.removeHover(button)
        }
        val textColor = if (isPrimary) BaseScreen.skinStrings.getNamedColor("text-on-brass", Color.WHITE)
            else Color.WHITE
        // Action portraits are groups that don't follow their cell's size, so scale them
        val naturalSize = icon.width.takeIf { it > 0f } ?: iconSize
        (icon as? Group)?.isTransform = true
        icon.setOrigin(naturalSize / 2, naturalSize / 2)
        icon.setScale(iconSize / naturalSize)
        button.add(icon).size(naturalSize).pad((iconSize - naturalSize).coerceAtLeast(0f) / 2).row()
        val label = text.toLabel(textColor, fontSize, Align.center, hideIcons = true)
        if (isPrimary) label.color = textColor
        label.wrap = true
        button.add(label).width(slotWidth - 8f).padTop(2f)
        return button
    }

    /** There is nothing to build here, or the picker would only list things that can't be built */
    private fun isNothingToBuild(unit: MapUnit, action: UnitAction): Boolean {
        if (action.type != UnitActionType.ConstructImprovement) return false
        if (action.action == null) return unit.hasMovement() // without movement it's just disabled
        val tile = unit.getTile()
        if (tile.hasImprovementInProgress()) return false
        return tile.ruleset.tileImprovements.values.none {
            tile.improvementFunctions.canBuildImprovement(it, unit.cache.state) && unit.canBuildImprovement(it)
        }
    }

    /** Looks unavailable, but answers a tap with the reason */
    private fun getNothingToBuildButton(action: UnitAction): Button {
        val button = getButton(action.getIcon(), shortTitle(action), false)
        button.color.a = 0.45f
        button.onActivation { ToastPopup("Nothing can be built on this tile yet", worldScreen) }
        return button
    }

    private fun getSlotButton(unit: MapUnit, action: UnitAction, isPrimary: Boolean): Button {
        val button = getButton(action.getIcon(), shortTitle(action), isPrimary)
        if (action.action == null) button.disable()
        else button.onActivation(action.uncivSound) { performUnitAction(worldScreen, unit, action) }
        if (action.action != null) keyShortcuts.add(action.type.binding) { performUnitAction(worldScreen, unit, action) }
        return button
    }

    /** Titles are written for wide buttons, the slots need one or two short words */
    private fun shortTitle(action: UnitAction) = when (action.type) {
        UnitActionType.ConstructImprovement -> "Build"
        // "Fortification 40%" breaks within the word
        UnitActionType.Fortify, UnitActionType.FortifyUntilHealed ->
            if (action.title.endsWith("%")) "{Fortify} ${action.title.substringAfterLast(' ')}"
            else if (action.type == UnitActionType.FortifyUntilHealed) "Heal" else action.title
        UnitActionType.SleepUntilHealed -> "Heal"
        UnitActionType.StopMovement, UnitActionType.StopExploration, UnitActionType.StopAutomation -> "Stop"
        UnitActionType.Promote -> "Promote"
        UnitActionType.FoundCity -> "Found city"
        UnitActionType.Skip -> "Skip"
        // Without the "unit is used up" skull, which would need a third line. The sheet and popups keep full titles
        else -> action.title.removeSuffix(" (${Fonts.death})")
    }

    private fun getMoreButton(unit: MapUnit, slots: ActionSlots): Button {
        val button = getButton(ImageGetter.getImage("OtherIcons/ArrowRight"), "More", false)
        if (slots.more.isEmpty() && slots.destructive.isEmpty()) button.disable()
        else button.onActivation { openSheet(unit, slots) }
        return button
    }

    private fun openSheet(unit: MapUnit, slots: ActionSlots) {
        val popup = Popup(worldScreen)

        fun addButtons(actions: List<UnitAction>, isDestructive: Boolean) {
            val table = Table().apply { defaults().pad(4f).fillX().minHeight(72f) }
            for ((index, action) in actions.withIndex()) {
                val button = IconTextButton(action.title, action.getIcon(), fontColor = Color.WHITE)
                if (isDestructive) button.style = Button.ButtonStyle(
                    BaseScreen.skin.get("negative", com.badlogic.gdx.scenes.scene2d.ui.TextButton.TextButtonStyle::class.java))
                if (action is UpgradeUnitAction) {
                    // The menu is useful even when you can't upgrade, so don't disable
                    button.addContextMenu {
                        UnitUpgradeMenu(worldScreen.stage, button, unit, action, enable = action.action != null,
                            callbackAfterAnimation = true) { worldScreen.shouldUpdate = true }
                    }
                    if (action.action != null) button.onActivation(action.uncivSound) {
                        popup.close()
                        performUnitAction(worldScreen, unit, action)
                    }
                } else if (action.action == null) button.disable()
                else button.onActivation(action.uncivSound) {
                    popup.close()
                    performUnitAction(worldScreen, unit, action)
                }
                table.add(button)
                if (index % sheetColumns == sheetColumns - 1) table.row()
            }
            popup.add(table).row()
        }

        popup.add(unit.displayName().tr().toLabel(fontSize = 24)).row()
        addButtons(slots.more, false)
        if (slots.destructive.isNotEmpty()) {
            popup.addSeparator().padTop(8f)
            addButtons(slots.destructive, true)
        }
        popup.addCloseButton()
        popup.open()
    }
}
