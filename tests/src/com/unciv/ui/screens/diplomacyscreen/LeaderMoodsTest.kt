package com.unciv.ui.screens.diplomacyscreen

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.map.HexCoord
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderMoods
import com.unciv.ui.theme.LeaderMood
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** Which face a leader makes, from the state of diplomacy: the "Moods" line of docs/ios-port/Leader-animation.md */
@RunWith(BaseTestRunner::class)
class LeaderMoodsTest {
    private val testGame = TestGame()
    private lateinit var us: Civilization
    private lateinit var them: Civilization
    private lateinit var third: Civilization

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(8)
        us = testGame.addCiv(isPlayer = true)
        them = testGame.addCiv()
        third = testGame.addCiv()
        testGame.addCity(us, testGame.getTile(HexCoord.Zero))
        testGame.addCity(them, testGame.getTile(HexCoord.of(5, 0)))
        testGame.addCity(third, testGame.getTile(HexCoord.of(-5, 0)))
        us.diplomacyFunctions.makeCivilizationsMeet(them)
    }

    @Test
    fun `calm with strangers, oneself and those one has just met`() {
        assertEquals(LeaderMood.Calm, LeaderMoods.of(them, us))
        assertEquals(LeaderMood.Calm, LeaderMoods.of(us, us))
        assertEquals(LeaderMood.Calm, LeaderMoods.of(third, us))
    }

    @Test
    fun `angry at war`() {
        us.getDiplomacyManager(them)!!.declareWar()
        assertEquals(LeaderMood.Angry, LeaderMoods.of(them, us))
        assertEquals(LeaderMood.Angry, LeaderMoods.of(us, them))
        assertEquals(LeaderMood.Angry, LeaderMoods.unlessHostile(false, them, us))
    }

    @Test
    fun `angry whoever denounced whom`() {
        us.getDiplomacyManager(them)!!.denounce()
        assertEquals(LeaderMood.Angry, LeaderMoods.of(them, us))
        assertEquals(LeaderMood.Angry, LeaderMoods.of(us, them))
    }

    @Test
    fun `pleased as a declared friend, unless denounced`() {
        us.getDiplomacyManager(them)!!.signDeclarationOfFriendship()
        assertEquals(LeaderMood.Pleased, LeaderMoods.of(them, us))
        assertEquals(LeaderMood.Angry, LeaderMoods.unlessHostile(true, them, us))
        them.getDiplomacyManager(us)!!.setFlag(DiplomacyFlags.Denunciation, 30)
        assertEquals(LeaderMood.Angry, LeaderMoods.of(them, us))
    }

    @Test
    fun `defeated when they have nothing left`() {
        them.cities.first().destroyCity(overrideSafeties = true)
        assertEquals(true, them.isDefeated())
        assertEquals(LeaderMood.Defeated, LeaderMoods.of(them, us))
    }
}
