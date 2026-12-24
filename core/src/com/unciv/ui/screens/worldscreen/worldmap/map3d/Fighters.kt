package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Who takes part in a fight, among those shown on the map */
object Fighters {
    /** The one that is shown already, if there is something to see of it, or else a new one. `null` if that cannot be seen either: then there is no model for it. */
    fun <T : Any> shownOrNew(shown: List<T>, isIt: (T) -> Boolean, canBeSeen: (T) -> Boolean, make: () -> T): T? =
        shown.firstOrNull { isIt(it) && canBeSeen(it) } ?: make().takeIf(canBeSeen)
}
