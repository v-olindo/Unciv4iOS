package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import org.junit.Assert.assertEquals
import org.junit.Test

class PlateAlphaTest {
    private val plate = Rectangle(0f, 0f, 200f, 40f)
    private fun alphaUnder(vararg buttons: Rectangle) = plateAlpha(plate, buttons.toList())

    @Test fun aPlateDimsOnlyWhereAButtonHidesAFairPartOfIt() {
        assertEquals(1f, alphaUnder(Rectangle(195f, 0f, 100f, 100f)), 0f) // a sliver
        assertEquals(1f, alphaUnder(Rectangle(0f, 60f, 100f, 100f)), 0f) // clear of it
        assertEquals(0.35f, alphaUnder(Rectangle(150f, 0f, 100f, 100f)), 0f)
    }
}
