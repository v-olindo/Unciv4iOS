package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Groundworks
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  How the land is changed for roads and railways in the hills: level under them, cut away above and heaped up below. What lies where is known to [Ways];
 *  here it is only applied to the ground, for [TerrainField] and so for everything that stands on it.
 */
internal class Earthworks(private val grid: HexGrid3D) : Groundworks {
    /** What was there at the last [update] */
    private val beds = HashMap<Int, List<Ways.Strand>>()
    /** By tile, the pieces of way on it and just beyond its edges, [STRIDE] numbers each, relative to its middle: both ends as x, z and height, then whether it is a bridge, and the portal nearby as x, z and the direction into the hill, or 0 */
    private val pieces = arrayOfNulls<FloatArray>(grid.size)

    /** Calls [onChanged] for each tile whose own way has changed. The ground is then different on those next to it too. */
    fun update(ways: Ways, onChanged: (Int) -> Unit) {
        val changed = ArrayList<Int>()
        for (tile in 0 until grid.size) {
            val now = if (ways.isGraded(tile)) ways.beds(tile) else null
            // The same list as long as nothing is different
            if (now === beds[tile]) continue
            if (now == null) beds.remove(tile) else beds[tile] = now
            changed.add(tile)
        }
        val touched = LinkedHashSet<Int>()
        for (tile in changed) {
            touched.add(tile)
            for (k in 0 until 6) grid.neighbors[tile * 6 + k].let { if (it >= 0) touched.add(it) }
        }
        for (tile in touched) collect(tile)
        changed.forEach(onChanged)
    }

    private fun collect(tile: Int) {
        val found = ArrayList<Float>()
        for (k in -1 until 6) {
            val from = if (k < 0) tile else grid.neighbors[tile * 6 + k]
            val strands = if (from < 0) null else beds[from]
            val shiftX = if (k < 0) 0f else NEIGHBOR_X[k]
            val shiftZ = if (k < 0) 0f else NEIGHBOR_Z[k]
            if (strands != null) for (strand in strands) for (i in 1 until strand.size) {
                val portal = (0..PORTAL_REACH).firstNotNullOfOrNull { n -> intArrayOf(i - 1 - n, i + n).firstOrNull { it in 0 until strand.size && strand.isInTunnel(it) } }
                val a = i - 1
                if (strand.isInTunnel(a) && strand.isInTunnel(i)) continue
                if (k >= 0 && !isNear(strand.x(a) + shiftX, strand.z(a) + shiftZ) && !isNear(strand.x(i) + shiftX, strand.z(i) + shiftZ)) continue
                found.add(strand.x(a) + shiftX); found.add(strand.z(a) + shiftZ); found.add(strand.y(a))
                found.add(strand.x(i) + shiftX); found.add(strand.z(i) + shiftZ); found.add(strand.y(i))
                found.add(if (strand.isOnBridge(a) || strand.isOnBridge(i)) 1f else 0f)
                val inwards = if (portal == null) 0f else if (portal >= i) 1f else -1f
                found.add(if (portal == null) 0f else strand.x(portal) + shiftX)
                found.add(if (portal == null) 0f else strand.z(portal) + shiftZ)
                found.add(if (portal == null) 0f else strand.dx(portal) * inwards)
                found.add(if (portal == null) 0f else strand.dz(portal) * inwards)
            }
        }
        pieces[tile] = if (found.isEmpty()) null else found.toFloatArray()
    }

    private fun isNear(x: Float, z: Float) = x * x + z * z < 1.45f * 1.45f

    override fun isNear(tile: Int) = pieces[tile] != null

    override fun shape(tile: Int, localX: Float, localZ: Float, out: TerrainField.Sample, heightOnly: Boolean) {
        val lines = pieces[tile] ?: return
        val natural = out.height
        var lowest = -Float.MAX_VALUE
        // Right below a bridge, whatever leads up to it
        var under = Float.MAX_VALUE
        var highest = Float.MAX_VALUE
        var least = Float.MAX_VALUE
        var bed = natural
        var i = 0
        while (i < lines.size) {
            val dx = lines[i + 3] - lines[i]
            val dz = lines[i + 4] - lines[i + 1]
            val along = ((localX - lines[i]) * dx + (localZ - lines[i + 1]) * dz) / max(0.000001f, dx * dx + dz * dz)
            val isBridge = lines[i + 6] != 0f
            // Behind a portal nothing is dug away
            if ((localX - lines[i + 7]) * lines[i + 9] + (localZ - lines[i + 8]) * lines[i + 10] < 0.03f) {
                val t = along.coerceIn(0f, 1f)
                val offX = localX - lines[i] - dx * t
                val offZ = localZ - lines[i + 1] - dz * t
                val away = sqrt(offX * offX + offZ * offZ)
                if (away < REACH) {
                    val height = mix(lines[i + 2], lines[i + 5], t)
                    val beyond = max(0f, away - LEVEL)
                    if (isBridge && along in 0f..1f && beyond < 0.03f) under = min(under, height - 0.05f)
                    if (isBridge) highest = min(highest, height - 0.05f + max(0f, beyond - 0.04f) * CUT)
                    else {
                        highest = min(highest, height + beyond * CUT)
                        // Nothing is heaped up in a river
                        if (out.river > 0.66f) lowest = max(lowest, height - beyond * FILL)
                        if (away < least) {
                            least = away
                            bed = height
                        }
                    }
                }
            }
            i += STRIDE
        }
        var height = min(under, if (lowest > highest) bed else natural.coerceIn(lowest, highest))
        // At the level of the sea it would be drawn as water
        if (height < DRY) height = min(natural, DRY)
        if (height == natural) return
        out.height = height
        if (heightOnly) return
        // Fresh earth and rock where something has been cut away, earth with grass on it where it has been heaped up
        val share = if (height < natural) 0.85f * smoothStep(0.01f, 0.07f, natural - height) else 0.45f * smoothStep(0.01f, 0.08f, height - natural)
        out.r = mix(out.r, 0.47f, share)
        out.g = mix(out.g, 0.39f, share)
        out.b = mix(out.b, 0.29f, share)
        out.grass = mix(out.grass, 0f, share)
        out.rock = mix(out.rock, if (height < natural) 0.8f else 0.35f, share)
        out.sand = mix(out.sand, 0.1f, share)
        out.snow = mix(out.snow, 0f, share)
    }

    companion object {
        private const val STRIDE = 11
        /** As many pieces from a portal, their cuts could reach behind it */
        private const val PORTAL_REACH = 7
        /** Half the width of the level ground: more than the way itself, as the points of the ground lie an eighth apart */
        const val LEVEL = 0.165f
        /** How steep a cut and a bank are */
        const val CUT = 2.2f
        const val FILL = 1.0f
        private const val DRY = 0.035f
        /** Farther away nothing changes */
        private const val REACH = 0.75f
    }
}
