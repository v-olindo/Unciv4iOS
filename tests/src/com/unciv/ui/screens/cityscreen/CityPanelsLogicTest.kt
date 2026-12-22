package com.unciv.ui.screens.cityscreen

import com.unciv.logic.city.City
import com.unciv.logic.city.managers.OccupationForecast
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.stats.Stat
import com.unciv.models.stats.Stats
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.cityscreen.panels.BuiltBuildings
import com.unciv.ui.screens.cityscreen.panels.ConstructionPreview
import com.unciv.ui.screens.cityscreen.panels.ProductionCatalog
import com.unciv.ui.screens.cityscreen.panels.ProductionTab
import com.unciv.ui.screens.cityscreen.panels.QueueSelection
import com.unciv.ui.screens.cityscreen.panels.getTurnsToNextTile
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** The parts of the city screen that decide and calculate, without its widgets */
@RunWith(BaseTestRunner::class)
class CityPanelsLogicTest {
    private val testGame = TestGame()
    private lateinit var civ: Civilization
    private lateinit var city: City

    private fun building(name: String) = testGame.ruleset.buildings[name]!!

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(5)
        civ = testGame.addCiv()
        for (tech in testGame.ruleset.technologies.keys) civ.tech.addTechnology(tech)
        city = testGame.addCity(civ, testGame.getTile(HexCoord.Zero), initialPopulation = 6)
        city.cityStats.update()
    }

    private fun shownStats(): Stats {
        // Same construction as in the preview, so that nothing else changes
        val stats = city.cityStats.currentCityStats.clone()
        stats[Stat.Happiness] = city.cityStats.happinessList.values.sum()
        return stats
    }

    private fun assertPreviewComesTrue(name: String): ConstructionPreview {
        val preview = ConstructionPreview.get(city, building(name))
        city.cityStats.update(building(name))
        val before = shownStats()
        city.cityConstructions.addBuilding(name)
        city.cityStats.update(building(name))
        val change = shownStats() - before
        for (stat in Stat.entries) assertEquals("$name: $stat", change[stat], preview.change[stat], 0.01f)
        return preview
    }

    @Test
    fun `preview equals what the building does once built`() {
        for (name in listOf("Monument", "Granary", "Library", "Market", "University", "Colosseum")) assertPreviewComesTrue(name)
    }

    @Test
    fun `preview includes maintenance`() {
        val preview = ConstructionPreview.get(city, building("Library"))
        assertEquals(building("Library").maintenance, preview.maintenance)
        assertEquals(-preview.maintenance.toFloat(), preview.change.gold, 0.01f)
        assertTrue(preview.change.science > 0f)
    }

    @Test
    fun `preview leaves the game alone`() {
        val stats = city.cityStats.currentCityStats.clone()
        val built = city.cityConstructions.builtBuildings.toSet()
        ConstructionPreview.get(city, building("Library"))
        assertTrue(stats.equals(city.cityStats.currentCityStats))
        assertEquals(built, city.cityConstructions.builtBuildings.toSet())
        for (tile in city.getTiles()) assertSame(city, tile.getCity())
    }

    @Test
    fun `preview shows food although a settler is in production`() {
        city.cityConstructions.addToQueue("Settler")
        city.cityStats.update()
        assertTrue(ConstructionPreview.get(city, building("Granary")).change.food > 0f)
    }

    @Test
    fun `unlocks name the next building and national wonders`() {
        val other = testGame.addCity(civ, testGame.getTile(0, 4))
        val unlocks = ConstructionPreview.get(city, building("Library")).unlocks
        assertNotNull(unlocks.firstOrNull { it.building.name == "University" })
        val college = unlocks.first { it.building.name == "National College" }
        assertEquals(1, college.citiesMissing)

        other.cityConstructions.addBuilding("Library")
        val afterwards = ConstructionPreview.get(city, building("Library")).unlocks
        assertEquals(0, afterwards.first { it.building.name == "National College" }.citiesMissing)
    }

    @Test
    fun `unlocks name a missing technology`() {
        civ.tech.techsResearched.remove("Education")
        val unlocks = ConstructionPreview.get(city, building("Library")).unlocks
        assertEquals("Education", unlocks.first { it.building.name == "University" }.missingTech)
        assertNull(ConstructionPreview.get(city, building("Market")).unlocks.first { it.building.name == "Bank" }.missingTech)
    }

    @Test
    fun `constructions are grouped, and the palace is no wonder`() {
        assertEquals(ProductionTab.Buildings, ProductionCatalog.getTab(building("Palace")))
        assertEquals(ProductionTab.Buildings, ProductionCatalog.getTab(building("Library")))
        assertEquals(ProductionTab.Wonders, ProductionCatalog.getTab(building("National College")))
        assertEquals(ProductionTab.Wonders, ProductionCatalog.getTab(building("The Oracle")))
        assertEquals(ProductionTab.Units, ProductionCatalog.getTab(testGame.ruleset.units["Warrior"]!!))
        assertEquals(ProductionTab.Other, ProductionCatalog.getTab(PerpetualConstruction.Gold))

        val built = BuiltBuildings.getSections(sequenceOf(building("Palace"), building("The Oracle"), building("National College"), building("Library")))
            .associate { (title, buildings) -> title to buildings.map { it.name } }
        assertEquals(listOf("The Oracle"), built["Wonders"])
        assertEquals(listOf("National College"), built["National Wonders"])
        assertTrue("Palace" in built["Buildings"]!!)
    }

    @Test
    fun `a queued building stays in the list and is marked`() {
        val before = ProductionCatalog.getOptions(city).filter { it.construction in testGame.ruleset.buildings.values }.map { it.name }.toSet()
        assertTrue("Library" in before)
        city.cityConstructions.addToQueue("Library")
        val options = ProductionCatalog.getOptions(city)
        val library = options.first { it.name == "Library" }
        assertEquals(1, library.timesQueued)
        assertNull(library.rejection)
        assertEquals(emptySet<String>(), before - options.map { it.name }.toSet())
    }

    @Test
    fun `a building that needs another one appears when that is built`() {
        fun isListed() = ProductionCatalog.getOptions(city).any { it.name == "University" }
        assertFalse(isListed())
        city.cityConstructions.addToQueue("Library")
        assertFalse(isListed()) // It could not be queued yet
        city.cityConstructions.addBuilding("Library")
        assertTrue(isListed())
    }

    @Test
    fun `disabled constructions move to their own section`() {
        val options = ProductionCatalog.getOptions(city)
        val disabled = setOf("Library")
        val shown = ProductionCatalog.getSections(options, ProductionTab.Buildings, disabled).flatMap { it.options }
        assertFalse(shown.any { it.name == "Library" })
        val other = ProductionCatalog.getSections(options, ProductionTab.Other, disabled)
        assertEquals(listOf("Library"), other.first { it.title == "Disabled" }.options.map { it.name })
    }

    @Test
    fun `every option is in exactly one section`() {
        val options = ProductionCatalog.getOptions(city)
        val shown = ProductionTab.entries.flatMap { ProductionCatalog.getSections(options, it, emptySet()) }.flatMap { it.options }
        assertEquals(options.size, shown.size)
        assertEquals(options.toSet(), shown.toSet())
    }

    @Test
    fun `selection follows its queue entry`() {
        val constructions = city.cityConstructions
        for (name in listOf("Monument", "Library", "Market")) constructions.addToQueue(name)
        val start = constructions.constructionQueue.toList()
        fun check(selected: Int, expected: String?) =
            assertEquals(expected, constructions.constructionQueue.getOrNull(selected))

        val newIndex = constructions.raisePriority(2)
        check(QueueSelection.afterSwap(2, 2, newIndex), start[2])
        check(QueueSelection.afterSwap(1, 2, newIndex), start[1])
        check(QueueSelection.afterSwap(0, 2, newIndex), start[0])

        val last = constructions.constructionQueue.last()
        constructions.removeFromQueue(0, false)
        check(QueueSelection.afterRemoval(2, 0), last)
        assertEquals(-1, QueueSelection.afterRemoval(1, 1))
        assertEquals(-1, QueueSelection.afterRemoval(-1, 0))
        assertEquals(0, QueueSelection.afterRemoval(0, 2))
    }

    @Test
    fun `turns to the next tile`() {
        assertEquals(2, getTurnsToNextTile(15, 20, 4f))
        assertEquals(1, getTurnsToNextTile(25, 20, 4f))
        assertNull(getTurnsToNextTile(15, 20, 0f))
        assertNull(getTurnsToNextTile(15, 20, -3f))
    }

    @Test
    fun `annexing changes happiness as predicted`() {
        val enemy = testGame.addCiv()
        for (population in listOf(1, 7, 12)) {
            val tile = testGame.getTile(HexCoord.of(if (population == 1) -4 else if (population == 7) 4 else 0, if (population == 12) 4 else 0))
            val puppet = testGame.addCity(enemy, tile, initialPopulation = population)
            puppet.moveToCiv(civ)
            puppet.isPuppet = true
            puppet.cityStats.update()
            val before = civ.getHappiness()
            val predicted = OccupationForecast.getHappiness(civ, puppet, isPuppet = false) - before
            assertEquals("Predicting changes nothing", before, civ.getHappiness())
            assertTrue(puppet.isPuppet)

            puppet.annexCity()
            assertEquals(before + predicted, civ.getHappiness())
            assertTrue("An occupied city costs happiness", predicted < 0)
        }
    }

    @Test
    fun `happiness after a conquest is as predicted`() {
        val enemy = testGame.addCiv()
        for (tech in testGame.ruleset.technologies.keys) enemy.tech.addTechnology(tech)
        civ.diplomacyFunctions.makeCivilizationsMeet(enemy)
        testGame.addCity(enemy, testGame.getTile(HexCoord.of(-4, -4)))
        civ.getDiplomacyManager(enemy)!!.declareWar()
        val places = listOf(HexCoord.of(4, 0), HexCoord.of(-4, 0), HexCoord.of(0, 4), HexCoord.of(0, -4))
        for ((index, place) in places.withIndex()) {
            val target = testGame.addCity(enemy, testGame.getTile(place), initialPopulation = 1 + index * 4)
            for (name in listOf("Colosseum", "Theatre", "Circus", "Monument", "Library", "National College"))
                if (name in testGame.ruleset.buildings) target.cityConstructions.addBuilding(name)
            val before = civ.getHappiness()
            val asPuppet = OccupationForecast.getHappiness(civ, target, isPuppet = true)
            val annexed = OccupationForecast.getHappiness(civ, target, isPuppet = false)
            assertEquals("Predicting changes nothing", before, civ.getHappiness())
            assertSame(enemy, target.civ)
            assertEquals(1 + index * 4, target.population.population)

            target.puppetCity(civ)
            assertEquals("Puppet at $place", asPuppet, civ.getHappiness())
            target.annexCity()
            assertEquals("Annexed at $place", annexed, civ.getHappiness())
            assertTrue(annexed < asPuppet)
        }
    }
}
