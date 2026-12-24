package com.unciv.ui.screens.worldscreen.worldmap.map3d

import org.junit.Assert.assertEquals
import org.junit.Test

class ReplaySpeedTest {
    @Test
    fun `our fights get brisker from the third one on, but not the loss of a city`() {
        assertEquals(1f, Fight3D.speedOfOurs(0, false), 0f)
        assertEquals(1f, Fight3D.speedOfOurs(1, false), 0f)
        assertEquals(1.5f, Fight3D.speedOfOurs(2, false), 0f)
        assertEquals(1.5f, Fight3D.speedOfOurs(9, false), 0f)
        assertEquals(1f, Fight3D.speedOfOurs(9, true), 0f)
    }
}
