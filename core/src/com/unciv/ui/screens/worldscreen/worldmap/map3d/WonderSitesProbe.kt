package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.logic.map.tile.Tile

/** Lets tests look at where world wonders would stand */
object WonderSitesProbe {
    /** @param kind Which of the kinds of tiles in `Models3D/WonderSites.json` it is, 0 the best */
    class Found(val wonder: String, val city: Int, val tile: Int, val kind: Int, val radius: Float, val isInWater: Boolean, val fillsTile: Boolean)

    val names: Set<String> get() = WonderSites.rules.keys
    fun kindsFor(wonder: String): List<List<String>> = WonderSites.rules[wonder]!!.on
    val words: Set<String> get() = WonderSites.WORDS.keys

    fun isLike(tile: Tile, wonder: String) = WonderSites.kindOf(tile, WonderSites.rules[wonder]!!) >= 0

    /** With every wonder as if it had a model of its own already */
    fun find(grid: HexGrid3D, tiles: List<Tile>, wondersIn: (Int) -> List<String>): List<Found> {
        val sites = WonderSites(grid) { true }.apply { update(tiles, wondersIn) }
        return tiles.filter { it.isCityCenter() }.flatMap { center -> sites.of(center.zeroBasedIndex).map { place ->
            val tile = grid.tileMap.tileList[place.tile]
            Found(place.wonder, place.city, place.tile, WonderSites.kindOf(tile, WonderSites.rules[place.wonder]!!), place.ground.radius, place.isInWater, place.fillsTile)
        } }
    }
}
