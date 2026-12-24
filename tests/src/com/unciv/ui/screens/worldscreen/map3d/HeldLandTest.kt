package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HeldPicture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class HeldLandTest {
    private val game = TestGame().apply { makeHexagonalMap(3) }
    private val tiles = game.tileMap.tileList
    private val field = TerrainField(HexGrid3D(game.tileMap))

    /** As the scene does it. @return the tiles that look different now */
    private fun look(held: Set<Int>): Set<Int> {
        field.held.update(tiles, held)
        return HashSet<Int>().also { changed -> field.refresh(tiles, { false }) { changed.add(it) } }
    }

    @Test
    fun `land that was hit stays as it was until the bomb has been seen`() {
        look(emptySet())
        val hit = game.getTile(0, 0)
        val before = game.getTile(2, 0) // from an older strike
        before.addTerrainFeature("Fallout")
        look(emptySet())

        hit.addTerrainFeature("Fallout")
        hit.setImprovement("Farm")
        hit.improvementIsPillaged = true
        val struck = setOf(hit.zeroBasedIndex, before.zeroBasedIndex)
        assertEquals(emptySet<Int>(), look(struck))
        assertFalse(field.held.hasFallout(hit))
        assertFalse(field.held.isPillaged(hit))
        assertFalse(TerrainField.FALLOUT in field.held.features(hit))
        assertTrue("Ashes of an older strike must not go away", field.held.hasFallout(before))

        assertTrue(hit.zeroBasedIndex in look(emptySet()))
        assertEquals(struck, field.held.released.toSet())
        assertTrue(field.held.hasFallout(hit))
        assertTrue(field.held.isPillaged(hit))
    }

    @Test
    fun `nothing is held of land that is seen for the first time`() {
        val hit = game.getTile(0, 0)
        hit.addTerrainFeature("Fallout")
        look(setOf(hit.zeroBasedIndex))
        assertTrue(field.held.hasFallout(hit))
    }

    @Test
    fun `the last picture stays only while there is something to wait for, and never long`() {
        assertTrue(HeldPicture.isWorthIt(0.5f))
        assertFalse(HeldPicture.isWorthIt(0.05f))
        assertTrue(HeldPicture.isHeld(0.5f, 700_000_000L))
        assertFalse(HeldPicture.isHeld(0.05f, 700_000_000L))
        assertFalse(HeldPicture.isHeld(1f, 1_000_000_000L))
        assertFalse(HeldPicture.isHeld(0f, 0L))
    }
}
