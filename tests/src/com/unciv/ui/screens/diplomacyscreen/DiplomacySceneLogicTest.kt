package com.unciv.ui.screens.diplomacyscreen

import com.unciv.json.json
import com.unciv.logic.trade.TradeRequest
import com.unciv.logic.automation.civilization.TradeAutomation
import com.unciv.Constants
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.civilization.diplomacy.DiplomacyManager
import com.unciv.logic.civilization.diplomacy.DiplomaticModifiers
import com.unciv.logic.map.HexCoord
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeEvaluation
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.logic.trade.TradeOffersList
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.diplomacyscreen.scene.DealMood
import com.unciv.ui.screens.diplomacyscreen.scene.DealOpinion
import com.unciv.ui.screens.diplomacyscreen.scene.RelationScale
import com.unciv.ui.screens.diplomacyscreen.scene.RelationshipSummary
import com.unciv.ui.screens.diplomacyscreen.scene.RelationshipSummary.Direction
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** The parts of the diplomacy scene that decide and calculate, without its widgets */
@RunWith(BaseTestRunner::class)
class DiplomacySceneLogicTest {
    private val testGame = TestGame()
    private lateinit var us: Civilization
    private lateinit var them: Civilization
    private lateinit var third: Civilization
    private val ours: DiplomacyManager get() = us.getDiplomacyManager(them)!!
    private val theirs: DiplomacyManager get() = them.getDiplomacyManager(us)!!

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
        for (civ in listOf(us, them)) civ.addGold(1000)
    }

    private fun gold(amount: Int) = TradeOffer("Gold", TradeOfferType.Gold, amount, testGame.gameInfo.speed)
    private fun perTurn(amount: Int, duration: Int) = TradeOffer("Gold per turn", TradeOfferType.Gold_Per_Turn, amount, duration)
    private fun luxury(name: String, amount: Int) = TradeOffer(name, TradeOfferType.Luxury_Resource, amount, 25)

    private fun trade(we: Int, they: Int) = Trade().apply {
        if (we > 0) ourOffers.add(gold(we))
        if (they > 0) theirOffers.add(gold(they))
    }

    //region Summary
    @Test
    fun `reasons are theirs and the strongest comes first`() {
        theirs.setModifier(DiplomaticModifiers.YearsOfPeace, 5f)
        theirs.setModifier(DiplomaticModifiers.DeclaredWarOnUs, -20f)
        ours.setModifier(DiplomaticModifiers.StealingTerritory, -40f) // What we think is not a reason
        val reasons = RelationshipSummary(us, them).reasons
        assertEquals(listOf(-20, 5), reasons.map { it.value })
        assertEquals(DiplomaticModifiers.DeclaredWarOnUs.text, reasons.first().text)
    }

    @Test
    fun `an attacked city-state does not count when it was destroyed`() {
        theirs.setModifier(DiplomaticModifiers.AttackedProtectedMinor, -15f)
        theirs.setModifier(DiplomaticModifiers.DestroyedProtectedMinor, -10f)
        assertEquals(listOf(-10), RelationshipSummary(us, them).reasons.map { it.value })
    }

    @Test
    fun `friendship is mutual and a denunciation is not`() {
        ours.signDeclarationOfFriendship()
        val friendship = RelationshipSummary(us, them).commitments.single()
        assertEquals(Direction.Mutual, friendship.direction)
        assertEquals(ours.getFlag(DiplomacyFlags.DeclarationOfFriendship), friendship.turns)

        theirs.setFlag(DiplomacyFlags.Denunciation, 12)
        val denunciation = RelationshipSummary(us, them).commitments.single { !it.isFriendly }
        assertEquals(Direction.TheyGive, denunciation.direction)
        assertEquals(12, denunciation.turns)
    }

    @Test
    fun `equal trades are all listed but a treaty only once`() {
        repeat(2) { index ->
            ours.trades.add(Trade().apply {
                theirOffers.add(perTurn(5, 10 + index))
                ourOffers.add(TradeOffer("Defensive Pact", TradeOfferType.Treaty, 1, 20))
                theirOffers.add(TradeOffer("Defensive Pact", TradeOfferType.Treaty, 1, 20))
            })
        }
        val commitments = RelationshipSummary(us, them).commitments
        assertEquals(listOf(10, 11), commitments.filter { it.direction == Direction.TheyGive }.map { it.turns })
        assertEquals(1, commitments.count { it.direction == Direction.Mutual })
    }

    @Test
    fun `wars of others are only known if we know them`() {
        them.diplomacyFunctions.makeCivilizationsMeet(third)
        them.getDiplomacyManager(third)!!.declareWar()
        assertTrue(RelationshipSummary(us, them).theirOtherEnemies.isEmpty())

        us.diplomacyFunctions.makeCivilizationsMeet(third)
        assertEquals(listOf(third), RelationshipSummary(us, them).theirOtherEnemies)
        us.getDiplomacyManager(third)!!.declareWar()
        assertEquals(listOf(third), RelationshipSummary(us, them).commonEnemies)
        assertTrue(RelationshipSummary(us, them).theirOtherEnemies.isEmpty())
    }

    @Test
    fun `only luxuries the other side lacks are wanted`() {
        val available = TradeOffersList().apply { add(luxury("Gems", 2)); add(luxury("Silk", 1)); add(luxury("Wine", 0)); add(gold(100)) }
        val owned = TradeOffersList().apply { add(luxury("Silk", 1)) }
        assertEquals(listOf("Gems"), RelationshipSummary.missingLuxuries(available, owned).map { it.name })
    }
    //endregion

    //region Mood
    @Test
    fun `mood says accepted exactly when they would accept`() {
        for ((we, they) in listOf(0 to 100, 100 to 0, 100 to 100, 100 to 110, 110 to 100, 500 to 20, 20 to 500)) {
            val trade = trade(we, they)
            val evaluation = TradeEvaluation()
            val reversed = trade.reverse()
            val accepts = evaluation.isTradeValid(reversed, them, us) && evaluation.isTradeAcceptable(reversed, them, us)
            assertEquals("We give $we for $they", accepts, DealMood.get(trade, us, them).opinion.isAccepted)
        }
    }

    /** As seen in a playtest: "would accept", and on their turn the same deal came back asking 1 gold per turn more */
    @Test
    fun `a deal without surplus can turn into a counteroffer and says so`() {
        for (civ in listOf(us, them)) civ.tech.addTechnology("Writing")
        val embassy = TradeOffer(Constants.acceptEmbassy, TradeOfferType.Embassy, speed = testGame.gameInfo.speed)
        val value = (30 * testGame.gameInfo.speed.goldCostModifier).toInt()
        val trade = Trade().apply { ourOffers.add(embassy); theirOffers.add(gold(value)) }

        them.stats.statsForNextTurn.gold = 10f
        us.stats.statsForNextTurn.gold = 3f
        assertEquals(DealOpinion.BarelyAccepts, DealMood.get(trade, us, them).opinion)

        them.stats.statsForNextTurn.gold = 1f // Their income shrank by their turn
        them.tradeRequests.add(TradeRequest(us.civID, trade.reverse()))
        TradeAutomation.respondToTradeRequests(them, true)

        val request = us.tradeRequests.single()
        val counter = request.trade
        // Marked as an answer to what we sent, with what was added to it told apart
        val added = counter.ourOffers.single { it.type == TradeOfferType.Gold_Per_Turn }
        assertEquals(0, request.proposedAmount(added, isOurs = true))
        assertEquals(value, request.proposedAmount(counter.theirOffers.single(), isOurs = false))
        val saved = json().fromJson(TradeRequest::class.java, json().toJson(request))
        assertEquals(value, saved.counterofferTo!!.theirOffers.single().amount)
        assertEquals(value, counter.theirOffers.single().amount)
        assertEquals(1, counter.ourOffers.single { it.type == TradeOfferType.Gold_Per_Turn }.amount)
    }

    @Test
    fun `mood knows empty and impossible deals`() {
        assertEquals(DealOpinion.NoDeal, DealMood.get(Trade(), us, them).opinion)
        assertEquals(DealOpinion.Impossible, DealMood.get(trade(us.gold * 2, 0) /* A little more than we have is tolerated */, us, them).opinion)
    }

    @Test
    fun `evaluating leaves the deal as it was`() {
        val trade = trade(100, 50)
        DealMood.get(trade, us, them)
        assertEquals(100, trade.ourOffers.single().amount)
        assertEquals(50, trade.theirOffers.single().amount)
    }

    @Test
    fun `mood grows with what they get`() {
        assertEquals(DealOpinion.Refuses, DealMood.rate(surplus = -300, gain = 100).opinion)
        assertEquals(DealOpinion.AlmostThere, DealMood.rate(surplus = -20, gain = 380).opinion)
        assertEquals(DealOpinion.BarelyAccepts, DealMood.rate(surplus = 0, gain = 400).opinion)
        assertEquals(DealOpinion.BarelyAccepts, DealMood.rate(surplus = 3, gain = 400).opinion)
        assertEquals(DealOpinion.Accepts, DealMood.rate(surplus = 4, gain = 400).opinion)
        assertEquals(DealOpinion.Delighted, DealMood.rate(surplus = 300, gain = 400).opinion)
        // The middle of the bar is where they start to agree
        assertEquals(0.5f, DealMood.rate(surplus = 0, gain = 400).balance, 0.001f)
        assertTrue(DealMood.rate(surplus = -1, gain = 400).balance < 0.5f)
        assertEquals(0f, DealMood.rate(surplus = -100000, gain = 0).balance, 0.001f)
    }
    //endregion

    //region Influence
    @Test
    fun `influence needed for the next level`() {
        assertEquals(1 to "Friend", RelationScale.toNextLevel(29f, 182f, false))
        assertEquals(30 to "Ally", RelationScale.toNextLevel(30f, null, false))
        // The present ally has to be surpassed, not only reached
        assertEquals(124 to "Ally", RelationScale.toNextLevel(59f, 182f, false))
        assertNull(RelationScale.toNextLevel(80f, null, true))
    }

    @Test
    fun `scale has room for everything on it`() {
        for (influence in listOf(-60f, 0f, 29f, 59.6f, 400f)) for (ally in listOf(null, 40f, 182f)) {
            val scale = RelationScale.forInfluence(influence, ally)
            assertTrue(scale.value in scale.min..scale.max)
            for (mark in scale.marks) assertTrue(mark.value in scale.min..scale.max)
        }
        assertEquals(182f, RelationScale.forInfluence(29f, 182f).marks.last().value, 0f)
        assertEquals(60f, RelationScale.forInfluence(29f, 40f).marks.last().value, 0f)
        assertEquals(0.5f, RelationScale.forOpinion(0f).let { it.position(it.value) }, 0f)
        assertFalse(RelationScale.forOpinion(500f).let { it.position(it.value) } > 1f)
    }
    //endregion
}
