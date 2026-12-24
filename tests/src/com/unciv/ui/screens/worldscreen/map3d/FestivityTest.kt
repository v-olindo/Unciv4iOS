package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Festivity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** The clock of the 3D map stops when nobody looks. No rocket may hang in the air then. */
class FestivityTest {
    private val step = 0.05f
    /** Longer than any rocket is in the air, see Fireworks.DURATION */
    private val long = 4f

    @Test
    fun `the clock runs on until the last rocket is out, and then stops`() {
        val festivity = Festivity()
        var time = 0f
        while (time < 10f) {
            festivity.update(time, true)
            time += step
        }
        val stop = time
        festivity.update(time, false)
        var frames = 0
        while (festivity.isEnding(time)) {
            festivity.update(time, false)
            time += step
            assertTrue("It never ends", ++frames < long / step)
        }
        assertTrue(frames > 10)
        // Whatever was started by then is still seen to its end, and nothing new after it
        assertTrue(festivity.hasStarted(stop - 0.1f))
        assertFalse(festivity.hasStarted(stop + 0.1f))
        assertEquals("Confetti has gone too", 0f, festivity.confetti(time), 0.001f)
    }

    @Test
    fun `after a pause none appears in mid-air`() {
        val festivity = Festivity()
        festivity.update(0f, true)
        festivity.update(10f, false)
        festivity.update(12f, true)
        assertFalse("Would have started during the pause", festivity.hasStarted(11.5f))
        assertTrue(festivity.hasStarted(12.1f))
        assertEquals("Confetti comes back little by little", 0f, festivity.confetti(12f), 0.001f)
        assertEquals(1f, festivity.confetti(15f), 0.001f)
    }

    @Test
    fun `there is nothing to end where nothing has begun`() {
        val festivity = Festivity()
        festivity.update(0f, false)
        assertFalse(festivity.isEnding(0f))
        assertFalse(festivity.hasStarted(0f))
        assertEquals(0f, festivity.confetti(0f), 0f)
    }
}
