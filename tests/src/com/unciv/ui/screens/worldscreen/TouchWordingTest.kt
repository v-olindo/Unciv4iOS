package com.unciv.ui.screens.worldscreen

import org.junit.Assert
import org.junit.Test

class TouchWordingTest {
    @Test
    fun clickBecomesTap() {
        Assert.assertEquals("Tap on a unit → tap on a destination",
            TouchWording.toTapText("Click on a unit → click on a destination"))
        Assert.assertEquals("Pick a construction!", TouchWording.toTapText("Pick a construction!"))
    }
}
