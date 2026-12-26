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
        val random = Random(7)
        val game = TestGame()
        UncivGame.Current.settings.useAStarPathfinding = false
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

    /** The number is that of the search before it used the same arrays again and again */
    @Test
    fun `the shortest paths are the same as ever`() {
        for (wrap in listOf(false, true)) {
            val random = Random(11)
            val game = TestGame()
            UncivGame.Current.settings.useAStarPathfinding = false
            game.makeHexagonalMap(9)
            game.tileMap.mapParameters.worldWrap = wrap
            game.tileMap.mapParameters.mapSize = MapSize(9)
            val terrains = listOf("Grassland", "Grassland", "Plains", "Desert", "Ocean", "Coast", "Mountain")
            for (tile in game.tileMap.values) { tile.baseTerrain = terrains.random(random); tile.setTransients() }
            val civ = game.addCiv()
            civ.tech.unitsCanEmbark = true
            for (tile in game.tileMap.values) if (random.nextInt(8) > 0) tile.setExplored(civ, true)
            val free = game.tileMap.values.filter { it.isLand && it.baseTerrain != "Mountain" }.shuffled(random)
            var hash = 0
            var longest = 0
            for ((number, name) in listOf("Warrior", "Horseman", "Scout", "Worker").withIndex()) {
                val unit = game.addUnit(name, civ, free[number])
                for (tile in game.tileMap.values) {
                    val path = unit.movement.getShortestPath(tile)
                    longest = maxOf(longest, path.size)
                    for (step in path) hash = hash * 31 + step.zeroBasedIndex
                    hash = hash * 31 + path.size
                }
            }
            assertTrue("Otherwise this test shows nothing: $longest", longest > 3)
            assertEquals(if (wrap) -786295162 else -85265638, hash)
        }
    }

    @Test
    fun `distances around the world are those of the unwrapped position`() {
        val game = TestGame()
        game.makeHexagonalMap(6)
        game.tileMap.mapParameters.worldWrap = true
        for (shape in listOf(MapShape.hexagonal, MapShape.rectangular)) {
            game.tileMap.mapParameters.shape = shape
            game.tileMap.mapParameters.mapSize = MapSize(6)
            for (from in game.tileMap.values) for (to in game.tileMap.values) {
                val direct = HexMath.getDistance(from.position, to.position)
                val around = HexMath.getDistance(from.position, game.tileMap.getUnwrappedPosition(to.position))
                val expected = if (direct <= game.tileMap.width / 2) direct else minOf(direct, around)
                assertEquals("$shape from $from to $to", expected, from.aerialDistanceTo(to))
            }
        }
    }
}
