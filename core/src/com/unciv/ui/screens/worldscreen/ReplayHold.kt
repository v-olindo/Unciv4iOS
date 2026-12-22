package com.unciv.ui.screens.worldscreen

/**
 *  Messages wait while the 3D map is showing what happened, so they don't cover the damage numbers.
 *  Never longer than [limit] milliseconds, so that a message can't get lost.
 */
class ReplayHold(private val limit: Long = 10_000) {
    private var since = -1L

    /** Call with what the map says at [now] in milliseconds, `true` means: hold the messages */
    fun isHolding(isReplaying: Boolean, now: Long): Boolean {
        if (!isReplaying) {
            since = -1
            return false
        }
        if (since < 0) since = now
        return now - since < limit
    }
}
