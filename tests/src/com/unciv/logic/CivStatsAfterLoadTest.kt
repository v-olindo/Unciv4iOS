package com.unciv.logic

import com.unciv.logic.city.City
import com.unciv.logic.city.CityFlags
import com.unciv.logic.city.CityStats
import com.unciv.logic.civilization.Civilization
import com.unciv.models.stats.Stats
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Loading a game sums up a civilization once, not once per city. That must give what the original way gives, which is repeated here. */
@RunWith(GdxTestRunner::class)
class CivStatsAfterLoadTest {
    private val testGame = TestGame()
    /** The levels of happiness that matter are looked up once, so this has to be there before the first city is */
    private val mood = testGame.createBuilding("[+3 Happiness, +5 Food] <when between [-10] and [5] [Happiness]>", "[+50]% [Production] <when above [2] [Happiness]>")
    private lateinit var civ: Civilization
    private lateinit var cities: List<City>

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(9, "Grassland")
        civ = testGame.addCiv(testGame.ruleset.nations.getValue("Rome"), isPlayer = true)
        testGame.gameInfo.currentPlayer = civ.civID
        cities = listOf(0 to 0, 5 to 0, 0 to 5, -5 to 0).map { (x, y) -> testGame.addCity(civ, testGame.getTile(x, y), initialPopulation = 4) }
        for (city in cities) city.cityConstructions.constructionQueue.apply { clear(); add("Monument") }
    }

    private fun forget() {
        civ.stats.happiness = 0
        civ.stats.statsForNextTurn = Stats()
        for (city in cities) city.cityStats = CityStats(city)
    }

    private fun describe() = "${civ.getHappiness()} ${civ.stats.statsForNextTurn}\n" + cities.joinToString("\n") {
        "${it.name} ${it.cityStats.currentCityStats} ${it.cityStats.happinessList} ${it.cityStats.finalStatList.mapValues { entry -> entry.value.toString() }} ${it.cityConstructions.constructionQueue}"
    }

    private fun loadOriginalWay(): String {
        forget()
        civ.cache.updateOurTiles()
        civ.cache.updateSightAndResources()
        civ.cache.updateCitiesConnectedToCapital(true)
        for (city in cities) {
            city.cityStats.updateTileStats()
            city.cityStats.updateCityHappiness(city.cityConstructions.getStats())
        }
        for (city in cities) {
            if (city.cityConstructions.constructionQueue.isEmpty()) city.cityConstructions.chooseNextConstruction()
            city.cityStats.update()
        }
        return describe()
    }

    private fun load(): String {
        forget()
        GameInfo::class.java.getDeclaredMethod("updateCivilizationState").apply { isAccessible = true }.invoke(testGame.gameInfo)
        return describe()
    }

    private fun assertSameAsOriginal(state: String) = assertEquals(state, loadOriginalWay(), load())

    /** From very happy to very unhappy, over every level that changes something on the way */
    private fun assertSameAtAnyHappiness(state: String) {
        val seen = HashSet<Int>()
        for (population in 1..30) {
            for (city in cities) city.population.addPopulation(population - city.population.population)
            assertSameAsOriginal("$state, population $population")
            seen.add(civ.getHappiness())
        }
        assertTrue("$seen", seen.any { it > 0 } && seen.any { it in -9..-1 } && seen.any { it < -20 })
    }

    private fun makeHappy() {
        val joy = testGame.createBuilding("[+30 Happiness]")
        cities[0].cityConstructions.addBuilding(joy)
    }

    @Test
    fun `happy and unhappy`() {
        makeHappy()
        assertSameAtAnyHappiness("plain")
    }

    @Test
    fun `in a golden age`() {
        makeHappy()
        civ.goldenAges.enterGoldenAge()
        assertTrue(civ.goldenAges.isGoldenAge())
        assertSameAtAnyHappiness("golden age")
    }

    @Test
    fun `with a puppet and an occupied city`() {
        makeHappy()
        cities[2].isPuppet = true
        cities[3].foundingCivObject = testGame.addCiv(testGame.ruleset.nations.getValue("Greece"))
        assertSameAtAnyHappiness("puppet")
    }

    @Test
    fun `while cities love their king`() {
        makeHappy()
        for (city in cities) city.setFlag(CityFlags.WeLoveTheKing, 10)
        assertSameAtAnyHappiness("king")
    }

    @Test
    fun `where what a city makes depends on happiness`() {
        makeHappy()
        cities[3].cityConstructions.addBuilding(mood)
        assertSameAtAnyHappiness("mood")
    }

    @Test
    fun `a city without anything to build gets the same`() {
        cities[2].isPuppet = true
        val queue = cities[2].cityConstructions.constructionQueue
        queue.clear()
        val original = loadOriginalWay()
        cities[2].cityConstructions.constructionQueue.clear()
        assertEquals(original, load())
        assertTrue(cities[2].cityConstructions.constructionQueue.isNotEmpty())
    }
}
