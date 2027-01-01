package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.mapunit.BusyWork
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.mapunit.PendingBusyMove
import com.unciv.logic.map.tile.Tile
import com.unciv.models.UncivSound
import com.unciv.models.translations.tr
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.clearUndoCheckpoints
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.worker.UndoNotice
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.ThemeStyles
import com.unciv.view.MapUnitView
import com.unciv.view.TileView

/** Whether a move of any of these has to be asked about first */
internal fun needsBusyMoveConfirmation(units: Collection<MapUnitView>) =
    UncivGame.Current.settings.confirmBusyUnitMoves && units.any { BusyWork.of(it.getUnit()) != null }

/** What moving would cost, in a few words */
internal fun BusyWork.costOfMoving(): String = when (kind) {
    BusyWork.Kind.Working -> {
        val pauses = "[$improvement] pauses".tr(hideIcons = true, hideStats = true)
        if (turnsLeft <= 0) pauses
        else "$pauses · ${turnsLeft.tr()} ${(if (turnsLeft == 1) "turn left" else "turns left").tr()}"
    }
    BusyWork.Kind.SetUp -> "No longer set up".tr()
    BusyWork.Kind.Healing -> "Stops healing".tr()
    BusyWork.Kind.Fortified -> "Ends fortification".tr()
    BusyWork.Kind.Sleeping -> "Wakes up".tr()
    BusyWork.Kind.Automated -> "Stops automation".tr()
    BusyWork.Kind.Exploring -> "Stops exploring".tr()
}

/** In place of the round "move here" button where moving would end something: says what, and waits for a tap */
internal class ConfirmBusyMoveOverlayButtonData(
    private val unitToTurns: Map<MapUnitView, Int>,
    private val tileView: TileView,
    private val pending: () -> PendingBusyMove?
) : OverlayButtonData {
    private companion object { const val MAX_TEXT_WIDTH = 460f }

    override fun createButton(worldMapHolder: WorldMapHolder): Actor {
        val style = PanelStyle(false)
        val units = unitToTurns.keys.filter { it.hasMovement() }
        val busy = unitToTurns.keys.firstNotNullOfOrNull { BusyWork.of(it.getUnit()) }
        val turns = unitToTurns.values.maxOrNull() ?: 1

        val button = Table()
        button.background = style.panel()
        button.touchable = Touchable.enabled
        button.pad(6f, 18f, 8f, 18f)
        val title = "Move here".tr() + if (turns > 1) " · ${turns.tr()} ${"turns".tr()}" else ""
        button.add(style.text(title, style.body, ThemeStyles.headingColor, hideIcons = true)).row()
        if (busy != null) {
            val cost = style.text(busy.costOfMoving(), style.small, style.bad, hideIcons = true)
            // Long names of mods take a second line rather than a bubble wider than the screen
            val width = minOf(cost.prefWidth + 1f, MAX_TEXT_WIDTH)
            cost.wrap = true
            cost.setAlignment(Align.center)
            button.add(cost).width(width).row()
        }
        button.pack()
        button.setSize(button.width, maxOf(button.height, style.touch))
        if (units.isEmpty()) button.color.a = 0.6f
        else {
            button.onActivation(UncivSound.Silent) {
                if (pending()?.isTooSoon(System.currentTimeMillis()) == true) return@onActivation
                worldMapHolder.moveUnitToTargetTile(units, tileView)
            }
            button.keyShortcuts.add(KeyCharAndCode.TAB)
        }
        return button
    }
}

/**
 *  Remembered before a move that interrupts something, to say afterwards what happened and offer to take it back.
 *  Taking back is only offered if the move showed nothing that was not known before.
 */
internal class InterruptedMove private constructor(
    private val busy: BusyWork,
    private val unit: MapUnit,
    private val exploredBefore: Int,
    private val seenBefore: Set<Int>,
    private val ruins: Boolean
) {
    companion object {
        /** `null` where there is nothing to say */
        fun before(unit: MapUnit, path: List<Tile>): InterruptedMove? {
            if (!UncivGame.Current.settings.confirmBusyUnitMoves) return null
            val busy = BusyWork.of(unit) ?: return null
            return InterruptedMove(busy, unit, explored(unit.civ), strangers(unit.civ),
                path.any { it.tileImprovement?.isAncientRuinsEquivalent() == true })
        }

        private fun explored(civ: Civilization) = civ.gameInfo.tileMap.values.count { it.isExplored(civ) }
        private fun strangers(civ: Civilization) =
            civ.viewableTiles.flatMap { tile -> tile.getUnits().filter { it.civ != civ }.map { it.id }.toList() }.toSet()
    }

    fun tell(worldScreen: WorldScreen) {
        val civ = unit.civ
        val revealed = ruins || explored(civ) > exploredBefore || !seenBefore.containsAll(strangers(civ))
        val what = if (busy.kind == BusyWork.Kind.Working) busy.costOfMoving() else when (busy.kind) {
            BusyWork.Kind.SetUp -> "No longer set up".tr()
            BusyWork.Kind.Healing -> "Stopped healing".tr()
            BusyWork.Kind.Fortified -> "Fortification ended".tr()
            BusyWork.Kind.Sleeping -> "Woke up".tr()
            BusyWork.Kind.Automated -> "Automation stopped".tr()
            else -> "Stopped exploring".tr()
        }
        if (revealed) worldScreen.clearUndoCheckpoints()
        val message = if (revealed) "$what\n${"No undo: the move uncovered something new".tr()}" else what
        UndoNotice.show(worldScreen, message, !revealed)
    }
}
