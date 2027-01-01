package com.unciv.utils

import com.unciv.models.metadata.GameSettings
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class MapQualityByDeviceTest {
    private fun decided(model: String?, before: Map3DQuality = Map3DQuality.Balanced) =
        GameSettings().apply { map3dQuality = before; assertTrue(MapQualityByDevice.decide(this, model)) }

    @Test
    fun `a measured phone begins with Full, all others with Balanced`() {
        assertEquals(Map3DQuality.Full, decided("iPhone17,1").map3dQuality)
        for (model in listOf("iPhone17,3", "iPhone15,2", "iPad16,3", "", null)) assertEquals(Map3DQuality.Balanced, decided(model).map3dQuality)
    }

    @Test
    fun `it is decided once, and what the player chooses then stays`() {
        val settings = decided("iPhone17,1")
        settings.map3dQuality = Map3DQuality.Balanced
        assertFalse(MapQualityByDevice.decide(settings, "iPhone17,1"))
        assertEquals(Map3DQuality.Balanced, settings.map3dQuality)
    }

    @Test
    fun `Economy is left alone`() = assertEquals(Map3DQuality.Economy, decided("iPhone17,1", Map3DQuality.Economy).map3dQuality)
}
