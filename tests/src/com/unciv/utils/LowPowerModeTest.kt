package com.unciv.utils

import com.unciv.models.metadata.GameSettings
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class LowPowerModeTest {
    private fun platform(isSaving: Boolean) = object : PlatformDisplay {
        override fun isLowPowerMode() = isSaving
    }

    @After
    fun tearDown() {
        Display.platform = platform(false)
    }

    @Test fun nothingMovesByItselfWhileSavingPowerAndTheChoicesAreKept() {
        val settings = GameSettings().apply { continuousRendering = true; map3dAmbientFps = 15 }

        Display.platform = platform(true)
        assertFalse(settings.isContinuousRenderingNow)
        assertEquals(0, settings.map3dAmbientFpsNow)

        Display.platform = platform(false)
        assertTrue(settings.isContinuousRenderingNow)
        assertEquals(15, settings.map3dAmbientFpsNow)
    }
}
