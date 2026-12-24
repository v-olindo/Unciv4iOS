package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.scenes.scene2d.Action

/**
 *  Runs [then] once [isMoving] is over and the player had a moment to see where the unit arrived.
 *  A move is always seen to its end; [MAX_SECONDS] only guards against one that never ends. Time is counted as the
 *  animations count it, no more than [MAX_STEP] a frame, or where frames are slow the wait would be over first.
 */
class AfterMoveAction(private val isMoving: () -> Boolean, private val then: () -> Unit) : Action() {
    companion object {
        const val SETTLE_SECONDS = 0.35f
        /** Longer than the longest march, a flight across the map */
        const val MAX_SECONDS = 6f
        const val MAX_STEP = 0.05f
    }

    private var total = 0f
    private var settled = 0f

    override fun act(delta: Float): Boolean {
        val step = minOf(delta, MAX_STEP)
        total += step
        if (!isMoving()) settled += step
        if (settled < SETTLE_SECONDS && total < MAX_SECONDS) return false
        then()
        return true
    }
}
