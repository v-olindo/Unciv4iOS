package com.unciv.ui.screens.worldscreen.unit

import org.junit.Assert
import org.junit.Test

class StackSelectionTest {
    @Test
    fun repeatedTapsCycleThroughTheStack() {
        val stack = listOf("city", "warrior", "settler")
        var selected: String? = null
        val taps = List(4) { StackSelection.next(stack, selected).also { selected = it } }
        Assert.assertEquals(listOf("city", "warrior", "settler", "city"), taps)
    }

    @Test
    fun selectionElsewhereStartsAtTheTop() {
        Assert.assertEquals("warrior", StackSelection.next(listOf("warrior", "settler"), "scout"))
    }

    @Test
    fun tappingALoneUnitAgainDeselects() {
        Assert.assertNull(StackSelection.next(listOf("warrior"), "warrior"))
    }
}
