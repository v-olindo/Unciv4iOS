package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WorksProbe
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class PrefabsTest {
    @Test
    fun `models not needed for long are packed again, and are the same when they come back`() {
        val (most, limit, isSame) = WorksProbe.unpackAll()
        assertTrue("$most bytes at once, of $limit", most in limit / 2..limit)
        assertTrue("Never packed again, or not the same afterwards", isSame)
    }
}
