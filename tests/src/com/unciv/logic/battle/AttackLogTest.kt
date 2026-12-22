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
}
