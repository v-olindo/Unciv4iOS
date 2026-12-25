package com.unciv.logic.map.mapunit.movement

import com.badlogic.gdx.utils.IntFloatMap
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import java.util.BitSet

/** For tests, which are another module */
object ReachableTilesProbe {
    fun collect(unit: MapUnit, from: Tile, unitMovement: Float, tilesToIgnore: BitSet): List<Tile> =
        ReachableTiles.obtain(from.tileMap.tileList.size).collect(unit, from, unitMovement, tilesToIgnore, ArrayList(), IntFloatMap()).toList()
}
