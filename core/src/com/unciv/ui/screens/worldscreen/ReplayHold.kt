package com.unciv.ui.screens.worldscreen

/**
 *  Messages wait while the 3D map is showing what happened, so they don't cover the damage numbers.
 *  Never longer than [limit] milliseconds for each thing it shows, so that a message can't get lost if one never ends.
 */
class ReplayHold(private val limit: Long = 10_000) {
    private var since = -1L
    private var lastStep = 0

    /** Call with what the map says at [now] in milliseconds, `true` means: hold the messages */
    fun isHolding(isReplaying: Boolean, now: Long,
                  /** Changes whenever the replay gets on; the limit counts from the last change */
                  step: Int = 0,
                  /** Waiting for the player, behind a card: that time does not count towards the limit */
                  isPaused: Boolean = false): Boolean {
        if (!isReplaying) {
            since = -1
            return false
        }
        if (since < 0 || isPaused || step != lastStep) since = now
        lastStep = step
        return now - since < limit
    }
}
