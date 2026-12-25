package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.map.HexCoord
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class MountainFaceTest {
    @Test
    fun `meadows around a mountain do not go on up its face`() {
        val game = TestGame().apply { makeHexagonalMap(5, Constants.grassland) }
        val mountains = listOf(HexCoord.of(0, 0), HexCoord.of(3, 0), HexCoord.of(0, 3), HexCoord.of(-3, 0), HexCoord.of(0, -3))
        for (position in mountains) game.setTileTerrain(position, Constants.mountain)
        val grid = HexGrid3D(game.tileMap)
        val field = TerrainField(grid)
        val sample = TerrainField.Sample()
        var high = 0
        var meadow = 0
        for (position in mountains) {
            val tile = game.tileMap[position].zeroBasedIndex
            for (row in -16..16) for (column in -16..16) {
                val x = column * 0.05f
                val z = row * 0.05f
                if (x * x + z * z > 0.72f) continue
                field.sample(tile, grid.x[tile] + x, grid.z[tile] + z, sample)
                if (sample.height > 0.75f) {
                    high++
                    assertTrue("${sample.grass} grass at a height of ${sample.height}", sample.grass < 0.12f)
                } else if (sample.height < 0.3f && sample.grass > 0.3f) meadow++
            }
        }
        assertTrue("High places: $high", high > 200)
        assertTrue("Its foot is still green: $meadow", meadow > 0)
    }
}
