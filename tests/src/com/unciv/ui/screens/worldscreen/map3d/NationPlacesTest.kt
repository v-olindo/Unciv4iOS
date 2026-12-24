package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.math.Rectangle
import com.unciv.ui.screens.worldscreen.worldmap.map3d.NationPlaces
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NationPlacesTest {
    private val screen = Rectangle(0f, 0f, 850f, 390f)
    private val taken = Rectangle()
    private fun choose(last: Int, x: Float, y: Float, vararg blockers: Rectangle) = NationPlaces.choose(last, x, y, 200f, 40f, blockers.toList(), blockers.size, screen, taken)

    @Test fun `with nothing in the way it is in the middle, in full size`() {
        assertEquals(0, choose(-1, 400f, 200f))
        assertEquals(1f, NationPlaces.scaleAt(0), 0f)
    }

    @Test fun `it is never behind anything, nor cut off`() {
        // Cities and badges all over the place, the same every time
        val random = java.util.Random(4)
        var shown = 0
        for (round in 0 until 300) {
            val blockers = Array(1 + round % 25) { Rectangle(random.nextFloat() * 800, random.nextFloat() * 370, 30f + random.nextFloat() * 60, 24f) }
            if (choose(-1, random.nextFloat() * 850, random.nextFloat() * 390, *blockers) < 0) continue
            shown++
            assertFalse(blockers.any { it.overlaps(taken) })
            assertTrue("$taken", taken.x >= 0f && taken.y >= 0f && taken.x + taken.width <= 850f && taken.y + taken.height <= 390f)
        }
        assertTrue("$shown", shown > 100)
    }

    @Test fun `it moves aside before it gets smaller, and is left out where there is no room`() {
        assertEquals(1f, NationPlaces.scaleAt(choose(0, 400f, 200f, Rectangle(380f, 190f, 40f, 20f))), 0f)
        assertEquals(-1, choose(0, 400f, 200f, Rectangle(0f, 0f, 850f, 390f)))
    }

    @Test fun `it stays where it is as long as it can`() {
        val city = Rectangle(380f, 190f, 40f, 20f)
        val place = choose(0, 400f, 200f, city)
        assertEquals(place, choose(place, 400f, 200f, city))
        assertEquals("all is clear again", 0, choose(place, 400f, 200f))
    }
}
