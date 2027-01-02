package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.TileMap
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CoastsProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

/** Where towns meet water, and those who work the land meet ways */
@RunWith(GdxTestRunner::class)
class CoastsTest {
    /** A town with a wavy edge and a sea on one side, as near as [gap] and as crooked as a shore is */
    private class Place(seed: Int, val gap: Float) {
        private val random = Random(seed)
        val towards = random.nextFloat() * 2 * PI.toFloat()
        private val phase = random.nextFloat() * 6f
        private val rough = random.nextFloat() * 0.04f
        fun town(angle: Float) = 0.66f + 0.05f * sin(angle * 3 + phase)
        fun isSea(x: Float, z: Float): Boolean {
            val along = -x * sin(towards) + z * cos(towards)
            return x * cos(towards) + z * sin(towards) > 0.66f + gap + rough * sin(along * 9 + phase)
        }
    }

    private fun front(place: Place, isOpen: Boolean = false, hasHarbour: Boolean = true, water: String = "Sea", isCrossed: (Float, Float) -> Boolean = { _, _ -> false }) =
        CoastsProbe.front(place::town, { x, z -> if (place.isSea(x, z)) water else null }, isCrossed, if (hasHarbour) listOf(place.towards) else emptyList(), isOpen)

    @Test
    fun `quays stand between the walls and the water, without gaps or sharp corners`() {
        for (seed in 0 until 60) for (isOpen in listOf(false, true)) {
            val place = Place(seed, seed % 6 * 0.04f)
            val front = front(place, isOpen)
            val name = "Seed $seed, open $isOpen"
            assertTrue("$name: no quay", front.quays.any { it.isHarbour.any { it } })
            for (quay in front.quays) {
                for (point in quay.points) {
                    val (x, z, outX, outZ) = point
                    val outside = hypot(x, z) - place.town(atan2(z, x))
                    assertTrue("$name: a quay $outside from the walls", outside > 0.105f)
                    assertTrue("$name: paved into the town", point[4] < outside + 0.01f)
                    assertEquals("$name: outwards has no length", 1f, hypot(outX, outZ), 0.01f)
                    assertTrue("$name: looks at the town", x * outX + z * outZ > 0f)
                }
                for ((a, b) in quay.points.zipWithNext()) {
                    // A piece of this length is stretched by five in a hundred
                    assertEquals("$name: a gap", CoastsProbe.PITCH, hypot(b[0] - a[0], b[1] - a[1]), CoastsProbe.PITCH * 0.35f)
                    assertTrue("$name: a sharp corner", a[2] * b[2] + a[3] * b[3] > 0.80f)
                }
                // Where it ends it is narrow, and does not lie on the beach like a board
                if (quay.points.size > 4) for (end in listOf(quay.points.first(), quay.points.last())) assertTrue("$name: ends ${end[4]} wide", end[4] < 0.07f)
            }
        }
    }

    @Test
    fun `whoever stands on a quay stands on its surface`() {
        for (seed in 0 until 30) {
            val front = front(Place(seed, 0.06f))
            for (quay in front.quays) for (i in 2 until quay.points.size - 2) {
                val (x, z, outX, outZ) = quay.points[i]
                assertEquals("On it", quay.level, front.heightAt(x - outX * 0.03f, z - outZ * 0.03f), 0.0001f)
                assertTrue("In the water before it", front.heightAt(x + outX * 0.05f, z + outZ * 0.05f).isNaN())
            }
            assertTrue("In the middle of the town", front.heightAt(0f, 0f).isNaN())
        }
    }

    @Test
    fun `a town far from the water has no quay, and an open one leaves its river alone`() {
        for (seed in 0 until 30) {
            assertTrue("Too far", front(Place(seed, 0.50f)).quays.isEmpty())
            assertTrue("An open town", front(Place(seed, 0.10f), isOpen = true, hasHarbour = false, water = "River").quays.isEmpty())
            assertTrue("A walled town", front(Place(seed, 0.10f), hasHarbour = false, water = "River").quays.let { it.isNotEmpty() && it.all { it.isRiver } })
        }
    }

    @Test
    fun `no quay goes across a bridge`() {
        for (seed in 0 until 30) {
            val place = Place(seed, 0.10f)
            // The way out of the town, straight through the middle of the shore
            fun isCrossed(x: Float, z: Float) = x * cos(place.towards) + z * sin(place.towards) > 0f && abs(x * sin(place.towards) - z * cos(place.towards)) < 0.14f
            val front = front(place, hasHarbour = false, water = "River", isCrossed = ::isCrossed)
            assertTrue("Seed $seed: nothing beside the bridge", front.quays.isNotEmpty())
            for (quay in front.quays) for ((a, b) in quay.points.zipWithNext()) assertFalse("Seed $seed: under the bridge", isCrossed((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        }
    }

    /** A pack in an old format was merged once, and no bridge could be read */
    @Test
    fun `everybody has all that stands along ways and water`() {
        val names = CoastsProbe.names()
        val cultures = names.filter { it.startsWith("works/") && it.count { c -> c == '/' } == 2 }.map { it.split('/')[1] }.toSet() + "Nobody"
        for (culture in cultures) for (era in 0..8) {
            for (what in listOf("quay", "quay-end", "mole", "landing", "portal", "quarry-face", "quarry-side")) assertTrue("$what, $culture, $era", CoastsProbe.model(what, culture, era) != null)
            if (era > 0) for (what in listOf("retaining", "revetment", "seawall", "bank", "mole-head", "goods")) assertTrue("$what, $culture, $era", CoastsProbe.model(what, culture, era) != null)
            if (era > 3) for (what in listOf("loading", "snowshed")) assertTrue("$what, $culture, $era", CoastsProbe.model(what, culture, era) != null)
            if (era > 1) assertTrue("quaycrane, $culture, $era", CoastsProbe.model("quaycrane", culture, era) != null)
        }
    }

    private fun land(seed: Int, kind: String, action: (HexGrid3D, TerrainField, List<String?>, (Int) -> Boolean) -> Unit) {
        val ruleset = TestGame().ruleset
        val tileMap = TileMap(12, 10, ruleset, false)
        tileMap.mapParameters.apply { shape = MapShape.rectangular; mapSize = MapSize(12, 10) }
        for (tile in tileMap.values) tile.baseTerrain = Constants.grassland
        tileMap.setTransients(ruleset)
        val grid = HexGrid3D(tileMap)
        val random = Random(seed)
        val kinds = arrayOfNulls<String>(grid.size)
        var at = random.nextInt(grid.size)
        val side = random.nextInt(6)
        repeat(8) { kinds[at] = kind; at = grid.neighbors[at * 6 + (side + random.nextInt(2)) % 6].takeIf { it >= 0 } ?: at }
        val worked = (0 until grid.size).filter { random.nextInt(3) > 0 }.toSet()
        action(grid, TerrainField(grid), kinds.toList()) { it in worked }
    }

    @Test
    fun `from all who work beside a way, and from those right behind them, a track leads on`() {
        var beside = 0
        var behind = 0
        for (kind in listOf("Road", "Rail")) for (seed in 0 until 12) land(seed, kind) { grid, field, kinds, isWorked ->
            val tracks = CoastsProbe.tracks(grid, field, kinds, isWorked)
            for ((tile, found) in tracks) {
                val (isServed, ends) = found
                val around = (0 until 6).map { grid.neighbors[tile * 6 + it] }.filter { it >= 0 }
                if (isServed && kinds[tile] == null) {
                    beside++
                    assertTrue("$kind, seed $seed: nothing from $tile", ends.isNotEmpty())
                } else if (!isServed && around.any { tracks[it]?.first == true && kinds[it] == null }) {
                    behind++
                    assertTrue("$kind, seed $seed: nobody helps $tile", ends.isNotEmpty())
                }
                // From both sides, or it ends at the edge in the grass
                for (k in 0 until 6) {
                    val there = grid.neighbors[tile * 6 + k]
                    fun meets(ends: List<List<Float>>, side: Int) = ends.any { hypot(it[0] - HexGrid3D.NEIGHBOR_X[side] / 2, it[1] - HexGrid3D.NEIGHBOR_Z[side] / 2) < 0.01f }
                    if (there >= 0 && meets(ends, k)) assertTrue("$kind, seed $seed: a track from $tile to $there ends between them", meets(tracks[there]?.second ?: emptyList(), (k + 3) % 6))
                }
            }
        }
        assertTrue("$beside beside ways, $behind behind them", beside > 150 && behind > 60)
    }
}
