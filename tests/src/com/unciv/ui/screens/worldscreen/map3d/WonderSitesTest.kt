package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.WonderSitesProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Where world wonders stand around their cities */
@RunWith(GdxTestRunner::class)
class WonderSitesTest {
    private val game = TestGame()
    private lateinit var civ: Civilization

    @Before
    fun setUp() {
        game.makeHexagonalMap(6)
        civ = game.addCiv()
    }

    private fun find(vararg cities: Pair<Tile, List<String>>): List<WonderSitesProbe.Found> {
        val grid = HexGrid3D(game.tileMap)
        val wonders = cities.associate { it.first.zeroBasedIndex to it.second }
        return WonderSitesProbe.find(grid, game.tileMap.tileList) { wonders[it] ?: emptyList() }
    }

    private fun city(x: Int, y: Int): Tile = game.tileMap[x, y].also { game.addCity(civ, it) }

    @Test
    fun `every wonder of the game has an entry, in words that are known`() {
        val wonders = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!.buildings.values.filter { it.isWonder }.map { it.name }.toSet()
        assertEquals(wonders, WonderSitesProbe.names)
        for (name in WonderSitesProbe.names) for (kind in WonderSitesProbe.kindsFor(name)) assertEquals("$name $kind", emptySet<String>(), kind.toSet() - WonderSitesProbe.words)
    }

    @Test
    fun `each finds the land it needs`() {
        val center = city(0, 0)
        game.setTileTerrain(game.tileMap[2, 0].position, Constants.mountain)
        game.setTileTerrain(game.tileMap[0, -1].position, Constants.coast)
        game.setTileTerrain(game.tileMap[-1, -1].position, Constants.desert)
        val found = find(center to listOf("Machu Picchu", "Colossus", "The Pyramids", "The Louvre")).associateBy { it.wonder }
        assertEquals(game.tileMap[2, 0].zeroBasedIndex, found["Machu Picchu"]!!.tile)
        assertTrue(found["Machu Picchu"]!!.fillsTile)
        assertEquals(game.tileMap[0, -1].zeroBasedIndex, found["Colossus"]!!.tile)
        assertTrue(found["Colossus"]!!.isInWater)
        assertEquals(game.tileMap[-1, -1].zeroBasedIndex, found["The Pyramids"]!!.tile)
        assertFalse("A palace in the city stays there", "The Louvre" in found)
    }

    @Test
    fun `without fitting land it stays in the city`() {
        val center = city(0, 0)
        assertEquals(emptyList<String>(), find(center to listOf("Machu Picchu", "Colossus", "Petra")).map { it.wonder })
    }

    @Test
    fun `no two stand on one tile, nor on that of a city`() {
        val first = city(0, 0)
        val second = city(0, 2)
        val all = WonderSitesProbe.names.toList()
        val found = find(first to all.take(20), second to all.drop(20))
        assertEquals(found.size, found.map { it.tile }.toSet().size)
        assertTrue(found.none { it.tile == first.zeroBasedIndex || it.tile == second.zeroBasedIndex })
        assertTrue(found.size > 8)
        // Within its tile, whose edges are 0.87 away
        for (place in found) assertTrue("${place.wonder} ${place.radius}", place.radius <= 0.95f)
    }

    @Test
    fun `a wonder does not move for what comes later`() {
        val center = city(0, 0)
        val before = find(center to listOf("Stonehenge", "The Pyramids"))
        val after = find(center to listOf("Stonehenge", "The Pyramids", "Great Wall", "Statue of Zeus"))
        assertEquals(before.map { it.tile }, after.take(2).map { it.tile })
        // What is built on its tile, and who owns it, makes no difference
        val tile = game.tileMap.tileList[before[0].tile]
        tile.setImprovement("Farm")
        tile.addTerrainFeature(Constants.forest)
        assertEquals(before.map { it.tile }, find(center to listOf("Stonehenge", "The Pyramids")).map { it.tile })
    }
}
