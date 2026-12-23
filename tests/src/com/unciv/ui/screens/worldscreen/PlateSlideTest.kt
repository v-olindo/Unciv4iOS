package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class PlateSlideTest {
    private val plate = Rectangle(100f, 100f, 200f, 40f)

    @Test fun aSliverDoesNotMoveAPlate() {
        assertTrue(plateShift(plate, listOf(Rectangle(295f, 100f, 100f, 100f)), 160f)!!.isZero)
    }

    @Test fun aCoveredPlateSlidesClearTheShortestWay() {
        val button = Rectangle(60f, 90f, 100f, 100f)
        val shift = plateShift(plate, listOf(button), 160f)!!
        val moved = Rectangle(plate.x + shift.x, plate.y + shift.y, plate.width, plate.height)
        assertFalse(moved.overlaps(button))
        assertEquals(51f, shift.len(), 2f) // below the button is nearer than beside it
    }

    @Test fun withNothingFreeNearbyItStays() {
        assertNull(plateShift(plate, listOf(Rectangle(-500f, -500f, 1500f, 1500f)), 160f))
    }
}
