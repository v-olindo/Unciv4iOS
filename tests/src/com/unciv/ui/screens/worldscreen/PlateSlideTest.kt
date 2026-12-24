package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.assertEquals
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

    @Test fun aPlateCutByTheScreenEdgeMovesBackInWhole() {
        val screen = Rectangle(130f, 0f, 600f, 600f)
        val shift = plateShift(plate, emptyList(), 160f, screen = screen)!!
        assertTrue(plate.x + shift.x >= screen.x)
        assertTrue(plate.x + shift.x + plate.width <= screen.x + screen.width)
    }

    @Test fun aPlateThatCannotBeWholeOnTheScreenHasNoPlace() {
        assertNull(plateShift(plate, emptyList(), 160f, screen = Rectangle(0f, 0f, 150f, 600f)))
    }

    @Test fun aRefreshedPlateStaysWhereItHasSlid() {
        val slid = Vector2(70f, -30f)
        val button = Actor().apply { setSize(60f, 20f) }
        centerAside(button, 100f, Vector2())
        button.moveBy(slid.x, slid.y)
        val place = button.x to button.y
        // However often: it must not drift either
        repeat(3) { centerAside(button, 100f, slid) }
        assertEquals(place, button.x to button.y)
        // The city has grown, and so has its plate
        button.width = 80f
        centerAside(button, 100f, slid)
        assertEquals(50f + slid.x, button.x + button.width / 2, 0.01f)
    }
}
