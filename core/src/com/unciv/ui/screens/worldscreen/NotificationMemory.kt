package com.unciv.ui.screens.worldscreen

import com.unciv.logic.civilization.Notification
import java.util.IdentityHashMap

/**
 *  What the player already did with this turn's notifications. It outlives the [WorldScreen], which
 *  is rebuilt e.g. when the device is rotated. Entries are recognized by their text, so copies of the
 *  game state don't bring dismissed ones back.
 */
class NotificationMemory {
    /** [nth] tells entries with the same text apart */
    data class Key(val text: String, val nth: Int)

    private var turn: String? = null
    val dismissed = HashSet<Key>()
    /** Already shown with their text once */
    val seen = HashSet<Key>()

    /** Forgets everything when [turnId] is not the one remembered */
    fun startTurn(turnId: String) {
        if (turnId == turn) return
        turn = turnId
        dismissed.clear()
        seen.clear()
    }

    fun keysOf(notifications: List<Notification>): IdentityHashMap<Notification, Key> {
        val count = HashMap<String, Int>()
        val keys = IdentityHashMap<Notification, Key>()
        for (notification in notifications) {
            val nth = count[notification.text] ?: 0
            count[notification.text] = nth + 1
            keys[notification] = Key(notification.text, nth)
        }
        return keys
    }
}
