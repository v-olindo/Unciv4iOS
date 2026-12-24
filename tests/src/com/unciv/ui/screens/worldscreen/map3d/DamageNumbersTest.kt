package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.math.Rectangle
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DamageNumbers
import org.junit.Assert.assertEquals
import org.junit.Test

class DamageNumbersTest {
    /** A column of round buttons at the right edge of a map 600 wide, and a panel bottom left */
    private val buttons = listOf(Rectangle(524f, 500f, 72f, 72f), Rectangle(524f, 572f, 72f, 72f), Rectangle(0f, 0f, 344f, 160f))

    @Test
    fun `a number in the open stays where it is`() {
        assertEquals(300f, DamageNumbers.clearOf(300f, 540f, 600f, buttons), 0.01f)
        assertEquals(560f, DamageNumbers.clearOf(560f, 300f, 600f, buttons), 0.01f)
    }

    @Test
    fun `a number steps from under a button towards the middle`() {
        assertEquals(524f - 31f, DamageNumbers.clearOf(560f, 540f, 600f, buttons), 0.01f)
        // Also one that only rises into it
        assertEquals(524f - 31f, DamageNumbers.clearOf(560f, 460f, 600f, buttons), 0.01f)
        assertEquals(344f + 31f, DamageNumbers.clearOf(100f, 80f, 600f, buttons), 0.01f)
    }
}
