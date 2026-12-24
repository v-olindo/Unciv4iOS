package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PlateSlideTest {
    private val plate = Rectangle(100f, 100f, 200f, 40f)

    @Test fun aButtonWellClearOfItLeavesAPlateAlone() {
        assertTrue(plateShift(plate, listOf(Rectangle(320f, 100f, 100f, 100f)), 160f)!!.isZero)
    }

    @Test fun evenATouchMovesItAndItEndsUpClearWithItsBadges() {
        for (button in listOf(Rectangle(295f, 100f, 100f, 100f), Rectangle(60f, 90f, 100f, 100f), Rectangle(100f, 0f, 200f, 105f))) {
            val shift = plateShift(plate, listOf(button), 160f)!!
            assertFalse(shift.isZero)
            val moved = Rectangle(plate.x + shift.x - 6f, plate.y + shift.y - 14f, plate.width + 12f, plate.height + 28f)
            assertFalse("$button", moved.overlaps(button))
        }
    }

    @Test fun itNeverSlidesUnderTheTopBar() {
        val button = Rectangle(60f, 90f, 100f, 100f)
        val bar = Rectangle(-500f, 150f, 1500f, 100f)
        val shift = plateShift(plate, listOf(button), 160f, listOf(bar))!!
        assertTrue(plate.y + shift.y + plate.height + 14f <= bar.y)
    }

    @Test fun withNothingFreeNearbyItStays() {
        assertNull(plateShift(plate, listOf(Rectangle(-500f, -500f, 1500f, 1500f)), 160f))
    }

    private val screen = Rectangle(0f, 0f, 850f, 390f)
    private val still = Vector2()

    private fun settled(plate: Rectangle, current: Vector2, buttons: List<Rectangle>, notInto: List<Rectangle> = emptyList()) =
        Rectangle(plate).also { val shift = settledShift(plate, current, buttons, 160f, notInto, screen); it.x += shift.x; it.y += shift.y }

    @Test fun itNeverLeavesTheScreen() {
        val bar = Rectangle(0f, 350f, 850f, 40f)
        val button = Rectangle(190f, 250f, 60f, 98f)
        val place = settled(Rectangle(120f, 330f, 130f, 20f), still, listOf(button, bar), listOf(bar))
        assertTrue("$place", screen.contains(place) && !place.overlaps(bar) && !place.overlaps(button))
    }

    @Test fun aNewButtonElsewhereDoesNotMakeItJump() {
        val button = Rectangle(60f, 90f, 100f, 100f)
        val first = settledShift(plate, still, listOf(button), 160f, emptyList(), screen)
        assertFalse(first.isZero)
        assertEquals(first, settledShift(plate, first, listOf(button, Rectangle(600f, 300f, 200f, 80f)), 160f, emptyList(), screen))
    }

    @Test fun withoutRoomNearbyItGoesFartherButNotUnderAButton() {
        val buttons = listOf(Rectangle(0f, 0f, 480f, 390f))
        val place = settled(plate, still, buttons)
        assertTrue("$place", screen.contains(place) && buttons.none { it.overlaps(place) })
    }

    @Test fun itReturnsOnceNothingIsInTheWay() {
        assertTrue(settledShift(plate, Vector2(80f, 0f), emptyList(), 160f, emptyList(), screen).isZero)
    }
}
