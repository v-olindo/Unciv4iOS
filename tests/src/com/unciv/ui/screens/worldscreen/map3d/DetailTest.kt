package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DCamera
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class DetailTest {
    private fun size(width: Float, height: Float, unitsToView: Float) = Map3DCamera().apply { update(0f, 0f, width, height, unitsToView) }.pointsPerUnit

    @Test
    fun `how much detail is shown does not depend on how many pixels a point has`() {
        for ((width, height) in listOf(852f to 393f, 393f to 852f)) for (pixels in 2..3)
            assertEquals(size(width, height, 60f), size(width * pixels, height * pixels, 60f * pixels), 0.01f)
    }

    @Test
    fun `things look larger from nearer`() = assertTrue(size(852f, 393f, 90f) > size(852f, 393f, 60f))
}
