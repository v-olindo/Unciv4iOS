package com.unciv.logic.lens

import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.tile.ResourceType

internal object LensLegend {
    /** More would be a list, not a legend */
    private const val maxReligions = 4
    private const val maxOwners = 5

    fun get(lens: MapLens, viewer: Civilization, tiles: List<LensTile>): List<LensLegendEntry> = when (lens) {
        MapLens.None -> emptyList()
        MapLens.Yields -> listOf("Food", "Production", "Gold", "Science", "Culture", "Faith")
            .map { LensLegendEntry(it, null, stat = it) }
        MapLens.Settler -> listOf(
            LensLegendEntry("Good", LensColors.outlineOfBand(LensBand.Good)),
            LensLegendEntry("Acceptable", LensColors.outlineOfBand(LensBand.Okay)),
            LensLegendEntry("Poor", LensColors.outlineOfBand(LensBand.Poor)),
            LensLegendEntry("Not allowed", LensColors.outlineOfBand(LensBand.Blocked), isHatched = true),
            LensLegendEntry("Best sites", null)
        )
        MapLens.Resources -> listOf(
            LensLegendEntry("Luxury", LensColors.ofResource(ResourceType.Luxury)),
            LensLegendEntry("Strategic", LensColors.ofResource(ResourceType.Strategic)),
            LensLegendEntry("Bonus", LensColors.ofResource(ResourceType.Bonus)),
            LensLegendEntry("New luxury", null)
        )
        MapLens.Borders -> getOwners(viewer, tiles) + LensLegendEntry("Next border tile", null)
        MapLens.Religion -> getReligions(viewer, tiles)
        MapLens.TradeRoutes -> listOf(
            LensLegendEntry("Connected", LensColors.connected),
            LensLegendEntry("Not connected", LensColors.disconnected),
            LensLegendEntry("Pillaged road", LensColors.pillaged)
        )
    }

    /** Whose tints are on the map: the viewer and those with the most land */
    private fun getOwners(viewer: Civilization, tiles: List<LensTile>): List<LensLegendEntry> {
        val tilesByColor = tiles.groupingBy { it.fill }.eachCount()
        return viewer.gameInfo.civilizations
            .filter { it == viewer || viewer.knows(it) || viewer.isSpectator() }
            .map { it to LensColors.ofTerritory(it.nation.getOuterColor()) }
            .filter { it.second in tilesByColor }
            .sortedByDescending { if (it.first == viewer) Int.MAX_VALUE else tilesByColor[it.second]!! }
            .distinctBy { it.second }
            .take(maxOwners)
            .map { (civ, color) -> LensLegendEntry(civ.civName, color) }
    }

    private fun getReligions(viewer: Civilization, tiles: List<LensTile>): List<LensLegendEntry> {
        val tilesByColor = tiles.groupingBy { it.fill }.eachCount()
        val religions = viewer.gameInfo.religions.values.withIndex()
            .map { (index, religion) -> religion to LensColors.ofReligion(index) }
            .filter { it.second in tilesByColor }
            .sortedByDescending { tilesByColor[it.second] }
            .distinctBy { it.second }
            .take(maxReligions)
            .map { (religion, color) -> LensLegendEntry(religion.getReligionDisplayName(), color) }
        return religions +
            LensLegendEntry("No majority religion", LensColors.noReligion) +
            LensLegendEntry("Holy City", null)
    }
}
