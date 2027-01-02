package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Wonders
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.JsonReader
import com.unciv.Constants
import com.unciv.logic.map.HexMath
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.TileMap
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.minimap.MinimapViewFrame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Fight3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DCamera
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DShaders
import com.unciv.ui.screens.worldscreen.worldmap.map3d.PerformanceReport
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Trace
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Weapon
import com.unciv.ui.screens.worldscreen.worldmap.map3d.WorkBeat
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModelLookup
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import java.io.File
import org.junit.Assume.assumeTrue
import com.unciv.UncivGame
import com.unciv.logic.files.UncivFiles
import com.unciv.models.metadata.GameSettings
import com.unciv.logic.map.tile.Tile
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WorksProbe
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.sin
import kotlin.math.cos
import kotlin.math.PI
import kotlin.random.Random

@RunWith(GdxTestRunner::class)
class Map3DTests {
    private val ruleset = TestGame().ruleset

    /** A world with every kind of terrain and some rivers, in no order at all */
    private fun chaoticMap(worldWrap: Boolean): TileMap {
        val tileMap = TileMap(16, 12, ruleset, worldWrap)
        tileMap.mapParameters.apply {
            shape = MapShape.rectangular
            mapSize = MapSize(16, 12)
            this.worldWrap = worldWrap
        }
        val random = Random(1)
        val terrains = listOf(Constants.ocean, Constants.coast, Constants.grassland, Constants.desert, Constants.mountain, Constants.snow)
        for (tile in tileMap.values) {
            tile.baseTerrain = terrains.random(random)
            tile.hasBottomRiver = random.nextInt(3) == 0
            tile.hasBottomLeftRiver = random.nextInt(3) == 0
            tile.hasBottomRightRiver = random.nextInt(3) == 0
        }
        tileMap.setTransients(ruleset)
        for (tile in tileMap.values)
            if (tile.isLand && random.nextInt(3) == 0) tile.addTerrainFeature(Constants.hill)
        return tileMap
    }

    @Test
    fun `tile positions match the 2D map`() {
        val tileMap = chaoticMap(false)
        val grid = HexGrid3D(tileMap)
        for (tile in tileMap.values) {
            val expected = HexMath.hex2WorldCoords(tile.position)
            assertEquals(expected.x, grid.x[tile.zeroBasedIndex], 0.001f)
            assertEquals(-expected.y, grid.z[tile.zeroBasedIndex], 0.001f)
        }
    }

    @Test
    fun `every point inside a hexagon belongs to its tile`() {
        val grid = HexGrid3D(chaoticMap(false))
        for (i in 0 until grid.size) for (corner in 0 until 6) {
            val x = grid.x[i] + HexGrid3D.CORNER_X[corner] * 0.97f
            val z = grid.z[i] + HexGrid3D.CORNER_Z[corner] * 0.97f
            assertEquals(i, grid.tileAt(x, z))
        }
        assertEquals(-1, grid.tileAt(grid.maxX + 5f, 0f))
    }

    @Test
    fun `every tile has its own texel`() {
        val grid = HexGrid3D(chaoticMap(false))
        assertEquals(grid.size, (0 until grid.size).map { grid.column[it] to grid.row[it] }.distinct().size)
        assertTrue((0 until grid.size).all { grid.column[it] in 0 until grid.columns && grid.row[it] in 0 until grid.rows })
    }

    @Test
    fun `neighbouring tiles agree on the land along their shared edge`() = assertNoSeams(chaoticMap(false))

    @Test
    fun `there is no seam where the world wraps around`() = assertNoSeams(chaoticMap(true))

    private fun assertNoSeams(tileMap: TileMap) {
        val grid = HexGrid3D(tileMap)
        val field = TerrainField(grid)
        val here = TerrainField.Sample()
        val there = TerrainField.Sample()
        var wrapped = 0
        for (i in 0 until grid.size) for (k in 0 until 6) {
            val neighbor = grid.neighbors[i * 6 + k]
            if (neighbor < 0) continue
            // The map may end differently for each of the two; only the inside has to match
            if ((0 until 6).any { grid.neighbors[i * 6 + it] < 0 || grid.neighbors[neighbor * 6 + it] < 0 }) continue
            val offsetX = grid.x[neighbor] - (grid.x[i] + HexGrid3D.NEIGHBOR_X[k])
            if (offsetX != 0f) wrapped++
            for (step in 0..6) {
                val t = step / 6f
                val x = grid.x[i] + HexGrid3D.CORNER_X[k] * (1 - t) + HexGrid3D.CORNER_X[(k + 1) % 6] * t
                val z = grid.z[i] + HexGrid3D.CORNER_Z[k] * (1 - t) + HexGrid3D.CORNER_Z[(k + 1) % 6] * t
                field.sample(i, x, z, here)
                field.sample(neighbor, x + offsetX, z, there)
                assertEquals("height", here.height, there.height, 0.002f)
                assertEquals("red", here.r, there.r, 0.002f)
                assertEquals("river", here.river, there.river, 0.01f)
            }
        }
        assertEquals(grid.wrapWidth > 0f, wrapped > 0)
    }

    @Test
    fun `tapping where a point is drawn finds that point`() {
        val camera = Map3DCamera()
        val view = Vector2()
        val found = Vector3()
        for (zoom in listOf(20f, 40f, 80f)) {
            camera.update(12f, -7f, 1000f, 460f, zoom)
            for (viewX in 100..900 step 200) for (viewY in 60..400 step 85) {
                camera.pick(viewX.toFloat(), viewY.toFloat(), found) { _, _ -> 0f }
                assertEquals(0f, found.y, 0.001f)
                camera.project(found.x, found.y, found.z, view)
                assertEquals(viewX.toFloat(), view.x, 0.5f)
                assertEquals(viewY.toFloat(), view.y, 0.5f)
                assertTrue(camera.isVisible(found.x, found.z, 0f))
            }
        }
    }

    @Test
    fun `zoom means the same as on the 2D map at the centre of the view`() {
        val camera = Map3DCamera()
        camera.update(0f, 0f, 1000f, 460f, 40f)
        assertEquals(500f, camera.project(0f, 0f, 0f, Vector2()).x, 0.1f)
        assertEquals(230f, camera.project(0f, 0f, 0f, Vector2()).y, 0.1f)
        assertEquals(540f, camera.project(1f, 0f, 0f, Vector2()).x, 0.1f)
    }

    @Test
    fun `things far behind the centre of the view look smaller by as much as the camera says`() {
        val camera = Map3DCamera()
        camera.update(3f, -2f, 1000f, 460f, 40f)
        for (z in listOf(-9f, -2f, 1f)) {
            val width = camera.project(3.1f, 0f, z, Vector2()).x - camera.project(2.9f, 0f, z, Vector2()).x
            assertEquals(width / (0.2f * 40f), camera.sizeAt(z), 0.01f)
        }
        assertTrue(camera.sizeAt(-9f) < 1f && camera.sizeAt(1f) > 1f)
    }

    @Test
    fun `mountains hide what is behind them from a tap`() {
        val camera = Map3DCamera()
        camera.update(0f, 0f, 1000f, 460f, 40f)
        val behind = camera.project(0f, 0f, -1.2f, Vector2())
        val found = camera.pick(behind.x, behind.y, Vector3()) { _, z -> if (z in -1f..1f) 1.2f else 0f }
        assertTrue("Found ${found.z}", found.z >= -1f)
    }

    @Test
    fun `unit models fall back from nation to culture to generic to the replaced unit`() {
        val files = hashSetOf("Warrior", "Warrior-Egypt", "Warrior-EastAsia", "Tank", "Tank-European")
        val lookup = UnitModelLookup(files::contains, hashMapOf("China" to "EastAsia", "Egypt" to "Africa")::get)
        assertEquals("Warrior-Egypt", lookup.find("Warrior", "Egypt", "", null))
        assertEquals("Warrior-EastAsia", lookup.find("Warrior", "China", "", null))
        assertEquals("Warrior", lookup.find("Warrior", "Rome", "", null))
        assertEquals("A ruleset's own style wins", "Tank-European", lookup.find("Tank", "China", "European", null))
        assertEquals("Warrior-Egypt", lookup.find("Jaguar", "Egypt", "", "Warrior"))
        assertNull(lookup.find("Archer", "Egypt", "", null))
    }

    @Test
    fun `civilians and generals dress for their time`() {
        val files = hashSetOf("Worker", "Worker-EastAsia", "Worker-Steppe", "Worker-Industrial", "Worker-Industrial-EastAsia", "Worker-Modern", "Great General", "Great General-Modern", "Great General-Modern-China", "Khan",
            "Work Boats", "Work Boats-Industrial", "Work Boats-Modern", "Great Prophet", "Great Prophet-Modern", "Inquisitor", "Inquisitor-Industrial")
        val lookup = UnitModelLookup(files::contains, hashMapOf("China" to "EastAsia", "Mongolia" to "Steppe")::get)
        assertEquals("Worker-EastAsia", lookup.find("Worker", "China", "", null, era = 3))
        assertEquals("Worker-Industrial-EastAsia", lookup.find("Worker", "China", "", null, era = 4))
        assertEquals("A hard hat from the Modern era on", "Worker-Modern", lookup.find("Worker", "China", "", null, era = 5))
        assertEquals("The nearest there is", "Worker-Industrial-EastAsia", lookup.find("Worker", "Mongolia", "", null, era = 4))
        assertEquals("Worker-Modern", lookup.find("Worker", "China", "", null, era = 8))
        assertEquals("No model for that time yet", "Great General", lookup.find("Great General", "Rome", "", null, era = 3))
        assertEquals("Great General-Modern-China", lookup.find("Great General", "China", "", null, era = 5))
        assertEquals("Khan", lookup.find("Khan", "Mongolia", "", "Great General", era = 6))
        assertEquals("Work Boats-Industrial", lookup.find("Work Boats", "Rome", "", null, era = 4))
        assertEquals("Work Boats-Modern", lookup.find("Work Boats", "Rome", "", null, era = 7))
        assertEquals("Great Prophet", lookup.find("Great Prophet", "Rome", "", null, era = 4))
        assertEquals("Inquisitor-Industrial", lookup.find("Inquisitor", "Rome", "", null, era = 8))
    }

    @Test
    fun `great people of every nation and era find a fitting model`() {
        val files = Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION).mapTo(HashSet()) { it.nameWithoutExtension() }
        val cultures = JsonReader().parse(Gdx.files.internal("Models3D/Cultures.json")).flatMap { culture -> culture.map { it.asString() to culture.name } }.toMap()
        val lookup = UnitModelLookup(files::contains, cultures::get)
        fun general(nation: String) = (0..7).map { lookup.find("Great General", nation, "", null, it)!!.removePrefix("Great General").removePrefix("-") }
        assertEquals(listOf("", "", "Medieval", "Renaissance", "Industrial", "Modern", "Modern", "Modern"), general("Rome"))
        assertEquals(listOf("NorthEurope", "NorthEurope", "Medieval", "Renaissance", "Industrial-Germany", "Modern-Germany"), general("Germany").take(6))
        assertEquals(listOf("EastAsia", "EastAsia", "Medieval-Japan", "Renaissance-Japan", "Industrial-Japan", "Modern-Japan"), general("Japan").take(6))
        assertEquals("No knights in Mexico, and no horses", listOf("Mesoamerica", "Mesoamerica", "Mesoamerica", "Mesoamerica", "Industrial-Andes", "Modern-Andes"), general("Aztecs").take(6))
        assertEquals("Of a mod", "Great General-Medieval", lookup.find("Great General", "Atlantis", "", null, 2))
        assertEquals("Of a mod", "Great General-Medieval", lookup.find("Great General", "Atlantis", "Lost continents", null, 2))
        assertEquals("Great Artist-Renaissance", lookup.find("Great Artist", "France", "", null, 3))
        assertEquals("Great Artist-EastAsia", lookup.find("Great Artist", "China", "", null, 3))
        assertEquals("Great Admiral-Medieval", lookup.find("Great Admiral", "China", "", null, 2))
    }

    /** In playtest 11 one unit without a height took the flags of all others and the names of cities with it */
    @Test
    fun `there is ground everywhere on the map of a long game, with its roads and railways`() {
        val save = listOf("", "../", "../../").map { File("${it}docs/ios-port/screenshots/playtest11/America-281-turns.save") }.firstOrNull { it.exists() }
        assumeTrue("The save is not there", save != null)
        UncivGame.Current = UncivGame()
        UncivGame.Current.settings = GameSettings()
        val tileMap = UncivFiles.gameInfoFromString(save!!.readText()).tileMap
        val grid = HexGrid3D(tileMap)
        val field = TerrainField(grid)
        val tiles = tileMap.tileList
        fun where(isSo: (Tile) -> Boolean) = tiles.filter(isSo).mapTo(HashSet()) { it.zeroBasedIndex }
        val cities = where { it.isCityCenter() }
        WorksProbe.crossings(grid, field, cities, where { it.roadStatus == RoadStatus.Road } - cities, where { it.roadStatus == RoadStatus.Railroad } - cities) // digs, too
        val sample = TerrainField.Sample()
        for (tile in 0 until grid.size) for (ring in 0..6) for (step in 0 until 12) {
            val angle = step * PI.toFloat() / 6
            val x = grid.x[tile] + cos(angle) * ring * 0.2f
            val z = grid.z[tile] + sin(angle) * ring * 0.2f
            assertTrue("Tile ${tiles[tile].position}, $ring rings out", field.surfaceHeight(tile, x, z, sample).isFinite())
            assertTrue(field.sampleBeyond(x, z, sample, heightOnly = true) && sample.height.isFinite())
        }
        // By rail in one go: asked from the tile it left, long after it has left it
        val start = tiles.first { it.position.x == -9 && it.position.y == 12 }.zeroBasedIndex
        for (step in 0..40) assertTrue(field.surfaceHeight(start, grid.x[start] - step * 0.4f, grid.z[start] - step * 0.3f, sample).isFinite())
    }

    /** Asked for three times: neither roads, nor railways, nor the trodden tracks of farmers and miners go over a hilltop */
    @Test
    fun `no way of any kind climbs over a hill`() {
        for (name in listOf("playtest12/T281air.save", "playtest13/T281spain.save")) {
            val save = listOf("", "../", "../../").map { File("${it}docs/ios-port/screenshots/$name") }.firstOrNull { it.exists() }
            assumeTrue("$name is not there", save != null)
            UncivGame.Current = UncivGame()
            UncivGame.Current.settings = GameSettings()
            val tileMap = UncivFiles.gameInfoFromString(save!!.readText()).tileMap
            val grid = HexGrid3D(tileMap)
            val tiles = tileMap.tileList
            val kinds = tiles.map { if (it.isCityCenter()) "City" else if (it.roadStatus == RoadStatus.Railroad) "Rail" else if (it.roadStatus == RoadStatus.Road) "Road" else null }
            val climbs = WorksProbe.climbs(grid, TerrainField(grid), kinds) { tiles[it].improvement != null && tiles[it].isLand && !tiles[it].isCityCenter() }
            // Rise per length, and how much higher than the higher one of its ends it may come. The top of a hill is some 0.4 higher than the land around it.
            for ((kind, slope, rise) in listOf(Triple("rail", 0.17f, 0.09f), Triple("road", 0.31f, 0.09f), Triple("track", 0.48f, 0.06f))) {
                val all = climbs.filter { it.kind == kind }
                assertTrue("$name: only ${all.size} of $kind", all.size > 20 && all.any { tiles[it.tile].isHill() })
                for (climb in all) assertTrue("$name: a $kind at ${tiles[climb.tile].position}, slope ${climb.slope}, ${climb.rise} above its ends", climb.slope <= slope && climb.rise <= rise)
            }
        }
    }

    @Test
    fun `models unused for longest are freed first, and never those in view`() {
        class Loaded(val name: String, val bytes: Int, val lastUse: Int)
        fun freed(budget: Long, vararg loaded: Loaded) = UnitModels.leastRecent(loaded.toList(), 100, budget, { it.bytes }, { it.lastUse }).map { it.name }
        val old = Loaded("old", 10, 3)
        val older = Loaded("older", 10, 2)
        val recent = Loaded("recent", 10, 98)
        val inView = Loaded("in view", 50, 99)
        assertEquals("All fit", emptyList<String>(), freed(80, old, older, recent, inView))
        assertEquals("No more than needed", listOf("older"), freed(70, old, older, recent, inView))
        assertEquals(listOf("older", "old", "recent"), freed(10, old, older, recent, inView))
        assertEquals("Nothing to be gained from one already freed", listOf("old"), freed(50, Loaded("gone", 0, 1), old, inView))
    }

    @Test
    fun `speed is reported once per quality, from consecutive frames only`() {
        val lines = ArrayList<String>()
        val report = PerformanceReport { lines.add(it) }
        fun frames(count: Int, isBusy: Boolean, interval: Float, quality: Map3DQuality = Map3DQuality.Full) =
            repeat(count) { report.addFrame(isBusy, false, 1_000_000L, quality, "stats", interval) }
        frames(500, false, 0.07f)
        assertTrue("Idle frames are no measure of speed", lines.isEmpty())
        frames(1, true, 9f) // the first touch comes after a pause
        frames(PerformanceReport.FRAMES, true, 0.02f)
        assertEquals(1, lines.size)
        assertTrue(lines[0], lines[0].startsWith("quality Full: 20.0 ms") || lines[0].startsWith("quality Full: 19.9 ms"))
        frames(1000, true, 0.02f)
        assertEquals(1, lines.size)
        frames(PerformanceReport.FRAMES + 1, true, 0.01f, Map3DQuality.Economy)
        assertEquals(2, lines.size)
    }

    @Test
    fun `shipped models keep to the rules in the architecture document`() {
        val names = JsonReader().parse(Gdx.files.internal("Models3D/Cultures.json"))
        val nations = names.flatMap { culture -> culture.map { it.asString() } }
        assertEquals("Each nation has one culture", nations.size, nations.distinct().size)
        assertEquals("Every playable nation has a culture", emptyList<String>(), ruleset.nations.values.filter { it.isMajorCiv }.map { it.name } - nations)

        val models = Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION)
        assertTrue(models.isNotEmpty())
        for (file in models) {
            val data = PackedModel.load(file)
            val figures = data.nodes.count { it.id.startsWith("slot") }
            // What its people show, each in an outfit of their own; what is stored has the others, too
            val far = data.meshes[0]
            val indices = far.parts.single().indices
            val shown = (0..2).maxOf { k -> (indices.indices step 3).count { t ->
                val mask = (java.lang.Float.floatToRawIntBits(far.vertices[(indices[t].toInt() and 0xFFFF) * 7 + 5]) ushr 24) shr 3
                mask == 0 || mask shr k and 1 != 0
            } }
            assertTrue(file.name(), figures * shown <= 4500)
            assertTrue(file.name(), (if (PackedModel.stretches(far.vertices, indices) != null) 1 else figures) * indices.size / 3 <= 7200)
            if (PackedModel.hasDetail(file)) {
                val detail = PackedModel.loadDetail(file)
                // People made one by one are all in it, each once
                val drawn = if (PackedModel.stretches(detail.vertices, detail.parts.single().indices) != null) 1 else figures
                assertTrue(file.name(), drawn * detail.parts.single().indices.size / 3 <= 45000)
                assertTrue(file.name(), detail.vertices.none { it.isNaN() })
            }
            assertTrue(file.name(), data.nodes.first { it.id == "figure" }.parts.all { it.bones.size <= Map3DShaders.MAX_BONES })
            val clips = data.animations.map { it.id }.toSet()
            assertEquals(file.name(), emptySet<String>(), setOf("idle", "walk", "attack", "hit", "die") - clips)
            assertEquals(file.name(), emptySet<String>(), clips - setOf("idle", "walk", "attack", "hit", "die", "idle2", "idle3", "walk2", "walk3", "guard", "rest", "rest2", "gait0", "gait1", "gait2", "gait3"))
        }

        val modelled = models.map { it.nameWithoutExtension() }
        for (culture in names) for (unit in listOf("Settler", "Worker", "Scout", "Warrior", "Archer", "Spearman"))
            assertTrue("$unit-${culture.name}", "$unit-${culture.name}" in modelled)
        assertEquals("Every unit has a model of its own", emptyList<String>(), ruleset.units.keys.filterNot { it in modelled })
    }

    private fun outcome(toAttacker: Int = 0, toDefender: Int = 10, isRanged: Boolean = false) = Fight3D.Outcome(
        toAttacker, toDefender, attackerDies = false, defenderDies = false, isRanged = isRanged, advances = false, isGunpowder = false
    )

    /** Seconds from the start until the defender is hit, the attacker is hit (or null) and all is over */
    private fun playFight(outcome: Fight3D.Outcome, way: Int = 1): Triple<Float, Float?, Float> {
        val fight = Fight3D(null, null, 0, 1)
        fight.begin(outcome, FloatArray(way) { 1.5f * it }, FloatArray(way), 1.5f * way, 0f)
        var seconds = 0f
        var defenderHit: Float? = null
        var attackerHit: Float? = null
        do {
            if (defenderHit == null && fight.hasDefenderBeenHit) defenderHit = seconds
            if (attackerHit == null && fight.hasAttackerBeenHit) attackerHit = seconds
            seconds += 0.02f
        } while (fight.advance(0.02f) && seconds < 20f)
        return Triple(defenderHit!!, attackerHit, seconds)
    }

    @Test
    fun `in a fight blows land after the swing and before the end`() {
        val (hit, answer, end) = playFight(outcome(toAttacker = 5))
        assertTrue(hit >= Fight3D.STRIKE_AT)
        assertTrue(answer!! > hit)
        assertTrue(end > answer && end < 5f)
        assertNull(playFight(outcome(isRanged = true)).second)
        assertTrue(playFight(outcome(isRanged = true)).first > 0.2f)
        // First it has to get there
        assertTrue(playFight(outcome(), way = 3).first > playFight(outcome()).first + 0.5f)
    }

    @Test
    fun `big guns are seen to fire before anything is hit, and swords are not`() {
        fun outcome(weapon: Weapon, answer: Weapon) = Fight3D.Outcome(
            10, 10, attackerDies = false, defenderDies = false, isRanged = false, advances = false, isGunpowder = true, weapon = weapon, answer = answer
        )
        val duel = Fight3D(null, null, 0, 1)
        duel.begin(outcome(Weapon.Shell, Weapon.Shell), floatArrayOf(0f), floatArrayOf(0f), 1.5f, 0f)
        var hasFired = false
        var hasAnswered = false
        do {
            if (duel.hasDefenderBeenHit && !hasFired) fail("Hit by a shot that nobody saw")
            if (duel.hasAttackerBeenHit && !hasAnswered) fail("Answered by a shot that nobody saw")
            if (duel.hasFired && duel.shotProgress in 0.2f..0.8f) hasFired = true
            if (duel.isAnswering && duel.answerProgress(0f) in 0.2f..0.8f) hasAnswered = true
        } while (duel.advance(0.02f))
        assertTrue(hasFired && hasAnswered)

        val brawl = Fight3D(null, null, 0, 1)
        brawl.begin(outcome(Weapon.Blade, Weapon.Blade), floatArrayOf(0f), floatArrayOf(0f), 1.5f, 0f)
        do assertTrue(!brawl.isShooting && !brawl.isAnswering) while (brawl.advance(0.05f))
    }

    @Test
    fun `what a fight leaves on the ground fades and is gone`() {
        val crater = Trace(Trace.Kind.Crater, 0, 0f, 0f, 1f, 0f, turn = 10)
        assertEquals(1f, crater.freshness(10), 0.001f)
        assertTrue(crater.freshness(11) in 0.1f..0.9f)
        assertEquals(0f, crater.freshness(10 + Trace.Kind.Crater.turns), 0.001f)
        assertEquals(0f, crater.freshness(500), 0.001f)
    }

    @Test
    fun `workers strike again and again with a pause in between`() {
        for (seed in listOf(0, 7, 12345)) {
            val moments = (0 until 400).map { WorkBeat.swing(it * 0.05f, seed) }
            assertTrue("They never rest", moments.any { it < 0f })
            assertTrue(moments.all { it < Fight3D.STRIKE_SECONDS })
            // Twenty seconds hold about a dozen blows
            assertTrue(moments.zipWithNext().count { (a, b) -> a < 0f && b >= 0f } in 10..13)
        }
    }

    @Test
    fun `a fight that never comes to anything does not wait forever`() {
        val fight = Fight3D(null, null, 0, 1)
        var steps = 0
        while (fight.advance(0.05f)) steps++
        assertTrue(steps < 100)
    }

    @Test
    fun `beyond the map's edge the land goes on without a gap`() {
        for (worldWrap in listOf(false, true)) {
            val grid = HexGrid3D(chaoticMap(worldWrap))
            val field = TerrainField(grid)
            val inside = TerrainField.Sample()
            val beyond = TerrainField.Sample()
            val places = HashSet<Pair<Int, Int>>()
            for ((tile, sides) in grid.aprons) for (k in sides) {
                assertEquals(-1, grid.neighbors[tile * 6 + k])
                val x = grid.x[tile] + HexGrid3D.NEIGHBOR_X[k]
                val z = grid.z[tile] + HexGrid3D.NEIGHBOR_Z[k]
                assertTrue("Two hexagons in one place", places.add((grid.wrapNear(x, 0.1f) * 4).toInt() to (z * 4).toInt()))
                // The middle of the shared edge
                val edgeX = grid.x[tile] + HexGrid3D.NEIGHBOR_X[k] / 2
                val edgeZ = grid.z[tile] + HexGrid3D.NEIGHBOR_Z[k] / 2
                field.sample(tile, edgeX, edgeZ, inside)
                assertTrue(field.sampleBeyond(edgeX, edgeZ, beyond))
                assertEquals(inside.height, beyond.height, 0.01f)
                // All of it, also the corners farthest out
                for (step in 0 until 24) for (radius in floatArrayOf(0f, 0.5f, 0.87f, 0.999f)) {
                    val angle = step * PI.toFloat() / 12
                    assertTrue(field.sampleBeyond(x + cos(angle) * radius, z + sin(angle) * radius, beyond))
                    assertTrue(beyond.height.isFinite() && beyond.r.isFinite() && beyond.grass.isFinite())
                }
            }
            // With world wrap only the top and bottom have an edge
            if (worldWrap) assertEquals(2 * grid.columns, places.size) else assertTrue(places.size > 2 * grid.columns)
        }
    }

    @Test
    fun `the view outline on the minimap is cut off at its edge without crossing lines`() {
        fun points(vararg xy: Int) = xy.toList().chunked(2).map { (x, y) -> Vector2(x.toFloat(), y.toFloat()) }
        val trapezoid = points(-20, 10, 40, 10, 70, 60, -50, 60)
        val clipped = MinimapViewFrame.clip(trapezoid, 0f, 100f, 0f, 50f)
        assertTrue(clipped.all { it.x in -0.01f..100.01f && it.y in -0.01f..50.01f })
        // Convex and always turning the same way, so no two sides cross
        for (i in clipped.indices) {
            val (a, b, c) = List(3) { clipped[(i + it) % clipped.size] }
            assertTrue((b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x) >= -0.01f)
        }
        assertTrue(MinimapViewFrame.clip(trapezoid, 80f, 100f, 0f, 50f).isEmpty())
        assertEquals(trapezoid, MinimapViewFrame.clip(trapezoid, -100f, 100f, 0f, 100f))
    }

    @Test
    fun `every national wonder can be seen`() {
        RulesetCache.loadRulesets(noMods = true)
        for (ruleset in listOf(BaseRuleset.Civ_V_GnK, BaseRuleset.Civ_V_Vanilla)) {
            val national = RulesetCache[ruleset.fullName]!!.buildings.values.filter { it.isNationalWonder }.map { it.name }
            // The palace is the middle of a capital, the project ends the game
            assertEquals(emptyList<String>(), national.filterNot { it == "Palace" || it == "Utopia Project" || Wonders.isShownInCity(it) })
        }
    }

    @Test
    fun `every world wonder has a model`() {
        RulesetCache.loadRulesets(noMods = true)
        val wonders = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!.buildings.values.filter { it.isWonder }.map { it.name }.toSet()
        assertEquals(emptySet<String>(), wonders - Wonders.names)
        assertEquals(emptySet<String>(), Wonders.names - wonders)
        for (name in Wonders.names) {
            val vertices = Wonders.vertexCount(name)
            assertTrue("$name has $vertices vertices", vertices in 200..9000)
        }
    }
}
