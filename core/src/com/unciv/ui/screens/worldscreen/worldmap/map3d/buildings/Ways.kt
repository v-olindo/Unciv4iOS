package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** What the player knows of the way through a tile. A railway replaces the road. The rails of the land lead up to every city, whatever the city itself has. */
internal enum class WayKind { None, Road, Rail, City }

/**
 *  Where roads and railways run, to the last curve, and how high. Both those who draw them and those who drive on them ask here, so nothing drives where nothing is drawn.
 *
 *  Each tile has its own part, from the middle of one edge to that of another. There every way runs straight across the edge, so parts meet without a bend.
 */
internal class Ways(private val grid: HexGrid3D, private val field: TerrainField, private val brokenAt: (tile: Int) -> Boolean = { false }, private val kindOf: (tile: Int) -> WayKind) {
    /**
     *  One curve on a tile. [points]: x and z relative to its middle, the direction there, the height, and 1 on a bridge or else 0, six numbers each.
     *  @param from,to Sides of the tile, or -1 where it ends on the tile
     */
    class Strand(val tile: Int, val from: Int, val to: Int, val isRail: Boolean, val points: FloatArray) {
        val size get() = points.size / STRIDE
        fun x(i: Int) = points[i * STRIDE]
        fun z(i: Int) = points[i * STRIDE + 1]
        fun dx(i: Int) = points[i * STRIDE + 2]
        fun dz(i: Int) = points[i * STRIDE + 3]
        fun y(i: Int) = points[i * STRIDE + 4]
        fun isOnBridge(i: Int) = points[i * STRIDE + 5] > 0f
    }

    private val sample = TerrainField.Sample()

    /** Whether enemies have torn up what leads through a tile */
    fun isBroken(tile: Int) = kind(tile) != WayKind.None && kind(tile) != WayKind.City && brokenAt(tile)

    fun kind(tile: Int) = if (tile < 0) WayKind.None else kindOf(tile)
    private fun beside(tile: Int, side: Int) = grid.neighbors[tile * 6 + side]

    /** By tile: a bit for each side a railway leads over, and 64 times that for roads */
    private val linked = HashMap<Int, Int>()

    /** To be called before any question when roads or cities may have changed */
    fun refresh() = linked.clear()

    /** Which sides of a tile a way leads over: changes with everything that changes the look of its own part */
    fun links(tile: Int): Int = linked.getOrPut(tile) {
        var bits = 0
        for (side in 0 until 6) if (couldLink(tile, side) && !isNeedless(tile, side)) bits = bits or ((if (couldBeRail(tile, side)) 1 else 64) shl side)
        bits
    }

    /** Whether a railway leads from a tile over one of its sides */
    fun isRail(tile: Int, side: Int) = tile >= 0 && links(tile) and (1 shl side) != 0
    fun isRoad(tile: Int, side: Int) = tile >= 0 && links(tile) and (64 shl side) != 0

    private fun couldLink(tile: Int, side: Int) = kind(tile) != WayKind.None && kind(beside(tile, side)) != WayKind.None
    private fun couldBeRail(tile: Int, side: Int): Boolean {
        val here = kind(tile)
        val there = kind(beside(tile, side))
        // If a river runs along the walls, the station is on the other bank, or the track would end on the bridge
        return here == WayKind.Rail && (there == WayKind.Rail || there == WayKind.City && !field.hasRiverOn(tile, side)) || here == WayKind.City && there == WayKind.Rail && !field.hasRiverOn(tile, side)
    }

    /**
     *  Where many tiles with roads lie next to each other, not all of them are joined, or it would be a tangle. Wherever three or four of them could be
     *  joined in a ring, the link [worth][burden] least is left out. As it is always the least of a ring, everything stays connected. A ring around other land stays.
     */
    private fun isNeedless(tile: Int, side: Int): Boolean {
        val own = burden(tile, side)
        val there = beside(tile, side)
        for (turn in intArrayOf(1, 5)) {
            // On each side of it, the tile next to both
            val third = beside(tile, (side + turn) % 6)
            if (third < 0 || kind(third) == WayKind.None) continue
            if (own > burden(tile, (side + turn) % 6) && own > burden(third, (side + 6 - turn) % 6)) return true
            // Rings of four: with it as the side of a rhombus, that leans one way or the other
            for (lean in intArrayOf(turn, 2 * turn % 6)) {
                val a = beside(tile, (side + lean) % 6)
                val b = beside(there, (side + lean) % 6)
                if (a < 0 || b < 0 || kind(a) == WayKind.None || kind(b) == WayKind.None) continue
                if (own > burden(tile, (side + lean) % 6) && own > burden(there, (side + lean) % 6) && own > burden(a, side)) return true
            }
        }
        return false
    }

    /** Low for what has to stay: rails, then what leads to a city, then roads among themselves, then what goes on straight. No two are the same. */
    private fun burden(tile: Int, side: Int): Long {
        val there = beside(tile, side)
        if (there < tile) return burden(there, (side + 3) % 6)
        val isRail = couldBeRail(tile, side)
        fun goesOn(from: Int, to: Int) = couldLink(from, to) && couldBeRail(from, to) == isRail
        var burden = if (isRail) 0L else 1L
        burden = burden * 2 + if (kind(tile) == WayKind.City || kind(there) == WayKind.City) 0 else 1
        // Roads go on beside a railway, and lead to it here and there
        burden = burden * 2 + if (!isRail && (kind(tile) == WayKind.Rail || kind(there) == WayKind.Rail)) 1 else 0
        burden = burden * 3 + (if (goesOn(there, side)) 0 else 1) + if (goesOn(tile, (side + 3) % 6)) 0 else 1
        burden = burden * 3 + side % 3
        burden = burden * 1024 + (Noise3D.hash(tile, side, 403) * 1023).toInt()
        return burden * grid.size + tile
    }

    fun railSides(tile: Int) = (0 until 6).filter { isRail(tile, it) }
    fun roadSides(tile: Int) = (0 until 6).filter { isRoad(tile, it) }

    /** A house with a platform beside a track. [turn]: with this, its x runs along the track. [awayX], [awayZ]: from the track to it. */
    class Station(val x: Float, val z: Float, val y: Float, val turn: Float, val awayX: Float, val awayZ: Float)

    /** All ways through a tile that is no city */
    fun strands(tile: Int): List<Strand> {
        val found = tracks(tile)
        val roads = roadSides(tile)
        if (kind(tile) != WayKind.City && kind(tile) != WayKind.None && links(tile) == 0) found.add(lonely(tile))
        if (roads.size == 1) {
            // Up to the forecourt of the station, or to the track, or to the middle of the tile
            val station = if (found.isEmpty()) null else station(tile, found)
            found.add(if (station != null) approach(tile, roads[0], station) else straight(tile, roads[0], false, if (found.isEmpty()) 0f else YARD / HexGrid3D.HALF_ROW))
        } else for ((a, b) in links(roads)) found.add(curve(tile, a, b, false, isTight = roads.size > 2))
        return found
    }

    private fun tracks(tile: Int): ArrayList<Strand> {
        val found = ArrayList<Strand>()
        val kind = kind(tile)
        if (kind == WayKind.None || kind == WayKind.City) return found
        val rails = railSides(tile)
        // A single track ends a little before the middle
        if (rails.size == 1) found.add(straight(tile, rails[0], true, RAIL_STOP))
        else for ((a, b) in links(rails)) found.add(curve(tile, a, b, true))
        return found
    }

    /** Beside the last piece before a city, where the only road leads to the track, or at the end of the track: wherever there is most room. Null if none is needed, or possible. */
    fun station(tile: Int): Station? = station(tile, tracks(tile))

    private fun station(tile: Int, tracks: List<Strand>): Station? {
        if (tracks.isEmpty()) return null
        val rails = railSides(tile)
        val roads = roadSides(tile)
        val toCity = rails.firstOrNull { kind(beside(tile, it)) == WayKind.City }
        // Not at every siding where many tracks lie side by side
        val isEnd = rails.size == 1 && (0 until 6).count { couldBeRail(tile, it) } == 1
        if (toCity == null && roads.size != 1 && !isEnd) return null
        val others = if (roads.size > 1) links(roads).map { (a, b) -> curve(tile, a, b, false, isTight = true) } else emptyList()
        var best: Station? = null
        var most = 0f
        for (track in tracks) {
            if (toCity != null && track.from != toCity && track.to != toCity) continue
            for (i in 1 until track.size - 1) for (side in intArrayOf(-1, 1)) {
                val awayX = -track.dz(i) * side
                val awayZ = track.dx(i) * side
                val x = track.x(i) + awayX * PLATFORM
                val z = track.z(i) + awayZ * PLATFORM
                var room = 0.30f
                for (along in PLATFORM_POINTS) {
                    val px = x + track.dx(i) * along
                    val pz = z + track.dz(i) * along
                    // Not over the edge of the tile, nor in the river, nor on a slope
                    if (hypot(px, pz) > 0.72f || abs(ground(tile, px, pz) - track.y(i)) > 0.05f) room = -1f
                    for (other in tracks + others) for (k in 0 until other.size) {
                        val away = hypot(other.x(k) - px, other.z(k) - pz)
                        if (other === track) { if (away < PLATFORM - 0.025f) room = -1f } else room = min(room, away - if (other.isRail) 0f else 0.03f)
                    }
                }
                if (room < 0.16f) continue
                var worth = room
                if (toCity != null) worth += 0.4f - 0.4f * hypot(track.x(i) - NEIGHBOR_X[toCity] / 2, track.z(i) - NEIGHBOR_Z[toCity] / 2)
                // On the side the road comes from; else behind the track, where the platform is seen
                if (roads.size == 1) worth += 0.2f * (awayX * NEIGHBOR_X[roads[0]] + awayZ * NEIGHBOR_Z[roads[0]]) / HexGrid3D.SQRT3
                worth -= 0.05f * awayZ
                if (worth <= most) continue
                val station = Station(x, z, track.y(i), atan2(-track.dz(i) * side, track.dx(i) * side), awayX, awayZ)
                // The road has to get there without a sharp turn
                if (roads.size == 1 && !isSmooth(approach(tile, roads[0], station))) continue
                most = worth
                best = station
            }
        }
        return best
    }

    private fun isSmooth(strand: Strand) = (1 until strand.size).all { strand.dx(it) * strand.dx(it - 1) + strand.dz(it) * strand.dz(it - 1) > 0.94f }

    /** A road that comes in over one side and ends behind the station */
    private fun approach(tile: Int, side: Int, station: Station): Strand {
        val x = NEIGHBOR_X[side] / 2
        val z = NEIGHBOR_Z[side] / 2
        val endX = station.x + station.awayX * FORECOURT
        val endZ = station.z + station.awayZ * FORECOURT
        // It keeps its direction at first, as long as it is on a bridge
        val straight = if (field.hasRiverOn(tile, side)) STRAIGHT else 0
        val from = if (straight > 0) 0.54f else 1f
        val turnX = x * from * 0.55f
        val turnZ = z * from * 0.55f
        val points = FloatArray((STEPS + 1) * STRIDE)
        for (i in 0..STEPS) {
            if (i > STEPS - straight) {
                val at = 1 - (1 - from) * (STEPS - i) / straight
                put(points, i, x * at, z * at, x, z)
                continue
            }
            val t = i / (STEPS - straight).toFloat()
            put(points, i, endX * (1 - t) * (1 - t) + turnX * 2 * t * (1 - t) + x * from * t * t, endZ * (1 - t) * (1 - t) + turnZ * 2 * t * (1 - t) + z * from * t * t,
                (turnX - endX) * (1 - t) + (x * from - turnX) * t, (turnZ - endZ) * (1 - t) + (z * from - turnZ) * t)
        }
        return Strand(tile, -1, side, false, points).also { raise(it) }
    }

    /** What leads into a city from one side: the last of the rails, up to the station, or a road from [start] on, a length from the middle. */
    fun intoCity(tile: Int, side: Int, start: Float): List<Strand> {
        val found = ArrayList<Strand>()
        val isRail = isRail(tile, side)
        if (isRail) found.add(straight(tile, side, true, RAIL_END / HexGrid3D.HALF_ROW))
        val inner = start / HexGrid3D.HALF_ROW
        val outer = if (isRail) (RAIL_END - 0.02f) / HexGrid3D.HALF_ROW else 1f
        if (inner < outer - 0.04f) found.add(straight(tile, side, false, inner, outer))
        return found
    }

    /** From one side to the other, or the other way round. Null if nothing leads there directly. */
    fun through(tile: Int, from: Int, to: Int, isRail: Boolean): Strand? {
        val sides = if (isRail) railSides(tile) else roadSides(tile)
        return if (links(sides).any { (a, b) -> a == from && b == to || a == to && b == from }) curve(tile, from, to, isRail, isTight = !isRail && sides.size > 2) else null
    }

    /** The direction, as an angle, in which somebody has begun a road that is not joined to anything: towards the nearest city if there is one */
    fun beginning(tile: Int): Float {
        var least = NEAR * NEAR
        var angle = 0.4f
        for (other in 0 until grid.size) {
            val dx = grid.wrapNear(grid.x[other], grid.x[tile]) - grid.x[tile]
            val dz = grid.z[other] - grid.z[tile]
            if (dx * dx + dz * dz >= least || kind(other) != WayKind.City) continue
            least = dx * dx + dz * dz
            angle = atan2(dz, dx)
        }
        return angle
    }

    private fun lonely(tile: Int): Strand {
        val angle = beginning(tile)
        val points = FloatArray(9 * STRIDE)
        for (i in 0..8) put(points, i, cos(angle) * STUB * (i / 4f - 1), sin(angle) * STUB * (i / 4f - 1), cos(angle), sin(angle))
        return Strand(tile, -1, -1, kind(tile) == WayKind.Rail, points).also { raise(it) }
    }

    /** @param isTight Close to the middle of the tile, so that all roads of a junction meet there in one place */
    private fun curve(tile: Int, from: Int, to: Int, isRail: Boolean, isTight: Boolean = false): Strand {
        // A bridge is straight
        val isLate = isTight || field.hasRiverOn(tile, from) || field.hasRiverOn(tile, to)
        val points = FloatArray((STEPS + 1) * STRIDE)
        val ax = NEIGHBOR_X[from] / 2
        val az = NEIGHBOR_Z[from] / 2
        val bx = NEIGHBOR_X[to] / 2
        val bz = NEIGHBOR_Z[to] / 2
        if (isLate) for (i in 0..STEPS) {
            // Straight, a short bend, and straight again
            val arm = if (i < STRAIGHT) 1 - (1 - BEND) * i / STRAIGHT else if (i > STEPS - STRAIGHT) 1 - (1 - BEND) * (STEPS - i) / STRAIGHT else 0f
            if (i < STRAIGHT) put(points, i, ax * arm, az * arm, -ax, -az)
            else if (i > STEPS - STRAIGHT) put(points, i, bx * arm, bz * arm, bx, bz)
            else {
                val t = (i - STRAIGHT) / (STEPS - 2f * STRAIGHT)
                put(points, i, (ax * (1 - t) * (1 - t) + bx * t * t) * BEND, (az * (1 - t) * (1 - t) + bz * t * t) * BEND, bx * t - ax * (1 - t), bz * t - az * (1 - t))
            }
        } else for (i in 0..STEPS) {
            val t = i / STEPS.toFloat()
            put(points, i, ax * (1 - t) * (1 - t) + bx * t * t, az * (1 - t) * (1 - t) + bz * t * t, bx * t - ax * (1 - t), bz * t - az * (1 - t))
        }
        return Strand(tile, from, to, isRail, points).also { raise(it) }
    }

    /** From a place on the tile outwards. [start], [end]: shares of the way from the middle to the edge. */
    private fun straight(tile: Int, side: Int, isRail: Boolean, start: Float, end: Float = 1f): Strand {
        val steps = max(2, ((end - start) * STEPS / 2 + 0.5f).toInt())
        val points = FloatArray((steps + 1) * STRIDE)
        val x = NEIGHBOR_X[side] / 2
        val z = NEIGHBOR_Z[side] / 2
        for (i in 0..steps) (start + (end - start) * i / steps).let { put(points, i, x * it, z * it, x, z) }
        return Strand(tile, -1, if (end == 1f) side else -1, isRail, points).also { raise(it) }
    }

    private fun put(points: FloatArray, i: Int, x: Float, z: Float, dx: Float, dz: Float) {
        val length = hypot(dx, dz).coerceAtLeast(0.0001f)
        points[i * STRIDE] = x
        points[i * STRIDE + 1] = z
        points[i * STRIDE + 2] = dx / length
        points[i * STRIDE + 3] = dz / length
    }

    /** Heights: that of the ground with its hollows filled, on bridges that of the deck, and a ramp down from there. Depends on nothing but the place, so tracks that share a stretch lie on one bed. */
    private fun raise(strand: Strand) {
        val tile = strand.tile
        val bridges = (0 until 6).mapNotNull { side -> if (isRail(tile, side) || isRoad(tile, side)) bridge(tile, side)?.let { side to it } else null }
        for (i in 0 until strand.size) {
            val x = strand.x(i)
            val z = strand.z(i)
            val land = ground(tile, x, z)
            var y = (land * 2 + ground(tile, x + BED, z) + ground(tile, x - BED, z) + ground(tile, x, z + BED) + ground(tile, x, z - BED)) / 6
            for ((side, bridge) in bridges) {
                val awayX = NEIGHBOR_X[side] / 2 - x
                val awayZ = NEIGHBOR_Z[side] / 2 - z
                val away = hypot(awayX, awayZ)
                if (away < BRIDGE) {
                    // From this end of it
                    val along = (awayX * NEIGHBOR_X[side] + awayZ * NEIGHBOR_Z[side]) / HexGrid3D.SQRT3
                    y = mix(bridge.near, bridge.far, (0.5f - along / BRIDGE / 2).coerceIn(0f, 1f))
                    // Where the bank is higher than the deck, the way lies on the bank
                    if (y > land - DECK) strand.points[i * STRIDE + 5] = 1f
                } else if (away < BRIDGE + RAMP) y = max(y, mix(bridge.near, y, (away - BRIDGE) / RAMP))
            }
            strand.points[i * STRIDE + 4] = max(y, land)
        }
    }

    private fun ground(tile: Int, x: Float, z: Float): Float {
        val there = grid.tileAt(grid.wrapNear(grid.x[tile] + x, (grid.minX + grid.maxX) / 2), grid.z[tile] + z).let { if (it < 0) tile else it }
        return field.surfaceHeight(there, grid.wrapNear(grid.x[tile] + x, grid.x[there]), grid.z[tile] + z, sample)
    }

    /** Heights of a deck: at its end on the tile asked for, and at the other */
    class Bridge(val near: Float, val far: Float)

    /** The bridge over one side of a tile, the same from both tiles; null if no water runs there. Each end lies on its bank, but where one is much lower it is raised, or the deck would be too steep. */
    fun bridge(tile: Int, side: Int): Bridge? {
        if (!field.hasRiverOn(tile, side)) return null
        val there = beside(tile, side)
        if (there in 0 until tile) return bridge(there, (side + 3) % 6)?.let { Bridge(it.far, it.near) }
        val x = NEIGHBOR_X[side] / 2
        val z = NEIGHBOR_Z[side] / 2
        /** @param along -1 at the near end, 1 at the far one */
        fun bank(along: Float) = ground(tile, x * (1 + along * BRIDGE / HexGrid3D.HALF_ROW), z * (1 + along * BRIDGE / HexGrid3D.HALF_ROW))
        var near = max(bank(-1f), 0.06f)
        var far = max(bank(1f), 0.06f)
        near = max(near, far - STEEPEST * 2 * BRIDGE)
        far = max(far, near - STEEPEST * 2 * BRIDGE)
        return Bridge(near + DECK, far + DECK)
    }

    companion object {
        const val STRIDE = 6
        private const val STEPS = 16
        /** At a junction: steps before and after the bend, and where it begins, as a share of the way from the middle to the edge */
        private const val STRAIGHT = 4
        private const val BEND = 0.42f
        /** Half the length of a road that leads nowhere, and how far away a city may be for it to point there */
        private const val STUB = 0.50f
        private const val NEAR = 12f
        /** How far around the ground is evened out */
        private const val BED = 0.07f
        /** Half the length of a bridge */
        const val BRIDGE = 0.36f
        /** Of a deck above its banks, its steepest slope, and the length of the bank that leads up to it */
        private const val DECK = 0.012f
        private const val STEEPEST = 0.55f
        private const val RAMP = 0.42f
        /** Where a track ends that leads nowhere, as a share of the way from the middle to the edge */
        const val RAIL_STOP = 0.14f
        /** Where the rails end in a city, from its middle: at its edge */
        const val RAIL_END = 0.80f
        /** Where a road ends that leads to a track without a station, from the middle of the tile */
        private const val YARD = 0.30f
        /** From the middle of the track to that of the station, and on to that of the road behind it */
        private const val PLATFORM = 0.15f
        private const val FORECOURT = 0.12f
        private val PLATFORM_POINTS = floatArrayOf(-0.15f, 0f, 0.15f)

        /**
         *  Which sides are joined directly: each with all that lie well across from it, so that trains and carts can take every turn that is not too sharp.
         *  Two sides next to each other only if there is no other way.
         */
        fun links(sides: List<Int>): List<Pair<Int, Int>> {
            fun apart(a: Int, b: Int) = (a - b).mod(6).let { minOf(it, 6 - it) }
            val found = ArrayList<Pair<Int, Int>>()
            for (i in sides.indices) for (j in i + 1 until sides.size) if (apart(sides[i], sides[j]) >= 2) found.add(sides[i] to sides[j])
            for (side in sides) if (found.none { it.first == side || it.second == side }) sides.filter { it != side }.maxByOrNull { apart(it, side) }?.let { found.add(side to it) }
            return found
        }
    }
}
