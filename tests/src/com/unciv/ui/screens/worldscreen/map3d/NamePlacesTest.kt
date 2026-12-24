package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.math.Rectangle
import com.unciv.ui.screens.worldscreen.worldmap.map3d.NamePlaces
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Test

class NamePlacesTest {
    private fun choose(last: Int, others: List<Rectangle>) = NamePlaces.choose(last) { place, margin ->
        val bounds = Rectangle()
        NamePlaces.set(bounds, place, 100f, 100f, 80f, 23f)
        val wider = Rectangle(bounds.x - margin, bounds.y - margin, bounds.width + 2 * margin, bounds.height + 2 * margin)
        others.none { it.overlaps(wider) }
    }
    private val above = Rectangle(60f, 110f, 80f, 23f)

    @Test fun `a name goes above its city, or elsewhere if that is taken`() {
        assertEquals(0, choose(0, emptyList()))
        assertEquals(1, choose(0, listOf(above)))
    }

    @Test fun `it only moves if it must`() {
        val place = choose(0, listOf(above))
        assertEquals(place, choose(place, listOf(above)))
        // Barely free again: not worth it
        assertEquals(place, choose(place, listOf(Rectangle(60f, 124f, 80f, 23f))))
        assertEquals(0, choose(place, emptyList()))
    }

    @Test fun `it is left out where there is no room, and comes back only with some to spare`() {
        assertEquals(-1, choose(0, listOf(Rectangle(-200f, -200f, 600f, 600f))))
        val allButAbove = listOf(Rectangle(-200f, 0f, 600f, 99f), Rectangle(-200f, 124f, 600f, 99f), Rectangle(-50f, 60f, 100f, 80f), Rectangle(150f, 60f, 100f, 80f))
        assertEquals(0, choose(0, allButAbove))
        assertEquals(-1, choose(-1, allButAbove))
    }

    @Test fun `the places do not lie on each other`() {
        val places = (0 until NamePlaces.COUNT).map { Rectangle().also { bounds -> NamePlaces.set(bounds, it, 100f, 100f, 80f, 23f) } }
        assertFalse(places[0].overlaps(places[1]))
        assertFalse(places[2].overlaps(places[3]))
    }

    @Test fun `at the edge of the screen a name is whole or not there`() {
        val screen = Rectangle(0f, 0f, 850f, 390f)
        fun at(x: Float, y: Float) = NamePlaces.choose(0) { place, _ ->
            val bounds = Rectangle()
            NamePlaces.set(bounds, place, x, y, 80f, 23f)
            NamePlaces.isWhole(bounds, screen)
        }
        assertEquals(0, at(400f, 200f))
        assertEquals("beside it, towards the middle", 2, at(5f, 200f))
        assertEquals(3, at(845f, 200f))
        assertEquals("below it", 1, at(400f, 380f))
        assertEquals(-1, at(-60f, 200f))
    }
}
