package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Rectangle
import com.unciv.logic.files.UncivFiles
import com.unciv.logic.map.HexMath
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import kotlin.random.Random

/** The rule for city name plates, docs/ios-port/3D-architecture.md "City name plates" */
@RunWith(GdxTestRunner::class)
class PlateLayoutTest {
    private val screen = Rectangle(0f, 0f, 600f, 1100f)

    private fun plate(x: Float, y: Float, rank: Long) =
        PlateRequest(Rectangle(x - 100f, y, 200f, 44f), Rectangle(x - 60f, y + 8f, 120f, 30f), x, y, rank)

    @Test fun theCapitalWinsTheSpotThenOnesOwnThenTheLarger() {
        assertTrue(plateRank(true, false, 1) > plateRank(false, true, 40))
        assertTrue(plateRank(false, true, 1) > plateRank(false, false, 40))
        assertTrue(plateRank(false, false, 9) > plateRank(false, false, 8))
        val states = arrangePlates(listOf(plate(300f, 500f, 1), plate(470f, 500f, 2)), emptyList(), screen)
        assertEquals(listOf(PlateState.Chip, PlateState.Full), states)
    }

    @Test fun underTheHudItShrinksAndThenGoes() {
        val corner = Rectangle(0f, 0f, 225f, 1100f)
        assertEquals(listOf(PlateState.Chip), arrangePlates(listOf(plate(300f, 500f, 1)), listOf(corner), screen))
        val half = Rectangle(0f, 0f, 260f, 1100f)
        assertEquals(listOf(PlateState.Hidden), arrangePlates(listOf(plate(300f, 500f, 1)), listOf(half), screen))
    }

    @Test fun aCityOffTheScreenHasNoPlate() {
        assertEquals(listOf(PlateState.Hidden), arrangePlates(listOf(plate(-5f, 500f, 1)), emptyList(), screen))
    }

    /** The cities of a late game, looked at from 500 places in each orientation, the map drawn flat */
    @Test fun fromAnywhereEveryShownPlateSitsOnItsCityClearOfTheHud() {
        RulesetCache.loadRulesets(noMods = true)
        val save = File("../../docs/ios-port/screenshots/playtest14/T281wonder.save")
        val game = UncivFiles.gameInfoFromString(save.readText())
        val cities = game.getCities().map { it to HexMath.hex2WorldCoords(it.location) }.toList()
        assertTrue(cities.size > 30)
        val random = Random(281)

        // What stays on the screen, roughly as a phone has it: tech buttons, round buttons, unit card, turn button, minimap
        fun hud(width: Float, height: Float) = listOf(
            Rectangle(10f, height - 130f, 310f, 120f), Rectangle(width - 80f, height - 620f, 80f, 500f),
            Rectangle(0f, 0f, 350f, 220f), Rectangle(width - 240f, 0f, 240f, 110f), Rectangle(width - 160f, 230f, 160f, 140f))

        for ((width, height) in listOf(600f to 1110f, 1300f to 500f)) {
            val screen = Rectangle(0f, 0f, width, height)
            val hud = hud(width, height)
            var shown = 0
            repeat(500) {
                val centre = cities[random.nextInt(cities.size)].second
                val zoom = 40f + random.nextFloat() * 120f // stage units to a tile
                val lookX = centre.x + random.nextFloat() * 8 - 4
                val lookY = centre.y + random.nextFloat() * 8 - 4
                val requests = cities.map { (city, world) ->
                    val x = width / 2 + (world.x - lookX) * zoom
                    val y = height / 2 + (world.y - lookY) * zoom
                    val nameWidth = 110f + city.name.length * 9f
                    PlateRequest(Rectangle(x - nameWidth / 2, y, nameWidth, 56f), Rectangle(x - nameWidth * 0.3f, y + 12f, nameWidth * 0.6f, 30f),
                        x, y, plateRank(city.isCapital(), city.civ.civName == "America", city.population.population))
                }
                val states = arrangePlates(requests, hud, screen)
                val drawn = requests.indices.filter { states[it] != PlateState.Hidden }
                    .map { requests[it] to if (states[it] == PlateState.Full) requests[it].full else requests[it].chip }
                shown += drawn.size
                for ((index, pair) in drawn.withIndex()) {
                    val (request, area) = pair
                    assertEquals("directly above", request.anchorX, area.x + area.width / 2, 0.01f)
                    assertTrue("within 14 of its city", area.y - request.anchorY in -0.01f..14f)
                    assertTrue("on the screen", area.x >= 0f && area.y >= 0f && area.x + area.width <= width && area.y + area.height <= height)
                    assertTrue("clear of the HUD", hud.none { it.overlaps(area) })
                    assertTrue("clear of other plates", drawn.drop(index + 1).none { it.second.overlaps(area) })
                }
            }
            assertTrue("names are still shown: $shown", shown > 300)
        }
    }
}
