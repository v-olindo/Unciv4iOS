package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Armies
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Armies.Member
import com.unciv.ui.screens.worldscreen.worldmap.map3d.NameChange
import org.junit.Assert.assertArrayEquals
import com.unciv.ui.screens.worldscreen.worldmap.map3d.bannerTouch
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class FarViewTest {
    private fun leaders(vararg members: Member, wrapWidth: Float = 0f) = Armies.leaders(members.toList(), 3f, wrapWidth)

    @Test
    fun `the strongest speaks for those near to it`() =
        assertArrayEquals(intArrayOf(1, 1, 1), leaders(Member("Rome", 0f, 0f, 5), Member("Rome", 2f, 0f, 30), Member("Rome", 4f, 1f, 10)))

    @Test
    fun `nations do not mix, and those far away are on their own`() =
        assertArrayEquals(intArrayOf(0, 1, 2), leaders(Member("Rome", 0f, 0f, 5), Member("Egypt", 1f, 0f, 30), Member("Rome", 9f, 0f, 10)))

    @Test
    fun `the chosen unit keeps its own badge`() =
        assertArrayEquals(intArrayOf(0, 2, 2), leaders(Member("Rome", 0f, 0f, 50, isAlone = true), Member("Rome", 1f, 0f, 5), Member("Rome", 2f, 0f, 10)))

    @Test
    fun `an army on both sides of the seam of a wrapping world is one`() =
        assertArrayEquals(intArrayOf(0, 0), leaders(Member("Rome", 1f, 0f, 9), Member("Rome", 99.5f, 0f, 5), wrapWidth = 100f))

    @Test
    fun `groups grow on the way out, but not with every small step`() {
        assertTrue(Armies.reachAt(0.3f) > Armies.reachAt(0.5f))
        assertEquals(Armies.reachAt(0.500f), Armies.reachAt(0.501f), 0f)
    }

    @Test
    fun `a tap on bare ground passes through the banners, near, halfway and from afar`() {
        val banner = Actor().apply { setBounds(100f, 100f, 80f, 20f) }
        val layer = Group().apply { setSize(800f, 400f); addActor(banner) }
        for (farness in listOf(0f, 0.3f, 0.49f, 0.5f, 0.7f, 1f)) {
            layer.touchable = bannerTouch(farness)
            assertNull("bare ground at $farness", layer.hit(400f, 200f, true))
            assertEquals("a banner at $farness", if (farness < 0.5f) banner else null, layer.hit(140f, 110f, true))
        }
    }

    @Test
    fun `a city always has a name while its banner gives way to a plate`() {
        for (i in 0..100) {
            val change = i / 100f
            assertTrue("at $change", maxOf(NameChange.bannerAt(change), NameChange.plateAt(change)) > 0.8f)
        }
        assertEquals(0f, NameChange.plateAt(0f), 0f)
        assertEquals(0f, NameChange.bannerAt(1f), 0f)
    }
}
