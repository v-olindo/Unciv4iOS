package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.logic.map.tile.Tile

/**
 *  Land that is shown as it was, because the strike that lays it waste has yet to be seen.
 *
 *  The turn of the others is over when its strikes are shown, so the game knows of ashes and ruins already. Remembers for each tile what was shown last, and
 *  goes on saying so for those that are held.
 */
class HeldLand(size: Int) {
    private val isHeld = BooleanArray(size)
    private val hadFallout = BooleanArray(size)
    private val wasPillaged = BooleanArray(size)
    private val hadRoadPillaged = BooleanArray(size)
    private var isRead = false
    /** Tiles that were held until the last [update]: what has happened there is to be seen before the flash is over */
    val released = ArrayList<Int>()

    /** @param held Tiles that strikes have hit that are still to be shown. Nothing can be held of land that was never looked at. */
    fun update(tiles: List<Tile>, held: Set<Int>) {
        released.clear()
        for ((i, tile) in tiles.withIndex()) {
            if (isHeld[i] && i !in held) released.add(i)
            isHeld[i] = isRead && i in held
            if (isHeld[i]) continue
            hadFallout[i] = TerrainField.FALLOUT in tile.terrainFeatures
            wasPillaged[i] = tile.improvementIsPillaged
            hadRoadPillaged[i] = tile.roadIsPillaged
        }
        isRead = true
    }

    fun isHeld(tile: Int) = isHeld[tile]
    fun hasFallout(tile: Tile) = tile.zeroBasedIndex.let { if (isHeld[it]) hadFallout[it] else TerrainField.FALLOUT in tile.terrainFeatures }
    fun isPillaged(tile: Tile) = tile.zeroBasedIndex.let { if (isHeld[it]) wasPillaged[it] else tile.improvementIsPillaged }
    fun isRoadPillaged(tile: Tile) = tile.zeroBasedIndex.let { if (isHeld[it]) hadRoadPillaged[it] else tile.roadIsPillaged }
    fun features(tile: Tile): List<String> =
        if (isHeld[tile.zeroBasedIndex] && !hasFallout(tile) && TerrainField.FALLOUT in tile.terrainFeatures) tile.terrainFeatures.filter { it != TerrainField.FALLOUT }
        else tile.terrainFeatures
}
