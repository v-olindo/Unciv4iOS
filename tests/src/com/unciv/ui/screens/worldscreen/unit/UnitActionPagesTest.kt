package com.unciv.ui.screens.worldscreen.unit

import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.ui.screens.worldscreen.unit.actions.UnitActionsTable
import org.junit.Assert
import org.junit.Test

class UnitActionPagesTest {
    private fun pages(buttonsPerPage: Int, vararg types: UnitActionType) =
        UnitActionsTable.distributeToPages(types.map { UnitAction(it, 0f) }, buttonsPerPage) { it.defaultPage }
            .map { page -> page.map { it.type } }

    @Test
    fun destructiveActionsNeverShareAPageWithRoutineOnes() {
        for (buttonsPerPage in 3..7) {
            val result = pages(buttonsPerPage, UnitActionType.Fortify, UnitActionType.DisbandUnit,
                UnitActionType.Automate, UnitActionType.GiftUnit, UnitActionType.Skip)
            Assert.assertEquals(listOf(UnitActionType.DisbandUnit, UnitActionType.GiftUnit), result.last())
            Assert.assertTrue(result.size > 1)
            for (page in result.dropLast(1))
                Assert.assertTrue(page.none { it == UnitActionType.DisbandUnit || it == UnitActionType.GiftUnit })
        }
    }

    @Test
    fun loneDisbandStillNeedsAStepFirst() {
        Assert.assertEquals(listOf(emptyList(), listOf(UnitActionType.DisbandUnit)),
            pages(6, UnitActionType.DisbandUnit))
    }

    @Test
    fun routineActionsStillFitOnOnePage() {
        Assert.assertEquals(1, pages(6, UnitActionType.Fortify, UnitActionType.Automate, UnitActionType.Skip).size)
    }
}
