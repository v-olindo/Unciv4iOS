package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.graphics.Color
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TileMarks
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TileMarksTest {
    private val chosen = Color.rgba8888(Color.WHITE)
    /** The strongest that anything else gets */
    private val reachable = Color.rgba8888(1f, 1f, 1f, 0.98f)
    private val target = Color.rgba8888(1f, 0f, 0f, 0.5f)

    @Test fun `the chosen tile has a line on every side, also beside tiles a unit can reach`() {
        for (neighbor in listOf(reachable, target, 0)) assertFalse(TileMarks.isSameArea(chosen, neighbor))
    }

    @Test fun `tiles with the same colour share one outline, and it does not run around the chosen one`() {
        assertTrue(TileMarks.isSameArea(reachable, reachable))
        assertTrue(TileMarks.isSameArea(reachable, chosen))
        assertFalse(TileMarks.isSameArea(reachable, target))
        assertFalse(TileMarks.isSameArea(reachable, 0))
    }
}
