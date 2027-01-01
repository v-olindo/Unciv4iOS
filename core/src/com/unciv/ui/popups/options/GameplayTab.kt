package com.unciv.ui.popups.options

import com.unciv.GUI

internal class GameplayTab(
    optionsPopup: OptionsPopup
) : OptionsPopupTab(optionsPopup) {
    override fun lateInitialize() {
        addCheckbox("Check for idle units", settings::checkForDueUnits, updateWorld = true)
        addCheckbox("'Next unit' button cycles idle units", settings::checkForDueUnitsCycles, updateWorld = true)
        addCheckbox("Show Small Skip/Cycle Unit Button", settings::smallUnitButton, updateWorld = true)
        addCheckbox("Auto Unit Cycle", settings::autoUnitCycle, updateWorld = true)
        addCheckbox("Cycle idle units by distance", settings::alternateUnitCycleOrder, updateWorld = true)
        addCheckbox("Move units with a single tap", settings::singleTapMove)
        addCheckbox("Confirm before moving busy units", settings::confirmBusyUnitMoves)
        addCheckbox("Choose improvements on the map", settings::improvementSheet)
        // On touch devices a long tap inspects the tile, so this is only about the right mouse button
        if (!GUI.isTouchPlatform)
            addCheckbox("Move units with a right click", settings::longTapMove)
        addCheckbox("Order trade offers by amount", settings::orderTradeOffersByAmount)
        addCheckbox("Ask for confirmation when pressing next turn", settings::confirmNextTurn)

        addSlider("Notifications log max turns", settings.notificationsLogMaxTurns, 3, 15, 1) { value, _ ->
            settings.notificationsLogMaxTurns = value.toInt()
        }

        super.lateInitialize()
    }
}
