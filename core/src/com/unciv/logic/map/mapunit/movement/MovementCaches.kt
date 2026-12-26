package com.unciv.logic.map.mapunit.movement

import com.badlogic.gdx.utils.IntFloatMap
import yairm210.purity.annotations.Readonly

/**
 *  What one search for the tiles within reach remembers. The first of the two is as long as the map has tiles, so making it for each search
 *  adds up over a turn. One pair is kept for each thread, and whoever takes it is the only one to have it: a search within a search gets a new one.
 *  Holds no tiles or units, which would keep their game in memory.
 */
internal class MovementCaches private constructor() {
    /** By [com.unciv.logic.map.tile.Tile.zeroBasedIndex] */
    val passThrough = ArrayList<Boolean?>()
    /** By [com.unciv.logic.map.HexMath.tilesAndNeighborUniqueIndex] */
    val movementCosts = IntFloatMap()

    companion object {
        private val spare = ThreadLocal<MovementCaches>()

        /** @return empty ones */
        @Readonly @Suppress("purity")
        fun take(): MovementCaches {
            val caches = spare.get() ?: return MovementCaches()
            spare.remove()
            caches.passThrough.clear()
            caches.movementCosts.clear()
            return caches
        }

        /** Not necessary after an exception */
        @Readonly @Suppress("purity")
        fun giveBack(caches: MovementCaches) = spare.set(caches)
    }
}
