package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.map.HexCoord
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import org.junit.Assert.assertEquals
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

    private val sample = TerrainField.Sample()
    private fun TerrainField.heightAt(grid: HexGrid3D, tile: Int, x: Float, z: Float): Float {
        sample(tile, grid.x[tile] + x, grid.z[tile] + z, sample)
        return sample.height
    }

    @Test
    fun `mountains side by side are one range with a summit each, and a few great ones`() {
        val game = TestGame().apply { makeHexagonalMap(8, Constants.grassland) }
        for (i in -6..6) game.setTileTerrain(HexCoord.of(i, 0), Constants.mountain)
        val grid = HexGrid3D(game.tileMap)
        val field = TerrainField(grid)
        val summits = ArrayList<Float>()
        for (i in -6..6) {
            val tile = game.tileMap[HexCoord.of(i, 0)].zeroBasedIndex
            summits.add((0 until 400).maxOf { k -> field.heightAt(grid, tile, (k % 20 - 9.5f) * 0.07f, (k / 20 - 9.5f) * 0.07f) })
            if (i == 6) continue
            val next = game.tileMap[HexCoord.of(i + 1, 0)].zeroBasedIndex
            val side = (0 until 6).first { grid.neighbors[tile * 6 + it] == next }
            val dx = HexGrid3D.NEIGHBOR_X[side] / 2
            val dz = HexGrid3D.NEIGHBOR_Z[side] / 2
            // The highest way over the edge between the two
            val pass = (-10..10).maxOf { k -> field.heightAt(grid, tile, dx - dz * k * 0.05f, dz + dx * k * 0.05f) }
            assertTrue("The range is broken between $i and ${i + 1}: $pass", pass in 0.80f..1.70f)
        }
        assertTrue("Each is a mountain of its own: $summits", summits.all { it > 1.7f })
        assertTrue("Great summits: $summits", summits.count { it > 2.15f } in 2..7)
    }

    @Test
    fun `both sides of an edge have the same height in a range`() {
        val game = TestGame().apply { makeHexagonalMap(5, Constants.grassland) }
        for (x in -2..2) for (y in -1..1) game.setTileTerrain(HexCoord.of(x, y), Constants.mountain)
        val grid = HexGrid3D(game.tileMap)
        val field = TerrainField(grid)
        for (x in -3..3) for (y in -2..2) {
            val tile = game.tileMap[HexCoord.of(x, y)].zeroBasedIndex
            for (side in 0 until 6) {
                val next = grid.neighbors[tile * 6 + side]
                if (next < 0) continue
                for (k in 0..6) {
                    val worldX = grid.x[tile] + HexGrid3D.CORNER_X[side] + (HexGrid3D.CORNER_X[(side + 1) % 6] - HexGrid3D.CORNER_X[side]) * k / 6
                    val worldZ = grid.z[tile] + HexGrid3D.CORNER_Z[side] + (HexGrid3D.CORNER_Z[(side + 1) % 6] - HexGrid3D.CORNER_Z[side]) * k / 6
                    val here = field.heightAt(grid, tile, worldX - grid.x[tile], worldZ - grid.z[tile])
                    val there = field.heightAt(grid, next, worldX - grid.x[next], worldZ - grid.z[next])
                    assertEquals("Crack at $worldX, $worldZ", here, there, 0.002f)
                }
            }
        }
    }
}
