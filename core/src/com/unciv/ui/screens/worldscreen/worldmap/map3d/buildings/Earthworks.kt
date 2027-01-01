package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Groundworks
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  How the land is changed for roads and railways in the hills: level under them, cut away above and heaped up below. What lies where is known to [Ways];
 *  here it is only applied to the ground, for [TerrainField] and so for everything that stands on it.
 */
internal class Earthworks(private val grid: HexGrid3D) : Groundworks {
    private var ways: Ways? = null
    /** What there was at the last [update], 0 for nothing */
    private val keys = LongArray(grid.size)
    private val versions = IntArray(grid.size)
    /** By tile, the pieces of way on it and just beyond its edges, [STRIDE] numbers each, relative to its middle: both ends as x, z and height, then whether it is a bridge, and the portal nearby as x, z and the direction into the hill, or 0 */
    private val pieces = arrayOfNulls<FloatArray>(grid.size)
    /** By tile, the portals on it and just beyond its edges, [MOUTH_STRIDE] numbers each: x, z and height, and the direction into the hill */
    private val mouths = arrayOfNulls<FloatArray>(grid.size)
    /** Of which [pieces] have to be found again. That is done when somebody asks for that piece of land, so a large map is not planned at once. */
    private val isStale = BooleanArray(grid.size)

    /** Calls [onChanged] for each tile whose own way has changed. The ground is then different on those next to it too. */
    fun update(ways: Ways, field: TerrainField, onChanged: (Int) -> Unit) {
        this.ways = ways
        for (tile in 0 until grid.size) {
            val key = if (ways.isGraded(tile)) ways.keyOf(tile) else 0L
            if (key == keys[tile] && (key == 0L || versions[tile] == field.versionAt(tile))) continue
            keys[tile] = key
            versions[tile] = field.versionAt(tile)
            isStale[tile] = true
            for (k in 0 until 6) grid.neighbors[tile * 6 + k].let { if (it >= 0) isStale[it] = true }
            onChanged(tile)
        }
    }

    private fun piecesOf(tile: Int): FloatArray? {
        if (isStale[tile]) {
            isStale[tile] = false
            collect(tile, ways!!)
        }
        return pieces[tile]
    }

    private fun collect(tile: Int, ways: Ways) {
        val found = ArrayList<Float>()
        val portals = ArrayList<Float>()
        for (k in -1 until 6) {
            val from = if (k < 0) tile else grid.neighbors[tile * 6 + k]
            val strands = if (from < 0 || keys[from] == 0L) null else ways.beds(from)
            val shiftX = if (k < 0) 0f else NEIGHBOR_X[k]
            val shiftZ = if (k < 0) 0f else NEIGHBOR_Z[k]
            if (strands != null) for (strand in strands) for (i in 1 until strand.size) {
                val portal = (0..PORTAL_REACH).firstNotNullOfOrNull { n -> intArrayOf(i - 1 - n, i + n).firstOrNull { it in 0 until strand.size && strand.isInTunnel(it) } }
                val a = i - 1
                if (strand.isInTunnel(a) != strand.isInTunnel(i)) {
                    val at = if (strand.isInTunnel(a)) a else i
                    val inwards = if (at == a) -1f else 1f
                    portals.add(strand.x(at) + shiftX); portals.add(strand.z(at) + shiftZ); portals.add(strand.y(at))
                    portals.add(strand.dx(at) * inwards); portals.add(strand.dz(at) * inwards)
                }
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
        pieces[tile] = if (found.isEmpty() && portals.isEmpty()) null else found.toFloatArray()
        mouths[tile] = if (portals.isEmpty()) null else portals.toFloatArray()
    }

    /** Everything that can change the land up to the corners of a tile. The tiles around it have to agree about that, or there would be a crack between them. */
    private fun isNear(x: Float, z: Float) = x * x + z * z < (1 + REACH) * (1 + REACH)

    override fun isNear(tile: Int) = piecesOf(tile) != null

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
                        highest = min(highest, height + beyond * CUT + max(0f, beyond - FACE) * CLIFF)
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
        mouths[tile]?.let { height = max(height, min(highest, cover(it, localX, localZ))) }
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

    /** Earth heaped over the first of a tunnel, or its front would stand out above a low ridge */
    private fun cover(mouths: FloatArray, localX: Float, localZ: Float): Float {
        var highest = -Float.MAX_VALUE
        var i = 0
        while (i < mouths.size) {
            val x = localX - mouths[i]
            val z = localZ - mouths[i + 1]
            val inside = x * mouths[i + 3] + z * mouths[i + 4]
            val aside = abs(x * mouths[i + 4] - z * mouths[i + 3])
            // Not as far as the tile after next, which does not know of it
            if (inside > 0.03f && x * x + z * z < 0.8f * 0.8f) highest = max(highest, mouths[i + 2] + FRONT - max(0f, aside - 0.15f) * FILL - max(0f, inside - 0.22f) * 0.8f)
            i += MOUTH_STRIDE
        }
        return highest
    }

    override fun nudge(tile: Int, localX: Float, localZ: Float, natural: Float, most: Float, out: FloatArray) {
        out.fill(0f)
        val lines = pieces[tile] ?: return
        var least = 0.62f
        var awayX = 0f
        var awayZ = 0f
        var bed = 0f
        var i = 0
        while (i < lines.size) {
            if (lines[i + 6] == 0f) {
                val dx = lines[i + 3] - lines[i]
                val dz = lines[i + 4] - lines[i + 1]
                val t = (((localX - lines[i]) * dx + (localZ - lines[i + 1]) * dz) / max(0.000001f, dx * dx + dz * dz)).coerceIn(0f, 1f)
                val offX = localX - lines[i] - dx * t
                val offZ = localZ - lines[i + 1] - dz * t
                val away = sqrt(offX * offX + offZ * offZ)
                if (away < least) {
                    least = away
                    awayX = offX
                    awayZ = offZ
                    bed = mix(lines[i + 2], lines[i + 5], t)
                }
            }
            i += STRIDE
        }
        if (least > 0.61f || least < 0.02f || abs(natural - bed) < 0.03f) return
        val rim = LEVEL + if (natural > bed) (natural - bed) / CUT else (bed - natural) / FILL
        val target = if (abs(least - LEVEL) < abs(least - rim)) LEVEL else rim
        if (abs(target - least) > most) return
        out[0] = awayX / least * (target - least)
        out[1] = awayZ / least * (target - least)
    }

    companion object {
        private const val STRIDE = 11
        private const val MOUTH_STRIDE = 5
        /** Height of a portal */
        private const val FRONT = 0.215f
        /** As many pieces from a portal, their cuts could reach behind it */
        private const val PORTAL_REACH = 7
        /** Half the width of the level ground: more than the way itself, as the points of the ground lie an eighth apart */
        const val LEVEL = 0.165f
        /** How steep a cut and a bank are */
        const val CUT = 1.45f
        const val FILL = 1.0f
        /** Deep cuts are blasted out of rock: from that far beside the level ground on they are so much steeper. So they end within [REACH], however high the mountain. */
        private const val FACE = 0.22f
        private const val CLIFF = 8f
        private const val DRY = 0.035f
        /** Farther away nothing changes */
        private const val REACH = 0.64f
    }
}
