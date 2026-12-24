package com.unciv.ui.screens.worldscreen

import com.unciv.logic.map.HexCoord

/**
 *  Where the player was looking when they ended the turn. Cards and the replay of the others' fights take the
 *  camera around the world, and once they are through it goes back there, unless the last of it was the player's
 *  own loss or win, or the player has moved on by themselves.
 */
class ReturnView {
    private var game = ""
    private var turn = -1
    private var place: HexCoord? = null

    fun remember(gameId: String, turns: Int, position: HexCoord?) {
        game = gameId
        turn = turns
        place = position
    }

    /** The player went somewhere, or what they have just seen is where they are needed */
    fun forget() {
        place = null
    }

    val isPending get() = place != null

    /**
     *  Called once everything has been shown, and good for one time.
     *  @return where to go back to, or `null` to stay. Nothing is remembered for another game, or an older turn. */
    fun take(gameId: String, turns: Int, isOnOwnOutcome: Boolean): HexCoord? {
        val result = place.takeIf { gameId == game && turns == turn + 1 && !isOnOwnOutcome }
        place = null
        return result
    }
}
