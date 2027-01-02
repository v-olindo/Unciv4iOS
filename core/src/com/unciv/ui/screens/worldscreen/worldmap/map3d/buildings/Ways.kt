package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.PI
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
internal class Ways(private val grid: HexGrid3D, private val field: TerrainField, private val brokenAt: (tile: Int) -> Boolean = { false }, private val isEarlyAt: (tile: Int) -> Boolean = { false }, private val walledAt: (city: Int) -> Boolean = { false }, private val kindOf: (tile: Int) -> WayKind) {
    /**
     *  One curve on a tile. [points]: x and z relative to its middle, the direction there, the height, and [BRIDGED], [TUNNELLED] or 0, six numbers each.
     *  @param from,to Sides of the tile, or -1 where it ends on the tile
     */
    class Strand(val tile: Int, val from: Int, val to: Int, val isRail: Boolean, val points: FloatArray) {
        val size get() = points.size / STRIDE
        fun x(i: Int) = points[i * STRIDE]
        fun z(i: Int) = points[i * STRIDE + 1]
        fun dx(i: Int) = points[i * STRIDE + 2]
        fun dz(i: Int) = points[i * STRIDE + 3]
        fun y(i: Int) = points[i * STRIDE + 4]
        fun isOnBridge(i: Int) = points[i * STRIDE + 5] == BRIDGED
        fun isInTunnel(i: Int) = points[i * STRIDE + 5] == TUNNELLED

        /** Whether the bridge at its beginning and the one at its end have a deck of masonry or ballast, that modelled stones and rails can lie on. Set by who knows how bridges are built here. */
        var isFirstDeckFirm = false
        var isLastDeckFirm = false

        /** The same from its other end */
        fun reversed() = Strand(tile, to, from, isRail, FloatArray(points.size) { n ->
            val value = points[points.size - STRIDE - n / STRIDE * STRIDE + n % STRIDE]
            if (n % STRIDE == 2 || n % STRIDE == 3) -value else value
        }).also { it.isFirstDeckFirm = isLastDeckFirm; it.isLastDeckFirm = isFirstDeckFirm }
    }

    private val sample = TerrainField.Sample()

    /** What stands on a tile with ground of its own, which roads go around */
    var groundOf: (tile: Int) -> Ground? = { null }
    private fun groundOn(tile: Int) = if (isHilly(tile)) null else groundOf(tile)

    /** Whether enemies have torn up what leads through a tile */
    fun isBroken(tile: Int) = kind(tile) != WayKind.None && kind(tile) != WayKind.City && brokenAt(tile)

    /** As it was found since the last [refresh], which is much sooner than asking the game again */
    private val kinds = arrayOfNulls<WayKind>(grid.size)
    fun kind(tile: Int) = if (tile < 0) WayKind.None else kinds[tile] ?: kindOf(tile).also { kinds[tile] = it }
    /** Whether those who keep the road on a tile do not know how to build bridges yet: 1, or 2 if they do */
    private val early = ByteArray(grid.size)
    private fun isEarly(tile: Int): Boolean {
        if (early[tile] == 0.toByte()) early[tile] = if (isEarlyAt(tile)) 1 else 2
        return early[tile] == 1.toByte()
    }

    /** Whether the road over this side goes through the river itself, the same from both tiles. Between hills the banks are too steep for that. */
    fun isFord(tile: Int, side: Int): Boolean {
        if (!field.hasRiverOn(tile, side)) return false
        val there = beside(tile, side)
        return there >= 0 && isEarly(tile) && isEarly(there) && isRoad(tile, side) && !isGraded(tile) && !isGraded(there)
    }

    private fun beside(tile: Int, side: Int) = grid.neighbors[tile * 6 + side]

    /** By tile: a bit for each side a railway leads over, and 64 times that for roads */
    private val linked = HashMap<Int, Int>()

    /** To be called before any question when roads or cities may have changed */
    fun refresh() {
        linked.clear()
        kinds.fill(null)
        early.fill(0)
        cities = null
    }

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

    private class Known(val key: Long, val version: Int, val strands: List<Strand>)
    private val known = HashMap<Int, Known>()

    /** All ways through a tile that is no city. The same list as long as nothing around it changes. */
    fun strands(tile: Int): List<Strand> {
        if (links(tile) == 0) return findStrands(tile)
        return remember(tile) { if (isHilly(tile)) join(tile, planned(tile)) else findStrands(tile) }
    }

    private val plans = HashMap<Int, Known>()

    /** Before anybody has looked at the next tile */
    private fun planned(tile: Int) = if (isHilly(tile)) remember(tile, plans) { findStrands(tile) } else emptyList()

    /** Whether a railway goes on over an edge as a single line, on both sides of it */
    fun isOneLine(tile: Int, side: Int) = easing.isOneLine(tile, side)

    /** Two tunnels that end shortly before and begin again shortly behind the edge of a tile are one */
    private fun join(tile: Int, planned: List<Strand>) = planned.map { strand ->
        var points = strand.points
        for (side in intArrayOf(strand.from, strand.to)) if (side >= 0) {
            // Ways that leave a tunnel over the same side share its mouth: it is where the first of them comes out
            fun open(of: Strand): Int {
                val order = if (of.from == side) 0 until of.size else of.size - 1 downTo 0
                return order.indexOfFirst { of.isInTunnel(it) }
            }
            val open = open(strand)
            val most = planned.filter { it !== strand && it.isRail == strand.isRail && (it.from == side || it.to == side) }.maxOfOrNull(::open) ?: -1
            if (open in 1 until most && most - open < 7) {
                if (points === strand.points) points = points.copyOf()
                for (i in open until min(most, strand.size)) (if (strand.from == side) i else strand.size - 1 - i).let { if (points[it * STRIDE + 5] == TUNNELLED) points[it * STRIDE + 5] = 0f }
                continue
            }
            val there = if (side < 0 || field.hasRiverOn(tile, side)) -1 else beside(tile, side)
            if (there < 0 || kind(there) == WayKind.None || kind(there) == WayKind.City) continue
            // At a junction all of them, or the cut for one would open the tunnel of another
            fun longest(of: List<Strand>, end: Int): Float {
                var longest = -1f
                for (it in of) if (it.from == end || it.to == end) longest = max(longest, (gap(it, end) ?: return Float.MAX_VALUE).second)
                return if (longest < 0f) Float.MAX_VALUE else longest
            }
            val own = gap(strand, side) ?: continue
            if (longest(planned, side) + longest(planned(there), (side + 3) % 6) > SHORTEST_GAP) continue
            if (points === strand.points) points = points.copyOf()
            for (i in own.first) points[i * STRIDE + 5] = TUNNELLED
        }
        if (points === strand.points) strand else Strand(strand.tile, strand.from, strand.to, strand.isRail, points)
    }

    /** What lies in the open between the edge of the tile and a tunnel, and how long that is; null if there is none, or the land is too low there */
    private fun gap(strand: Strand, side: Int): Pair<IntProgression, Float>? {
        val order = if (strand.from == side) 0 until strand.size else strand.size - 1 downTo 0
        if (strand.isInTunnel(order.first)) return null
        var length = 0f
        var last = order.first
        for (i in order) {
            length += hypot(strand.x(i) - strand.x(last), strand.z(i) - strand.z(last))
            last = i
            if (strand.isInTunnel(i)) return IntProgression.fromClosedRange(order.first, i, order.step) to length
            if (length > SHORTEST_GAP || strand.isOnBridge(i) || evenGround(strand.tile, strand.x(i), strand.z(i)) - strand.y(i) < COVERED) return null
        }
        return null
    }

    /** All that the ground has to be made ready for, in cities too */
    fun beds(tile: Int): List<Strand> =
        if (kind(tile) != WayKind.City && links(tile) != 0) strands(tile)
        else remember(tile) { if (kind(tile) == WayKind.City) (0 until 6).filter { isRail(tile, it) || isRoad(tile, it) }.flatMap { intoCity(tile, it, CITY_EDGE) } else strands(tile) }

    /** Different whenever the ways of a tile would be, and much quicker to find */
    fun keyOf(tile: Int): Long {
        var key = links(tile).toLong() * 4 + kind(tile).ordinal
        if (kind(tile) == WayKind.City && walledAt(tile)) key = -key
        for (side in 0 until 6) key = key * 4 + kind(beside(tile, side)).ordinal
        // How those beside it go on, for tunnels
        if (isHilly(tile)) for (side in 0 until 6) beside(tile, side).let { key = key * 4099 + if (isHilly(it)) links(it) else 0 }
        // See [Easing] for how far a curve depends on others
        for (side in 0 until 6) if (isRail(tile, side)) {
            val there = beside(tile, side)
            key = key * 67 + (links(there) and 63)
            for (next in 0 until 6) if (isRail(there, next)) beside(there, next).let { key = key * 71 + (links(it) and 63) + if (kind(it) == WayKind.City) 64 else 0 }
        }
        if (field.hasRiver(tile)) for (side in 0 until 6) key = key * 2 + if (isFord(tile, side)) 1 else 0
        if (links(tile) == 0) key = key * 31 + beginning(tile).toRawBits()
        groundOn(tile)?.let { key = ((((key * 31 + it.x.toRawBits()) * 31 + it.z.toRawBits()) * 31 + it.radius.toRawBits()) * 31 + it.doorX.toRawBits()) * 31 + it.doorZ.toRawBits() }
        return key
    }

    private fun remember(tile: Int, known: HashMap<Int, Known> = this.known, find: () -> List<Strand>): List<Strand> {
        val key = keyOf(tile)
        val last = known[tile]
        if (last != null && last.key == key && last.version == field.versionAt(tile)) return last.strands
        return find().also { known[tile] = Known(key, field.versionAt(tile), it) }
    }

    /** Whether the way through a tile lies in or beside hills, so that the land is dug up for it */
    fun isGraded(tile: Int): Boolean {
        if (kind(tile) == WayKind.None) return false
        if (isHilly(tile)) return true
        for (side in 0 until 6) if (isHilly(beside(tile, side))) return true
        return false
    }
    private fun isHilly(tile: Int) = tile >= 0 && (field.isHill(tile) || field.isMountain(tile))

    private fun findStrands(tile: Int): List<Strand> {
        if (kind(tile) != WayKind.City && kind(tile) != WayKind.None && isHilly(tile)) return detours(tile)
        val found = tracks(tile)
        val roads = roadSides(tile)
        if (kind(tile) != WayKind.City && kind(tile) != WayKind.None && links(tile) == 0) found.add(lonely(tile))
        val ground = groundOn(tile)
        if (ground != null) for (side in roads) found.add(Strand(tile, side, -1, false, ground.road(side)).reversed().also { raise(it) })
        else if (roads.size == 1) {
            // Up to the forecourt of the station, or to the track, or to the middle of the tile
            val station = if (found.isEmpty()) null else station(tile, found)
            found.add(if (station != null) approach(tile, roads[0], station) else straight(tile, roads[0], false, if (found.isEmpty()) 0f else YARD / HexGrid3D.HALF_ROW))
        } else for ((a, b) in pairs(roads)) found.add(curve(tile, a, b, false, isTight = roads.size > 2))
        return found
    }

    private fun tracks(tile: Int): ArrayList<Strand> {
        val found = ArrayList<Strand>()
        val kind = kind(tile)
        if (kind == WayKind.None || kind == WayKind.City) return found
        if (isHilly(tile)) return strands(tile).filterTo(found) { it.isRail }
        val rails = railSides(tile)
        // A single track ends a little before the middle
        if (rails.size == 1) found.add(if (field.hasRiverOn(tile, rails[0])) straight(tile, rails[0], true, RAIL_STOP)
            else Strand(tile, -1, rails[0], true, easing.stub(tile, rails[0], RAIL_STOP * HexGrid3D.HALF_ROW)).also { raise(it) })
        else for ((a, b) in pairs(rails)) found.add(arc(tile, a, b))
        return found
    }

    /** Where the only road leads to the track, or at the end of the track: wherever there is most room. Null if none is needed, or possible. */
    fun station(tile: Int): Station? = station(tile, null)

    private class KnownStation(val key: Long, val version: Int, val station: Station?)
    private val knownStations = HashMap<Int, KnownStation>()

    private fun station(tile: Int, tracks: List<Strand>?): Station? {
        val key = keyOf(tile)
        val last = knownStations[tile]
        if (last != null && last.key == key && last.version == field.versionAt(tile)) return last.station
        return findStation(tile, tracks ?: tracks(tile)).also { knownStations[tile] = KnownStation(key, field.versionAt(tile), it) }
    }

    private fun findStation(tile: Int, tracks: List<Strand>): Station? {
        if (tracks.isEmpty() || groundOn(tile) != null) return null
        val rails = railSides(tile)
        val roads = roadSides(tile)
        // Not at every siding where many tracks lie side by side
        val isEnd = rails.size == 1 && (0 until 6).count { couldBeRail(tile, it) } == 1
        // Before a city there is none: that is in the city
        if (roads.size != 1 && !isEnd) return null
        val others = if (roads.size > 1) pairs(roads).map { (a, b) -> curve(tile, a, b, false, isTight = true) } else emptyList()
        var best: Station? = null
        var most = 0f
        for (track in tracks) {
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
                // On the side the road comes from; else behind the track, where the platform is seen
                if (roads.size == 1) worth += 0.2f * (awayX * NEIGHBOR_X[roads[0]] + awayZ * NEIGHBOR_Z[roads[0]]) / HexGrid3D.SQRT3
                worth -= 0.05f * awayZ
                if (worth <= most) continue
                val station = Station(x, z, track.y(i), atan2(-track.dz(i) * side, track.dx(i) * side), awayX, awayZ)
                // The road has to get there without a sharp turn
                if (roads.size == 1 && !isSmooth(approach(tile, roads[0], station, isRaised = false))) continue
                most = worth
                best = station
            }
        }
        return best
    }

    private fun isSmooth(strand: Strand) = (1 until strand.size).all { strand.dx(it) * strand.dx(it - 1) + strand.dz(it) * strand.dz(it - 1) > 0.94f }

    /** A road that comes in over one side and ends behind the station
     *  @param isRaised Without this it has no heights yet, which take longer than all the rest */
    private fun approach(tile: Int, side: Int, station: Station, isRaised: Boolean = true): Strand {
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
        return Strand(tile, -1, side, false, points).also { if (isRaised) raise(it) }
    }

    /** What becomes of the railways of a city */
    fun townRails(city: Int) = TownRails(railSides(city), walledAt(city))

    /** What leads into a city from one side: the last of the rails, up to the station, or a road from [start] on, a length from the middle. A line that runs through belongs to the first of its sides. */
    fun intoCity(tile: Int, side: Int, start: Float): List<Strand> {
        val found = ArrayList<Strand>()
        val isRail = isRail(tile, side)
        val through = if (isRail) townRails(tile).throughOf(side) else null
        if (through != null) return if (side == through[0]) listOf(Strand(tile, through[0], through[1], true, TownRails.lineOf(through[0], through[1])).also { raise(it) }) else emptyList()
        if (isRail) found.add(straight(tile, side, true, RAIL_END / HexGrid3D.HALF_ROW))
        val inner = start / HexGrid3D.HALF_ROW
        val outer = if (isRail) (RAIL_END - 0.02f) / HexGrid3D.HALF_ROW else 1f
        if (inner < outer - 0.04f) found.add(straight(tile, side, false, inner, outer))
        return found
    }

    /** The way of somebody who leaves a city over one side, from where he sets out: by rail from the platform */
    fun outOfCity(tile: Int, side: Int, isRail: Boolean): Strand? {
        val through = if (isRail) townRails(tile).throughOf(side) else null
        if (through == null) return intoCity(tile, side, CITY_EDGE).firstOrNull { it.isRail == isRail && it.to == side }
        val line = intoCity(tile, through[0], CITY_EDGE)[0].let { if (it.to == side) it else it.reversed() }
        return Strand(tile, -1, side, true, line.points.copyOfRange(line.size / 2 * STRIDE, line.points.size))
    }

    /** Whether a place in a city lies on a railway or its platforms */
    fun isOnRailway(city: Int, x: Float, z: Float, distance: Float): Boolean {
        if (railSides(city).isEmpty()) return false
        for (strand in beds(city)) if (strand.isRail) for (i in 0 until strand.size) if (hypot(strand.x(i) - x, strand.z(i) - z) < distance) return true
        return townRails(city).stations.any { hypot(it.x - x, it.z - z) < distance + 0.07f }
    }

    /** From one side to the other, or the other way round. Null if nothing leads there directly. */
    fun through(tile: Int, from: Int, to: Int, isRail: Boolean): Strand? {
        for (strand in strands(tile)) if (strand.isRail == isRail) {
            if (strand.from == from && strand.to == to) return strand
            if (strand.from == to && strand.to == from) return strand.reversed()
        }
        if (isRail || groundOn(tile) == null) return null
        // By the door of what stands there
        val first = strands(tile).firstOrNull { !it.isRail && it.to == from } ?: return null
        val last = strands(tile).firstOrNull { !it.isRail && it.to == to } ?: return null
        return Strand(tile, from, to, false, first.reversed().points + last.points.copyOfRange(STRIDE, last.points.size))
    }

    /** The direction, as an angle, in which somebody has begun a road that is not joined to anything: towards the nearest city if there is one */
    fun beginning(tile: Int): Float {
        var least = NEAR * NEAR
        var angle = 0.4f
        for (other in cities()) {
            val dx = grid.wrapNear(grid.x[other], grid.x[tile]) - grid.x[tile]
            val dz = grid.z[other] - grid.z[tile]
            if (dx * dx + dz * dz >= least) continue
            least = dx * dx + dz * dz
            angle = atan2(dz, dx)
        }
        return angle
    }

    private var cities: IntArray? = null
    private fun cities() = cities ?: (0 until grid.size).filter { kind(it) == WayKind.City }.toIntArray().also { cities = it }

    private fun lonely(tile: Int): Strand {
        val angle = beginning(tile)
        val points = FloatArray(9 * STRIDE)
        for (i in 0..8) put(points, i, cos(angle) * STUB * (i / 4f - 1), sin(angle) * STUB * (i / 4f - 1), cos(angle), sin(angle))
        return Strand(tile, -1, -1, kind(tile) == WayKind.Rail, points).also { raise(it) }
    }

    private val easing = Easing({ tile, side -> beside(tile, side) }, ::railSides, ::slant) { tile, side ->
        val there = beside(tile, side)
        there < 0 || kind(there) != WayKind.Rail || kind(tile) != WayKind.Rail || field.hasRiverOn(tile, side)
    }

    private class Passes(val key: Long, val version: Int, val rails: List<Line>, val roads: List<Line>)
    private val passes = HashMap<Int, Passes>()

    /** Where the ways through a hill pass, as if the next tiles were not there: what both of them agree on is found from this. Roads only if there is no railway they would have to keep off. */
    private fun passesOf(tile: Int): Passes {
        val key = keyOf(tile)
        val last = passes[tile]
        if (last != null && last.key == key && last.version == field.versionAt(tile)) return last
        val relief = Relief(tile)
        val rails = railSides(tile)
        val roads = roadSides(tile)
        return Passes(key, field.versionAt(tile), if (rails.isEmpty()) emptyList() else bestLines(tile, relief, routesOf(rails), true, emptyList()),
            if (roads.isEmpty() || rails.isNotEmpty()) emptyList() else bestLines(tile, relief, routesOf(roads), false, emptyList())).also { passes[tile] = it }
    }

    /** See [Easing]: in radians, from straight across towards z if it is more than 0 */
    private fun slantTo(side: Int, x: Float, z: Float): Float {
        val dx = NEIGHBOR_X[side] / 2 - x
        val dz = NEIGHBOR_Z[side] / 2 - z
        return atan2(NEIGHBOR_X[side] * dz - NEIGHBOR_Z[side] * dx, NEIGHBOR_X[side] * dx + NEIGHBOR_Z[side] * dz)
    }

    private fun slant(tile: Int, side: Int): Float? {
        if (!isHilly(tile) && !isHilly(beside(tile, side))) return null
        if (isHilly(tile)) return passesOf(tile).rails.firstOrNull()?.let { slantTo(side, it.x, it.z) } ?: 0f
        // On the plain a single line cuts the corner, and those of a junction come from the middle
        val sides = railSides(tile)
        return if (sides.size != 2) 0f else slantTo(side, (NEIGHBOR_X[sides[0]] + NEIGHBOR_X[sides[1]]) / 7, (NEIGHBOR_Z[sides[0]] + NEIGHBOR_Z[sides[1]]) / 7)
    }

    /** How a way through a hill slants where it leaves the tile. Roads only from one hill to the next: on the plain they go straight over every edge. */
    private fun leanOf(tile: Int, side: Int, isRail: Boolean): Float {
        if (side < 0) return 0f
        if (isRail) return easing.lean(tile, side)
        val there = beside(tile, side)
        fun isWinding(tile: Int) = isHilly(tile) && kind(tile) == WayKind.Road && roadSides(tile).size == 2 && railSides(tile).isEmpty()
        if (there < 0 || field.hasRiverOn(tile, side) || !isWinding(tile) || !isWinding(there)) return 0f
        val own = passesOf(tile).roads.first()
        val other = passesOf(there).roads.first()
        return ((slantTo(side, own.x, own.z) + slantTo((side + 3) % 6, other.x, other.z)) / 2).coerceIn(-MOST_LEAN, MOST_LEAN)
    }

    /** A railway from one side to another: straight over a bridge, and else as wide a curve as there is room for. All that leave over one side begin as one track. */
    private fun arc(tile: Int, from: Int, to: Int) = Strand(tile, from, to, true, easing.points(tile, from, to, field.hasRiverOn(tile, from), field.hasRiverOn(tile, to))).also { raise(it) }

    private fun arcPoints(tile: Int, from: Int, to: Int) = arcPoints(from, to, field.hasRiverOn(tile, from), field.hasRiverOn(tile, to))

    /** @param isTight Close to the middle of the tile, so that all roads of a junction meet there in one place */
    private fun curve(tile: Int, from: Int, to: Int, isRail: Boolean, isTight: Boolean = false) =
        // A bridge is straight
        Strand(tile, from, to, isRail, bendPoints(from, to, isTight || field.hasRiverOn(tile, from) || field.hasRiverOn(tile, to))).also { raise(it) }

    /** From a place on the tile outwards. [start], [end]: shares of the way from the middle to the edge. */
    private fun straight(tile: Int, side: Int, isRail: Boolean, start: Float, end: Float = 1f): Strand {
        val steps = max(2, ((end - start) * STEPS / 2 + 0.5f).toInt())
        val points = FloatArray((steps + 1) * STRIDE)
        val x = NEIGHBOR_X[side] / 2
        val z = NEIGHBOR_Z[side] / 2
        for (i in 0..steps) (start + (end - start) * i / steps).let { put(points, i, x * it, z * it, x, z) }
        return Strand(tile, -1, if (end == 1f) side else -1, isRail, points).also { raise(it) }
    }

    /** Heights: that of the ground with its hollows filled, on bridges that of the deck, and a ramp down from there. Depends on nothing but the place, so tracks that share a stretch lie on one bed. */
    private fun raise(strand: Strand) {
        val tile = strand.tile
        if (isGraded(tile)) return grade(strand)
        val bridges = (0 until 6).mapNotNull { side -> if (isRail(tile, side) || isRoad(tile, side)) bridge(tile, side)?.let { side to it } else null }
        for (i in 0 until strand.size) {
            val x = strand.x(i)
            val z = strand.z(i)
            val land = ground(tile, x, z)
            // As low as in the hills, or they would not meet
            var y = max(evenGround(tile, x, z), if (strand.isRail) RAIL_FOOT else ROAD_FOOT)
            var isBridged = false
            for ((side, bridge) in bridges) {
                val awayX = NEIGHBOR_X[side] / 2 - x
                val awayZ = NEIGHBOR_Z[side] / 2 - z
                val away = hypot(awayX, awayZ)
                if (away < BRIDGE) {
                    // From this end of it
                    val along = (awayX * NEIGHBOR_X[side] + awayZ * NEIGHBOR_Z[side]) / HexGrid3D.SQRT3
                    y = bridge.height(-along)
                    strand.points[i * STRIDE + 5] = BRIDGED
                    isBridged = true
                } else if (away < BRIDGE + RAMP) y = max(y, mix(bridge.near, y, (away - BRIDGE) / RAMP))
            }
            // Down into the water, and up again
            for (side in 0 until 6) if (isFord(tile, side)) y = mix(land, y, smoothStep(BRIDGE - 0.06f, BRIDGE + 0.14f, hypot(NEIGHBOR_X[side] / 2 - x, NEIGHBOR_Z[side] / 2 - z)))
            strand.points[i * STRIDE + 4] = if (isBridged) y else max(y, land)
        }
    }

    /** Of the land as it was before */
    private fun ground(tile: Int, x: Float, z: Float): Float {
        val there = grid.tileAt(grid.wrapNear(grid.x[tile] + x, (grid.minX + grid.maxX) / 2), grid.z[tile] + z).let { if (it < 0) tile else it }
        return field.naturalHeight(there, grid.wrapNear(grid.x[tile] + x, grid.x[there]), grid.z[tile] + z, sample)
    }

    /** With hollows filled */
    private fun evenGround(tile: Int, x: Float, z: Float): Float {
        val land = ground(tile, x, z)
        return max(land, (land * 2 + ground(tile, x + BED, z) + ground(tile, x - BED, z) + ground(tile, x, z + BED) + ground(tile, x, z - BED)) / 6)
    }

    private val edges = HashMap<Int, Float>()
    private var edgesOf = -1

    /** Height of a way in the middle of an edge, the same from both tiles: through a ridge, not over it */
    private fun edgeHeight(tile: Int, side: Int): Float {
        val there = beside(tile, side)
        if (there in 0 until tile) return edgeHeight(there, (side + 3) % 6)
        if (edgesOf != field.version) edges.clear()
        edgesOf = field.version
        val isRail = isRail(tile, side)
        return edges.getOrPut(tile * 12 + side * 2 + if (isRail) 1 else 0) {
            val x = NEIGHBOR_X[side] / 2
            val z = NEIGHBOR_Z[side] / 2
            var height = evenGround(tile, x, z)
            if (isHilly(tile) || isHilly(there)) {
                // Clearly below a top that is right beside it
                var top = height
                for (i in 0 until 8) top = max(top, ground(tile, x + cos(i * PI.toFloat() / 4) * 0.28f, z + sin(i * PI.toFloat() / 4) * 0.28f))
                height = min(height, top - UNDER_TOP)
            }
            if (isRail) height.coerceIn(RAIL_FOOT, RAIL_CREST) else height.coerceIn(ROAD_FOOT, ROAD_CREST)
        }
    }

    //region Hills

    /** The land of one tile, coarsely, so that many ways through it can be compared */
    private inner class Relief(tile: Int) {
        private val heights = FloatArray(GRID * GRID) { n ->
            val x = (n % GRID) * CELL - 1f
            val z = (n / GRID) * CELL - 1f
            if (x * x + z * z > 1.35f) Float.NaN else ground(tile, x, z)
        }
        val summitX: Float
        val summitZ: Float
        /** Whether it is worth going around */
        val isSteep: Boolean

        init {
            var top = -1f
            var low = Float.MAX_VALUE
            var at = 0
            for (n in heights.indices) {
                val x = (n % GRID) * CELL - 1f
                val z = (n / GRID) * CELL - 1f
                if (x * x + z * z > 0.62f * 0.62f) continue
                if (heights[n] > top) { top = heights[n]; at = n }
                low = min(low, heights[n])
            }
            summitX = (at % GRID) * CELL - 1f
            summitZ = (at / GRID) * CELL - 1f
            isSteep = top - low > 0.10f
        }

        fun height(x: Float, z: Float): Float {
            val u = ((x + 1f) / CELL).coerceIn(0f, GRID - 1.001f)
            val v = ((z + 1f) / CELL).coerceIn(0f, GRID - 1.001f)
            val a = u.toInt() + v.toInt() * GRID
            val s = u - u.toInt()
            val t = v - v.toInt()
            val height = mix(mix(heights[a], heights[a + 1], s), mix(heights[a + GRID], heights[a + GRID + 1], s), t)
            return if (height.isNaN()) 0.5f else height
        }
        fun summitDistance(x: Float, z: Float) = if (isSteep) hypot(x - summitX, z - summitZ) else 9f
    }

    /** Ways through hills: all of a kind meet at one place on the flank, and bend around the summit */
    private fun detours(tile: Int): List<Strand> {
        val relief = Relief(tile)
        val rails = railSides(tile)
        val roads = roadSides(tile)
        val found = ArrayList<Strand>()
        for (isRail in booleanArrayOf(true, false)) {
            val sides = if (isRail) rails else roads
            if (sides.isEmpty()) continue
            val routes = routesOf(sides)
            val lines = if (isRail) passesOf(tile).rails else passesOf(tile).roads.ifEmpty { bestLines(tile, relief, routes, false, found.toList()) }
            val x = lines[0].x
            val z = lines[0].z
            // All of them are equally high where they meet, and a road where it crosses the rails
            var low = LOWEST
            var high = 1f
            for ((from, to) in routes) for (side in intArrayOf(from, to)) if (side >= 0) {
                val end = bridge(tile, side)?.near ?: edgeHeight(tile, side)
                val rise = max(0.1f, hypot(NEIGHBOR_X[side] / 2 - x, NEIGHBOR_Z[side] / 2 - z) - if (field.hasRiverOn(tile, side)) BRIDGE else 0f) * if (isRail) RAIL_SLOPE else ROAD_SLOPE
                low = max(low, end - rise * 0.9f)
                high = min(high, end + rise * 0.9f)
            }
            val height = if (low > high) (low + high) / 2 else relief.height(x, z).coerceIn(low, high)
            val crossed = found.toList()
            for ((n, route) in routes.withIndex()) found.add(Strand(tile, route.first, route.second, isRail, smoothest(tile, relief, route.first, route.second, x, z, lines[n].turn, isRail)).also { strand ->
                val pins = ArrayList<Pair<Int, Float>>()
                if (routes.size > 1) pins.add(HALF_STEPS to height)
                for (other in crossed) nearest(strand, other)?.let { pins.add(it) }
                grade(strand, pins)
            })
            // From one side to the next one it does not go by there, but cuts the corner
            for ((from, to) in pairs(if (isRail) rails else roads)) if (routes.none { it.first == from && it.second == to || it.first == to && it.second == from }) {
                val others = found.toList()
                found.add(Strand(tile, from, to, isRail, arcPoints(tile, from, to)).also { strand -> grade(strand, others.mapNotNull { nearest(strand, it) }.distinctBy { it.first }) })
            }
        }
        if (found.isEmpty()) found.add(besideSummit(tile, relief))
        // Where the only road leads to a railway that is under the ground there, it would end somewhere on the slope: it stops at the edge, and tracks go on
        if (rails.isNotEmpty() && roads.size == 1 && !field.hasRiverOn(tile, roads[0])) found.removeAll { road ->
            if (road.isRail) return@removeAll false
            fun away(rail: Strand, i: Int) = hypot(rail.x(i) - road.x(0), rail.z(i) - road.z(0))
            val tracks = found.filter { it.isRail }
            val nearest = tracks.minByOrNull { rail -> (0 until rail.size).minOf { away(rail, it) } }!!
            nearest.isInTunnel((0 until nearest.size).minByOrNull { away(nearest, it) }!!) && tracks.none { rail -> (0 until rail.size).any { !rail.isInTunnel(it) && away(rail, it) < REACHED } }
        }
        return found
    }

    /** In the direction through the place it has to pass in which it is bent least, now that it is known how it goes over the edges */
    private fun smoothest(tile: Int, relief: Relief, from: Int, to: Int, x: Float, z: Float, turn: Float, isRail: Boolean): FloatArray {
        val leanFrom = leanOf(tile, from, isRail)
        val leanTo = leanOf(tile, to, isRail)
        var best = turn
        var least = Float.MAX_VALUE
        // At a junction all of them part from one place, in the directions found for the land
        if (from >= 0 && (if (isRail) railSides(tile) else roadSides(tile)).size == 2) for (i in -SMOOTH_TURNS..SMOOTH_TURNS) {
            val tried = turn + i * 0.1f
            val points = trace(tile, from, to, x, z, HALF_STEPS / 2, tried, leanFrom, leanTo)
            var bent = 0f
            for (k in STRIDE until points.size step STRIDE) {
                val turned = abs(points[k - STRIDE + 2] * points[k + 3] - points[k - STRIDE + 3] * points[k + 2])
                bent = max(bent, turned / hypot(points[k] - points[k - STRIDE], points[k + 1] - points[k - STRIDE + 1]).coerceAtLeast(0.01f))
            }
            // Hardly better is no reason to leave the line that was found best for the land, and nothing is one to go over the top
            bent += abs(i) * 0.08f
            var highest = 0f
            for (k in points.indices step STRIDE) highest = max(highest, relief.height(points[k], points[k + 1]))
            bent += highest * 8f
            for (k in points.indices step STRIDE) bent += max(0f, SUMMIT + 0.05f - relief.summitDistance(points[k], points[k + 1])) * 40f
            if (bent < least) { least = bent; best = tried }
        }
        return trace(tile, from, to, x, z, HALF_STEPS, best, leanFrom, leanTo)
    }

    private fun routesOf(sides: List<Int>) = if (sides.size == 1) listOf(-1 to sides[0]) else links(sides)

    /** Whether a way that leaves a tile over one side is drawn on the next one too */
    fun goesOn(tile: Int, side: Int): Boolean {
        val there = beside(tile, side)
        if (there < 0 || kind(there) == WayKind.City || !isHilly(there)) return true
        return strands(there).any { it.from == (side + 3) % 6 || it.to == (side + 3) % 6 }
    }

    /** Whether a road just stops at its first or last point: neither where it goes on, nor where other ways begin, nor at a station */
    fun endsAlone(strand: Strand, at: Int): Boolean {
        if (strand.isRail) return false
        val side = if (at == 0) strand.from else strand.to
        if (side >= 0) return !goesOn(strand.tile, side)
        val x = strand.x(at)
        val z = strand.z(at)
        val station = station(strand.tile)
        if (groundOn(strand.tile) != null) return false
        return (station == null || hypot(station.x - x, station.z - z) > AT_STATION) &&
            strands(strand.tile).none { it !== strand && (0 until it.size).any { i -> hypot(it.x(i) - x, it.z(i) - z) < MEETING } }
    }

    /** Whether it is because of enemies that a road stops here */
    fun isWarTorn(tile: Int) = isBroken(tile) || (0 until 6).any { isBroken(beside(tile, it)) }

    /** The point of a way that is nearest to another, and how high that is there, if they touch */
    private fun nearest(strand: Strand, other: Strand): Pair<Int, Float>? {
        var least = 0.09f
        var at = -1
        var height = 0f
        for (i in 1 until strand.size - 1) for (k in 0 until other.size) {
            val away = hypot(strand.x(i) - other.x(k), strand.z(i) - other.z(k))
            if (away < least) { least = away; at = i; height = other.y(k) }
        }
        return if (at < 0) null else at to height
    }

    /** Points from the middle of an edge to a place on the tile, and on to the next edge. There it goes in the direction of the next edge, or by [turn] beside that. From -1: it begins at that place. */
    private fun trace(tile: Int, from: Int, to: Int, x: Float, z: Float, steps: Int, turn: Float = 0f, leanFrom: Float = 0f, leanTo: Float = 0f): FloatArray {
        val endX = NEIGHBOR_X[to] / 2
        val endZ = NEIGHBOR_Z[to] / 2
        val startX = if (from < 0) x else NEIGHBOR_X[from] / 2
        val startZ = if (from < 0) z else NEIGHBOR_Z[from] / 2
        val points = FloatArray((if (from < 0) steps + 1 else 2 * steps + 1) * STRIDE)
        val span = hypot(endX - startX, endZ - startZ).coerceAtLeast(0.01f)
        val aheadX = (endX - startX) / span
        val aheadZ = (endZ - startZ) / span
        val turnX = aheadX * cos(turn) - aheadZ * sin(turn)
        val turnZ = aheadX * sin(turn) + aheadZ * cos(turn)
        if (from >= 0) half(tile, from, x, z, -turnX, -turnZ, steps, leanFrom) { i, px, pz, dx, dz -> put(points, i, px, pz, -dx, -dz) }
        half(tile, to, x, z, turnX, turnZ, steps, leanTo) { i, px, pz, dx, dz -> put(points, points.size / STRIDE - 1 - i, px, pz, dx, dz) }
        return points
    }

    /** From an edge inwards, while the directions are outwards. On a bridge it is straight. */
    private inline fun half(tile: Int, side: Int, x: Float, z: Float, turnX: Float, turnZ: Float, steps: Int, lean: Float, action: (i: Int, x: Float, z: Float, dx: Float, dz: Float) -> Unit) {
        val edgeX = NEIGHBOR_X[side] / 2
        val edgeZ = NEIGHBOR_Z[side] / 2
        val straight = if (field.hasRiverOn(tile, side)) steps / 3 else 0
        val bank = if (straight > 0) 0.56f else 1f
        for (i in 0 until straight) (1 - (1 - bank) * i / straight).let { action(i, edgeX * it, edgeZ * it, edgeX, edgeZ) }
        val ax = edgeX * bank
        val az = edgeZ * bank
        val reach = hypot(ax - x, az - z) * 1.05f
        val outX = (edgeX * cos(lean) - edgeZ * sin(lean)) / HexGrid3D.HALF_ROW * reach
        val outZ = (edgeX * sin(lean) + edgeZ * cos(lean)) / HexGrid3D.HALF_ROW * reach
        for (i in straight..steps) {
            // From the place on the tile outwards
            val t = 1 - (i - straight) / (steps - straight).toFloat()
            val a = 2 * t * t * t - 3 * t * t + 1
            val b = t * t * t - 2 * t * t + t
            val c = 3 * t * t - 2 * t * t * t
            val d = t * t * t - t * t
            val da = 6 * t * t - 6 * t
            val db = 3 * t * t - 4 * t + 1
            val dd = 3 * t * t - 2 * t
            action(i, a * x + b * turnX * reach + c * ax + d * outX, a * z + b * turnZ * reach + c * az + d * outZ,
                da * x + db * turnX * reach - da * ax + dd * outX, da * z + db * turnZ * reach - da * az + dd * outZ)
        }
    }

    private class Line(val x: Float, val z: Float, val turn: Float, val worth: Float)

    /**
     *  How bad a line through a tile would be: how much there is to dig, how near it comes to the top, how sharply it turns, how steep it has to be
     *  @param ends Heights in the middle of the edges
     */
    private fun judge(tile: Int, relief: Relief, from: Int, to: Int, x: Float, z: Float, turn: Float, isRail: Boolean, ends: FloatArray, others: List<Strand>): Float {
        val points = trace(tile, from, to, x, z, 6, turn)
        val size = points.size / STRIDE
        var length = 0f
        var digging = 0f
        var fault = 0f
        for (i in 0 until size) {
            val px = points[i * STRIDE]
            val pz = points[i * STRIDE + 1]
            if (i > 0) {
                length += hypot(px - points[(i - 1) * STRIDE], pz - points[(i - 1) * STRIDE + 1])
                val straightness = points[i * STRIDE + 2] * points[(i - 1) * STRIDE + 2] + points[i * STRIDE + 3] * points[(i - 1) * STRIDE + 3]
                fault += max(0f, (if (isRail) 0.90f else 0.86f) - straightness) * 12f + max(0f, 0.70f - straightness) * 60f
            }
            // What it would be with an even slope
            val line = if (from < 0) ends[to] else mix(ends[from], ends[to], i / (size - 1f))
            val land = relief.height(px, pz)
            val depth = land - line
            // The end of a river may reach into the tile
            if (!(from >= 0 && field.hasRiverOn(tile, from) && i * 2 < size || field.hasRiverOn(tile, to) && i * 2 > size)) fault += max(0f, 0.11f - land) * 12f
            digging += if (depth > 0f) depth * 2 + depth * depth * 6 else -depth
            fault += max(0f, SUMMIT + 0.05f - relief.summitDistance(px, pz)) * 30f
            // Its cuts and banks have to end on this tile, but where it crosses an edge
            for (side in 0 until 6) if (side != from && side != to) {
                val room = HexGrid3D.HALF_ROW - (px * NEIGHBOR_X[side] + pz * NEIGHBOR_Z[side]) / HexGrid3D.SQRT3
                fault += max(0f, (if (field.hasRiverOn(tile, side)) 0.42f else 0.22f) - room) * 10f
            }
            for (other in others) for (k in 0 until other.size step 2) fault += max(0f, 0.24f - hypot(other.x(k) - px, other.z(k) - pz)) * 1.5f
        }
        if (from >= 0) {
            // Bridges are level, the climb is on the rest
            for (side in intArrayOf(from, to)) if (field.hasRiverOn(tile, side)) length -= BRIDGE
            val slope = abs(ends[from] - ends[to]) / max(length, 0.1f)
            fault += max(0f, slope - 0.93f * if (isRail) RAIL_SLOPE else ROAD_SLOPE) * 60f
        } else fault += 0.3f * abs(hypot(x, z) - 0.42f)
        return digging / size * 6 + fault + length * 0.6f
    }

    /** Where on the tile the ways should pass so that the worst of them is as good as possible, and in which direction each of them */
    private fun bestLines(tile: Int, relief: Relief, routes: List<Pair<Int, Int>>, isRail: Boolean, others: List<Strand>): List<Line> {
        val ends = FloatArray(6) { side -> if (routes.any { it.first == side || it.second == side }) (bridge(tile, side)?.near ?: edgeHeight(tile, side)) else 0f }
        val tried = ArrayList<Line>()
        fun tryPlace(x: Float, z: Float) = tried.add(Line(x, z, 0f, routes.maxOf { (from, to) -> judge(tile, relief, from, to, x, z, 0f, isRail, ends, others) }))
        for ((from, to) in routes) if (from >= 0) tryPlace((NEIGHBOR_X[from] + NEIGHBOR_X[to]) / 8, (NEIGHBOR_Z[from] + NEIGHBOR_Z[to]) / 8)
        for (ring in 0..6) for (i in 0 until if (ring == 0) 1 else 14) (ring * 0.115f).let { tryPlace(cos(i * PI.toFloat() / 7) * it, sin(i * PI.toFloat() / 7) * it) }
        tried.sortBy { it.worth }
        // On hard ground a closer look at the most promising: it may lie across the direct way
        var best = routes.map { tried[0] }
        var least = tried[0].worth
        if (least > EASY && routes[0].first >= 0) for (place in tried.subList(0, min(PROMISING, tried.size))) {
            val lines = routes.map { (from, to) -> TURNS.map { Line(place.x, place.z, it, judge(tile, relief, from, to, place.x, place.z, it, isRail, ends, others)) }.minByOrNull { it.worth }!! }
            val worth = lines.maxOf { it.worth }
            if (worth < least) { least = worth; best = lines }
        }
        return best
    }

    /** A way without neighbours: along the contour, where it is low */
    private fun besideSummit(tile: Int, relief: Relief): Strand {
        var x = 0f
        var z = 0f
        var least = Float.MAX_VALUE
        for (i in 0 until 16) {
            val px = relief.summitX * 0.5f + cos(i * PI.toFloat() / 8) * 0.50f
            val pz = relief.summitZ * 0.5f + sin(i * PI.toFloat() / 8) * 0.50f
            val height = relief.height(px, pz) + max(0f, SUMMIT + 0.1f - relief.summitDistance(px, pz)) * 5f + max(0f, hypot(px, pz) - 0.55f) + if (relief.height(px, pz) < 0.08f) 1f else 0f
            if (height < least) { least = height; x = px; z = pz }
        }
        val away = hypot(x - relief.summitX, z - relief.summitZ).coerceAtLeast(0.01f)
        val dx = -(z - relief.summitZ) / away
        val dz = (x - relief.summitX) / away
        val points = FloatArray(9 * STRIDE)
        for (i in 0..8) put(points, i, x + dx * (i / 4f - 1) * 0.34f, z + dz * (i / 4f - 1) * 0.34f, dx, dz)
        return Strand(tile, -1, -1, kind(tile) == WayKind.Rail, points).also { grade(it) }
    }

    /** @param pins Points of it that have to lie at a certain height
     *  Heights of a way in the hills: never steeper than such ways are. What is higher has to go, hollows are filled, and what is much higher gets a tunnel. */
    private fun grade(strand: Strand, pins: List<Pair<Int, Float>> = emptyList()) {
        val tile = strand.tile
        val size = strand.size
        val natural = FloatArray(size) { evenGround(tile, strand.x(it), strand.z(it)) }
        val heights = natural.copyOf()
        val lengths = FloatArray(size)
        for (i in 1 until size) lengths[i] = lengths[i - 1] + hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1))
        var first = 0
        var last = size - 1
        var startHeight = Float.NaN
        var endHeight = Float.NaN
        // In a city the last piece may not reach the edge, but has to go on where the other one ends
        val towards = if (kind(tile) == WayKind.City) (0 until 6).firstOrNull { strand.dx(0) * NEIGHBOR_X[it] + strand.dz(0) * NEIGHBOR_Z[it] > 1.7f } ?: -1 else -1
        for (side in intArrayOf(strand.from, strand.to)) if (side >= 0) {
            val isStart = side == strand.from
            val bridge = bridge(tile, side)
            if (bridge == null) edgeHeight(tile, side).let { if (isStart) startHeight = it else endHeight = it }
            else {
                for (i in 0 until size) {
                    val along = ((NEIGHBOR_X[side] / 2 - strand.x(i)) * NEIGHBOR_X[side] + (NEIGHBOR_Z[side] / 2 - strand.z(i)) * NEIGHBOR_Z[side]) / HexGrid3D.SQRT3
                    if (hypot(NEIGHBOR_X[side] / 2 - strand.x(i), NEIGHBOR_Z[side] / 2 - strand.z(i)) >= BRIDGE) continue
                    heights[i] = bridge.height(-along)
                    strand.points[i * STRIDE + 5] = BRIDGED
                    if (isStart) first = max(first, i + 1) else last = min(last, i - 1)
                }
                if (isStart) startHeight = bridge.near else endHeight = bridge.near
            }
        }
        if (towards >= 0 && strand.to < 0) endHeight = max(edgeHeight(tile, towards), 0f)
        if (first <= last) {
            val fixed = ArrayList<Pair<Int, Float>>()
            if (!startHeight.isNaN()) fixed.add(first to startHeight)
            for (pin in pins.sortedBy { it.first }) if (pin.first > (fixed.lastOrNull()?.first ?: first) + 1 && pin.first < last - 1) fixed.add(pin)
            if (!endHeight.isNaN()) fixed.add(last to endHeight)
            // As gentle as can be: steeper only if two of them lie too far apart
            var steepest = if (strand.isRail) RAIL_SLOPE else ROAD_SLOPE
            fun needed() = fixed.zipWithNext().maxOfOrNull { (a, b) -> abs(a.second - b.second) / max(lengths[b.first] - lengths[a.first], 0.05f) * 1.02f } ?: 0f
            // Better a little step where ways meet than one that is too steep
            if (needed() > steepest * 1.03f) fixed.removeAll(pins)
            steepest = max(steepest, needed())
            for (i in first..last) {
                heights[i] = max(heights[i], LOWEST)
                // Who has to dig anyway does not climb first
                val before = fixed.lastOrNull { it.first <= i } ?: fixed.firstOrNull()
                val after = fixed.firstOrNull { it.first >= i } ?: before
                if (before != null && after != null) {
                    val line = if (after.first == before.first) before.second else mix(before.second, after.second, (lengths[i] - lengths[before.first]) / (lengths[after.first] - lengths[before.first]))
                    if (heights[i] > line + CLIMB) heights[i] = line + CLIMB
                }
                for ((at, height) in fixed) abs(lengths[i] - lengths[at]).let { heights[i] = heights[i].coerceIn(height - steepest * it, height + steepest * it) }
            }
            for (i in first + 1..last) heights[i] = min(heights[i], heights[i - 1] + steepest * (lengths[i] - lengths[i - 1]))
            for (i in last - 1 downTo first) heights[i] = min(heights[i], heights[i + 1] + steepest * (lengths[i + 1] - lengths[i]))
        }
        for (i in 0 until size) strand.points[i * STRIDE + 4] = heights[i]
        if (kind(tile) != WayKind.City) bore(strand, natural, lengths)
    }

    private fun bore(strand: Strand, natural: FloatArray, lengths: FloatArray) {
        val deepest = if (strand.isRail) DEEPEST_CUT else 2 * DEEPEST_CUT
        fun isDeep(i: Int) = !strand.isOnBridge(i) && natural[i] - strand.y(i) > deepest
        val size = strand.size
        // Both tiles agree about their edge
        fun isThrough(side: Int) = side >= 0 && !field.hasRiverOn(strand.tile, side) && kind(beside(strand.tile, side)) != WayKind.City && (isHilly(strand.tile) || isHilly(beside(strand.tile, side))) &&
            evenGround(strand.tile, NEIGHBOR_X[side] / 2, NEIGHBOR_Z[side] / 2) - edgeHeight(strand.tile, side) > if (strand.isRail) DEEP_UNDER_RIDGE else deepest
        val fromStart = isThrough(strand.from)
        val fromEnd = isThrough(strand.to)
        var i = 0
        while (i < size) {
            if (!isDeep(i)) { i++; continue }
            var end = i
            while (end + 1 < size && isDeep(end + 1)) end++
            if (lengths[end] - lengths[i] > 0.34f || i == 0 && fromStart || end == size - 1 && fromEnd) for (k in i..end) strand.points[k * STRIDE + 5] = TUNNELLED
            i = end + 1
        }
        // From a ridge on as far as it is well covered
        for (isStart in booleanArrayOf(true, false)) if (if (isStart) fromStart else fromEnd) {
            val order = if (isStart) 0 until size else size - 1 downTo 0
            for (k in order) if (!strand.isOnBridge(k) && natural[k] - strand.y(k) > 0.19f) strand.points[k * STRIDE + 5] = TUNNELLED else break
        }
        for (k in 0 until size) if (fromStart && lengths[k] < 0.20f || fromEnd && lengths.last() - lengths[k] < 0.20f) strand.points[k * STRIDE + 5] = TUNNELLED
        // Not out into the light for a moment and in again
        fun isDug(k: Int) = strand.points[k * STRIDE + 5] == TUNNELLED
        var last = -1
        for (k in 0 until size) if (isDug(k)) {
            if (last in 0 until k - 1 && lengths[k] - lengths[last] < SHORTEST_GAP && (last + 1 until k).none { strand.isOnBridge(it) || natural[it] - strand.y(it) < if (lengths[k] - lengths[last] < SHORTEST_GAP * 0.7f) COVERED else 0.17f }) for (between in last + 1 until k) strand.points[between * STRIDE + 5] = TUNNELLED
            last = k
        }
        // Up to the edge only if it goes on there
        if (!fromStart && strand.from >= 0) strand.points[5].let { if (it == TUNNELLED) strand.points[5] = 0f }
        if (!fromEnd && strand.to >= 0) strand.points[(size - 1) * STRIDE + 5].let { if (it == TUNNELLED) strand.points[(size - 1) * STRIDE + 5] = 0f }
    }

    //endregion

    /**
     *  Places on it are given by how far outwards from the middle of the edge they are: from -[BRIDGE], on the tile asked for, to [BRIDGE] on the other.
     *  @param near,far Heights of its deck at both ends
     *  @param hump By how much its middle is higher than that
     *  @param waterFrom,waterTo Where the river begins and ends
     *  @param landFrom,landTo Where the banks have come up to the deck
     */
    class Bridge(val near: Float, val far: Float, val hump: Float, val waterFrom: Float, val waterTo: Float, val landFrom: Float, val landTo: Float) {
        fun height(at: Float): Float {
            val t = (at / BRIDGE).coerceIn(-1f, 1f)
            return mix(near, far, (t + 1) / 2) + hump * (1 - t * t)
        }
        fun turned() = Bridge(far, near, hump, -waterTo, -waterFrom, -landTo, -landFrom)
    }

    private class KnownBridge(val version: Int, val isRail: Boolean, val bridge: Bridge)
    private val knownBridges = HashMap<Int, KnownBridge>()

    /** The bridge over one side of a tile, the same from both tiles; null if no water runs there, or if people wade through it. Each end lies on its bank, but where one is much lower it is raised, or the deck would be too steep. */
    fun bridge(tile: Int, side: Int): Bridge? {
        if (!field.hasRiverOn(tile, side) || isFord(tile, side)) return null
        val there = beside(tile, side)
        if (there in 0 until tile) return bridge(there, (side + 3) % 6)?.turned()
        val isRail = isRail(tile, side)
        knownBridges[tile * 6 + side]?.let { if (it.version == field.versionAt(tile) && it.isRail == isRail) return it.bridge }
        return findBridge(tile, side, isRail).also { knownBridges[tile * 6 + side] = KnownBridge(field.versionAt(tile), isRail, it) }
    }

    private fun findBridge(tile: Int, side: Int, isRail: Boolean): Bridge {
        val x = NEIGHBOR_X[side] / 2
        val z = NEIGHBOR_Z[side] / 2
        // Not from a hilltop: the way comes along the foot of the hill, through a cut
        val crest = if (isRail) RAIL_CREST else ROAD_CREST
        val lowest = if (isRail) RAIL_FOOT else ROAD_FOOT
        /** @param along -1 at the near end, 1 at the far one */
        fun bank(along: Float) = ground(tile, x * (1 + along * BRIDGE / HexGrid3D.HALF_ROW), z * (1 + along * BRIDGE / HexGrid3D.HALF_ROW))
        var near = max(bank(-1f), bank(-1.14f) - 0.03f).coerceIn(lowest, crest)
        var far = max(bank(1f), bank(1.14f) - 0.03f).coerceIn(lowest, crest)
        near = max(near, far - STEEPEST * 2 * BRIDGE)
        far = max(far, near - STEEPEST * 2 * BRIDGE)
        // A shallow between them
        val lift = (evenGround(tile, x, z) - (near + far) / 2).coerceIn(0f, 0.06f) + DECK
        // The water, across the whole width of the way, as it does not run at right angles to it
        var from = Float.MAX_VALUE
        var to = -Float.MAX_VALUE
        val lands = FloatArray(PROBES + 1)
        for (i in 0..PROBES) for (aside in PROBE_ASIDE) {
            val along = 2f * i / PROBES - 1
            val reach = 1 + along * BRIDGE / HexGrid3D.HALF_ROW
            val land = ground(tile, x * reach - z / HexGrid3D.HALF_ROW * aside, z * reach + x / HexGrid3D.HALF_ROW * aside)
            lands[i] = if (aside == PROBE_ASIDE[0]) land else min(lands[i], land)
            if (sample.river > WET && land > 0.03f) continue
            from = min(from, along * BRIDGE)
            to = max(to, along * BRIDGE)
        }
        // Where there is none left, at least a ditch
        if (from > to) { from = 0f; to = 0f }
        from = (from - SHORE).coerceIn(-BRIDGE + LANDING, BRIDGE - LANDING - LEAST_SPAN)
        to = (to + SHORE).coerceIn(from + LEAST_SPAN, BRIDGE - LANDING)
        val whole = Bridge(near + lift, far + lift, if (isRail) 0f else HUMP, from, to, -BRIDGE, BRIDGE)
        fun place(i: Int) = (2f * i / PROBES - 1) * BRIDGE
        var first = 0
        while (first < PROBES / 2 && place(first + 1) < from && lands[first + 1] > whole.height(place(first + 1)) - COVERS) first++
        var last = PROBES
        while (last > PROBES / 2 && place(last - 1) > to && lands[last - 1] > whole.height(place(last - 1)) - COVERS) last--
        return Bridge(whole.near, whole.far, whole.hump, from, to, place(first), place(last))
    }

    companion object {
        const val STRIDE = 6
        /** Radius of the place where a road ends */
        const val TURNING = 0.21f
        const val BRIDGED = 1f
        const val TUNNELLED = 2f

        /** How near to the top of a hill nothing comes, but in a tunnel */
        const val SUMMIT = 0.32f
        const val RAIL_SLOPE = 0.16f
        const val ROAD_SLOPE = 0.30f
        /** The highest a way crosses a ridge; how deep under it a railway rather takes a tunnel, and how deep elsewhere */
        private const val RAIL_CREST = 0.20f
        private const val ROAD_CREST = 0.33f
        /** The lowest where it leaves a tile, so that the ends never lie too far apart for its slope */
        /** Above an even slope */
        private const val CLIMB = 0.07f
        private const val UNDER_TOP = 0.16f
        private const val RAIL_FOOT = 0.11f
        private const val ROAD_FOOT = 0.08f
        private const val DEEP_UNDER_RIDGE = 0.20f
        private const val DEEPEST_CUT = 0.32f
        private const val LOWEST = 0.05f
        /** From the middle of a city: farther in, the land is not changed */
        private const val CITY_EDGE = 0.45f
        /** Closer than this, two ways meet */
        private const val MEETING = 0.15f
        private const val AT_STATION = 0.35f
        /** Between two tunnels */
        private const val SHORTEST_GAP = 0.6f
        /** So near to a track a road has arrived at it */
        private const val REACHED = 0.34f
        /** Deep enough for a train not to be seen */
        private const val COVERED = 0.12f
        private const val HALF_STEPS = 12
        /** Below this nothing better is looked for */
        private const val EASY = 1.7f
        private const val PROMISING = 10
        private val TURNS = floatArrayOf(0f, 0.45f, -0.45f, 0.9f, -0.9f, 1.4f, -1.4f)
        private const val CELL = 0.125f
        private const val GRID = 17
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
        /** Of a road, as rain has to run off, and as everybody builds them */
        private const val HUMP = 0.016f
        /** Places looked at along a bridge, and beside its middle */
        private const val PROBES = 24
        private val PROBE_ASIDE = floatArrayOf(-0.09f, 0f, 0.09f)
        /** Up to this share of the distance to its middle a river is drawn as water */
        const val WET = 0.40f
        /** From the water to an abutment, the least room between one and the end of the bridge, and the least between two */
        private const val SHORE = 0.012f
        private const val LANDING = 0.05f
        private const val LEAST_SPAN = 0.13f
        /** With the land so close under the deck nobody can fall off */
        private const val COVERS = 0.022f
        private const val STEEPEST = 0.55f
        private const val RAMP = 0.42f
        /** Where a track ends that leads nowhere, as a share of the way from the middle to the edge */
        const val RAIL_STOP = 0.14f
        /** Where the rails end in a city, from its middle: at the square before it, with the station beside them */
        const val RAIL_END = 0.56f
        /** Where a road ends that leads to a track without a station, from the middle of the tile */
        private const val YARD = 0.30f
        private const val MOST_LEAN = 0.55f
        private const val SMOOTH_TURNS = 7
        /** From the middle of the track to that of the station, and on to that of the road behind it */
        internal const val PLATFORM = 0.15f
        private const val FORECOURT = 0.12f
        private val PLATFORM_POINTS = floatArrayOf(-0.15f, 0f, 0.15f)

        private fun put(points: FloatArray, i: Int, x: Float, z: Float, dx: Float, dz: Float) {
            val length = hypot(dx, dz).coerceAtLeast(0.0001f)
            points[i * STRIDE] = x
            points[i * STRIDE + 1] = z
            points[i * STRIDE + 2] = dx / length
            points[i * STRIDE + 3] = dz / length
        }

        /** A railway without heights. On a bridge it is straight. */
        private fun arcPoints(from: Int, to: Int, isFromBridge: Boolean, isToBridge: Boolean): FloatArray {
            val fromX = NEIGHBOR_X[from] / 2
            val fromZ = NEIGHBOR_Z[from] / 2
            val toX = NEIGHBOR_X[to] / 2
            val toZ = NEIGHBOR_Z[to] / 2
            val cosine = (fromX * toX + fromZ * toZ) / (HexGrid3D.HALF_ROW * HexGrid3D.HALF_ROW)
            // Half of what it turns by; what is left of the way to the middle when the curve begins
            val half = (PI.toFloat() - kotlin.math.acos(cosine.coerceIn(-1f, 1f))) / 2
            val leg = if (isFromBridge || isToBridge) 1 - BRIDGE / HexGrid3D.HALF_ROW else 1f
            val before = if (leg < 1f) STRAIGHT else 0
            val points = FloatArray((STEPS + 1) * STRIDE)
            for (i in 0 until before) (1 - (1 - leg) * i / before).let { put(points, i, fromX * it, fromZ * it, -fromX, -fromZ) }
            for (i in 0 until before) (1 - (1 - leg) * i / before).let { put(points, STEPS - i, toX * it, toZ * it, toX, toZ) }
            val reach = leg * HexGrid3D.HALF_ROW
            for (i in before..STEPS - before) {
                val t = (i - before) / (STEPS - 2f * before)
                if (half < 0.01f) { put(points, i, mix(fromX, toX, t) * leg, mix(fromZ, toZ, t) * leg, toX - fromX, toZ - fromZ); continue }
                val radius = reach / kotlin.math.tan(half)
                val turned = 2 * half * t
                // Along the first direction, and aside of it towards the second
                val along = -reach + radius * sin(turned)
                val aside = radius * (1 - cos(turned))
                val dirX = -fromX / HexGrid3D.HALF_ROW
                val dirZ = -fromZ / HexGrid3D.HALF_ROW
                var sideX = toX / HexGrid3D.HALF_ROW + cosine * dirX
                var sideZ = toZ / HexGrid3D.HALF_ROW + cosine * dirZ
                hypot(sideX, sideZ).let { sideX /= it; sideZ /= it }
                put(points, i, dirX * along + sideX * aside, dirZ * along + sideZ * aside, dirX * cos(turned) + sideX * sin(turned), dirZ * cos(turned) + sideZ * sin(turned))
            }
            return points
        }

        /** A road without heights. @param isLate Straight at first, with a short bend in the middle */
        private fun bendPoints(from: Int, to: Int, isLate: Boolean): FloatArray {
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
            return points
        }

        /** As it lies on a level tile without rivers, beside others where it goes straight on. [sides]: of all ways of its kind there */
        internal fun flat(from: Int, to: Int, isRail: Boolean, sides: List<Int>) =
            if (isRail) Easing.alone(sides).points(0, from, to) else bendPoints(from, to, sides.size > 2)

        /** Everybody can get from each side to every other, also to the next one */
        fun pairs(sides: List<Int>): List<Pair<Int, Int>> = sides.indices.flatMap { i -> (i + 1 until sides.size).map { sides[i] to sides[it] } }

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
