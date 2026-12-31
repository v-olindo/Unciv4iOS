package com.unciv.ui.screens.worldscreen.unit.actions

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.UpgradeUnitAction
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.wrapByWords
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.images.IconTextButton
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.Portrait
import com.unciv.ui.images.StatArt
import com.unciv.ui.popups.AnimatedMenuPopup.Companion.addContextMenu
import com.unciv.ui.popups.Popup
import com.unciv.ui.popups.UnitUpgradeMenu
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.UnavailableReason
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.dimWithReason

/**
 *  The unit actions on touch devices: a row of [ActionSlots] on top of the unit panel, plus a "More" sheet.
 *  See docs/ios-port/Turn-flow.md.
 */
class UnitActionBar(private val worldScreen: WorldScreen) : Table() {
    companion object {
        /** What the bar takes above the unit panel */
        const val rowHeight = 82f
        /** A bit more than 44pt, and wider at the large font sizes so that long words stay readable */
        private val slotWidth get() = 76f * UncivGame.Current.settings.fontSizeMultiplier.coerceIn(1f, 1.35f)
        private const val slotHeight = 80f
        private const val slotPad = 1f
        private const val iconSize = 28f
        /** The modelled ones have no disc around them. They reach a little out of their place, which nothing else is near. */
        private const val paintedIconSize = 34f
        private const val fontSize = 13
        private val labelWidth get() = slotWidth - 12f
        /** Two lines */
        private const val labelHeight = 34f
        private const val sheetColumns = 3
    }

    init {
        // An empty slot is nothing to see, so the map there stays tappable
        touchable = Touchable.childrenOnly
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
            else add(getSlotButton(unit, action, isSignature = slot == ActionSlots.Slot.Signature))
        }
        add(getMoreButton(unit, slots))

        // Keys keep working for actions that are only in the sheet
        for (action in slots.more + slots.destructive) {
            if (action.action == null) continue
            keyShortcuts.add(action.type.binding) { performUnitAction(worldScreen, unit, action) }
        }
        pack()
    }

    /** Holds the place, so the other buttons don't move from one unit to the next */
    private fun getEmptySlot() = Table()

    /** Solid like its neighbours, so it doesn't melt into the map: only what is on it is faded */
    private fun dim(button: Button, reason: String) {
        button.dimWithReason(reason, alpha = 1f)
        for (child in button.children) child.color.a = 0.4f
    }

    private fun getButton(icon: Actor, text: String, isPrimary: Boolean): Button {
        val button = Button(BaseScreen.skin)
        // Icon and label clear of the frame
        button.pad(8f, 4f, 5f, 4f)
        if (isPrimary) {
            ThemeStyles.setBackground(button, "MainMenuScreen/MenuButtonPrimary")
            ThemeStyles.removeHover(button)
        }
        val textColor = if (isPrimary) BaseScreen.skinStrings.getNamedColor("text-on-brass", Color.WHITE)
            else Color.WHITE
        // Action portraits are groups that don't follow a new size, so scale them. The cell holds a box of the size
        // they are drawn at: with their own size in it they would push each other against the frame.
        val naturalSize = icon.width.takeIf { it > 0f } ?: iconSize
        (icon as? Group)?.isTransform = true
        icon.setSize(naturalSize, naturalSize)
        icon.setOrigin(naturalSize / 2, naturalSize / 2)
        val isPainted = StatArt.isPainted(((icon as? Portrait)?.image ?: icon as? Image)?.drawable)
        icon.setScale((if (isPainted) paintedIconSize else iconSize) / naturalSize)
        icon.setPosition((iconSize - naturalSize) / 2, (iconSize - naturalSize) / 2)
        val box = Group()
        box.addActor(icon)
        button.add(box).size(iconSize).row()
        val label = text.toLabel(textColor, fontSize, Align.center, hideIcons = true)
        if (isPrimary) label.color = textColor
        // "Manufactory" gets smaller rather than broken in two, and so do long words at a large font size
        label.wrapByWords(labelWidth, smallestSize = 8)
        // A title of more than two lines, from a mod or a long translation, has to stay inside the button
        label.width = labelWidth
        label.validate()
        repeat(4) {
            if (label.prefHeight <= labelHeight) return@repeat
            label.setFontScale(label.fontScaleX * 0.9f)
            label.invalidate()
        }
        if (label.prefHeight > labelHeight) label.setEllipsis(true)
        button.add(label).width(labelWidth).maxHeight(labelHeight).padTop(2f)
        return button
    }

    private fun getSlotButton(unit: MapUnit, action: UnitAction, isSignature: Boolean): Button {
        val reason = UnavailableReason.forAction(unit, action)
        // The highlight says "you can do this now", and its dark text is unreadable when dimmed
        val button = getButton(action.getIcon(), shortTitle(action), isSignature && reason == null)
        if (reason != null) dim(button, reason)
        else button.onActivation(action.uncivSound) { performUnitAction(worldScreen, unit, action) }
        if (reason == null) keyShortcuts.add(action.type.binding) { performUnitAction(worldScreen, unit, action) }
        return button
    }

    /** Titles are written for wide buttons, the slots need one or two short words */
    private fun shortTitle(action: UnitAction) = when (action.type) {
        UnitActionType.ConstructImprovement -> "Build"
        // "Create [Manufactory]" would be cut off; the icon says what
        UnitActionType.CreateImprovement -> "Create"
        // "Fortification 40%" breaks within the word
        UnitActionType.Fortify, UnitActionType.FortifyUntilHealed ->
            if (action.title.endsWith("%")) "{Fortify} ${action.title.substringAfterLast(' ')}"
            else if (action.type == UnitActionType.FortifyUntilHealed) "Heal" else action.title
        UnitActionType.SleepUntilHealed -> "Heal"
        UnitActionType.StopMovement, UnitActionType.StopExploration, UnitActionType.StopAutomation -> "Stop"
        UnitActionType.Promote -> "Promote"
        UnitActionType.FoundCity -> "Found city"
        UnitActionType.Skip -> "Skip"
        // "Empire enters a 6-turn Golden Age" is a sentence, not a title
        UnitActionType.TriggerUnique ->
            if (action.associatedUnique?.type == UniqueType.OneTimeEnterGoldenAgeTurns) "Golden Age"
            else action.title.removeSuffix(" (${Fonts.death})")
        // Without the "unit is used up" skull, which would need a third line. The sheet and popups keep full titles
        else -> action.title.removeSuffix(" (${Fonts.death})")
    }

    private fun getMoreButton(unit: MapUnit, slots: ActionSlots): Button {
        val button = getButton(StatArt.painted("UnitActionIcons/ShowMore") ?: ImageGetter.getImage("OtherIcons/ArrowRight"), "More", false)
        if (slots.more.isEmpty() && slots.destructive.isEmpty()) dim(button, "No other actions")
        else button.onActivation { openSheet(unit, slots) }
        return button
    }

    private fun openSheet(unit: MapUnit, slots: ActionSlots) {
        val popup = Popup(worldScreen)

        fun addButtons(actions: List<UnitAction>, isDestructive: Boolean) {
            val table = Table().apply { defaults().pad(4f).fillX().minHeight(72f) }
            // Upright there is room for one: a second would be cut at the edge
            val columns = if (worldScreen.stage.height > worldScreen.stage.width) 1 else sheetColumns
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
                    else button.dimWithReason(UnavailableReason.forAction(unit, action)!!)
                } else if (action.action == null) button.dimWithReason(UnavailableReason.forAction(unit, action)!!)
                else button.onActivation(action.uncivSound) {
                    popup.close()
                    performUnitAction(worldScreen, unit, action)
                }
                table.add(button)
                if (index % columns == columns - 1) table.row()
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
