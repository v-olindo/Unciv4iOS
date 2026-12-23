package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildingNames
import com.unciv.view.GameView
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class BuildingNamesTest {
    /** x, roof, z, ground */
    private val places = mapOf(
        "Palace" to floatArrayOf(0f, 0.4f, 0f, 0f), "Library" to floatArrayOf(0.5f, 0.2f, 0f, 0f), "Public School" to floatArrayOf(0.5f, 0.2f, 0f, 0f),
        "The Great Library" to floatArrayOf(-0.5f, 0.3f, 0f, 0f), "Temple" to floatArrayOf(0f, 0.2f, 0.5f, 0f)
    )

    /** Seen from the south and above */
    private fun at(x: Float, y: Float) = BuildingNames.at(x, y, places, 100f) { worldX, worldY, worldZ, out -> out.set(worldX * 100, worldY * 70 - worldZ * 70) }

    @Test
    fun `a touch finds the building under it, or none`() {
        assertEquals(listOf("Palace"), at(3f, 25f))
        assertEquals(listOf("The Great Library"), at(-55f, 5f))
        assertEquals(emptyList<String>(), at(-120f, 5f))
    }

    @Test
    fun `one building may stand for several`() = assertEquals(listOf("Library", "Public School"), at(50f, 5f))

    @Test
    fun `of the cities of others only wonders and the palace have names`() {
        val game = TestGame()
        game.makeHexagonalMap(4)
        val owner = game.addCiv(isPlayer = true)
        val other = game.addCiv()
        val city = game.addCity(owner, game.tileMap[0, 0])
        for (name in listOf("Palace", "Library", "The Great Library")) if (!city.cityConstructions.isBuilt(name)) city.cityConstructions.addBuilding(name)
        fun namesFor(viewer: com.unciv.logic.civilization.Civilization) = BuildingNames.known(GameView(game.gameInfo, viewer).getForeignCityView(city), places).keys
        assertEquals(setOf("Palace", "Library", "The Great Library"), namesFor(owner))
        assertEquals(setOf("Palace", "The Great Library"), namesFor(other))
    }
}
