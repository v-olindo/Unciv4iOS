package com.unciv.ui.screens.worldscreen.worldmap.map3d

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.max

class HiddenTest {
    /** A mountain at [z], as high as [height] and as wide as a tile, on a plain at sea level */
    private fun mountainAt(z: Float, height: Float): (Float, Float) -> Float = { atX, atZ -> max(0f, height * (1f - max(abs(atX), abs(atZ - z)) / 0.8f)) }

    /** Seen as from the usual camera, which looks north: the eye is to the south and high up */
    private fun isHidden(land: (Float, Float) -> Float, z: Float = 0f, eyeHeight: Float = 12f) =
        Hidden.isBehindLand(0f, 0.15f, z, 0f, eyeHeight, z + 12f, 2.2f) { x, atZ -> land(x, atZ) }

    @Test
    fun `a ship behind a mountain is hidden, beside or before it she is not`() {
        assertTrue(isHidden(mountainAt(1.1f, 1.9f)))
        assertFalse("The mountain is behind her", isHidden(mountainAt(-1.3f, 1.9f)))
        assertFalse("It is far away", isHidden(mountainAt(6f, 1.9f)))
        assertFalse("Only a hill", isHidden(mountainAt(1.1f, 0.5f)))
        assertFalse(isHidden({ _, _ -> 0f }))
    }

    @Test
    fun `from straight above hardly anything is hidden`() {
        assertFalse(isHidden(mountainAt(1.1f, 1.9f), eyeHeight = 60f))
    }

    @Test
    fun `whoever stands on a slope is not hidden by the ground under their feet`() {
        val slope = { _: Float, z: Float -> 0.3f * -z }
        assertFalse(Hidden.isBehindLand(0f, 0.45f, -1f, 0f, 12f, 11f, 2.2f) { x, z -> slope(x, z) })
    }

    @Test
    fun `a good part hidden is enough to be lost from sight`() {
        assertFalse(Hidden.isLostFromSight(1, 5))
        assertTrue(Hidden.isLostFromSight(2, 5))
        assertTrue(Hidden.isLostFromSight(5, 5))
    }
}
