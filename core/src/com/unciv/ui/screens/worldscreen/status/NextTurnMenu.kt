package com.unciv.ui.screens.worldscreen.status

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
    nextTurnButton: NextTurnButton,
    private val worldScreen: WorldScreen
) : AnimatedMenuPopup(stage, nextTurnButton) {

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
