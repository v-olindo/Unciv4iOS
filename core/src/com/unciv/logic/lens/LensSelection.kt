package com.unciv.logic.lens

/**
 *  Decides which lens is active: the player's [choice], except that selecting a unit that can found cities
 *  turns on [MapLens.Settler] until that unit is deselected.
 *
 *  While such a unit is selected, an explicit choice wins over the automatic lens, including the choice to turn it off.
 *  @property automaticSettlerLens Backing setting
 */
class LensSelection(private val automaticSettlerLens: () -> Boolean) {
    /** What the player chose, and what comes back once a settler is deselected */
    var choice = MapLens.None
        private set

    private var settlerId: Int? = null
    /** Explicit choice made while the current settler is selected */
    private var settlerOverride: MapLens? = null

    val active: MapLens
        get() = if (settlerId == null) choice
            else settlerOverride ?: if (automaticSettlerLens()) MapLens.Settler else choice

    val isSettlerSelected get() = settlerId != null

    /** @param unitId id of the selected unit if it can found cities, null otherwise */
    fun onSettlerSelected(unitId: Int?) {
        if (unitId == settlerId) return
        settlerId = unitId
        settlerOverride = null
    }

    /** Player tapped a lens: turn it on, or off if it is the active one */
    fun toggle(lens: MapLens) = choose(if (lens == active) MapLens.None else lens)

    fun choose(lens: MapLens) {
        if (settlerId == null) {
            choice = lens
            return
        }
        // Toggling the settler lens for this unit says nothing about what to show once it's deselected
        if (lens == MapLens.None) {
            if (active == choice) choice = MapLens.None
        } else if (lens != MapLens.Settler) choice = lens
        settlerOverride = lens
    }
}
