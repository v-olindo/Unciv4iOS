package com.unciv.ui.screens.worldscreen

import com.unciv.logic.civilization.diplomacy.WarForecast
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.civilization.Notification
import com.unciv.logic.civilization.Civilization
import com.badlogic.gdx.math.Rectangle
import com.unciv.UncivGame
import com.unciv.json.json
import com.unciv.logic.battle.InterceptionForecast
import com.unciv.logic.battle.CityCombatant
import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.PopupAlert
import com.unciv.logic.civilization.managers.EspionageManager
import com.unciv.logic.map.HexCoord
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.diplomacyscreen.StableOfferOrder
import com.unciv.ui.screens.worldscreen.bottombar.BattleTable
import com.unciv.ui.screens.worldscreen.status.NextTurnMenu
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(BaseTestRunner::class)
class PlaytestBehaviourTest {

    /** [TestGame] replaces global state that other tests rely on */
    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    @Test
    fun turnMenuKeepsOffTheButtonThatOpenedIt() {
        // Stage of a phone in landscape and in portrait, the turn button in the bottom right corner
        for ((stageWidth, stageHeight) in listOf(1170f to 540f, 540f to 1170f)) {
            val button = Rectangle(stageWidth - 230f, 60f, 210f, 110f)
            for (menuHeight in listOf(150f, 280f, stageHeight - 100f)) {
                val width = 260f
                val center = NextTurnMenu.centerClearOf(button, stageHeight, width, menuHeight)
                val menu = Rectangle(center.x - width / 2, center.y - menuHeight / 2, width, menuHeight)
                assertFalse("$menu covers $button", menu.overlaps(button))
            }
        }
    }

    private fun offer(name: String, amount: Int) =
        TradeOffer(name, TradeOfferType.Luxury_Resource, amount, duration = 30)

    @Test
    fun tradeRowsStayInPlaceWhileAmountsChange() {
        val order = StableOfferOrder()
        order.arrange(listOf(offer("Silk", 3), offer("Wine", 2)), emptyList())
        // One Silk was offered, sorting by amount would now put Wine first
        val after = order.arrange(listOf(offer("Wine", 2), offer("Silk", 2)), listOf(offer("Silk", 1)))
        assertEquals(listOf("Silk", "Wine"), after.map { it.offer.name })
        // All of it offered: the row stays, so that Wine doesn't move under the finger
        val usedUp = order.arrange(listOf(offer("Wine", 2)), listOf(offer("Silk", 3)))
        assertEquals(listOf("Silk" to true, "Wine" to false), usedUp.map { it.offer.name to it.isUsedUp })
        // Gone for another reason: no row
        assertEquals(listOf("Wine"), order.arrange(listOf(offer("Wine", 2)), emptyList()).map { it.offer.name })
    }

    @Test
    fun spiesLeftInTheHideoutAreNotAskedAboutAgain() {
        val game = TestGame()
        game.gameInfo.gameParameters.espionageEnabled = true
        game.makeHexagonalMap(3)
        val civ = game.addCiv()
        val other = game.addCiv()
        game.addCity(other, game.getTile(HexCoord.Zero))
        civ.viewableTiles = setOf()
        game.getTile(HexCoord.Zero).setExplored(civ, true)
        val manager: EspionageManager = civ.espionageManager
        val spy = manager.addSpy()
        assertTrue(manager.shouldShowMoveSpies())

        manager.leaveIdleSpies()
        assertFalse(manager.shouldShowMoveSpies())
        val saved = json().fromJson(EspionageManager::class.java, json().toJson(manager))
        assertEquals(setOf(spy.name), saved.spiesLeftIdle)
        assertEquals(setOf(spy.name), manager.clone().spiesLeftIdle)

        manager.addSpy() // a new one is asked about
        assertTrue(manager.shouldShowMoveSpies())
        manager.leaveIdleSpies()
        spy.moveTo(null) // back from somewhere
        assertTrue(manager.shouldShowMoveSpies())
    }

    @Test
    fun meetingAnEnemyComesBeforeItsDeclarationOfWar() {
        val game = TestGame()
        val viewer = game.addCiv(isPlayer = true)
        val cityState = game.addCiv(cityStateType = "Militaristic")
        val stranger = game.addCiv()
        game.makeHexagonalMap(3)
        game.addCity(cityState, game.getTile(HexCoord.Zero)) // without one it counts as destroyed
        viewer.popupAlerts.add(PopupAlert(AlertType.FirstContact, stranger.civID))
        viewer.popupAlerts.add(PopupAlert(AlertType.FirstContact, cityState.civID))
        assertNull(RoutineAlerts.contactBeforeWar(viewer))
        viewer.popupAlerts.add(PopupAlert(AlertType.WarDeclaration, cityState.civID))
        assertEquals(cityState.civID, RoutineAlerts.contactBeforeWar(viewer)?.value)
    }

    @Test
    fun namingAGreatPersonIsNotShownToPlayers() {
        assertTrue(UniqueType.OneTimeUnitGetsName.flags.any { it.name == "HiddenToUsers" })
    }

    @Test
    fun whereThePlayerLookedIsSavedWithTheGame() {
        val game = TestGame()
        game.gameInfo.lastViewCivID = "Rome"
        game.gameInfo.lastViewPosition = HexCoord(2, -1)
        game.gameInfo.lastViewUnitID = 7
        // Autosaves write a clone
        val saved = game.gameInfo.clone()
        assertEquals("Rome", saved.lastViewCivID)
        assertEquals(HexCoord(2, -1), saved.lastViewPosition)
        assertEquals(7, saved.lastViewUnitID)
    }

    @Test
    fun thePreviewWarnsOnlyWhenEitherSideCanFall() {
        assertTrue(BattleTable.mayBothFall(20, 25, 10, 12))
        assertFalse(BattleTable.mayBothFall(100, 25, 10, 12)) // we can't die
        assertFalse(BattleTable.mayBothFall(20, 25, 50, 12)) // they can't
        assertTrue(BattleTable.mayBothFall(20, 25, 11, 10, defenderFallsAt = 1)) // a city is taken at 1
    }

    @Test
    fun aStrikeForecastNamesOnlyInterceptorsWeCanSee() {
        val game = TestGame()
        game.makeHexagonalMap(6)
        val us = game.addCiv(isPlayer = true)
        val them = game.addCiv()
        game.addCity(us, game.getTile(HexCoord.Zero))
        val theirCity = game.addCity(them, game.getTile(HexCoord.of(3, 0)))
        us.diplomacyFunctions.makeCivilizationsMeet(them)
        us.getDiplomacyManager(them)!!.declareWar()
        val bomber = MapUnitCombatant(game.addUnit("Bomber", us, game.getTile(HexCoord.Zero)))
        val fighter = game.addUnit("Triplane", them, theirCity.getCenterTile())
        val target = CityCombatant(theirCity)
        fun forecast() = InterceptionForecast.getPossibleDamage(bomber, theirCity.getCenterTile(), target)

        us.viewableTiles = emptySet()
        assertEquals("A fighter in the fog is not given away", 0, forecast())
        us.viewableTiles = setOf(theirCity.getCenterTile())
        assertTrue(forecast() > 0)
        assertEquals("Forecasting takes no shot", 0, fighter.attacksThisTurn)
        assertEquals(100, bomber.getHealth())
    }

    @Test
    fun theWarForecastNamesThoseWhoWouldFollow() {
        val game = TestGame()
        val us = game.addCiv(isPlayer = true)
        val target = game.addCiv()
        val partner = game.addCiv()
        val theirCityState = game.addCiv(cityStateType = "Militaristic")
        val partnersCityState = game.addCiv(cityStateType = "Militaristic")
        val ourCityState = game.addCiv(cityStateType = "Militaristic")
        game.makeHexagonalMap(8)
        for ((index, civ) in listOf(us, target, partner, theirCityState, partnersCityState, ourCityState).withIndex())
            game.addCity(civ, game.getTile(index * 3 - 8, 0))
        for (other in listOf(target, ourCityState)) us.diplomacyFunctions.makeCivilizationsMeet(other)
        target.diplomacyFunctions.makeCivilizationsMeet(partner)
        target.diplomacyFunctions.makeCivilizationsMeet(theirCityState)
        partner.diplomacyFunctions.makeCivilizationsMeet(partnersCityState)
        target.getDiplomacyManager(partner)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
        fun ally(cityState: Civilization, of: Civilization) {
            if (!cityState.knows(of)) cityState.diplomacyFunctions.makeCivilizationsMeet(of)
            cityState.getDiplomacyManager(of)!!.setInfluence(80f)
            assertEquals(of, cityState.allyCiv)
        }
        ally(theirCityState, target)
        ally(partnersCityState, partner)
        ally(ourCityState, us)

        val forecast = WarForecast.of(us, target)
        assertEquals(setOf(partner, theirCityState, partnersCityState), forecast.against.toSet())
        assertEquals(listOf(ourCityState), forecast.withUs)

        // And that is what then happens
        us.getDiplomacyManager(target)!!.declareWar()
        for (enemy in forecast.against) assertTrue("${enemy.civName} is at war with us", us.isAtWarWith(enemy))
        for (friend in forecast.withUs) assertTrue(friend.isAtWarWith(target))
    }

    @Test
    fun theGravestNewsLeadsTheColumn() {
        fun news(text: String, category: Notification.NotificationCategory) = Notification(text, emptyArray(), null, category)
        val lost = news("[Rome] has conquered our city of [Boston]!", Notification.NotificationCategory.War)
        val war = news("[Rome] has declared war on us!", Notification.NotificationCategory.Diplomacy)
        val grown = news("[Washington] has grown!", Notification.NotificationCategory.Cities)
        val built = news("[Monument] has been built in [Washington]", Notification.NotificationCategory.Production)
        assertEquals(listOf(lost, war, built, grown), byGravity(listOf(lost, war, grown, built)))
    }
}
