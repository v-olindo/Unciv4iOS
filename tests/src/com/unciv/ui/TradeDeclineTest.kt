package com.unciv.ui

import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.logic.trade.TradeRequest
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class TradeDeclineTest {
    @Test
    fun aPlayerWhoDeclinesALuxuryExchangeIsLeftAloneForTenTurns() {
        val testGame = TestGame()
        testGame.makeHexagonalMap(3)
        val player = testGame.addCiv(isPlayer = true)
        val ai = testGame.addCiv()
        ai.diplomacyFunctions.makeCivilizationsMeet(player)
        val trade = Trade()
        trade.ourOffers.add(TradeOffer("Silk", TradeOfferType.Luxury_Resource, speed = testGame.gameInfo.speed))
        trade.theirOffers.add(TradeOffer("Wine", TradeOfferType.Luxury_Resource, speed = testGame.gameInfo.speed))

        TradeRequest(ai.civID, trade).decline(player)

        assertEquals(10, ai.getDiplomacyManager(player)!!.getFlag(DiplomacyFlags.DeclinedLuxExchange))
    }
}
