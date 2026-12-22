package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.scenes.scene2d.Action

/**
 *  Runs [then] once [isMoving] is over and the player had a moment to see where the unit arrived.
 *  Never later than [MAX_SECONDS], so it doesn't feel slow.
 */
class AfterMoveAction(private val isMoving: () -> Boolean, private val then: () -> Unit) : Action() {
    companion object {
        const val SETTLE_SECONDS = 0.25f
        const val MAX_SECONDS = 1.5f
    }

    private var total = 0f
    private var settled = 0f

    override fun act(delta: Float): Boolean {
        total += delta
        if (!isMoving()) settled += delta
        if (settled < SETTLE_SECONDS && total < MAX_SECONDS) return false
        then()
        return true
    }
}
