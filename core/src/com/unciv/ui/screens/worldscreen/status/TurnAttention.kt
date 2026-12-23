package com.unciv.ui.screens.worldscreen.status

import com.unciv.ui.screens.worldscreen.status.NextTurnAction.*
import yairm210.purity.annotations.Readonly

/**
 *  What the one turn button on touch devices asks the player to do next, see docs/ios-port/Turn-flow.md.
 *  Upstream's order, used by the desktop button, is the declaration order of [NextTurnAction].
 */
object TurnAttention {
    /** Nothing can be done while one of these applies */
    private val blocking = listOf(RetryUpload, NextTurnAction.AutoPlay, Working, Waiting, SkipReplay)

    /** Things the player has to do or decide, most urgent first */
    private val attention = listOf(
        PickTech, PickPolicy, PickConstruction,
        NextUnit,
        PickPromotion, FoundPantheon, ExpandPantheon, FoundReligion, EnhanceReligion, ReformReligion, PickGreatPerson,
        AnswerTrade, MoveSpies, WorldCongressVote,
        MoveAutomatedUnits // only when the player turned off moving them at turn start
    )

    val order: List<NextTurnAction> = blocking + attention + NextTurn

    /** @param main What the button shows
     *  @param badges The other pending things, each reachable by its own badge */
    data class Items(val main: NextTurnAction, val badges: List<NextTurnAction>)

    /** @param isPostponed for pending things that come last, right before the next turn */
    @Readonly
    fun of(isPostponed: (NextTurnAction) -> Boolean = { false }, isPending: (NextTurnAction) -> Boolean): Items {
        val pending = order.filter { it != NextTurn && isPending(it) }
        val main = pending.firstOrNull { !isPostponed(it) } ?: pending.firstOrNull() ?: NextTurn
        val badges = if (main in blocking) emptyList()
            else attention.filter { it != main && isPending(it) }
        return Items(main, badges)
    }
}
