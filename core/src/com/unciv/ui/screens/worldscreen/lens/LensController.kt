package com.unciv.ui.screens.worldscreen.lens

import com.unciv.UncivGame
import com.unciv.logic.lens.LensModel
import com.unciv.logic.lens.LensOverlay
import com.unciv.logic.lens.LensSelection
import com.unciv.logic.lens.MapLens
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.ui.screens.worldscreen.WorldScreen

/** Connects the lens model to the world screen: what's selected goes in, the [overlay] to draw comes out. */
class LensController(private val worldScreen: WorldScreen) {
    /** Replaced only when a screen made anew takes over what was chosen, see [com.unciv.ui.screens.worldscreen.TurnedScreenState] */
    internal var selection = LensSelection { UncivGame.Current.settings.showSettlersSuggestedCityLocations }

    /** What the active lens says about the map, as of the last [update] */
    var overlay = LensOverlay.Empty
        private set

    /** Shows the map without any lens for a while. What is chosen comes back afterwards. */
    var isPaused = false
        set(value) {
            if (field != value) worldScreen.shouldUpdate = true
            field = value
        }

    val active get() = if (isPaused) MapLens.None else selection.active
    val isSettlerSelected get() = selection.isSettlerSelected

    fun choices() = MapLens.choices(viewer())

    fun toggle(lens: MapLens) {
        selection.toggle(lens)
        worldScreen.shouldUpdate = true
    }

    fun turnOff() {
        selection.choose(MapLens.None)
        worldScreen.shouldUpdate = true
    }

    /** To be called once per world screen update, after the selected unit is known */
    fun update() {
        val settler = worldScreen.bottomUnitTable.selectedUnit
            ?.takeIf { it.hasUnique(UniqueType.FoundCity) || it.hasUnique(UniqueType.FoundPuppetCity) }
            ?.getUnit()
        selection.onSettlerSelected(settler?.id)
        overlay = LensModel.getOverlay(active, if (active == MapLens.Settler && settler != null) settler.civ else viewer(), settler)
    }

    private fun viewer() = worldScreen.getGameViewConsideringForOfWar().civView.getCiv()
}
