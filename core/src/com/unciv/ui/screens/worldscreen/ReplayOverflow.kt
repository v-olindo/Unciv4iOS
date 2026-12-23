package com.unciv.ui.screens.worldscreen

import com.unciv.logic.battle.AttackLog
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.LocationAction
import com.unciv.logic.civilization.NotificationCategory
import com.unciv.logic.civilization.NotificationIcon
import com.unciv.logic.map.HexCoord

/** Of the fights during the others' turn only so many are played back. The rest are told of instead. */
object ReplayOverflow {
    /** Adds a notification that goes through the tiles of the [notShown] fights, one per tap */
    fun tell(civ: Civilization, notShown: List<HexCoord>) {
        if (notShown.isEmpty()) return
        val text = if (notShown.size == 1) "And one more attack" else "And [${notShown.size}] more attacks"
        civ.addNotification(text, LocationAction(notShown.distinct().asSequence()),
            NotificationCategory.War, NotificationIcon.War)
    }

    fun tell(civ: Civilization, all: List<AttackLog.Entry>, shown: List<AttackLog.Entry>) =
        tell(civ, (all - shown.toSet()).map { it.target })
}
