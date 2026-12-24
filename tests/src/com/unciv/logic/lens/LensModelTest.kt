package com.unciv.logic.lens

import com.unciv.Constants
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.logic.map.tile.Tile
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class LensModelTest {
    private lateinit var game: TestGame
    private lateinit var civ: Civilization
    private lateinit var otherCiv: Civilization

    @Before
    fun setUp() {
        game = TestGame()
        game.makeHexagonalMap(9)
        for (tile in game.tileMap.values) game.setTileTerrain(tile.position, Constants.grassland)
        civ = game.addCiv(isPlayer = true)
        otherCiv = game.addCiv()
        exploreAll()
    }

    private fun exploreAll() = game.tileMap.values.forEach { it.setExplored(civ, true) }
    private fun tile(x: Int, y: Int) = game.getTile(x, y)
    private fun settler(x: Int = 0, y: Int = 0) = game.addUnit("Settler", civ, tile(x, y))
    private fun LensTile?.texts() = this!!.reasons.map { it.text }
    private fun LensTile?.hasReason(start: String, impact: LensReason.Impact? = null) =
        this!!.reasons.any { it.text.startsWith(start) && (impact == null || it.impact == impact) }

    @Test
    fun `settler lens covers exactly the explored tiles in range`() {
        val settler = settler()
        tile(1, 1).setExplored(civ, false) // After placing the unit, as that reveals its surroundings
        val overlay = LensModel.getOverlay(MapLens.Settler, civ, settler)
        val expected = tile(0, 0).getTilesInDistance(SettlerLens.searchRange).map { it.position }.toSet() - HexCoord.of(1, 1)
        assertEquals(expected, overlay.tiles.keys)
        assertTrue(overlay.showsGridAt(HexCoord.Zero))
        assertFalse(overlay.showsGridAt(HexCoord.of(8, 0)))
    }

    @Test
    fun `settler lens blocks exactly the tiles where founding is illegal`() {
        game.setTileTerrain(HexCoord.of(2, 0), Constants.ocean)
        game.setTileTerrain(HexCoord.of(0, 2), Constants.mountain)
        game.addCity(civ, tile(-4, -4))
        game.addCity(otherCiv, tile(5, 5))
        val overlay = LensModel.getOverlay(MapLens.Settler, civ, settler())
        for ((position, lensTile) in overlay.tiles)
            assertEquals("$position ${lensTile.texts()}", game.getTile(position).canBeSettled(civ), lensTile.band != LensBand.Blocked)
        assertTrue(overlay.tiles.values.any { it.band == LensBand.Blocked } && overlay.tiles.values.any { it.band != LensBand.Blocked })
    }

    @Test
    fun `settler lens neither praises nor recommends a tile with a barbarian camp or an enemy on it`() {
        val settler = settler()
        val best = LensModel.getOverlay(MapLens.Settler, civ, settler).tiles.entries.filter { it.value.isHighlighted }.map { it.key }
        val camp = game.getTile(best[0])
        camp.setImprovement(Constants.barbarianEncampment)
        val enemy = game.getTile(best[1])
        game.addUnit("Warrior", game.addBarbarianCiv(), enemy)
        civ.viewableTiles = game.tileMap.values.toSet()
        civ.setLastSeenImprovement(camp.position, camp.improvement)

        val overlay = LensModel.getOverlay(MapLens.Settler, civ, settler)
        for ((tile, reason) in listOf(camp to "Barbarian encampment here", enemy to "Enemy unit here")) {
            val lensTile = overlay[tile]!!
            assertEquals(LensBand.Poor, lensTile.band)
            assertFalse(lensTile.isHighlighted)
            assertEquals(reason, lensTile.texts().first())
        }
    }

    @Test
    fun `settler lens does not call a tile next to a camp or within an enemy's reach a good site`() {
        val settler = settler()
        fun best() = LensModel.getOverlay(MapLens.Settler, civ, settler).tiles.entries.filter { it.value.isHighlighted }.map { game.getTile(it.key) }

        val campSide = best().first()
        val camp = campSide.neighbors.first { it.militaryUnit == null && it.civilianUnit == null }
        camp.setImprovement(Constants.barbarianEncampment)
        civ.setLastSeenImprovement(camp.position, camp.improvement)
        assertDanger(settler, campSide, "Barbarian encampment next to this tile")
        camp.setImprovement(null)
        civ.setLastSeenImprovement(camp.position, null)

        val reached = best().first()
        val enemyTile = game.tileMap.values.first { it.aerialDistanceTo(reached) == 2 && it.militaryUnit == null }
        game.addUnit("Warrior", game.addBarbarianCiv(), enemyTile)
        civ.viewableTiles = game.tileMap.values.toSet()
        assertDanger(settler, reached, "Enemy unit within reach")
    }

    private fun assertDanger(settler: MapUnit, tile: Tile, reason: String) {
        val lensTile = LensModel.getOverlay(MapLens.Settler, civ, settler)[tile]!!
        assertFalse(lensTile.band == LensBand.Good)
        assertFalse(lensTile.isHighlighted)
        assertEquals(reason, lensTile.texts().first())
    }

    @Test
    fun `settler lens says why a tile is blocked`() {
        game.setTileTerrain(HexCoord.of(2, 0), Constants.ocean)
        game.setTileTerrain(HexCoord.of(0, 2), Constants.mountain)
        val city = game.addCity(civ, tile(-4, -4))
        val overlay = LensModel.getOverlay(MapLens.Settler, civ, settler())
        assertEquals("Cities can't be founded on water", overlay[tile(2, 0)].texts().single())
        assertNull("Water stays untinted", overlay[tile(2, 0)]!!.fill)
        assertEquals("Impassable terrain", overlay[tile(0, 2)].texts().single())
        assertEquals("Too close to [${city.name}]: [2] tiles away, the minimum is [4]", overlay[tile(-2, -2)].texts().single())
        assertNull(overlay[tile(-2, -2)]!!.score)
    }

    @Test
    fun `settler lens does not give away undiscovered cities`() {
        val city = game.addCity(otherCiv, tile(3, 3))
        val farSettler = settler(-1, -1)
        val nearSettler = settler(1, 1)
        for (tile in city.getCenterTile().getTilesInDistance(1)) tile.setExplored(civ, false)
        val fromAfar = LensModel.getOverlay(MapLens.Settler, civ, farSettler)
        assertTrue(fromAfar[tile(1, 1)]!!.band != LensBand.Blocked)
        assertFalse(fromAfar.tiles.values.any { lensTile -> lensTile.texts().any { city.name in it } })
        // But a settler standing there would be refused by the game anyway
        val onTheSpot = LensModel.getOverlay(MapLens.Settler, civ, nearSettler)
        assertEquals("Too close to an undiscovered city", onTheSpot[tile(1, 1)].texts().single())
    }

    @Test
    fun `settler lens explains fresh water, coast, resources, overlap and distance`() {
        tile(0, 0).hasBottomRiver = true
        tile(0, 0).setTerrainTransients()
        game.setTileTerrain(HexCoord.of(0, 1), Constants.coast)
        game.tileMap.setTransients(game.ruleset)
        tile(-1, 0).setTileResource(game.ruleset.tileResources["Silk"]!!)
        val city = game.addCity(civ, tile(5, 5))
        exploreAll()
        val overlay = LensModel.getOverlay(MapLens.Settler, civ, settler(-1, -1))
        val here = overlay[tile(0, 0)]
        assertTrue(here.hasReason("Fresh water", LensReason.Impact.Positive))
        assertTrue(here.hasReason("Coastal", LensReason.Impact.Positive))
        assertTrue(here.hasReason("New luxury: [Silk]", LensReason.Impact.Positive))
        assertTrue(here.hasReason("Distance from the settler: [1] tile", LensReason.Impact.Negative))
        assertTrue("${here.texts()}", here.hasReason("Shares [", LensReason.Impact.Negative) && here.texts().any { city.name in it })
        assertTrue(overlay[tile(-4, -4)].hasReason("No fresh water", LensReason.Impact.Negative))
        assertFalse(overlay[tile(-1, -1)].hasReason("Distance from the settler"))
    }

    @Test
    fun `better land gets a better band, and the best tiles are recommended`() {
        val luxuries = listOf("Silk", "Wine", "Gold Ore")
        for (tile in game.tileMap.values)
            if (tile.position.x > 0) game.setTileTerrain(tile.position, Constants.snow)
        for ((index, luxury) in luxuries.withIndex())
            tile(-2, index - 1).setTileResource(game.ruleset.tileResources[luxury]!!)
        val overlay = LensModel.getOverlay(MapLens.Settler, civ, settler())
        val good = overlay[tile(-2, 0)]!!
        val poor = overlay[tile(4, 2)]!!
        assertEquals(LensBand.Good, good.band)
        assertEquals(LensBand.Poor, poor.band)
        assertTrue(good.score!! > poor.score!!)
        val recommended = overlay.tiles.values.filter { it.isHighlighted }
        assertEquals(SettlerLens.recommendedCount, recommended.size)
        assertTrue(recommended.all { it.band == LensBand.Good })
        assertEquals(overlay.tiles.values.maxOf { it.score ?: 0f }, recommended.maxOf { it.score!! })
    }

    @Test
    fun `settler lens without settler advises around own cities`() {
        assertTrue(LensModel.getOverlay(MapLens.Settler, civ).tiles.isEmpty())
        game.addCity(civ, tile(0, 0))
        val overlay = LensModel.getOverlay(MapLens.Settler, civ)
        assertEquals(LensBand.Blocked, overlay[tile(1, 0)]!!.band)
        assertTrue(overlay[tile(5, 5)]!!.band != LensBand.Blocked)
    }

    @Test
    fun `resource lens hides resources the viewer can't see`() {
        tile(1, 0).setTileResource(game.ruleset.tileResources["Uranium"]!!)
        tile(2, 0).setTileResource(game.ruleset.tileResources["Silk"]!!)
        tile(3, 0).setTileResource(game.ruleset.tileResources["Silk"]!!)
        tile(3, 0).setExplored(civ, false)
        val overlay = LensModel.getOverlay(MapLens.Resources, civ)
        assertEquals(setOf(HexCoord.of(2, 0)), overlay.tiles.keys)
        assertTrue(overlay[tile(2, 0)]!!.isHighlighted)
    }

    @Test
    fun `yield lens delivers the yields the viewer would get`() {
        val overlay = LensModel.getOverlay(MapLens.Yields, civ)
        assertEquals(game.tileMap.values.size, overlay.tiles.size)
        assertEquals(2f, overlay[tile(0, 0)]!!.stats!!.food)
        assertNull(overlay[tile(0, 0)]!!.fill)
    }

    @Test
    fun `border lens shows territory and the next border tile`() {
        val city = game.addCity(civ, tile(0, 0))
        val overlay = LensModel.getOverlay(MapLens.Borders, civ)
        assertEquals(city.getTiles().map { it.position }.toSet(), overlay.tiles.filterValues { it.fill != null }.keys)
        val next = overlay.tiles.values.single { it.isHighlighted }
        assertEquals(city.expansion.chooseNewTileToOwn()!!.position, next.position)
        assertTrue(next.hasReason("Next border tile of [${city.name}]"))
    }

    @Test
    fun `religion lens follows majority religion`() {
        val city = game.addCity(civ, tile(0, 0), initialPopulation = 4)
        val before = LensModel.getOverlay(MapLens.Religion, civ)[tile(0, 0)]!!
        val religion = game.addReligion(civ)
        city.religion.addPressure(religion.name, 10000)
        val after = LensModel.getOverlay(MapLens.Religion, civ)[tile(0, 0)]!!
        assertTrue(before.hasReason("[${city.name}] has no majority religion"))
        assertEquals(LensColors.ofReligion(0), after.fill)
        assertTrue(after.hasReason("[${city.name}] follows [${religion.name}]"))
        assertTrue(MapLens.Religion in MapLens.choices(civ))
    }

    @Test
    fun `trade route lens tells connected from unconnected roads`() {
        civ.tech.addTechnology("The Wheel")
        val capital = game.addCity(civ, tile(0, 0))
        val connected = game.addCity(civ, tile(4, 0))
        val unconnected = game.addCity(civ, tile(-4, 0))
        for (x in 1..3) tile(x, 0).setRoadStatus(RoadStatus.Road, civ)
        tile(-5, 0).setRoadStatus(RoadStatus.Road, civ)
        civ.cache.updateCitiesConnectedToCapital()
        val overlay = LensModel.getOverlay(MapLens.TradeRoutes, civ)
        assertEquals(LensColors.connected, overlay[capital.getCenterTile()]!!.fill)
        assertEquals(LensColors.connected, overlay[connected.getCenterTile()]!!.fill)
        assertEquals(LensColors.connected, overlay[tile(2, 0)]!!.fill)
        assertTrue(overlay[unconnected.getCenterTile()]!!.isHighlighted)
        assertEquals(LensColors.disconnected, overlay[tile(-5, 0)]!!.fill)
        assertNull(overlay[tile(0, 3)])
        assertNotNull(overlay[tile(-5, 0)]!!.reasons.single())
    }

    @Test
    fun `legend explains every fill and marker of a lens`() {
        game.setTileTerrain(HexCoord.of(0, 2), Constants.mountain)
        val capital = game.addCity(civ, tile(-6, -6))
        game.addCity(civ, tile(6, 6))
        capital.religion.addPressure(game.addReligion(civ).name, 10000)
        tile(2, 0).setTileResource(game.ruleset.tileResources["Silk"]!!)
        exploreAll()
        val settler = settler()
        for (lens in listOf(MapLens.Settler, MapLens.Resources, MapLens.Religion, MapLens.Borders)) {
            val overlay = LensModel.getOverlay(lens, civ, settler)
            val colors = overlay.legend.mapNotNull { it.color }
            for (lensTile in overlay.tiles.values) {
                val color = lensTile.outline ?: lensTile.fill ?: continue
                if (lens != MapLens.Borders) assertTrue("$lens ${lensTile.texts()}", color in colors)
            }
            if (overlay.tiles.values.any { it.isHighlighted }) assertTrue("$lens", overlay.legend.any { it.isMarker })
        }
        assertTrue(LensModel.getOverlay(MapLens.Settler, civ, settler)[tile(0, 2)]!!.isHatched)
    }
}
