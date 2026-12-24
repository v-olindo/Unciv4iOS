package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Fighters
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Test

class FightersTest {
    private class Plane(val id: Int, val hasModel: Boolean = true)
    private fun find(id: Int, shown: List<Plane>, hasModel: Boolean = true) = Fighters.shownOrNew(shown, { it.id == id }, { it.hasModel }) { Plane(id, hasModel) }

    @Test
    fun everyAircraftOfALargeBaseCanBeSeenToAttack() {
        // Five are based there, two circle over the city
        val shown = listOf(Plane(1), Plane(2))
        for (id in 1..5) assertEquals(id, find(id, shown)!!.id)
        assertSame("No second one of those in the air", shown[1], find(2, shown))
    }

    @Test
    fun aircraftWhoseModelHasNotBeenReadGetsOne() {
        assertEquals(true, find(1, listOf(Plane(1, hasModel = false)))!!.hasModel)
        assertNull("There is none", find(1, listOf(Plane(1, hasModel = false)), hasModel = false))
    }
}
