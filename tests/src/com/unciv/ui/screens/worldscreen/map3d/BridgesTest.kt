package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.TileMap
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BridgesProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.abs
import kotlin.math.sqrt
import kotlin.random.Random

/** Where ways meet rivers and mountains */
@RunWith(GdxTestRunner::class)
class BridgesTest {
    private val ruleset = TestGame().ruleset

    /** Roads and railways at random through rivers, hills and mountains */
    private fun land(seed: Int, hills: Int, mountains: Int, rivers: Int, action: (HexGrid3D, TerrainField, kinds: Map<Int, String>) -> Unit) {
        val random = Random(seed)
        val tileMap = TileMap(16, 12, ruleset, false)
        tileMap.mapParameters.apply { shape = MapShape.rectangular; mapSize = MapSize(16, 12) }
        for (tile in tileMap.values) {
            tile.baseTerrain = if (mountains > 0 && random.nextInt(mountains) == 0) Constants.mountain else Constants.grassland
            if (tile.baseTerrain == Constants.grassland && hills > 0 && random.nextInt(hills) == 0) tile.addTerrainFeature(Constants.hill)
            if (rivers == 0) continue
            if (random.nextInt(rivers) == 0) tile.hasBottomRiver = true
            if (random.nextInt(rivers) == 0) tile.hasBottomRightRiver = true
            if (random.nextInt(rivers) == 0) tile.hasBottomLeftRiver = true
        }
        tileMap.setTransients(ruleset)
        val grid = HexGrid3D(tileMap)
        val kinds = HashMap<Int, String>()
        for (n in 0 until 9) {
            var at = random.nextInt(grid.size)
            repeat(random.nextInt(4, 14)) {
                at = (0 until 6).map { grid.neighbors[at * 6 + it] }.filter { it >= 0 }.random(random)
                kinds[at] = if (n % 2 == 0) "Road" else "Rail"
            }
        }
        action(grid, TerrainField(grid), kinds)
    }

    /** They were seen as black tears in the picture */
    @Test
    fun `mountains have no cracks where a tunnel goes into them`() {
        val here = TerrainField.Sample()
        val there = TerrainField.Sample()
        var edges = 0
        for (seed in 0 until 40) land(seed, hills = 4, mountains = 3, rivers = 0) { grid, field, kinds ->
            BridgesProbe.dig(grid, field) { kinds[it] }
            for (tile in 0 until grid.size) for (side in 0 until 3) {
                val beside = grid.neighbors[tile * 6 + side]
                if (beside < 0) continue
                edges++
                for (step in 0..12) {
                    val along = (step / 12f - 0.5f) / sqrt(3f)
                    val x = grid.x[tile] + HexGrid3D.NEIGHBOR_X[side] / 2 - HexGrid3D.NEIGHBOR_Z[side] * along
                    val z = grid.z[tile] + HexGrid3D.NEIGHBOR_Z[side] / 2 + HexGrid3D.NEIGHBOR_X[side] * along
                    if (abs(field.naturalHeight(tile, x, z, here) - field.naturalHeight(beside, x, z, there)) > 0.001f) continue
                    field.sample(tile, x, z, here, heightOnly = true)
                    field.sample(beside, x, z, there, heightOnly = true)
                    assertEquals("Seed $seed: a crack between $tile and $beside", here.height, there.height, 0.004f)
                }
            }
        }
        assertTrue("$edges edges", edges > 10000)
    }

    @Test
    fun `a bridge reaches from bank to bank, whatever the river is like`() {
        val seen = HashMap<String, Int>()
        for (seed in 0 until 24) {
            val era = intArrayOf(1, 2, 4, 5, 6, 8)[seed % 6]
            val culture = listOf("Mediterranean", "America", "EastAsia", "NorthEurope")[seed / 6]
            land(seed, hills = 6, mountains = 0, rivers = 3) { grid, field, kinds ->
                val crossings = BridgesProbe.crossings(grid, field, { kinds[it] }, era, culture) { false }
                for (it in crossings) {
                    val name = "Seed $seed, ${it.type} over side ${it.side} of ${it.tile}"
                    seen[it.type] = (seen[it.type] ?: 0) + 1
                    assertTrue("$name: no ford", !it.isFord)
                    // Its abutments stand beside the river. A bridge can be no longer than it is, where two rivers meet.
                    val end = BridgesProbe.HALF - 0.051f
                    for (at in it.water) if (at > -end && at < end) assertTrue("$name: water at $at, abutments at ${it.waterFrom} and ${it.waterTo}", at > it.waterFrom - 0.001f && at < it.waterTo + 0.001f)
                    for (piece in it.pieces) if (piece.name.startsWith("bridge-pier")) assertTrue("$name: a pier on land", (piece.from + piece.to) / 2 > it.waterFrom && (piece.from + piece.to) / 2 < it.waterTo)
                    // What lies over the water has no gaps, and no steps
                    val spans = it.pieces.filter { p -> listOf("span", "bay", "truss").any { p.name.contains(it) } }.sortedBy { it.from }
                    assertTrue("$name: nothing over the water", spans.isNotEmpty() && spans.first().from < it.waterFrom + 0.006f && spans.last().to > it.waterTo - 0.006f)
                    for ((a, b) in spans.zipWithNext()) {
                        assertTrue("$name: a gap between ${a.name} and ${b.name} at ${a.to}, ${b.from}", b.from < a.to + 0.004f)
                        assertEquals("$name: a step between ${a.name} and ${b.name}", a.yTo, b.yFrom, 0.006f)
                    }
                    val other = crossings.first { o -> o.tile == grid.neighbors[it.tile * 6 + it.side] && o.side == (it.side + 3) % 6 }
                    assertEquals("$name, from the other side", it.waterFrom, -other.waterTo, 0.0001f)
                    assertEquals("$name, from the other side", it.landFrom, -other.landTo, 0.0001f)
                    for (a in it.wayHeights) for (b in other.wayHeights) assertEquals("$name: the way has a step", a, b, 0.001f)
                }
            }
        }
        for (type in BridgesProbe.types) assertTrue("$type: $seen", (seen[type] ?: 0) > 10)
    }

    @Test
    fun `paving goes on over a stone deck and lies on top of it, and stops before one of boards`() {
        val paved = BridgesProbe.laidOver(isRail = false, isFirm = true)
        assertTrue("Something is left out", paved.none { it == null })
        for (n in 0..100) {
            // The deck is 0.0095 higher above the way than a road on the ground, a little beyond the last point on the bridge as well
            if (n <= 35 || n >= 65) assertEquals("At $n", 0.0095f, paved[n]!!, 0.0001f)
            if (n in 42..58) assertEquals("On the ground at $n", 0f, paved[n]!!, 0.0001f)
            if (n > 0) assertEquals("A step at $n", paved[n - 1]!!, paved[n]!!, 0.0025f)
        }
        val railed = BridgesProbe.laidOver(isRail = true, isFirm = true)
        assertTrue("Trains run at one height", railed.all { it == 0f })
        for (isRail in listOf(false, true)) BridgesProbe.laidOver(isRail, isFirm = false).forEachIndexed { n, it -> if (n !in 29..31 && n !in 69..71) assertEquals("At $n", n < 30 || n > 70, it == null) }
    }

    @Test
    fun `before there are bridges people wade`() {
        var fords = 0
        var bridges = 0
        for (seed in 0 until 12) land(seed, hills = 12, mountains = 0, rivers = 3) { grid, field, kinds ->
            val isEarly = { tile: Int -> tile % 5 != 0 }
            val crossings = BridgesProbe.crossings(grid, field, { if (it in kinds) "Road" else null }, 0, "Egypt", isEarly)
            for (it in crossings) {
                val there = grid.neighbors[it.tile * 6 + it.side]
                if (it.isFord) fords++ else bridges++
                if (it.isFord) assertTrue("Only if neither of them can build one", isEarly(it.tile) && isEarly(there))
                val other = crossings.first { o -> o.tile == there && o.side == (it.side + 3) % 6 }
                assertEquals("Both tiles agree", it.isFord, other.isFord)
                for (a in it.wayHeights) for (b in other.wayHeights) assertEquals("The road has a step in the water", a, b, 0.001f)
            }
        }
        assertTrue("$fords fords, $bridges bridges", fords > 50 && bridges > 20)
    }
}
