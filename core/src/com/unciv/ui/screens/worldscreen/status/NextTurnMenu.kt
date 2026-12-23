package com.unciv.ui.screens.worldscreen.status

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.GUI
import com.unciv.models.UnitActionType
import com.unciv.ui.screens.worldscreen.unit.actions.UnitActions
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.popups.AnimatedMenuPopup
import com.unciv.ui.screens.worldscreen.WorldScreen

class NextTurnMenu(
    stage: Stage,
    private val nextTurnButton: NextTurnButton,
    private val worldScreen: WorldScreen
) : AnimatedMenuPopup(stage, nextTurnButton) {

    companion object {
        private const val gap = 8f

        /** A center for a menu of [width] x [height] that keeps all of it off [button]: above it, or else to its left.
         *  A second tap on the button must not land on a choice, those change the unit or end the turn. */
        fun centerClearOf(button: Rectangle, stageHeight: Float, width: Float, height: Float): Vector2 {
            val above = button.y + button.height + gap
            return if (above + height <= stageHeight) Vector2(button.x + button.width / 2, above + height / 2)
            else Vector2(button.x - gap - width / 2, button.y + height / 2)
        }
    }

    override fun placeCenter(position: Vector2, width: Float, height: Float): Vector2 {
        if (!GUI.isTouchPlatform) return position
        val corner = nextTurnButton.localToStageCoordinates(Vector2())
        val button = Rectangle(corner.x, corner.y, nextTurnButton.width, nextTurnButton.height)
        return centerClearOf(button, nextTurnButton.stage.height, width, height)
    }

    init {
        // We need to activate the end turn button again after the menu closes
        afterCloseCallback = { worldScreen.shouldUpdate = true }
    }

    override fun createContentTable(): Table {
        val table = super.createContentTable()!!
        val endTurnText = if (GUI.isTouchPlatform) "End turn anyway" else "Next Turn"
        table.add(getButton(endTurnText, KeyboardBinding.NextTurnMenuNextTurn) {
            worldScreen.nextTurn()
        }).row()
        if (GUI.isTouchPlatform && worldScreen.canChangeState) addUnitEntries(table)
        if (NextTurnAction.MoveAutomatedUnits.isChoice(worldScreen))
            table.add(getButton("Move automated units", KeyboardBinding.NextTurnMenuMoveAutomatedUnits) {
                NextTurnAction.MoveAutomatedUnits.action(worldScreen)
            }).row()
        return table
    }

    /** Ways out for the selected unit, so that nobody gets stuck with one that needs orders */
    private fun addUnitEntries(table: Table) {
        val unit = worldScreen.bottomUnitTable.selectedUnit?.getUnit() ?: return
        table.add(getButton("Skip this unit", KeyboardBinding.None) {
            worldScreen.switchToNextUnit(resetDue = true)
        }).row()
        val stayPut = listOf(UnitActionType.Fortify, UnitActionType.FortifyUntilHealed, UnitActionType.Sleep,
            UnitActionType.SleepUntilHealed).firstOrNull { type ->
                UnitActions.getUnitActions(unit, type).any { it.action != null }
            }
        if (stayPut != null) {
            val text = if (stayPut.name.startsWith("Fortify")) "Fortify" else "Sleep"
            table.add(getButton(text, KeyboardBinding.None) {
                unit.automated = false
                UnitActions.invokeUnitAction(unit, stayPut)
                worldScreen.switchToNextUnit(resetDue = false)
            }).row()
        }
        if (worldScreen.selectedGameView.civView.dueUnitsCount() > 1)
            table.add(getButton("Next unit (decide later)", KeyboardBinding.None) {
                worldScreen.switchToNextUnit(resetDue = false)
            }).row()
    }
}
