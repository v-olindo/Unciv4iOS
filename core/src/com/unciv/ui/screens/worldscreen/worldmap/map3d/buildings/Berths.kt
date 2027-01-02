package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.math.MathUtils
import kotlin.math.abs

/** Where a warship lies at a town: her stern at the edge of the quay, her bow out to sea. Places are relative to the middle of the town's tile. */
internal class Berth(val x: Float, val z: Float, val outX: Float, val outZ: Float) {
    /** In degrees, as ships are turned */
    val heading = MathUtils.atan2(outX, outZ) * MathUtils.radiansToDegrees
}

/**
 *  Places for warships at the quays of towns. Galleys were moored like that in the Mediterranean, or drawn up on a beach: it takes little of the quay and leaves room for the oars. Merchantmen and the
 *  jetty are in the middle of a harbour and its mole goes out from one end, see `harbour` in CityBuilder. So there is room at the other end, or on the sea wall beyond it.
 *  @param frontOf the quays of the town on a tile, none before it has been built
 *  @param isAfloat whether there is water at a place on the map, far enough from any shore
 */
internal class Berths(private val frontOf: (tile: Int) -> Waterfront?, private val isAfloat: (tile: Int, localX: Float, localZ: Float) -> Boolean) {
    private val found = HashMap<Int, Pair<Waterfront, List<Berth>>>()

    /** @param number 0 for the first ship in a port, 1 for another one beside her */
    fun at(tile: Int, number: Int): Berth? {
        val front = frontOf(tile) ?: return null
        found[tile]?.let { (built, berths) -> if (built === front) return berths.getOrNull(number) }
        val berths = find(front) { x, z -> isAfloat(tile, x, z) }
        found[tile] = front to berths
        return berths.getOrNull(number)
    }

    fun clear() = found.clear()

    companion object {
        /** What a ship of the usual size takes up, and a little more */
        const val LENGTH = 0.95f
        const val HALF = 0.11f
        /** From the quay's edge to her stern */
        const val GAP = 0.035f
        /** Points of the quay on either side of a harbour's middle that are taken */
        private const val TAKEN = 5
        /** Between two ships, in points */
        private const val APART = 3
        private const val BEYOND = 6

        fun find(front: Waterfront, isAfloat: (x: Float, z: Float) -> Boolean): List<Berth> {
            val quay = front.quays.filter { !it.isRiver }.maxByOrNull { it.isHarbour.count { port -> port } } ?: return emptyList()
            val ports = quay.isHarbour.indices.filter { quay.isHarbour[it] }
            if (ports.isEmpty()) return emptyList()
            val middle = (ports.first() + ports.last()) / 2
            // The mole begins at the end that is farther away from the player
            val (near, far) = if (quay.z(ports.first()) >= quay.z(ports.last())) ports.first() to ports.last() else ports.last() to ports.first()
            fun outwards(end: Int) = if (end == ports.first()) -1 else 1
            val places = (-1..BEYOND).map { near + outwards(near) * it } + (APART..BEYOND).map { far + outwards(far) * it }
            val taken = ArrayList<Int>()
            for (i in places) {
                if (i !in 1 until quay.size - 1 || abs(i - middle) < TAKEN || taken.any { abs(it - i) < APART }) continue
                if (isFree(quay, i, isAfloat)) taken.add(i)
                if (taken.size == 2) break
            }
            return taken.map { Berth(quay.x(it), quay.z(it), quay.outX(it), quay.outZ(it)) }
        }

        private fun isFree(quay: Waterfront.Quay, i: Int, isAfloat: (x: Float, z: Float) -> Boolean): Boolean {
            val outX = quay.outX(i)
            val outZ = quay.outZ(i)
            var out = 0.09f
            while (out < LENGTH) {
                for (side in -1..1) if (!isAfloat(quay.x(i) + outX * out + outZ * side * HALF, quay.z(i) + outZ * out - outX * side * HALF)) return false
                out += 0.08f
            }
            return true
        }
    }
}

/** The same without a screen, for tests */
object BerthsProbe {
    /** x, z and outwards as x and z, of each
     *  @param harbour in which direction it lies */
    fun find(town: (angle: Float) -> Float, isSea: (x: Float, z: Float) -> Boolean, harbour: Float): List<FloatArray> {
        val front = Waterfront(town, { x, z -> if (isSea(x, z)) Waterfront.Water.Sea else Waterfront.Water.None }, { _, _ -> false }, listOf(harbour))
        return Berths.find(front, isSea).map { floatArrayOf(it.x, it.z, it.outX, it.outZ) }
    }
    const val LENGTH = Berths.LENGTH
    const val HALF = Berths.HALF
}
