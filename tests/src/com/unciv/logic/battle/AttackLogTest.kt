package com.unciv.logic.battle

import com.unciv.logic.civilization.PlayerType
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class AttackLogTest {
    private val testGame = TestGame().apply { makeHexagonalMap(6) }
    private val human = testGame.addCiv().apply { playerType = PlayerType.Human }
    private val computer = testGame.addCiv().apply { playerType = PlayerType.AI }
    private val bystander = testGame.addCiv().apply { playerType = PlayerType.AI }
    private val log get() = testGame.gameInfo.attackLog

    @Test
    fun `attacks by computer players are told once, with health from before`() {
        val victim = testGame.addUnit("Warrior", human, testGame.getTile(0, 0)).apply { health = 5 }
        val attacker = testGame.addUnit("Swordsman", computer, testGame.getTile(1, 0))
        human.cache.updateViewableTiles()
        Battle.attack(MapUnitCombatant(attacker), MapUnitCombatant(victim))

        val entry = log.take(human).single()
        assertSame(victim, entry.defender)
        assertEquals(5, entry.defenderHealth)
        assertEquals(100, entry.attackerHealth)
        assertTrue(entry.defenderDies)
        assertTrue(entry.advances)
        assertEquals(testGame.getTile(1, 0).position, entry.from)
        assertEquals(5, entry.damageToDefender)
        assertTrue(log.take(human).isEmpty())
    }

    @Test
    fun `attacks out of sight and by the player are not told`() {
        testGame.addUnit("Warrior", human, testGame.getTile(-6, -6))
        val attacker = testGame.addUnit("Warrior", computer, testGame.getTile(4, 4))
        val victim = testGame.addUnit("Warrior", bystander, testGame.getTile(5, 5))
        human.cache.updateViewableTiles()
        assertFalse(victim.getTile() in human.viewableTiles)
        Battle.attack(MapUnitCombatant(attacker), MapUnitCombatant(victim))
        assertTrue(log.take(human).isEmpty())

        val own = testGame.addUnit("Warrior", human, testGame.getTile(0, 0))
        Battle.attack(MapUnitCombatant(own), MapUnitCombatant(testGame.addUnit("Warrior", computer, testGame.getTile(0, 1))))
        assertTrue(log.take(human).isEmpty())
    }

    @Test
    fun `whoever strikes at an aircraft on its way is told, with what that cost it`() {
        testGame.addCity(computer, testGame.getTile(-3, 0))
        val home = testGame.addCity(human, testGame.getTile(2, 0))
        val bomber = testGame.addUnit("Bomber", computer, testGame.getTile(-3, 0))
        val fighter = testGame.addUnit("Fighter", human, home.getCenterTile())
        val victim = testGame.addUnit("Infantry", human, testGame.getTile(0, 0))
        human.cache.updateViewableTiles()
        Battle.attack(MapUnitCombatant(bomber), MapUnitCombatant(victim))

        val entry = log.take(human).single()
        val interception = entry.interception!!
        assertSame(fighter, interception.interceptor)
        assertTrue(interception.damage > 0)
        assertTrue("A part of the whole", interception.damage <= entry.damageToAttacker)
        assertEquals(100 - entry.damageToAttacker, bomber.health)
        assertSame(interception, log.lastInterception)

        // Not told again for the next one
        val other = testGame.addUnit("Warrior", computer, testGame.getTile(0, 1))
        Battle.attack(MapUnitCombatant(other), MapUnitCombatant(victim))
        assertEquals(null, log.lastInterception)
    }

    @Test
    fun `an air sweep tells what it cost either side`() {
        testGame.addCity(human, testGame.getTile(-3, 0))
        testGame.addCity(computer, testGame.getTile(2, 0))
        human.diplomacyFunctions.makeCivilizationsMeet(computer)
        human.getDiplomacyManager(computer)!!.declareWar()
        val own = testGame.addUnit("Fighter", human, testGame.getTile(-3, 0))
        AirInterception.airSweep(MapUnitCombatant(own), testGame.getTile(0, 0))
        assertEquals("Nobody came", null, log.lastInterception)

        own.attacksThisTurn = 0
        val other = testGame.addUnit("Fighter", computer, testGame.getTile(2, 0))
        AirInterception.airSweep(MapUnitCombatant(own), testGame.getTile(0, 0))
        val meeting = log.lastInterception!!
        assertSame(other, meeting.interceptor)
        assertEquals(100 - own.health, meeting.damage)
        assertEquals(100 - other.health, meeting.damageToInterceptor)
        assertTrue(meeting.damage > 0 && meeting.damageToInterceptor > 0)
    }

    @Test
    fun `sweeps by computer players are told to whoever was met or can see it`() {
        testGame.addCity(computer, testGame.getTile(-3, 0))
        testGame.addCity(human, testGame.getTile(2, 0))
        human.diplomacyFunctions.makeCivilizationsMeet(computer)
        human.getDiplomacyManager(computer)!!.declareWar()
        val sweeper = testGame.addUnit("Fighter", computer, testGame.getTile(-3, 0))
        human.cache.updateViewableTiles()
        AirInterception.airSweep(MapUnitCombatant(sweeper), testGame.getTile(-1, 0))
        assertTrue("Nobody was met", log.take(human).isEmpty())

        sweeper.attacksThisTurn = 0
        val own = testGame.addUnit("Fighter", human, testGame.getTile(2, 0))
        AirInterception.airSweep(MapUnitCombatant(sweeper), testGame.getTile(-1, 0))
        val entry = log.take(human).single()
        assertTrue(entry.isSweep)
        assertSame(own, entry.interception!!.interceptor)
        assertSame(human, entry.defenderCiv)
        assertEquals(100 - sweeper.health, entry.damageToAttacker)
        assertEquals(100 - own.health, entry.interception!!.damageToInterceptor)
        assertTrue(log.take(human).isEmpty())
    }

    @Test
    fun `the loss of a city is told even at the end of a long war`() {
        val city = testGame.addCity(human, testGame.getTile(0, 0), initialPopulation = 5)
        testGame.addCity(human, testGame.getTile(-5, 0))
        testGame.addCity(computer, testGame.getTile(5, 0))
        human.diplomacyFunctions.makeCivilizationsMeet(computer)
        human.getDiplomacyManager(computer)!!.declareWar()
        val scout = testGame.addUnit("Warrior", human, testGame.getTile(0, 2))
        human.cache.updateViewableTiles()
        val archer = testGame.addUnit("Archer", computer, testGame.getTile(2, 2))
        repeat(60) {
            archer.attacksThisTurn = 0
            scout.health = 100
            Battle.attack(MapUnitCombatant(archer), MapUnitCombatant(scout))
        }
        city.health = 1
        val seen = human.viewableTiles.map { it.zeroBasedIndex }.toSet()
        Battle.attack(MapUnitCombatant(testGame.addUnit("Swordsman", computer, testGame.getTile(1, 0))), CityCombatant(city))
        assertSame(computer, city.civ)

        val told = log.take(human)
        assertTrue("Not everything", told.size < 60)
        assertTrue(told.last().takesCity)
        assertSame("Whose it was", human, told.last().defenderCiv)
        assertSame(human, told.last().cityBefore!!.owner)
        assertTrue(told.last().cityBefore!!.lands.isNotEmpty())
        assertFalse(told.first().takesCity)
        human.cache.updateViewableTiles()
        val unseen = seen - human.viewableTiles.map { it.zeroBasedIndex }.toSet()
        assertTrue(unseen.isNotEmpty())
        assertTrue("What is out of sight now is out of sight by this", told.last().lostSight.containsAll(unseen))
        assertTrue("Whoever survives sees as before", told.first().lostSight.isEmpty())
    }

    @Test
    fun `a strike tells what it has destroyed`() {
        testGame.addCity(human, testGame.getTile(4, 0), initialPopulation = 10) // the capital
        val city = testGame.addCity(human, testGame.getTile(-2, 0), initialPopulation = 3)
        val lands = city.tiles.map { it.toHexCoord() }.toSet()
        val health = city.health
        val wall = testGame.createTileImprovement("Unpillagable")
        val improved = testGame.getTile(-2, 1).apply { setImprovement(wall.name) }
        val dies = testGame.addUnit("Warrior", human, testGame.getTile(-1, 0)).apply { this.health = 40 }
        val farAway = testGame.addUnit("Warrior", human, testGame.getTile(3, 0))
        val missile = testGame.addUnit("Nuclear Missile", computer, null).apply { currentTile = testGame.getTile(6, 0) }
        human.diplomacyFunctions.makeCivilizationsMeet(computer)
        human.cache.updateViewableTiles()

        val seen = human.viewableTiles.map { it.zeroBasedIndex }.toSet()
        Nuke.NUKE(MapUnitCombatant(missile), city.getCenterTile())

        val strike = log.takeStrikes(human).single()
        assertEquals(listOf(city.location.toHexCoord() to health), strike.cities.map { it.place to it.health })
        assertFalse(city in human.cities)
        assertTrue(strike.razed.containsAll(lands))
        assertSame(city, strike.lostCities.single().city)
        assertEquals(human, strike.lostCities.single().owner)
        assertTrue(improved.position in strike.razed)
        human.cache.updateViewableTiles()
        val unseen = seen - human.viewableTiles.map { it.zeroBasedIndex }.toSet()
        assertTrue(unseen.isNotEmpty())
        assertTrue("What is out of sight now is out of sight by this", strike.lostSight.containsAll(unseen))
        val fallen = strike.fallen.single()
        assertSame(dies, fallen.unit)
        assertEquals(40, fallen.health)
        assertEquals(testGame.getTile(-1, 0).position, fallen.place)
        assertFalse(farAway.isDestroyed)
        assertTrue("Out of reach", strike.wounded.isEmpty())
        assertTrue(log.takeStrikes(human).isEmpty())
    }

    @Test
    fun `a nuclear strike keeps how many people a city had, for its plate`() {
        testGame.addCity(computer, testGame.getTile(-4, 0))
        val city = testGame.addCity(human, testGame.getTile(0, 0))
        city.population.setPopulation(8)
        val bomb = testGame.addUnit("Atomic Bomb", computer, testGame.getTile(-4, 0))
        human.cache.updateViewableTiles()
        Nuke.NUKE(MapUnitCombatant(bomb), testGame.getTile(0, 0))

        assertEquals(8, log.takeStrikes(human).single().cities.single { it.place == city.location }.population)
    }

    @Test
    fun `a withdrawal is known beforehand and told afterwards`() {
        val water = (-6..6).flatMap { x -> (-6..6).map { y -> x to y } }
        for ((x, y) in water) testGame.tileMap.getOrNull(x, y)?.apply { baseTerrain = "Coast"; setTerrainFeatures(emptyList()); setTransients() }
        var seen = false
        // By chance, so it is tried in several places
        for ((i, x) in listOf(-4, -1, 2).withIndex()) for (y in listOf(-2, 0, 2)) {
            val victim = testGame.addUnit("Caravel", human, testGame.getTile(x, y))
            val attacker = testGame.addUnit("Trireme", computer, testGame.getTile(x + 1, y))
            assertEquals(80, Battle.withdrawalChance(MapUnitCombatant(attacker), MapUnitCombatant(victim)))
            human.cache.updateViewableTiles()
            val before = victim.getTile()
            Battle.attack(MapUnitCombatant(attacker), MapUnitCombatant(victim))
            val entry = log.take(human).single()
            assertEquals(victim.getTile() != before, entry.withdrew)
            if (entry.withdrew) { seen = true; assertEquals(0, entry.damageToDefender) }
            victim.destroy()
            attacker.destroy()
        }
        assertTrue(seen)
    }
}
