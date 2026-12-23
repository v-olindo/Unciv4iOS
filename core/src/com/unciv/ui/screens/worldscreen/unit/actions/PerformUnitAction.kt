package com.unciv.ui.screens.worldscreen.unit.actions

import com.unciv.UncivGame
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.screens.worldscreen.WorldScreen

/** Orders for where a unit is or goes, which automation would override at the end of the turn */
private val standingOrders = setOf(UnitActionType.Fortify, UnitActionType.FortifyUntilHealed, UnitActionType.Guard,
    UnitActionType.Sleep, UnitActionType.SleepUntilHealed, UnitActionType.Explore, UnitActionType.ConnectRoad)

/** Runs an enabled [UnitAction] the player picked, then updates the selection */
internal fun performUnitAction(worldScreen: WorldScreen, unit: MapUnit, unitAction: UnitAction) {
    fun perform() {
        worldScreen.collapseLensBar()
        if (unitAction.type in standingOrders) unit.automated = false
        unitAction.action!!.invoke()
        worldScreen.shouldUpdate = true
        // We keep the unit action/selection overlay from the previous unit open even when already selecting another unit
        // so you need less clicks/touches to do things, but once we do an action with the new unit, we want to close this
        // overlay, since the user definitely wants to interact with the new unit.
        worldScreen.mapHolder.clearMovementOffer()
        if (!UncivGame.Current.settings.autoUnitCycle) return
        if (unit.isDestroyed ||
            unitAction.type.isSkippingToNextUnit && (!unit.isMoving() || !unit.hasMovement()))
            worldScreen.cycleUnitWhenSeen()
        else worldScreen.bottomUnitTable.shouldUpdate = true
    }

    // Disband asks for confirmation itself, gifting a unit away needs one too
    if (unitAction.type == UnitActionType.GiftUnit)
        ConfirmPopup(worldScreen, "Do you really want to gift this unit away?", "Gift unit") { perform() }.open()
    else perform()
}
