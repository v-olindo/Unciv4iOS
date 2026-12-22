package com.unciv.logic.lens

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.mapunit.MapUnit

/** Entry point to the lens data, for all renderers. */
object LensModel {
    /**
     *  @param viewer Whose knowledge to use - nothing [viewer] doesn't know is revealed
     *  @param settler The unit [MapLens.Settler] should advise; without one that lens advises around everything [viewer] owns.
     */
    fun getOverlay(lens: MapLens, viewer: Civilization, settler: MapUnit? = null): LensOverlay {
        if (!lens.isAvailable(viewer)) return LensOverlay.Empty
        val tiles = when (lens) {
            MapLens.None -> return LensOverlay.Empty
            MapLens.Settler -> SettlerLens(viewer, settler).getTiles()
            MapLens.Resources -> InformationLenses.getResources(viewer)
            MapLens.Yields -> InformationLenses.getYields(viewer)
            MapLens.Borders -> InformationLenses.getBorders(viewer)
            MapLens.Religion -> InformationLenses.getReligion(viewer)
            MapLens.TradeRoutes -> InformationLenses.getTradeRoutes(viewer)
        }
        return LensOverlay(lens, tiles.associateBy { it.position }, LensLegend.get(lens, viewer, tiles))
    }
}
