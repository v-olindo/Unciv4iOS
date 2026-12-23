package com.unciv.ui.screens.worldscreen.unit

import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.models.UnitActionType.*
import com.unciv.ui.screens.worldscreen.unit.actions.ActionSlots
import com.unciv.ui.screens.worldscreen.unit.actions.ActionSlots.Slot
import org.junit.Assert
import org.junit.Test

class ActionSlotsTest {
    private fun action(type: UnitActionType, enabled: Boolean = true) =
        UnitAction(type, 0f, action = if (enabled) ({}) else null)

    private fun slots(vararg actions: UnitAction, isBuilder: Boolean = false) =
        ActionSlots.of(actions.toList(), isBuilder) { it.defaultPage }

    private fun ActionSlots.types() = slots.map { it?.type }

    @Test
    fun sameKindOfActionAlwaysInTheSameSlot() {
        val settler = slots(action(FoundCity), action(Explore), action(Sleep), action(Skip))
        val warrior = slots(action(Skip), action(Fortify), action(Automate), action(Explore))
        Assert.assertEquals(listOf(FoundCity, Explore, Sleep, Skip), settler.types())
        // Fortifying and sleeping share a place, so the only gap is at the far end
        Assert.assertEquals(listOf(null, Explore, Fortify, Skip), warrior.types())
    }

    @Test
    fun buildersAutomateRatherThanExplore() {
        val worker = slots(action(Explore), action(Automate), action(ConstructImprovement), isBuilder = true)
        Assert.assertEquals(Automate, worker[Slot.Orders]!!.type)
        Assert.assertEquals(ConstructImprovement, worker[Slot.Signature]!!.type)
        Assert.assertEquals(listOf(Explore), worker.more.map { it.type })
    }

    @Test
    fun runningOrdersOfferStop() {
        val scout = slots(action(Explore), action(StopExploration))
        Assert.assertEquals(StopExploration, scout[Slot.Orders]!!.type)
    }

    @Test
    fun anUnavailableSignatureActionKeepsItsSlot() {
        val settler = slots(action(FoundCity, enabled = false), action(Skip))
        Assert.assertEquals(FoundCity, settler[Slot.Signature]!!.type)
        // but one that can be used now wins over one that can't
        val promotable = slots(action(Promote, enabled = false), action(ConstructImprovement))
        Assert.assertEquals(ConstructImprovement, promotable[Slot.Signature]!!.type)
    }

    @Test
    fun irreversibleActionsAreNeverInASlotOrBesideOthers() {
        val result = slots(action(DisbandUnit), action(GiftUnit), action(Skip), action(SwapUnits))
        Assert.assertEquals(listOf(DisbandUnit, GiftUnit), result.destructive.map { it.type })
        Assert.assertEquals(listOf(SwapUnits), result.more.map { it.type })
        Assert.assertTrue(result.types().none { it == DisbandUnit || it == GiftUnit })
    }
}
