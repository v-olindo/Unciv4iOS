package com.unciv.ui.screens.worldscreen.status

import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.status.NextTurnAction.*
import org.junit.Assert
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class TurnAttentionTest {
    private fun items(vararg pending: NextTurnAction) = TurnAttention.of { it in pending || it == NextTurn }

    @Test
    fun nothingPendingMeansNextTurn() {
        Assert.assertEquals(TurnAttention.Items(NextTurn, emptyList()), items())
    }

    @Test
    fun researchThenPolicyThenConstructionThenUnits() {
        val all = arrayOf(NextUnit, PickConstruction, PickPolicy, PickTech)
        Assert.assertEquals(TurnAttention.Items(PickTech, listOf(PickPolicy, PickConstruction, NextUnit)), items(*all))
        Assert.assertEquals(PickPolicy, items(NextUnit, PickConstruction, PickPolicy).main)
        Assert.assertEquals(PickConstruction, items(NextUnit, PickConstruction).main)
    }

    @Test
    fun decisionsComeAfterUnitsAndBeforeDiplomacy() {
        val result = items(WorldCongressVote, AnswerTrade, PickGreatPerson, FoundPantheon, PickPromotion, NextUnit)
        Assert.assertEquals(NextUnit, result.main)
        Assert.assertEquals(listOf(PickPromotion, FoundPantheon, PickGreatPerson, AnswerTrade, WorldCongressVote), result.badges)
    }

    @Test
    fun blockingStatesHaveNoBadges() {
        Assert.assertEquals(TurnAttention.Items(Waiting, emptyList()), items(Waiting, PickTech, NextUnit))
    }

    @Test
    fun postponedThingsComeLast() {
        fun items(vararg pending: NextTurnAction) = TurnAttention.of({ it == PickPolicy }) { it in pending }
        Assert.assertEquals(TurnAttention.Items(NextUnit, listOf(PickPolicy)), items(PickPolicy, NextUnit))
        Assert.assertEquals(TurnAttention.Items(PickPolicy, emptyList()), items(PickPolicy))
        Assert.assertEquals(NextTurn, items().main)
    }

    @Test
    fun everyActionIsRanked() {
        Assert.assertEquals(NextTurnAction.entries.toSet() - Default, TurnAttention.order.toSet())
        Assert.assertEquals(TurnAttention.order.size, TurnAttention.order.toSet().size)
    }
}
