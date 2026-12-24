package com.unciv.uniques

import com.unciv.logic.battle.CityCombatant
import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.city.City
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.unique.GameContext
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 *  [MapUnit.hasUnique] and [GameContext]'s relevant values were rewritten to allocate less during the computers'
 *  turn. These pin them to what they replaced.
 */
@RunWith(GdxTestRunner::class)
class AllocationShortcutsTest {
    private val testGame = TestGame()
    private lateinit var civ: Civilization
    private lateinit var enemy: Civilization
    private lateinit var city: City
    private lateinit var enemyCity: City

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(5)
        // A civ-level unique, which units only have when asked to check their civ
        civ = testGame.addCiv("[+1] Sight <for [All] units>", isPlayer = true)
        enemy = testGame.addCiv()
        city = testGame.addCity(civ, testGame.getTile(0, 0))
        enemyCity = testGame.addCity(enemy, testGame.getTile(4, 0))
    }

    private fun unitWith(vararg uniques: String, tile: Tile): MapUnit =
        testGame.addUnit(testGame.createBaseUnit(uniques = uniques).name, civ, tile)

    @Test
    fun hasUniqueIsAnyOfTheMatchingUniques() {
        val timed = unitWith("[+1] Sight <for [3] turns>", tile = testGame.getTile(1, 0))
        val none = unitWith("[+1] Movement <for every [Iron]>", tile = testGame.getTile(0, 1))
        val conditional = unitWith("[+1] Movement <when at war>", "No Sight", tile = testGame.getTile(-1, 0))
        val plain = testGame.addUnit("Warrior", civ, testGame.getTile(0, -1))

        // So that the cases are what they are meant to be
        assertTrue(none.getUniques().any { it.getUniqueMultiplier(none.cache.state) == 0 })
        assertTrue(timed.getUniques().any { it.isTimedTriggerable })

        var found = 0
        for (unit in listOf(timed, none, conditional, plain))
            for (state in listOf(unit.cache.state, GameContext.EmptyState, GameContext.IgnoreConditionals))
                for (type in UniqueType.entries)
                    for (checkCiv in listOf(false, true)) {
                        val expected = unit.getMatchingUniques(type, state, checkCiv).any()
                        assertEquals("${unit.name} $type civ=$checkCiv", expected, unit.hasUnique(type, state, checkCiv))
                        if (expected) found++
                    }
        assertTrue("Something matched at all", found > 0)
    }

    /** The definitions as they were, with `by lazy` */
    private class OldValues(private val context: GameContext) {
        val unit by lazy {
            val ours = context.ourCombatant
            if (ours != null && ours is MapUnitCombatant) ours.unit else context.unit
        }
        val tile: Tile? by lazy { context.attackedTile
            ?: context.tile
            ?: unit?.run { if (hasTile()) getTile() else null }
            ?: context.city?.getCenterTileOrNull()
        }
        val city: City? by lazy {
            if (context.city != null) return@lazy context.city
            val forCity = context.tile ?: unit?.run { if (hasTile()) getTile() else null }
            val there = forCity?.getCity()
            if (there != null && (there.civ == context.civInfo || there.civ == unit?.civ)) there else null
        }
        val civ: Civilization? by lazy { context.civInfo ?: city?.civ ?: unit?.civ }
    }

    @Test
    fun gameContextFindsWhatItFoundBefore() {
        val inCity = testGame.addUnit("Warrior", civ, city.getCenterTile())
        val inField = testGame.addUnit("Archer", civ, testGame.getTile(2, 0))
        val theirs = testGame.addUnit("Warrior", enemy, testGame.getTile(3, 0))
        val nowhere = testGame.addUnit("Warrior", civ, null)

        val contexts = listOf(
            GameContext.EmptyState, GameContext.IgnoreConditionals,
            GameContext(civ), GameContext(civ, enemy), GameContext(city), GameContext(enemyCity),
            GameContext(inCity), GameContext(inField), GameContext(nowhere),
            GameContext(civ, tile = city.getCenterTile()), GameContext(civ, tile = enemyCity.getCenterTile()),
            GameContext(tile = testGame.getTile(1, 0)), GameContext(civ, city, nowhere),
            GameContext(MapUnitCombatant(inField), MapUnitCombatant(theirs), theirs.getTile()),
            GameContext(MapUnitCombatant(inField), CityCombatant(enemyCity), enemyCity.getCenterTile()),
            GameContext(CityCombatant(city), MapUnitCombatant(theirs), theirs.getTile()),
        )
        for ((index, context) in contexts.withIndex()) {
            val before = OldValues(context)
            // Civ first: it has to find the city, and that the unit, by itself
            assertSame("civ of $index", before.civ, context.relevantCiv)
            assertSame("city of $index", before.city, context.relevantCity)
            assertSame("tile of $index", before.tile, context.relevantTile)
            assertSame("unit of $index", before.unit, context.relevantUnit)
        }
    }

    @Test
    fun aValueOnceReadStays() {
        val unit = testGame.addUnit("Warrior", civ, testGame.getTile(1, 0))
        val context = GameContext(civ, unit = unit)
        val first = context.relevantTile
        assertNotNull(first)
        unit.removeFromTile()
        unit.putInTile(testGame.getTile(2, 0))
        assertSame(first, context.relevantTile)
    }
}
