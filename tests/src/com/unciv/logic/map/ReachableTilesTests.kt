package com.unciv.logic.map

import com.badlogic.gdx.utils.IntFloatMap
import com.unciv.UncivGame
import com.unciv.logic.map.mapunit.movement.ReachableTilesProbe
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.util.BitSet
import kotlin.random.Random

/** The computer players decide by the order of these tiles, so not even that may differ */
@RunWith(GdxTestRunner::class)
class ReachableTilesTests {
    @Test
    fun `finds the same tiles in the same order as the search that also tells the way`() {
        UncivGame.Current.settings.useAStarPathfinding = false
        val random = Random(7)
        val game = TestGame()
        game.makeHexagonalMap(9)
        val terrains = listOf("Grassland", "Grassland", "Plains", "Desert", "Ocean", "Coast", "Mountain")
        for (tile in game.tileMap.values) {
            tile.baseTerrain = terrains.random(random)
            if (tile.isLand && tile.baseTerrain != "Mountain" && random.nextInt(3) == 0) tile.setTerrainFeatures(listOf(listOf("Hill"), listOf("Forest")).random(random))
            tile.setTransients()
        }
        val civ = game.addCiv()
        val enemy = game.addCiv()
        civ.tech.unitsCanEmbark = true
        // Some of the land is unknown, which counts as easy to cross
        for (tile in game.tileMap.values) if (random.nextInt(8) > 0) tile.setExplored(civ, true)
        val free = game.tileMap.values.filter { it.isLand && it.baseTerrain != "Mountain" }.shuffled(random)
        for (tile in free.take(12)) game.addUnit("Warrior", enemy, tile)
        val starts = free.drop(12)
        var most = 0
        for ((number, name) in listOf("Warrior", "Horseman", "Scout", "Worker").withIndex()) {
            val unit = game.addUnit(name, civ, starts[number])
            for (round in 0 until 60) {
                val from = game.tileMap.values.random(random)
                val ignored = BitSet()
                repeat(random.nextInt(40)) { ignored.set(random.nextInt(game.tileMap.tileList.size)) }
                val movement = listOf(0f, 0.5f, 1f, 2f, 4f, 5.5f).random(random)
                val old = unit.movement.getMovementToTilesAtPosition(from.position, movement, false, ignored, ArrayList(), IntFloatMap()).keys.toList()
                assertEquals("$name from $from with $movement", old, ReachableTilesProbe.collect(unit, from, movement, ignored))
                most = maxOf(most, old.size)
            }
        }
        assertTrue("Otherwise this test shows nothing: $most", most > 30)
    }
}
