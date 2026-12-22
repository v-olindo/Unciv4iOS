package com.unciv.logic.lens

import com.unciv.logic.civilization.Civilization

/**
 *  The map lenses a player can turn on. At most one is active at a time.
 *
 *  This package holds the renderer-independent half of the lens system: what a lens says about each tile.
 *  It must not depend on Scene2D, so that any map renderer can draw the same data.
 *  @see LensModel
 *  @property label Untranslated display name
 *  @property iconName Image name, for whatever UI offers the lens
 */
enum class MapLens(val label: String, val iconName: String) {
    None("No lens", "OtherIcons/Close"),
    Settler("Settler", "OtherIcons/Cities"),
    Resources("Resources", "OtherIcons/Resources"),
    Yields("Yields", "StatIcons/Food"),
    Borders("Borders", "StatIcons/Culture"),
    Religion("Religion", "StatIcons/Faith"),
    TradeRoutes("Trade routes", "StatIcons/CityConnection"),
    ;

    fun isAvailable(viewer: Civilization) = this != Religion || viewer.gameInfo.isReligionEnabled()

    companion object {
        /** Everything a player can choose, in display order, without [None] */
        fun choices(viewer: Civilization) = entries.filter { it != None && it.isAvailable(viewer) }
    }
}
