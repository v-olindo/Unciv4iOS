package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ClearOfHud
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ClearOfHudTest {
    private val screen = Rectangle(0f, 0f, 390f, 850f)
    /** Round buttons down the right edge, close to each other, and the minimap below */
    private val buttons = List(6) { Rectangle(342f, 400f + it * 46f, 40f, 40f) } + Rectangle(300f, 300f, 90f, 70f)

    @Test
    fun numbersUnderTheRoundButtonsGoBesideThem() {
        for (y in 260..700 step 7) for (x in 300..330 step 5) {
            val number = Rectangle(x.toFloat(), y.toFloat(), 60f, 40f)
            val way = ClearOfHud.nudge(number, buttons, screen)
            number.setPosition(number.x + way.x, number.y + way.y)
            assertTrue("$x, $y: under a button", buttons.none { it.overlaps(number) })
            assertTrue("$x, $y: off the screen", number.x >= 0f && number.y >= 0f && number.x + number.width <= screen.width && number.y + number.height <= screen.height)
            assertTrue("$x, $y: too far, $way", way.len() < 100f)
        }
    }

    @Test
    fun othersStayWhereTheyAre() {
        assertEquals(Vector2(), ClearOfHud.nudge(Rectangle(100f, 500f, 60f, 40f), buttons, screen))
        val whole = listOf(Rectangle(screen))
        assertEquals("No room anywhere", Vector2(), ClearOfHud.nudge(Rectangle(100f, 500f, 60f, 40f), whole, screen))
    }

    @Test
    fun theShortestWayIsTaken() {
        val panel = listOf(Rectangle(0f, 0f, 200f, 200f))
        assertEquals("Up", 0f, ClearOfHud.nudge(Rectangle(50f, 190f, 60f, 40f), panel, screen).x, 0f)
        assertEquals("Aside", 0f, ClearOfHud.nudge(Rectangle(190f, 50f, 60f, 40f), panel, screen).y, 0f)
    }
}
