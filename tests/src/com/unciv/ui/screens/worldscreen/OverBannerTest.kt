package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import org.junit.Assert.assertEquals
import org.junit.Test

class OverBannerTest {
    private val plate = listOf(Rectangle(0f, 0f, 200f, 40f))

    @Test fun faintOnlyWhereItHidesAFairPartOfAName() {
        assertEquals(1f, overBannerAlpha(Rectangle(195f, 0f, 100f, 100f), plate), 0f) // a sliver
        assertEquals(1f, overBannerAlpha(Rectangle(0f, 60f, 100f, 100f), plate), 0f) // clear of it
        assertEquals(0.3f, overBannerAlpha(Rectangle(150f, 0f, 100f, 100f), plate), 0f)
    }
}
