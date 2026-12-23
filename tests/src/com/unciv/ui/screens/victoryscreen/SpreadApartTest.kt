package com.unciv.ui.screens.victoryscreen

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SpreadApartTest {
    @Test fun namesAtTheSameSpotMoveApartAndStayInTheChart() {
        val result = spreadApart(listOf(10f, 10f, 10f, 99f, 100f), 18f, 0f, 100f)
        for (i in 1 until result.size) assertTrue(result[i] - result[i - 1] >= 18f - 0.01f)
        assertTrue(result.first() >= 0f && result.last() <= 100f)
    }

    @Test fun withoutRoomTheGapShrinks() {
        val result = spreadApart(List(20) { 50f }, 18f, 0f, 190f)
        assertEquals(10f, result[1] - result[0], 0.01f)
        assertEquals(190f, result.last(), 0.01f)
    }

    @Test fun whatHasRoomStaysWhereItIs() {
        assertEquals(listOf(10f, 60f), spreadApart(listOf(10f, 60f), 18f, 0f, 100f))
    }
}
