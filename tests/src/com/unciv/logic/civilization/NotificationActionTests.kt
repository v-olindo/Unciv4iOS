package com.unciv.logic.civilization

import com.unciv.json.json
import com.unciv.logic.city.City
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class NotificationActionTests {
    private val testGame = TestGame()
    private lateinit var player: Civilization
    private lateinit var cityState: Civilization

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(5)
        // Setting up a clone needs nations that are in the ruleset
        val nations = testGame.ruleset.nations.values
        player = testGame.addCiv(nations.first { it.isMajorCiv }, isPlayer = true)
        cityState = testGame.addCiv(nations.first { it.isCityState })
        testGame.addCity(player, testGame.getTile(HexCoord.Zero))
        testGame.addCity(cityState, testGame.getTile(HexCoord.of(3, 0)))
        player.diplomacyFunctions.makeCivilizationsMeet(cityState)
    }

    /** Every new turn and every undo continues with a clone, which shares the notifications */
    @Test
    fun `diplomacy notification leads to the running game after it was cloned`() {
        for (showTrade in listOf(false, true)) {
            player.notifications.clear()
            player.addNotification("Quest!", DiplomacyAction(cityState, showTrade), NotificationCategory.Diplomacy)
            val clone = testGame.gameInfo.clone().apply { setTransients() }
            val clonedPlayer = clone.getCivilization(player.civID)
            val action = clonedPlayer.notifications.single().actions.single() as DiplomacyAction

            val found = action.getOtherCiv(clone)
            assertSame(clone.getCivilization(cityState.civID), found)
            assertNotSame(cityState, found)

            // So what the player pays for arrives
            clonedPlayer.addGold(1000)
            found.cityStateFunctions.receiveGoldGift(clonedPlayer, 250)
            assertTrue(clone.getCivilization(cityState.civID).getDiplomacyManager(clonedPlayer)!!.getInfluence() > 0f)
            assertEquals(0f, cityState.getDiplomacyManager(player)!!.getInfluence(), 0.01f)
        }
    }

    @Test
    fun `using it in one game does not tie it to that game`() {
        val action = DiplomacyAction(cityState)
        action.getOtherCiv(testGame.gameInfo)
        val clone = testGame.gameInfo.clone().apply { setTransients() }
        assertSame(clone.getCivilization(cityState.civID), action.getOtherCiv(clone))
    }

    @Test
    fun `diplomacy notification can be saved and loaded`() {
        val notification = Notification("Quest!", arrayOf(), listOf(DiplomacyAction(cityState, true)))
        val loaded = json().fromJson(Notification::class.java, json().toJson(notification))
        val action = loaded.actions.single() as DiplomacyAction
        assertSame(cityState, action.getOtherCiv(testGame.gameInfo))
        assertEquals(json().toJson(notification), json().toJson(loaded))
    }

    @Test
    fun `no action holds an object of a game`() {
        val gameObjects = listOf(Civilization::class.java, City::class.java, Tile::class.java, MapUnit::class.java)
        for (holder in Class.forName("com.unciv.logic.civilization.NotificationActionsDeserializer").declaredFields) {
            if (!NotificationAction::class.java.isAssignableFrom(holder.type)) continue
            for (field in holder.type.declaredFields)
                assertTrue("${holder.name}.${field.name}", gameObjects.none { it.isAssignableFrom(field.type) })
        }
    }
}
