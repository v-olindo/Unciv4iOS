package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.TileMap
import com.unciv.models.metadata.BaseRuleset
import com.unciv.testing.GdxTestRunner
import com.unciv.logic.civilization.managers.TechManager
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Countryside
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Eras
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WorkModels
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WorksProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.random.Random

/** Improvements of the land on the 3D map */
@RunWith(GdxTestRunner::class)
class WorksTest {
    private val ruleset = TestGame().ruleset
    private val cultures = listOf("EastAsia", "SouthAsia", "Oceania", "Steppe", "NearEast", "Mediterranean", "NorthEurope", "EastEurope", "Egypt", "SubSaharan", "America", "NorthAmerica", "Mesoamerica", "Andes")
    private val improvements = listOf(BaseRuleset.Civ_V_GnK, BaseRuleset.Civ_V_Vanilla).flatMap { TestGame(baseRuleset = it).ruleset.tileImprovements.values }
        .filter { it.turnsToBuild > 0 || it.isGreatImprovement() }.map { it.name }.distinct()
        .filter { it !in setOf("Road", "Railroad", Constants.repair, Constants.cancelImprovementOrder) && !it.startsWith(Constants.remove) }

    init {
        assertTrue("Nothing to test: $improvements", improvements.size > 15)
    }

    private fun map(isWrapping: Boolean = false, terrain: String = Constants.grassland): HexGrid3D {
        val tileMap = TileMap(16, 12, ruleset, isWrapping)
        tileMap.mapParameters.apply {
            shape = MapShape.rectangular
            mapSize = MapSize(16, 12)
            worldWrap = isWrapping
        }
        for (tile in tileMap.values) tile.baseTerrain = terrain
        tileMap.setTransients(ruleset)
        return HexGrid3D(tileMap)
    }

    private fun inner(grid: HexGrid3D) = (0 until grid.size).first { abs(grid.x[it]) < 1f && abs(grid.z[it]) < 1f }

    @Test
    fun `a model is looked up by culture and era, then era, then without either`() {
        val models = WorkModels(setOf("works/barn", "works/barn@3", "works/barn@6", "works/Egypt/barn", "works/America/barn@2", "works/well")::contains)
        assertEquals("works/barn", models.find("barn", "Andes", 2))
        assertEquals("works/barn@3", models.find("barn", "Andes", 5))
        assertEquals("Not yet invented", "works/barn", models.find("barn", "America", 1))
        assertEquals("works/America/barn@2", models.find("barn", "America", 3))
        assertEquals("Its own, though everybody has something newer", "works/Egypt/barn", models.find("barn", "Egypt", 4))
        assertEquals("Machines are the same everywhere", "works/barn@6", models.find("barn", "Egypt", 7))
        assertEquals("works/well", models.find("well", "a culture from a mod", 9))
        assertNull(models.find("moon base", "Egypt", 7))
    }

    @Test
    fun `plots cover most of the land, and each belongs to one tile`() {
        for (isWrapping in listOf(false, true)) {
            val grid = map(isWrapping)
            val country = Countryside(grid)
            val seen = HashSet<Pair<Int, Int>>()
            var area = 0f
            for (tile in 0 until grid.size) for (plot in country.plotsOf(tile)) {
                assertTrue("${plot.column}, ${plot.row} twice", seen.add(plot.column to plot.row))
                val size = (0 until 4).sumOf { i -> (plot.x[i] * plot.z[(i + 1) % 4] - plot.x[(i + 1) % 4] * plot.z[i]).toDouble() }.toFloat() / 2
                assertTrue("Turned inside out", size > 0.05f)
                area += size
            }
            val expected = grid.size * 1.5f * HexGrid3D.SQRT3
            // The rest are balks between blocks
            assertTrue("Land in all plots: $area of $expected", area in expected * 0.85f..expected)
        }
    }

    @Test
    fun `every improvement of the base rulesets has a look for every culture and era`() {
        val grid = map()
        val field = TerrainField(grid)
        val tile = inner(grid)
        for (improvement in improvements) for (culture in cultures) for (era in 0..8)
            assertNotNull("$improvement, $culture, era $era", WorksProbe.build(grid, field, tile, improvement, null, culture, era))
        for (resource in ruleset.tileResources.values) for (improvement in resource.getImprovements()) if (improvement in improvements)
            for (isPillaged in listOf(false, true)) assertNotNull("$improvement with ${resource.name}", WorksProbe.build(grid, field, tile, improvement, resource.name, "NearEast", 3, isDesert = true, isPillaged = isPillaged))
    }

    @Test
    fun `an improvement or resource from a mod is no reason to stop`() {
        val grid = map()
        val field = TerrainField(grid)
        assertNull(WorksProbe.build(grid, field, 5, "Moon base", null, "Egypt", 7))
        for (improvement in listOf("Farm", "Pasture", "Mine", "Plantation", "Camp", "Quarry"))
            assertNotNull(WorksProbe.build(grid, field, 5, improvement, "Unobtainium", "a culture from a mod", 23))
    }

    @Test
    fun `the same tile always looks the same, and its neighbour does not`() {
        val grid = map()
        val field = TerrainField(grid)
        val tile = inner(grid)
        for (improvement in improvements) {
            fun look(at: Int) = WorksProbe.build(grid, field, at, improvement, null, "NorthEurope", 3)!!.fingerprint
            assertEquals(improvement, look(tile), look(tile))
            assertNotEquals(improvement, look(tile), look(grid.neighbors[tile * 6]))
        }
    }

    @Test
    fun `camps and ruins do not depend on what was built before them`() {
        val grid = map()
        val field = TerrainField(grid)
        for (tile in listOf(inner(grid), 40, 77)) for (land in WorksProbe.lands) for (shore in listOf(null, -1, 2)) {
            val alone = WorksProbe.buildWild(grid, field, tile, land, shore)
            val after = WorksProbe.buildWild(grid, field, tile, land, shore, before = "Camp")
            assertEquals("$land $shore", listOf(alone.near, alone.far), listOf(after.near, after.far))
            assertEquals("$land $shore", alone.fingerprint, WorksProbe.buildWild(grid, field, tile, land, shore).fingerprint)
        }
    }

    @Test
    fun `sails and pumps move, and stand still once pillaged`() {
        val grid = map()
        val field = TerrainField(grid)
        val times = listOf(0f, 0.4f, 0.8f)
        for ((improvement, resource, era) in listOf(Triple("Oil well", "Oil", 6), Triple("Plantation", "Sugar", 3), Triple("Polder", null, 3))) {
            fun parts(isPillaged: Boolean) = WorksProbe.movingParts(grid, field, inner(grid), improvement, resource, "NorthEurope", era, isPillaged, times)
            assertEquals("$improvement moves", 3, parts(false).distinct().size)
            assertEquals("$improvement is broken", 1, parts(true).distinct().size)
        }
        assertTrue("Nobody left", WorksProbe.movingParts(grid, field, inner(grid), "Farm", null, "NorthEurope", 0, true, times).isEmpty())
    }

    /** Hills that fall to the sea and to rivers */
    private fun roughMap(): HexGrid3D {
        val tileMap = TileMap(16, 12, ruleset, false)
        tileMap.mapParameters.apply {
            shape = MapShape.rectangular
            mapSize = MapSize(16, 12)
        }
        for ((i, tile) in tileMap.values.withIndex()) {
            tile.baseTerrain = if (i % 7 == 3) Constants.coast else Constants.grassland
            if (i % 7 != 3 && i % 3 != 0) tile.setTerrainFeatures(listOf(Constants.hill))
            if (i % 5 == 1) tile.hasBottomRiver = true
            if (i % 4 == 1) tile.hasBottomRightRiver = true
        }
        tileMap.setTransients(ruleset)
        return HexGrid3D(tileMap)
    }

    /** Distance beyond the edge of a tile, negative inside */
    private fun beyond(x: Float, z: Float) = (0 until 6).maxOf { k -> (x * HexGrid3D.NEIGHBOR_X[k] + z * HexGrid3D.NEIGHBOR_Z[k]) / HexGrid3D.SQRT3 } - HexGrid3D.SQRT3 / 2

    @Test
    fun `fields stop before cliffs`() {
        val grid = roughMap()
        val field = TerrainField(grid)
        val sample = TerrainField.Sample()
        var count = 0
        for (tile in 0 until grid.size) if (!field.isWater(tile)) for (plot in WorksProbe.plots(grid, field, tile) { "Farm" }) {
            count++
            for (side in 0 until 4) {
                val next = (side + 1) % 4
                fun height(t: Float): Float {
                    val x = plot[side * 2] * (1 - t) + plot[next * 2] * t
                    val z = plot[side * 2 + 1] * (1 - t) + plot[next * 2 + 1] * t
                    return field.surfaceHeight(grid.tileAt(x, z), x, z, sample)
                }
                val length = kotlin.math.hypot(plot[next * 2] - plot[side * 2], plot[next * 2 + 1] - plot[side * 2 + 1])
                assertTrue("Tile $tile hangs down", abs(height(1f) - height(0f)) < 0.8f * length)
            }
        }
        assertTrue("Hills are worked too: $count plots", count > grid.size * 3)
    }

    @Test
    fun `an unworked tile between farms does not look farmed`() {
        val grid = map()
        val field = TerrainField(grid)
        for (tile in 0 until grid.size) for (k in 0 until 6) {
            val farm = grid.neighbors[tile * 6 + k]
            if (farm < 0) continue
            for (plot in WorksProbe.plots(grid, field, farm) { if (it == tile) null else "Farm" }) for (corner in 0 until 4) {
                val depth = -beyond(plot[corner * 2] - grid.x[tile], plot[corner * 2 + 1] - grid.z[tile])
                assertTrue("$depth into tile $tile", depth < 0.16f)
            }
        }
    }

    @Test
    fun `every improvement has buildings inside its own tile, however rough the land`() {
        for (grid in listOf(map(), roughMap())) {
            val field = TerrainField(grid)
            for (improvement in improvements) if (improvement != "Fishing Boats" && improvement != "Offshore Platform") for (tile in 0 until grid.size) if (!field.isWater(tile)) for ((culture, era) in listOf("Egypt" to 1, "NorthEurope" to 3, "Steppe" to 0, "America" to 6)) {
                val places = WorksProbe.buildingsOf(grid, field, tile, improvement, culture, era)!!
                assertTrue("$improvement on tile $tile, $culture $era: $places", places.any { (x, z) -> beyond(x, z) < 0f })
            }
        }
    }

    @Test
    fun `canals are few, and all of them lead to water`() {
        for (grid in listOf(map(), roughMap())) {
            val field = TerrainField(grid)
            val canals = WorksProbe.canals(grid, field) { true }
            val count = canals.count { it.wayOut >= 0 }
            assertTrue("$count of ${grid.size}", count <= grid.size / 3)
            for (start in canals.indices) if (canals[start].wayOut >= 0) {
                var tile = start
                var steps = 0
                while (true) {
                    val side = canals[tile].wayOut
                    val next = grid.neighbors[tile * 6 + side]
                    if (field.hasRiverOn(tile, side) || next >= 0 && field.isWater(next)) break
                    assertTrue("Ends in tile $tile", next >= 0 && canals[next].wayOut >= 0)
                    // Somewhere the one goes over into the other. Parts that are nearly nothing are left out.
                    fun ends(of: Int) = canals[of].ends.flatMap { (x0, z0, x1, z1) -> listOf(x0 + grid.x[of] to z0 + grid.z[of], x1 + grid.x[of] to z1 + grid.z[of]) }
                    assertTrue("A gap between $tile and $next", ends(tile).any { (x, z) -> ends(next).any { abs(it.first - x) < 0.03f && abs(it.second - z) < 0.03f } })
                    tile = next
                    assertTrue("Runs in a circle", ++steps < 20)
                }
            }
        }
    }

    @Test
    fun `fields on level land are rectangles`() {
        val grid = map()
        val field = TerrainField(grid)
        val country = Countryside(grid, field)
        val plots = (0 until grid.size).flatMap { country.plotsOf(it) }
        val straight = plots.count { plot ->
            (0 until 4).all { i ->
                val ax = plot.x[(i + 1) % 4] - plot.x[i]
                val az = plot.z[(i + 1) % 4] - plot.z[i]
                val bx = plot.x[(i + 3) % 4] - plot.x[i]
                val bz = plot.z[(i + 3) % 4] - plot.z[i]
                abs(ax * bx + az * bz) < 0.001f
            }
        }
        // The others lie where two blocks meet
        assertTrue("$straight of ${plots.size}", straight > plots.size * 0.6f)
    }

    @Test
    fun `carts and trains keep to the way between two cities`() {
        for (isWrapping in listOf(false, true)) {
            val grid = map(isWrapping)
            val field = TerrainField(grid)
            // Five tiles in a line, across the seam of the world if it has one
            val start = (0 until grid.size).first { abs(grid.z[it]) < 1f && grid.x[it] > grid.maxX - 3f }
            val line = ArrayList<Int>().apply { add(start) }
            while (line.size < 6) (if (isWrapping) intArrayOf(0, 5) else intArrayOf(3, 2)).map { grid.neighbors[line.last() * 6 + it] }.filter { it >= 0 && it !in line }.minByOrNull { abs(grid.z[it]) }!!.let { line.add(it) }
            val ends = setOf(line.first(), line.last())
            val times = List(400) { it * 1.3f }
            val carts = WorksProbe.traffic(grid, field, ends, line.toSet(), emptySet(), 1, times)
            val trains = WorksProbe.traffic(grid, field, ends, line.toSet(), line.toSet(), 5, times)
            assertTrue("Carts: ${carts.size}", carts.size in 1..3)
            assertEquals("Engine and three cars", 4, trains.size)
            assertTrue("Carts are carts and trains are trains", carts.none { it.isTrain } && trains.all { it.isTrain })
            for (vehicle in carts + trains) {
                assertTrue("Never seen", vehicle.places.count { it != null } > times.size / 2)
                for (place in vehicle.places.filterNotNull()) {
                    val tile = Countryside(grid).tileAt(place.first, place.third)
                    assertTrue("$place in $tile is off the way $line", tile in line)
                }
            }
        }
        // Nowhere to go
        val grid = map()
        assertTrue(WorksProbe.traffic(grid, TerrainField(grid), setOf(5), setOf(5, 6, 7), emptySet(), 1, listOf(0f)).isEmpty())
    }

    /** Roads and railways at random, over hills and rivers, some of them leading nowhere */
    private fun network(isWrapping: Boolean, seed: Int, hills: Int = 6, hasRivers: Boolean = true, action: (HexGrid3D, TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>) -> Unit) {
        val random = Random(seed)
        val grid = map(isWrapping)
        val tiles = grid.tileMap.tileList
        for (tile in tiles) {
            if (random.nextInt(hills) == 0) tile.addTerrainFeature(Constants.hill)
            if (!hasRivers) continue
            if (random.nextInt(5) == 0) tile.hasBottomRiver = true
            if (random.nextInt(5) == 0) tile.hasBottomRightRiver = true
            if (random.nextInt(5) == 0) tile.hasBottomLeftRiver = true
        }
        val cities = tiles.indices.shuffled(random).take(7).toSet()
        val roads = HashSet<Int>()
        val rails = HashSet<Int>()
        for (n in 0 until 8) {
            var at = cities.random(random)
            repeat(random.nextInt(3, 12)) {
                at = (0 until 6).map { grid.neighbors[at * 6 + it] }.filter { it >= 0 }.random(random)
                (if (n % 2 == 0) roads else rails).add(at)
            }
        }
        action(grid, TerrainField(grid), cities, roads - rails - cities, rails - cities)
    }

    @Test
    fun `nothing drives where no road or railway is drawn`() {
        var trains = 0
        var carts = 0
        val times = List(300) { it * 1.7f }
        for (seed in 0 until 30) for (isWrapping in listOf(false, true)) network(isWrapping, seed) { grid, field, cities, roads, rails ->
            val pieces = WorksProbe.pieces(grid, field, cities, roads, rails)
            fun across(x: Float) = grid.wrapNear(x, 0f)
            for (vehicle in WorksProbe.traffic(grid, field, cities, roads, rails, 5, times)) {
                if (vehicle.isTrain) trains++ else carts++
                val ways = pieces.filter { it.isRail == vehicle.isTrain }
                for ((x, y, z) in vehicle.places.filterNotNull()) {
                    var least = Float.MAX_VALUE
                    // On one of those that pass there: on a slope they do not all lie equally high
                    var step = Float.MAX_VALUE
                    val near = if (vehicle.isTrain) 0.004f else 0.036f
                    for (way in ways) for ((a, b) in way.points.zipWithNext()) {
                        val ax = across(x - a[0]); val az = z - a[1]
                        val dx = b[0] - a[0]; val dz = b[1] - a[1]
                        val t = ((ax * dx + az * dz) / (dx * dx + dz * dz)).coerceIn(0f, 1f)
                        val away = hypot(ax - dx * t, az - dz * t)
                        least = min(least, away)
                        if (away < near) step = min(step, abs(a[4] + (b[4] - a[4]) * t - y))
                    }
                    assertTrue("Seed $seed, ${if (vehicle.isTrain) "train" else "cart"} at $x $z is $least off", least < near)
                    assertTrue("Seed $seed, at $x $z it is $step above or below", step < 0.06f)
                }
            }
        }
        assertTrue("Trains: $trains, carts: $carts", trains > 60 && carts > 40)
    }

    @Test
    fun `where many roads lie side by side they do not tangle, and all stay connected`() {
        val random = Random(11)
        for (n in 0 until 60) {
            val grid = map(isWrapping = n % 2 == 1)
            val field = TerrainField(grid)
            // From here and there to nearly everywhere
            val used = (0 until grid.size).filter { random.nextFloat() < 0.2f + 0.8f * n / 60 }
            val cities = used.filter { random.nextInt(12) == 0 }.toSet()
            val rails = (used - cities).filter { n % 3 == 0 && random.nextBoolean() }.toSet()
            val roads = used.toSet() - cities - rails
            val pieces = WorksProbe.pieces(grid, field, cities, roads, rails)
            val joined = HashMap<Int, HashSet<Int>>()
            for (piece in pieces) for (side in listOf(piece.from, piece.to)) if (side >= 0) joined.getOrPut(piece.tile) { HashSet() }.add(side)
            fun reach(start: Int, next: (Int) -> List<Int>): Set<Int> {
                val seen = hashSetOf(start)
                val open = ArrayDeque(listOf(start))
                while (open.isNotEmpty()) for (tile in next(open.removeFirst())) if (seen.add(tile)) open.add(tile)
                return seen
            }
            for (tile in used) {
                val sides = joined[tile].orEmpty()
                if (tile !in cities) {
                    assertTrue("Map $n: nothing to be seen of the road on $tile", pieces.any { it.tile == tile })
                }
                // Neither three nor four in a ring
                for (side in sides) for (turn in 1..2) {
                    val next = (side + turn) % 6
                    val across = grid.neighbors[tile * 6 + next]
                    if (next !in sides) continue
                    assertTrue("Map $n: a ring of three at $tile", turn == 2 || (side + 2) % 6 !in joined[grid.neighbors[tile * 6 + side]].orEmpty())
                    assertTrue("Map $n: a ring of four at $tile", next !in joined[grid.neighbors[tile * 6 + side]].orEmpty() || side !in joined[across].orEmpty())
                }
                for (side in sides) assertTrue("Map $n: $tile leads to $side, but not back", (side + 3) % 6 in joined.getValue(grid.neighbors[tile * 6 + side]))
            }
            for (tile in used.shuffled(random).take(5)) assertEquals("Map $n: from $tile",
                reach(tile) { at -> (0 until 6).map { grid.neighbors[at * 6 + it] }.filter { it in used } },
                reach(tile) { at -> joined[at].orEmpty().map { grid.neighbors[at * 6 + it] } })
        }
    }

    @Test
    fun `bridges lie on both banks`() {
        var bridges = 0
        var raised = 0
        for (seed in 0 until 40) for (isWrapping in listOf(false, true)) network(isWrapping, seed) { grid, field, cities, roads, rails ->
            val crossings = WorksProbe.crossings(grid, field, cities, roads, rails)
            for (it in crossings) {
                val name = "Seed $seed, side ${it.side} of ${it.tile}: deck at ${it.deck}, bank at ${it.bank}"
                bridges++
                assertTrue("$name, it hangs too low", it.deck > it.bank - 0.06f)
                assertTrue("$name, too steep: ${it.steepness}", it.steepness < 0.56f)
                // Seldom does it end above the bank: in a river bed, or where that is much lower than the other one. Then earth is heaped up to it.
                if (it.deck > it.bank + 0.10f && it.deck > 0.08f) {
                    raised++
                    assertTrue("$name: it ends in the air", it.deck < it.bank + 0.30f)
                    assertTrue("$name: what leads up to it is a wall, ${it.ramp}", it.ramp < 1.3f)
                }
                val other = crossings.first { o -> o.tile == grid.neighbors[it.tile * 6 + it.side] && o.side == (it.side + 3) % 6 }
                assertEquals("$name, seen from the other side", it.otherDeck, other.deck, 0.001f)
            }
        }
        assertTrue("$bridges bridges, $raised of them raised", bridges > 800 && raised < bridges / 20)
    }

    @Test
    fun `ways go around hills or through them`() {
        for (hasRivers in listOf(false, true)) {
            val passes = ArrayList<WorksProbe.Pass>()
            for (seed in 0 until 40) for (isWrapping in listOf(false, true)) network(isWrapping, seed, hills = 2, hasRivers = hasRivers) { grid, field, cities, roads, rails -> passes.addAll(WorksProbe.passes(grid, field, cities, roads, rails)) }
            val steep = passes.filter { !it.isEven }
            val about = "Rivers $hasRivers, ${steep.size} ways"
            assertTrue(about, steep.size > 1000)
            // Railways of 9 and roads of 17 degrees. Hardly ever is there no room for that, between two bridges side by side.
            val tooSteep = passes.filter { it.steepest > if (it.isRail) 0.17f else 0.32f }
            assertTrue("$about: too steep ${tooSteep.map { "${it.tile} ${it.isRail} ${it.steepest}" }}", tooSteep.size <= if (hasRivers) passes.size / 500 else 0)
            if (!hasRivers) for (it in passes) {
                // The ground is level where it runs. Where several ways meet, they need not be equally high just beside that place.
                assertTrue("${it.tile}: the ground differs from its bed by ${it.step}", it.step < if (it.ways == 1) 0.03f else 0.24f)
            }
            // Outside of tunnels, and but for the last bit before an edge, whose middle has to be crossed even if the top is right beside it
            val close = steep.filter { it.summit < 0.19f }
            assertTrue("$about: ${close.size} close to a top", close.size < steep.size * if (hasRivers) 0.06f else 0.02f)
            // Those lie well below it, in a cut
            val over = close.filter { it.below < 0.15f }
            assertTrue("$about: over the top ${over.map { "${it.tile} ${it.summit} ${it.below}" }}", over.size < steep.size * 0.01f)
            assertTrue("$about: tunnels ${passes.count { it.tunnel > 0 }}", passes.count { it.tunnel > 0 } in passes.size / 50..passes.size / 4)
        }
    }

    @Test
    fun `dug up land has no cracks and does not turn into water`() {
        val here = TerrainField.Sample()
        val there = TerrainField.Sample()
        for (seed in 0 until 20) for (isWrapping in listOf(false, true)) network(isWrapping, seed, hills = 2) { grid, field, cities, roads, rails ->
            WorksProbe.pieces(grid, field, cities, roads, rails)
            for (tile in 0 until grid.size) for (side in 0 until 3) {
                val beside = grid.neighbors[tile * 6 + side]
                if (beside < 0) continue
                for (step in 0..8) {
                    val along = (step / 8f - 0.5f) / HexGrid3D.SQRT3
                    val x = grid.x[tile] + HexGrid3D.NEIGHBOR_X[side] / 2 - HexGrid3D.NEIGHBOR_Z[side] * along
                    val z = grid.z[tile] + HexGrid3D.NEIGHBOR_Z[side] / 2 + HexGrid3D.NEIGHBOR_X[side] * along
                    field.sample(tile, x, z, here, heightOnly = true)
                    field.sample(beside, grid.wrapNear(x, grid.x[beside]), z, there, heightOnly = true)
                    val height = here.height
                    val other = there.height
                    // At the corners of the map a river may end without that
                    if (abs(field.naturalHeight(tile, x, z, here) - field.naturalHeight(beside, grid.wrapNear(x, grid.x[beside]), z, there)) < 0.001f)
                        assertEquals("Seed $seed: a crack between $tile and $beside", height, other, 0.004f)
                    field.sample(tile, x, z, there)
                    assertEquals("Seed $seed: another height with colours", height, there.height, 0f)
                    val natural = field.naturalHeight(tile, x, z, there)
                    assertTrue("Seed $seed: $height at the edge of $tile, once $natural", height >= minOf(natural, 0.03f) - 0.001f)
                }
            }
        }
    }

    @Test
    fun `a nation without any technology has ships of the first era`() {
        val civ = TestGame().run {
            makeHexagonalMap(2)
            addCiv()
        }
        civ.tech.era = TechManager().era // The test game gives a first technology to everybody
        assertEquals("What this is about", -1, civ.getEraNumber())
        assertEquals(0, Eras.shown(civ.getEraNumber()))
        assertEquals(0, Eras.shown(null))
        assertEquals(6, Eras.shown(6))
        // Two harbours at opposite ends of a sea
        val grid = map(isWrapping = false, terrain = Constants.coast)
        val tiles = grid.tileMap.tileList
        val cities = listOf(tiles.indices.minByOrNull { grid.x[it] }!!, tiles.indices.maxByOrNull { grid.x[it] }!!)
        for (city in cities) tiles[city].baseTerrain = Constants.grassland
        for (tile in tiles) tile.setTerrainTransients()
        val (lanes, _) = WorksProbe.shipping(grid, TerrainField(grid), cities.toSet(), emptySet(), listOf(0f), eraNumber = civ.getEraNumber())
        assertTrue("No ship sails, so this tests nothing", lanes.isNotEmpty())
    }

    @Test
    fun `ships keep to the open sea, and reach the harbours`() {
        var lanes = 0
        var ships = 0
        for (seed in 0 until 40) {
            val random = Random(seed)
            val grid = map(isWrapping = seed % 2 == 0, terrain = Constants.coast)
            val tiles = grid.tileMap.tileList
            for (tile in tiles) if (random.nextInt(4) == 0) tile.baseTerrain = Constants.grassland
            val ice = tiles.indices.filter { tiles[it].baseTerrain == Constants.coast && random.nextInt(8) == 0 }.toSet()
            for (tile in ice) tiles[tile].addTerrainFeature(Constants.ice)
            for (tile in tiles) tile.setTerrainTransients()
            val cities = tiles.indices.filter { tiles[it].baseTerrain == Constants.grassland }.shuffled(random).take(6).toSet()
            val (found, places) = WorksProbe.shipping(grid, TerrainField(grid), cities, ice, List(60) { it * 3.1f })
            fun check(what: String, x: Float, z: Float, shore: Float) {
                val near = grid.wrapNear(x, (grid.minX + grid.maxX) / 2)
                val tile = grid.tileAt(near, z)
                assertTrue("Seed $seed: $what off the map", tile >= 0)
                // Never even near the middle of any other tile
                if (tiles[tile].baseTerrain == Constants.coast && tile !in ice) return
                val dx = grid.wrapNear(near, grid.x[tile]) - grid.x[tile]
                assertTrue("Seed $seed: $what on land or ice", kotlin.math.hypot(dx, z - grid.z[tile]) > HexGrid3D.HALF_ROW - shore)
            }
            lanes += found.size
            for (lane in found) for ((x, z) in lane) check("A lane", x, z, 0.02f)
            for (place in places) if (place != null) { ships++; check("A ship", place.first, place.second, 0.12f) }
        }
        assertTrue("$lanes lanes, $ships ships", lanes > 40 && ships > 1000)
    }

    /** An archipelago: three islands with a city each */
    private fun islands(action: (HexGrid3D, List<Int>) -> Unit) {
        val grid = map(terrain = Constants.coast)
        val tiles = grid.tileMap.tileList
        val cities = listOf(-5f, 0f, 5f).map { x -> tiles.indices.minByOrNull { abs(grid.x[it] - x) + abs(grid.z[it]) }!! }
        for (city in cities) tiles[city].baseTerrain = Constants.grassland
        for (tile in tiles) tile.setTerrainTransients()
        action(grid, cities)
    }

    /** It once took a harbour that had opened for one that was not there, and the 3D map failed. Every number of sea tiles hid other changes. */
    @Test
    fun `ships notice when harbours open and close`() = islands { grid, (a, b, c) ->
        val lanes = WorksProbe.harboursOverTime(grid, TerrainField(grid), setOf(a, b, c), listOf(setOf(a, b), setOf(b, c), setOf(a, b, c), setOf(c), emptySet(), setOf(a, c)))
        assertEquals(listOf(1, 1, 3, 0, 0, 1), lanes)
    }

    @Test
    fun `nations that trade send each other ships`() = islands { grid, (a, b, c) ->
        val field = TerrainField(grid)
        val nations = mapOf(a to "Us", b to "Them", c to "Others")
        fun lanes(ports: Set<Int>, capitals: Set<Int>, home: String?, vararg partners: String) = WorksProbe.overseas(grid, field, nations, ports, capitals, home, partners.toList())
        // One with their flag, one with ours, and nothing for those we have no trade with
        assertEquals(listOf(a to b) to mapOf("Us" to 1, "Them" to 1, "Others" to 0), lanes(emptySet(), setOf(a, b, c), "Us", "Them"))
        assertEquals(setOf(a to b, a to c), lanes(emptySet(), setOf(a, b, c), "Us", "Others", "Them").first.toSet())
        // Harbours do where the capital lies inland
        assertEquals(listOf(a to c), lanes(setOf(a, c), setOf(b), "Us", "Others").first)
        // Nowhere to land, nobody we know of
        assertTrue(lanes(setOf(a), setOf(c), "Us", "Them").first.isEmpty())
        assertTrue(lanes(setOf(a), setOf(c), "Us", "Atlantis").first.isEmpty())
        assertTrue(lanes(emptySet(), setOf(a, b, c), null).first.isEmpty())
    }

    @Test
    fun `if something is wrong with the traffic there is none, and nothing else happens`() = islands { grid, (a, b, c) ->
        assertEquals(listOf(1, null, null), WorksProbe.harboursOverTime(grid, TerrainField(grid), setOf(a, b, c), listOf(setOf(a, b), setOf(b, c), setOf(a, b)), failsAt = 1))
    }

    @Test
    fun `from high above nothing has more faces than before, and nothing is lost`() {
        for ((name, faces, isInOrder) in WorksProbe.faces()) {
            val (far, distant) = faces
            assertTrue("$name: $far, $distant", distant <= far && distant <= 34 && (distant > 0 || far == 0) && isInOrder)
        }
    }

    @Test
    fun `nobody gets over a road that is torn up`() {
        val grid = map()
        val field = TerrainField(grid)
        val line = ArrayList<Int>().apply { add((0 until grid.size).first { abs(grid.z[it]) < 1f && grid.x[it] > grid.maxX - 3f }) }
        while (line.size < 6) intArrayOf(3, 2).map { grid.neighbors[line.last() * 6 + it] }.filter { it >= 0 && it !in line }.minByOrNull { abs(grid.z[it]) }!!.let { line.add(it) }
        val ends = setOf(line.first(), line.last())
        for (rails in listOf(emptySet(), line.toSet())) {
            assertTrue(WorksProbe.traffic(grid, field, ends, line.toSet(), rails, 5, listOf(0f)).isNotEmpty())
            assertTrue(WorksProbe.traffic(grid, field, ends, line.toSet(), rails, 5, listOf(0f), broken = setOf(line[2])).isEmpty())
        }
    }

    @Test
    fun `nobody builds on a road`() {
        val grid = map()
        val field = TerrainField(grid)
        val tile = inner(grid)
        val random = Random(3)
        val counts = HashMap<String, IntArray>()
        for (n in 0 until 40) {
            val roads = (0 until 6).shuffled(random).take(1 + n % 3).map { grid.neighbors[tile * 6 + it] }.toSet() + tile
            for (improvement in improvements) {
                val (blocked, all) = WorksProbe.onRoad(grid, field, tile, improvement, cultures.random(random), n % 8, roads) ?: continue
                counts.getOrPut(improvement) { IntArray(2) }.let { it[0] += blocked; it[1] += all }
            }
        }
        for ((name, count) in counts) assertTrue("$name: ${count[0]} of ${count[1]} on a road", count[0] == 0)
    }

    @Test
    fun `roads and railways run on without a bend or a step and stay dry`() {
        for (seed in 0 until 30) for (isWrapping in listOf(false, true)) network(isWrapping, seed) { grid, field, cities, roads, rails ->
            val pieces = WorksProbe.pieces(grid, field, cities, roads, rails)
            for (piece in pieces) {
                for ((a, b) in piece.points.zipWithNext()) assertTrue("Seed $seed: a bend in ${piece.tile}, from ${piece.from} to ${piece.to}: ${a[2] * b[2] + a[3] * b[3]}, hill ${field.isHill(piece.tile)}", a[2] * b[2] + a[3] * b[3] > 0.80f)
                for (point in piece.points) {
                    if (point[5] > 0f) continue // in a tunnel
                    val (x, z, _, _, y) = point
                    val tile = Countryside(grid).tileAt(x, z)
                    if (tile < 0) continue
                    val land = field.surfaceHeight(tile, grid.wrapNear(x, grid.x[tile]), z, TerrainField.Sample())
                    assertTrue("Seed $seed: ${piece.tile}, from ${piece.from} to ${piece.to} at $y is under water at $x $z", y > 0.005f)
                    assertTrue("Seed $seed: ${piece.tile} lies $y, but the land $land", y > land - 0.10f)
                }
                for ((side, end, sign) in listOf(Triple(piece.from, piece.points.first(), -1), Triple(piece.to, piece.points.last(), 1))) if (side >= 0) {
                    // Over the middle of the edge, in the direction and as high as the one on the other side. Railways slant there, and roads from hill to hill.
                    val beside = grid.neighbors[piece.tile * 6 + side]
                    val length = hypot(HexGrid3D.NEIGHBOR_X[side], HexGrid3D.NEIGHBOR_Z[side])
                    val across = sign * (HexGrid3D.NEIGHBOR_X[side] * end[2] + HexGrid3D.NEIGHBOR_Z[side] * end[3]) / length
                    assertTrue("Seed $seed: ${piece.tile} over $side at $across", across > if (piece.isRail || field.isHill(piece.tile) && field.isHill(beside)) 0.85f else 0.999f)
                    val others = pieces.filter { it.tile == beside && it.isRail == piece.isRail }.flatMap { listOf(it.from to it.points.first(), it.to to it.points.last()) }.filter { it.first == (side + 3) % 6 }
                    // A road stops before a hill where all it could reach is a railway in a tunnel
                    val isLost = !piece.isRail && field.isHill(beside) && pieces.any { it.tile == beside && it.isRail && it.points.any { point -> point[5] == 1f } }
                    assertTrue("Seed $seed: nothing goes on from ${piece.tile} into $beside", others.isNotEmpty() || isLost)
                    for ((_, other) in others) assertEquals("Seed $seed: a bend between ${piece.tile} and $beside, rail ${piece.isRail}, cities ${piece.tile in cities} ${beside in cities}, hills ${field.isHill(piece.tile)} ${field.isHill(beside)}, river ${field.hasRiverOn(piece.tile, side)}", 1f, abs(end[2] * other[2] + end[3] * other[3]), 0.001f)
                    for ((_, other) in others) assertEquals("Seed $seed: a step between ${piece.tile} and $beside, rail ${piece.isRail}, cities ${piece.tile in cities} ${beside in cities}, hills ${field.isHill(piece.tile)} ${field.isHill(beside)}, river ${field.hasRiverOn(piece.tile, side)}", end[4], other[4], 0.02f)
                }
            }
        }
    }

    @Test
    fun `lines swing through the hills instead of turning at every edge`() {
        for (isRail in listOf(true, false)) {
            val tightest = ArrayList<Float>()
            for (seed in 0 until 60) network(seed % 2 == 0, seed, hills = 2, hasRivers = false) { grid, field, cities, roads, rails ->
                val pieces = WorksProbe.pieces(grid, field, cities, roads, rails).filter { it.isRail == isRail && it.tile !in cities }
                val single = pieces.groupBy { it.tile }.filterValues { it.size == 1 && it[0].from >= 0 && it[0].to >= 0 }.mapValues { it.value[0] }
                for (piece in single.values) if (field.isHill(piece.tile)) {
                    // Where the next tile is a town, or has a junction, there is less room
                    if (listOf(piece.from, piece.to).any { grid.neighbors[piece.tile * 6 + it] !in single }) continue
                    var least = 9f
                    for ((a, b) in piece.points.zipWithNext()) {
                        val angle = kotlin.math.acos((a[2] * b[2] + a[3] * b[3]).coerceIn(-1f, 1f))
                        least = minOf(least, hypot(a[0] - b[0], a[1] - b[1]) / max(angle, 1e-4f))
                    }
                    tightest.add(least)
                }
            }
            tightest.sort()
            val (tenth, half) = tightest[tightest.size / 10] to tightest[tightest.size / 2]
// It was 0.10 and 0.13 while all of them had to go straight across
            val about = "rail $isRail: ${tightest.size} lines, radius of the tightest tenth $tenth, of half $half"
            assertTrue(about, tightest.size > 20 && tenth > (if (isRail) 0.15f else 0.11f) && half > if (isRail) 0.28f else 0.22f)
        }
    }

    @Test
    fun `a building site grows with every step`() {
        val grid = map()
        val field = TerrainField(grid)
        val tile = inner(grid)
        for (improvement in listOf("Farm", "Pasture", "Plantation", "Mine", "Quarry", "Lumber mill", "Camp", "Trading post", "Fort", "Oil well", "Terrace farm", "Polder")) for ((culture, era) in listOf("Egypt" to 0, "NorthEurope" to 3, "America" to 6)) {
            val looks = listOf(0.1f, 0.5f, 0.8f, 1f).map { WorksProbe.build(grid, field, tile, improvement, null, culture, era, progress = it)!! }
            assertEquals("$improvement, $culture", 4, looks.map { it.fingerprint }.distinct().size)
            assertTrue("$improvement, $culture: ${looks.map { it.near }}", looks.all { it.near <= 8000 && it.far <= 2000 })
        }
        assertNull(WorksProbe.build(grid, field, tile, "Moon base", null, "Egypt", 7, progress = 0.1f))
    }

    @Test
    fun `nobody is at work where the city sends nobody`() {
        val grid = map()
        val field = TerrainField(grid)
        for (improvement in listOf("Farm", "Mine", "Quarry", "Lumber mill", "Trading post")) {
            assertTrue(improvement, WorksProbe.movingParts(grid, field, inner(grid), improvement, null, "NorthEurope", 1, false, listOf(0f)).isNotEmpty())
            assertTrue(improvement, WorksProbe.movingParts(grid, field, inner(grid), improvement, null, "NorthEurope", 1, false, listOf(0f), isWorked = false).isEmpty())
        }
    }

    @Test
    fun `improvements stay within what a phone can draw`() {
        val grid = map()
        val field = TerrainField(grid)
        val tile = inner(grid)
        val table = StringBuilder()
        for (improvement in improvements) {
            val built = cultures.flatMap { culture -> (0..7).map { WorksProbe.build(grid, field, tile, improvement, null, culture, it)!! } }
            table.appendLine("%-18s near %5d to %5d, far %5d to %5d, ground up to %4d".format(improvement, built.minOf { it.near }, built.maxOf { it.near }, built.minOf { it.far }, built.maxOf { it.far }, built.maxOf { it.ground }))
            assertTrue("$improvement from near", built.maxOf { it.near } <= 8000)
            assertTrue("$improvement from afar", built.maxOf { it.far } <= 2000)
        }
        val camps = WorksProbe.lands.map { WorksProbe.buildWild(grid, field, tile, it, 2) }
        val ruins = WorksProbe.lands.flatMap { land -> (0 until grid.size).map { WorksProbe.buildWild(grid, field, it, land, null) } }
        val burnt = listOf(false, true).map { WorksProbe.build(grid, field, tile, "City ruins", null, "Egypt", 0, isDesert = it)!! }
        for ((name, built) in listOf("Barbarian camp" to camps, "Ancient ruins" to ruins, "City ruins" to burnt)) {
            table.appendLine("%-18s near %5d to %5d, far %5d to %5d, ground up to %4d".format(name, built.minOf { it.near }, built.maxOf { it.near }, built.minOf { it.far }, built.maxOf { it.far }, built.maxOf { it.ground }))
            assertTrue("$name from near", built.maxOf { it.near } <= 8000)
            assertTrue("$name from afar", built.maxOf { it.far } <= 2000)
        }
        // What each costs, for the documentation
        System.getenv("WORKS_TABLE")?.let { File(it).writeText(table.toString()) }
    }
}
