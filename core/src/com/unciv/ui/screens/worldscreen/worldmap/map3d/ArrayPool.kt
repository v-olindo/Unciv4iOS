package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.max

/** Some amount at a place on the map or in a city. Unlike `(Float, Float) -> Float` it makes no object for each number that goes in or out. */
fun interface AmountAt { operator fun invoke(x: Float, z: Float): Float }
/** The same for a yes or no */
fun interface TestAt { operator fun invoke(x: Float, z: Float): Boolean }

/**
 *  Arrays for building meshes, used again and again. A crowded chunk goes through some 10 MB of them, and what is thrown away has to be collected while
 *  the game goes on, in pauses that can be felt.
 *  Whoever has been given one may keep it, but nobody may use an array that has been given [back][give].
 */
internal object ArrayPool {
    /** Of all that is not in use, in bytes: about what is built at the same time in a late game. With half of it twice as much is made anew. */
    private const val MOST_KEPT = 24 * 1024 * 1024
    /** How many times larger than asked for an array may be. Without a limit the small writers hold the large arrays when a large one needs them. */
    private const val MOST_WASTED = 4
    /** Up to this size it does not matter */
    private const val SMALL = 8192
    private val floats = ArrayList<FloatArray>()
    private val shorts = ArrayList<ShortArray>()
    private var kept = 0

    /** @return of at least this size, with anything in it */
    @Synchronized
    fun floats(size: Int): FloatArray {
        var best = -1
        for (i in floats.indices) if (fits(floats[i].size, size) && (best < 0 || floats[i].size < floats[best].size)) best = i
        if (best < 0) return FloatArray(roundUp(size))
        // Takes the last one's place, so that nothing has to move
        val found = floats[best]
        floats[best] = floats[floats.size - 1]
        floats.removeAt(floats.size - 1)
        kept -= found.size * 4
        return found
    }

    @Synchronized
    fun shorts(size: Int): ShortArray {
        var best = -1
        for (i in shorts.indices) if (fits(shorts[i].size, size) && (best < 0 || shorts[i].size < shorts[best].size)) best = i
        if (best < 0) return ShortArray(roundUp(size))
        val found = shorts[best]
        shorts[best] = shorts[shorts.size - 1]
        shorts.removeAt(shorts.size - 1)
        kept -= found.size * 2
        return found
    }

    @Synchronized
    fun give(array: FloatArray) {
        if (array.size < SMALLEST || kept + array.size * 4 > MOST_KEPT) return
        floats.add(array)
        kept += array.size * 4
    }

    @Synchronized
    fun give(array: ShortArray) {
        if (array.size < SMALLEST || kept + array.size * 2 > MOST_KEPT) return
        shorts.add(array)
        kept += array.size * 2
    }

    /** For when nothing will be built for a while */
    @Synchronized
    fun clear() {
        floats.clear()
        shorts.clear()
        kept = 0
    }

    private fun fits(there: Int, wanted: Int) = there >= wanted && there <= max(wanted * MOST_WASTED, SMALL)

    private const val SMALLEST = 1024
    /** Few sizes, so that they fit others too */
    private fun roundUp(size: Int): Int {
        var rounded = SMALLEST
        while (rounded < size) rounded *= 2
        return max(rounded, size)
    }
}
