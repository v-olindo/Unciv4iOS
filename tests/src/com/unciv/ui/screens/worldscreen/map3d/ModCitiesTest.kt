package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.files.FileHandle
import com.unciv.logic.city.City
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.Ruleset
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildingNames
import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityProbe
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Wonders
import com.unciv.view.GameView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/** Cities of the 3D map with buildings and nations from mods, and with more wonders than are shown */
@RunWith(GdxTestRunner::class)
class ModCitiesTest {
    private val game = TestGame().apply { makeHexagonalMap(6) }

    private fun load(mod: String) = Ruleset().apply {
        name = mod
        load(FileHandle(File("../../tests/ruleset-mods/$mod/jsons")))
    }.also { game.ruleset.add(it) }

    private fun civ(nation: String): Civilization = game.addCiv(game.ruleset.nations[nation]!!, isPlayer = true)

    private fun city(civ: Civilization, vararg buildings: String, population: Int = 14): City {
        val place = game.tileMap.values.first { tile -> tile.getCity() == null && game.gameInfo.getCities().none { it.getCenterTile().aerialDistanceTo(tile) < 4 } }
        val city = game.addCity(civ, place, initialPopulation = population)
        for (name in buildings) if (!city.cityConstructions.isBuilt(name)) city.cityConstructions.addBuilding(name)
        return city
    }

    private fun build(city: City, wish: String? = null): CityProbe.Built {
        val grid = HexGrid3D(game.tileMap)
        val field = TerrainField(grid).apply { refresh(game.tileMap.tileList, { false }) {} }
        return CityProbe.build(grid, field, city.getCenterTile().zeroBasedIndex, view(city, city.civ), wish)
    }
    private fun view(city: City, viewer: Civilization) = GameView(game.gameInfo, viewer).getForeignCityView(city)

    @Test
    fun `buildings of a mod take the place of those they replace, and unknown ones are left out`() {
        load("Test buildings")
        val rome = city(civ("Rome"), "Moon Temple", "Golden Throne", "Library", "Monument", "Crystal Spire", "Hall of Echoes")
        val built = build(rome)
        assertTrue("${built.places.keys}", built.places.keys.containsAll(listOf("Moon Temple", "Golden Throne", "Library", "Monument")))
        assertFalse("Crystal Spire" in built.places || "Hall of Echoes" in built.places)
        val names = BuildingNames.known(view(rome, rome.civ), built.places).keys
        assertEquals("Only what it really has", setOf("Moon Temple", "Golden Throne", "Library", "Monument"), names)
        assertFalse(Wonders.canBeShown("Crystal Spire"))
        // To wish for one of those changes nothing
        assertEquals(built.fingerprint, build(rome, wish = "Crystal Spire").fingerprint)
        assertEquals(built.fingerprint, build(rome, wish = "No such building").fingerprint)
    }

    @Test
    fun `others know the palace of a mod by its name`() {
        load("Test buildings")
        val rome = city(civ("Rome"), "Golden Throne", "Library")
        val greece = civ("Greece")
        assertEquals(setOf("Golden Throne"), BuildingNames.known(view(rome, greece), build(rome).places).keys)
    }

    @Test
    fun `nations of a mod get cities like all others`() {
        load("Test nations")
        for (nation in listOf("Atlantis", "Lemuria", "New Memphis", "Egypt")) {
            val built = build(city(civ(nation), "Palace", "Library"))
            assertTrue("$nation: ${built.near} triangles", built.near > 1000 && built.far > 100)
            assertTrue("$nation: ${built.places.keys}", "Palace" in built.places)
        }
    }

    @Test
    fun `both mods at once`() {
        load("Test buildings")
        load("Test nations")
        assertTrue(build(city(civ("Atlantis"), "Palace", "Crystal Spire", "Monument", "The Great Library")).places.keys.containsAll(listOf("Palace", "Monument", "The Great Library")))
    }

    @Test
    fun `an older wonder is shown when it is chosen, instead of the oldest of those shown`() {
        val wonders = listOf("The Great Library", "The Pyramids", "Temple of Artemis", "Hanging Gardens", "Stonehenge", "Colossus")
        val rome = city(civ("Rome"), *wonders.toTypedArray())
        fun shown(wish: String?) = build(rome, wish).places.keys.filter { it in wonders }
        val usual = shown(null)
        assertEquals(4, usual.size)
        for (wish in wonders - usual.toSet()) {
            val now = shown(wish)
            assertTrue("$wish not in $now", wish in now)
            assertEquals("The others stay", 3, now.count { it in usual })
        }
        // One that is there anyway changes nothing
        assertEquals(build(rome).fingerprint, build(rome, usual.last()).fingerprint)
        assertNotEquals(build(rome).fingerprint, build(rome, (wonders - usual.toSet()).first()).fingerprint)
    }
}
