package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/**
 *  Puts a bridge together over the water that is really there: river and banks are measured along the way, see [Ways.Bridge]. Walls lead from the top of each bank to the water's edge,
 *  there the abutments stand, and between them a whole number of spans, with piers where two of them meet. On top lies the surface of the way itself.
 *  The pieces are modelled in Blender by tools/ways3d.
 */
internal object Bridges {
    enum class Type { Timber, Stone, RoadTruss, Concrete, Trestle, Viaduct, RailTruss, Girder }

    /** @param at From the middle of the edge outwards, as in [Ways.Bridge]
     *  @param turned Looking back to where the way comes from
     *  @param stretchY For what reaches from the deck down to the water */
    class Piece(val name: String, val at: Float, val y: Float, val turned: Boolean, val stretch: Float, val stretchY: Float, val stretchZ: Float, val slope: Float)

    fun typeOf(isRail: Boolean, era: Int, culture: String) = when {
        isRail && era >= 6 -> Type.Girder
        isRail && era == 5 -> Type.RailTruss
        // Masons built those of the old countries; where a line had to go far and fast it was timber
        isRail -> if (culture in MASONS) Type.Viaduct else Type.Trestle
        era >= 6 -> Type.Concrete
        era == 5 -> Type.RoadTruss
        era >= 2 || era == 1 && culture in EARLY_MASONS -> Type.Stone
        else -> Type.Timber
    }

    /** What the way over it is paved with */
    private fun surfaceOf(type: Type, era: Int) = when (type) {
        Type.Viaduct, Type.Girder -> "deck-rails"
        Type.Stone -> if (era >= 4) "deck-road" else "deck-stoneroad"
        Type.RoadTruss, Type.Concrete -> "deck-asphalt"
        else -> null
    }

    fun pieces(bridge: Ways.Bridge, type: Type, era: Int): List<Piece> {
        val found = ArrayList<Piece>()
        val isRail = type == Type.Trestle || type == Type.Viaduct || type == Type.RailTruss || type == Type.Girder
        val lift = if (isRail) 0.017f else 0.013f
        fun slope(from: Float, to: Float) = (bridge.height(to) - bridge.height(from)) / (to - from)
        /** In one plane from one place to another, with the middle of the piece half way */
        fun lay(name: String, from: Float, to: Float, nominal: Float, isDeep: Boolean = false, turned: Boolean = false, wide: Float = 1f) {
            val y = (bridge.height(from) + bridge.height(to)) / 2 + lift
            val slope = slope(from, to)
            found.add(Piece(name, (from + to) / 2, y, turned, (to - from) / nominal, if (isDeep) depth(y) else 1f, wide, if (turned) -slope else slope))
        }
        fun stand(name: String, at: Float, isDeep: Boolean, turned: Boolean = false, wide: Float = 1f) =
            found.add(Piece(name, at, bridge.height(at) + lift, turned, 1f, if (isDeep) depth(bridge.height(at) + lift) else 1f, wide, 0f))
        /** Evenly, as many as come closest to their [nominal] length */
        fun row(name: String, from: Float, to: Float, nominal: Float, isDeep: Boolean = false, wide: Float = 1f): Int {
            val count = max(1, ((to - from) / nominal).roundToInt())
            for (i in 0 until count) lay(name, from + (to - from) * i / count, from + (to - from) * (i + 1) / count, nominal, isDeep, wide = wide)
            return count
        }

        val end = Ways.BRIDGE
        val from = bridge.waterFrom
        val to = bridge.waterTo
        // In one piece, curved as the bridge is, leaning if its banks are not equally high
        surfaceOf(type, era)?.let { found.add(Piece(it, 0f, (bridge.near + bridge.far) / 2 + lift, false, 1f, 1f, 1f, (bridge.far - bridge.near) / (2 * end))) }
        if (type == Type.Timber || type == Type.Trestle) {
            val (bent, bay) = if (type == Type.Timber) "bridge-bent" to "bridge-bay" else "trestle-bent" to "trestle-bay"
            val count = row(bay, -end, end, BAY)
            for (i in 1 until count) (-end + 2 * end * i / count).let { if (it > bridge.landFrom && it < bridge.landTo) stand(bent, it, isDeep = true) }
            val wide = if (type == Type.Timber) 1f else NARROW
            stand("bridge-sill", -end, isDeep = false, wide = wide)
            stand("bridge-sill", end, isDeep = false, turned = true, wide = wide)
            return found
        }

        val wide = if (type == Type.Viaduct || type == Type.RailTruss) NARROW else if (type == Type.Girder) 0.78f else if (type == Type.RoadTruss) 1.03f else 1f
        fun masonry(name: String) = if (type == Type.RoadTruss || type == Type.RailTruss) "$name@1" else name
        // From the land to the water
        for (isFar in booleanArrayOf(false, true)) {
            val water = if (isFar) to else from
            // No farther than the bank needs it, or a wall would lie on the grass
            val land = if (isFar) min(end, max(bridge.landTo, water + APPROACH / 2) + INTO_LAND) else max(-end, min(bridge.landFrom, water - APPROACH / 2) - INTO_LAND)
            val count = max(1, (kotlin.math.abs(land - water) / APPROACH).roundToInt())
            for (i in 0 until count) {
                val a = water + (land - water) * i / count
                val b = water + (land - water) * (i + 1) / count
                // Modelled from the water on, not from its middle
                val y = bridge.height(a) + lift
                found.add(Piece(masonry("bridge-approach"), a, y, !isFar, kotlin.math.abs(b - a) / APPROACH, depth(y), wide, (bridge.height(b) - bridge.height(a)) / kotlin.math.abs(b - a)))
            }
            stand(masonry("bridge-abutment"), water, isDeep = true, turned = !isFar, wide = wide)
        }
        // Over the water
        when (type) {
            Type.Stone, Type.Viaduct -> {
                val count = row("bridge-span", from, to, SPAN, isDeep = true, wide = wide)
                for (i in 1 until count) stand("bridge-pier", from + (to - from) * i / count, isDeep = true, wide = wide)
            }
            Type.Concrete, Type.Girder -> {
                val count = row(if (type == Type.Girder) "railgirder-span" else "bridge-span", from, to, GIRDER)
                for (i in 1 until count) stand("bridge-pier", from + (to - from) * i / count, isDeep = true, wide = wide)
            }
            else -> {
                val name = if (type == Type.RailTruss) "railtruss" else "truss"
                // A little beyond the face of the abutments, on which it rests
                val a = max(-end, from - BEARING)
                val b = min(end, to + BEARING)
                val half = max(2, ((b - a) / PANEL / 2).roundToInt())
                val length = (b - a) / 2 / half
                for (i in 0 until half * 2) {
                    val isFirstHalf = i < half
                    // Both halves begin with their raking end posts, and the ties fall towards the middle
                    val isEnd = i == 0 || i == half * 2 - 1
                    lay(if (isEnd) "$name-end" else "$name-panel", a + length * i, a + length * (i + 1), PANEL, turned = if (isEnd) isFirstHalf else !isFirstHalf)
                }
                if (type == Type.RailTruss) for (side in listOf(-end to a, b to end)) if (side.second - side.first > 0.01f) row("deck-rails-short", side.first, side.second, DECK)
            }
        }
        // Parapets from where the bank falls away to where it has risen again
        if (type == Type.Viaduct || type == Type.Girder || type == Type.RailTruss) {
            if (type == Type.Viaduct) {
                row("bridge-parapet", bridge.landFrom, bridge.landTo, SPAN, wide = wide)
                stand("bridge-end", bridge.landFrom, isDeep = false, turned = true, wide = wide)
                stand("bridge-end", bridge.landTo, isDeep = false, wide = wide)
            }
            return found
        }
        val railFrom = bridge.landFrom
        val railTo = bridge.landTo
        if (type == Type.RoadTruss) {
            if (from - BEARING - railFrom > 0.03f) row("bridge-parapet@1", railFrom, from - BEARING, SPAN)
            if (railTo - to - BEARING > 0.03f) row("bridge-parapet@1", to + BEARING, railTo, SPAN)
        } else row("bridge-parapet", railFrom, railTo, SPAN)
        stand(masonry("bridge-end"), railFrom, isDeep = false, turned = true)
        stand(masonry("bridge-end"), railTo, isDeep = false)
        return found
    }

    /** By how much what is modelled for a deck at [MODELLED] above the water has to be stretched */
    private fun depth(deck: Float) = ((deck - WATERLINE) / MODELLED).coerceIn(0.5f, 3f)

    /** Of a river, as it is drawn */
    const val WATERLINE = 0.032f
    private const val MODELLED = 0.14f
    // Lengths of the pieces in tools/ways3d/bridges.py
    private const val DECK = 0.10f
    private const val SPAN = 0.16f
    private const val BAY = 0.09f
    private const val PANEL = 0.075f
    private const val GIRDER = 0.20f
    private const val APPROACH = 0.10f
    private const val BEARING = 0.025f
    private const val INTO_LAND = 0.03f
    /** Of a track against a road */
    private const val NARROW = 0.80f
    private val MASONS = setOf("Mediterranean", "NorthEurope", "EastEurope", "EastAsia", "SouthAsia", "NearEast", "Egypt")
    /** Who vaulted stone over rivers in antiquity */
    private val EARLY_MASONS = setOf("Mediterranean", "EastAsia")
}
