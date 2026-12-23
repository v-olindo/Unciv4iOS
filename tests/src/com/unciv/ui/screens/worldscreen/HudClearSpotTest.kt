package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import com.unciv.ui.screens.worldscreen.worldmap.HudClearTable
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class HudClearSpotTest {
    private val free = Rectangle(0f, 0f, 600f, 1200f)

    @Test fun staysWhereNothingCoversIt() {
        val wanted = Rectangle(300f, 500f, 60f, 60f)
        assertEquals(wanted, HudClearTable.clearSpot(wanted, free, listOf(Rectangle(0f, 1100f, 600f, 100f))))
    }

    /** The two chips below the top bar of a portrait phone, which once sent the move button back and forth */
    @Test fun leavesTwoPanelsSideBySide() {
        val panels = listOf(Rectangle(0f, 1066f, 600f, 134f), Rectangle(10f, 975f, 102f, 76f), Rectangle(116f, 975f, 96f, 76f))
        val spot = HudClearTable.clearSpot(Rectangle(67f, 975f, 60f, 60f), free, panels)
        assertTrue(panels.none { it.overlaps(spot) })
        assertTrue(free.contains(spot))
        assertTrue("moved further than needed: $spot", spot.y > 900f)
    }
}
