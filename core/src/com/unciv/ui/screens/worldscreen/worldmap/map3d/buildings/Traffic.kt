package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.FogTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.utils.Log
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min

/**
 *  Carts on the roads and trains on the railways between cities that lie next to each other on them. They go to and fro along [Ways], where these are drawn and nowhere else:
 *  a train from station to station as far as the rails reach, a cart as far as the road does. Where they are depends only on the map and the time.
 *  Nothing of this means anything in the game: it shows which cities are connected.
 */
internal class Traffic(private val grid: HexGrid3D) {
    /** Whose city it is.
     *  @param port Whoever owns it, if it has a harbour that connects it with others, or null
     *  @param roads Whoever owns it, if it is a capital where ships from abroad can land, with a harbour or without
     *  @param flag Of the nation, for its ships */
    class Town(val culture: String, val era: Int, val port: String? = null, val roads: String? = null, val flag: Tints = Tints.PLAIN)

    /** Whom [home] trades with overseas */
    class Trade(val home: String, val partners: List<String>)

    /** What goes to and fro on one stretch: a train, or some carts. Never farther than [reach] from the middle. */
    private class Convoy(val vehicles: List<Walker>, val x: Float, val z: Float, val reach: Float, val hasEngine: Boolean, val rank: Float, val shipLength: Float)

    private var convoys = ArrayList<Convoy>()
    /** Those of before, until all of the new ones are known */
    private var shown = convoys
    private var count = 0
    private val driven = HashSet<Long>()
    private var known = 0

    /** Of the last [show] */
    val inSightCount get() = inSight.size
    val engineCount get() = shown.count { it.hasEngine }
    val all: List<Walker> get() = shown.flatMap { it.vehicles }

    /** Something went wrong with it, so there is none any more. It is only decoration, and nothing the map should fail for. */
    var hasFailed = false
        private set

    private inline fun guarded(action: () -> Unit) {
        if (hasFailed) return
        try {
            action()
        } catch (ex: Exception) {
            hasFailed = true
            Log.error("Carts, trains and ships are left out from now on", ex)
            convoys = ArrayList()
            shown = convoys
            towns = arrayOfNulls(0)
            inSight.clear()
            steaming.clear()
            sailing.clear()
        }
    }

    /** To be called when anything may have changed */
    fun update(ways: Ways, isSea: (Int) -> Boolean = { false }, isBusy: (Int) -> Boolean = { false }, trade: Trade? = null, townAt: (Int) -> Town?) = guarded { lookAt(ways, isSea, isBusy, trade, townAt) }

    private fun lookAt(ways: Ways, isSea: (Int) -> Boolean, isBusy: (Int) -> Boolean, trade: Trade?, townAt: (Int) -> Town?) {
        ways.refresh()
        val towns = arrayOfNulls<Town>(grid.size)
        var signature = if (trade == null) 1 else trade.home.hashCode() * 31 + trade.partners.hashCode()
        for (tile in 0 until grid.size) {
            val kind = ways.kind(tile)
            if (kind == WayKind.None) continue
            if (kind == WayKind.City) towns[tile] = townAt(tile)
            signature = ((signature * 31 + tile) * 31 + kind.ordinal * 2 + (if (ways.isBroken(tile)) 1 else 0)) * 31 + (towns[tile]?.let { ((it.culture.hashCode() * 8 + it.era) * 31 + it.port.hashCode()) * 31 + it.roads.hashCode() } ?: 0)
        }
        val ports = (0 until grid.size).filter { towns[it]?.port != null || towns[it]?.roads != null }
        // What has just been discovered may be a shorter way
        if (ports.size > 1) for (tile in 0 until grid.size) if (isSea(tile)) signature = signature * 31 + tile * 2 + if (isBusy(tile)) 1 else 0
        if (signature == known) return
        known = signature
        convoys = ArrayList()
        count = 0
        driven.clear()
        this.ways = ways
        this.towns = towns
        this.ports = ports
        seaLanes = SeaLanes(grid, isSea, isBusy)
        lanes = ArrayList()
        waiting = 0
        abroad = if (trade == null) emptyList() else trade.partners.map { trade.home to it }
        abroadDone = 0
    }

    private var abroad = emptyList<Pair<String, String>>()
    private var abroadDone = 0

    private var ports = emptyList<Int>()
    private var seaLanes: SeaLanes? = null
    private var lanes = ArrayList<FloatArray>()
    /** Where ships sail, five numbers for each point as in [lay]. Another list whenever that changes. */
    var shownLanes: List<FloatArray> = lanes
        private set

    private var ways: Ways? = null
    private var towns = arrayOfNulls<Town>(0)
    /** The next city whose ways have to be looked at */
    private var waiting = 0
    val isComplete get() = waiting >= towns.size && abroadDone >= abroad.size || count >= MOST_KNOWN

    /** Finds the routes of some more cities, as many as fit into this time. All at once would take too long on a large map. */
    fun advance(milliseconds: Int) = guarded { findRoutes(milliseconds) }

    private fun findRoutes(milliseconds: Int) {
        if (shown === convoys && isComplete) return
        val ways = ways ?: return
        val end = System.nanoTime() + milliseconds * 1000000L
        while (!isComplete && System.nanoTime() < end) {
            // First of all, as these are few and mean the most
            if (abroadDone < abroad.size) {
                abroad[abroadDone++].let { (home, partner) -> sailAbroad(home, partner) }
                continue
            }
            val tile = waiting++
            if (towns[tile] == null) continue
            for (route in routesFrom(tile, ways)) if (count < MOST_KNOWN) send(route, ways, towns)
            sail(tile, towns)
        }
        // Where there are too many, some from everywhere are left out, always the same
        if (isComplete) convoys.sortBy { it.rank }
        if (isComplete || shown.isEmpty()) shown = convoys
        if (isComplete) shownLanes = lanes
    }

    /** The shortest way to each city that is reached before any other, as tiles from one to the other. Only to those counted later, or each would be found twice. */
    private fun routesFrom(start: Int, ways: Ways): List<IntArray> {
        val from = HashMap<Int, Int>()
        from[start] = -1
        var edge = listOf(start)
        val routes = ArrayList<IntArray>()
        for (step in 1..LONGEST) {
            val next = ArrayList<Int>()
            for (tile in edge) for (k in 0 until 6) {
                val beside = grid.neighbors[tile * 6 + k]
                if (beside < 0 || beside in from) continue
                // Nobody gets over what is torn up
                if (!ways.isRail(tile, k) && !ways.isRoad(tile, k) || ways.isBroken(beside)) continue
                val kind = ways.kind(beside)
                from[beside] = tile
                if (kind != WayKind.City) next.add(beside)
                else if (beside > start && step > 1) {
                    val route = ArrayList<Int>()
                    var at = beside
                    while (at >= 0) { route.add(at); at = from.getValue(at) }
                    routes.add(route.toIntArray())
                }
            }
            edge = next
        }
        return routes
    }

    /** Ships to the nearest harbours of the same owner */
    private fun sail(city: Int, towns: Array<Town?>) {
        val owner = towns[city]!!.port ?: return
        val lanes = seaLanes!!
        for (way in lanes.from(city, ports.filter { it != city && towns[it]!!.port == owner })) {
            val other = way.last()
            if (driven.add((min(city, other).toLong() shl 32) or max(city, other).toLong() or Long.MIN_VALUE)) launch(way, listOf(towns[city]!!).let { if (way.size > 11) it + it else it }, max(towns[city]!!.era, towns[other]!!.era))
        }
    }

    /** Where a nation's ships from abroad land: at its capital, or failing that at any of its harbours */
    private fun landings(owner: String) = ports.filter { towns[it]!!.roads == owner }.ifEmpty { ports.filter { towns[it]!!.port == owner } }

    /** Between two nations that trade: one ship of theirs and one of ours */
    private fun sailAbroad(home: String, partner: String) {
        val from = landings(home)
        val to = landings(partner)
        // Of all our harbours only the one with the shortest way
        val way = from.mapNotNull { seaLanes!!.from(it, to, nearest = 1, longest = OVERSEAS).firstOrNull() }.minByOrNull { it.size } ?: return
        launch(way, listOf(towns[way.last()]!!, towns[way[0]]!!), era = null)
    }

    /** @param homes Of each ship, which has the looks and the flag of that nation
     *  @param era Of all ships, or each has that of its nation */
    private fun launch(way: IntArray, homes: List<Town>, era: Int?) {
        val city = way[0]
        val other = way.last()
        val lanes = seaLanes!!
        val line = lanes.line(way)
        this.lanes.add(line)
        val chance = Noise3D.hash(city, other, 411)
        val track = roundTrip(line, SEA_LANE)
        val hidden = floatArrayOf(-1f, HARBOUR, track.half - HARBOUR, track.half + track.turn + HARBOUR, track.whole - track.turn - HARBOUR, track.whole + 1f)
        var length = 0f
        // The slower one sets the pace, or one would sail through the other
        val speed = homes.minOf { SHIP_SPEEDS[min(era ?: it.era, SHIP_SPEEDS.size - 1)] }
        val ships = homes.mapIndexed { i, home ->
            val years = era ?: home.era
            val ship = model("trader", home, years)
            val scale = SHIP_SCALES[min(years, SHIP_SCALES.size - 1)]
            length = max(length, ship.width * scale)
            Walker(ship, home.flag, scale, track.way, speed, (0.08f + 0.40f * chance + i * 0.5f) * track.whole, sway = 0.05f, isSmall = false, hidden = hidden)
        }
        // Those from abroad are never among those left out
        add(ships, line, hasEngine = false, rank = if (era == null) -1f else Noise3D.hash(city, other, 412), shipLength = length)
    }

    private class RoundTrip(val way: FloatArray, val half: Float, val turn: Float, val whole: Float)

    /** There on one side of a line, five numbers for each point, and back on the other */
    private fun roundTrip(line: FloatArray, aside: Float): RoundTrip {
        val count = line.size / 5
        val way = FloatArray(count * 6)
        for (i in 0 until count) for (isBack in booleanArrayOf(false, true)) {
            val side = if (isBack) -aside else aside
            val at = (if (isBack) 2 * count - 1 - i else i) * 3
            way[at] = line[i * 5] - line[i * 5 + 4] * side
            way[at + 1] = line[i * 5 + 1]
            way[at + 2] = line[i * 5 + 2] + line[i * 5 + 3] * side
        }
        val half = lengthOf(way, 0, count)
        return RoundTrip(way, half, 2 * aside, half + 4 * aside + lengthOf(way, count, 2 * count))
    }

    /** Goes by rail as far as there are rails, and by road where there is one: each stretch has its own vehicles */
    private fun send(route: IntArray, ways: Ways, towns: Array<Town?>) {
        val sides = IntArray(route.size - 1) { i -> (0 until 6).first { grid.neighbors[route[i] * 6 + it] == route[i + 1] } }
        val home = towns[route[0]]!!
        val era = max(home.era, towns[route.last()]!!.era)
        var first = 0
        while (first < sides.size) {
            val isRail = ways.isRail(route[first], sides[first])
            var last = first
            while (last + 1 < sides.size && ways.isRail(route[last + 1], sides[last + 1]) == isRail) last++
            // From the tile where it begins to the one where it ends
            if (last > first && driven.add((route[first].toLong() shl 32) or (route[last + 1].toLong() shl 1) or (if (isRail) 1L else 0L)))
                lay(route, sides, first, last + 1, isRail, ways)?.let { if (isRail) runTrain(it, home, era, route[first]) else runCarts(it, home, era, route, first, last + 1, ways) }
            first = last + 1
        }
    }

    /** x, y, z and the direction, five numbers for each point from tile [first] to tile [last] of a route; null if some turn is not possible */
    private fun lay(route: IntArray, sides: IntArray, first: Int, last: Int, isRail: Boolean, ways: Ways): FloatArray? {
        val line = ArrayList<Float>()
        // Copies of the world lie side by side: go on from the last tile
        var centerX = grid.x[route[first]]
        for (i in first..last) {
            val tile = route[i]
            val back = if (i == first) -1 else (sides[i - 1] + 3) % 6
            val out = if (i == last) -1 else sides[i]
            val strand = if (back >= 0 && out >= 0) ways.through(tile, back, out, isRail) ?: return null
            else {
                val side = max(back, out)
                if (ways.kind(tile) == WayKind.City) ways.intoCity(tile, side, 0.45f).firstOrNull { it.isRail == isRail && it.to == side }
                else ways.strands(tile).firstOrNull { it.isRail == isRail && it.from < 0 && it.to == side }
            } ?: return null
            // Those that end on a tile are laid outwards
            val isReversed = out < 0
            for (n in (if (i == first) 0 else 1) until strand.size) {
                val at = if (isReversed) strand.size - 1 - n else n
                val way = if (isReversed) -1f else 1f
                line.add(centerX + strand.x(at)); line.add(strand.y(at)); line.add(grid.z[tile] + strand.z(at)); line.add(strand.dx(at) * way); line.add(strand.dz(at) * way)
            }
            if (out >= 0) centerX += NEIGHBOR_X[out]
        }
        return line.toFloatArray()
    }

    private fun add(vehicles: List<Walker>, line: FloatArray, hasEngine: Boolean, rank: Float, shipLength: Float = 0f) {
        var least = Float.MAX_VALUE; var most = -Float.MAX_VALUE
        var near = Float.MAX_VALUE; var far = -Float.MAX_VALUE
        for (i in 0 until line.size / 5) {
            least = min(least, line[i * 5]); most = max(most, line[i * 5])
            near = min(near, line[i * 5 + 2]); far = max(far, line[i * 5 + 2])
        }
        convoys.add(Convoy(vehicles, (least + most) / 2, (near + far) / 2, hypot(most - least, far - near) / 2, hasEngine, rank, shipLength))
        count += vehicles.size
    }

    private fun model(name: String, home: Town, era: Int) = Prefabs[Works.MODELS.find(name, home.culture, era)!!]!!

    /** An engine and up to three cars, as many as the stretch has room for */
    private fun runTrain(line: FloatArray, home: Town, era: Int, seed: Int) {
        val way = FloatArray(line.size / 5 * 3) { line[it / 3 * 5 + it % 3] + if (it % 3 == 1) Roads.RAIL_LEVEL else 0f }
        val length = lengthOf(way, 0, way.size / 3)
        val cars = ((length - 1.0f) / CAR).toInt().coerceIn(0, 3)
        if (length < 1.2f) return
        val chance = Noise3D.hash(seed, way.size, 401)
        // Between the buffers, with the last car at one end and the engine at the other
        val rear = 0.145f + if (cars > 0) 0.012f + cars * CAR else 0f
        val front = way.copyOf()
        fun vehicle(name: String, lag: Float) = Walker(model(name, home, era), Tints.PLAIN, Roads.GAUGE, front, 0.36f, 8f + 12f * chance, isSmall = false, shuttle = rear, lag = lag + 0.135f)
        val train = List(cars + 1) { i -> if (i == 0) vehicle("engine", 0f) else vehicle(if (chance < 0.5f) "car" else "truckload", 0.012f + i * CAR) }
        add(train, line, hasEngine = era < 6, rank = Noise3D.hash(seed, way.size, 409))
    }

    private fun runCarts(line: FloatArray, home: Town, era: Int, route: IntArray, first: Int, last: Int, ways: Ways) {
        val count = line.size / 5
        // There on one side of the road and back on the other
        val way = FloatArray(count * 6)
        for (i in 0 until count) for (isBack in booleanArrayOf(false, true)) {
            val side = if (isBack) -LANE else LANE
            val at = (if (isBack) 2 * count - 1 - i else i) * 3
            way[at] = line[i * 5] - line[i * 5 + 4] * side
            way[at + 1] = line[i * 5 + 1] + 0.010f
            way[at + 2] = line[i * 5 + 2] + line[i * 5 + 3] * side
        }
        val half = lengthOf(way, 0, count)
        val turn = 2 * LANE
        val whole = half + turn + lengthOf(way, count, 2 * count) + turn
        // Not among the houses
        fun gate(tile: Int) = if (ways.kind(tile) == WayKind.City) 0.27f else 0f
        val from = gate(route[first])
        val to = gate(route[last])
        val hidden = ArrayList<Float>()
        if (from > 0f) { hidden.add(-1f); hidden.add(from) }
        if (to > 0f) { hidden.add(half - to); hidden.add(half + turn + to) }
        if (from > 0f) { hidden.add(whole - turn - from); hidden.add(whole + 1f) }
        val chance = Noise3D.hash(route[first], route[last], 402)
        add(List(min(2, (last - first) / 4) + 1) { i -> Walker(
            model("cart", home, era), Tints.PLAIN, SCALE, way, if (era >= 5) 0.20f else 0.09f, (0.10f + 0.12f * chance + i * 0.29f) * whole, hidden = hidden.toFloatArray()
        ) }, line, hasEngine = false, rank = Noise3D.hash(route[first], route[last], 410))
    }

    private fun lengthOf(way: FloatArray, from: Int, to: Int): Float {
        var length = 0f
        for (i in from + 1 until to) length += hypot(way[i * 3] - way[i * 3 - 3], way[i * 3 + 2] - way[i * 3 - 1])
        return length
    }

    /** Not a function type of Kotlin, which would make an object of each number */
    fun interface SightTest { operator fun invoke(x: Float, z: Float, margin: Float): Boolean }

    private val inSight = ArrayList<Walker>()
    private var sightOffsets = FloatArray(MOST + 8)
    private val steaming = HashSet<Walker>()
    private val sailing = HashMap<Walker, Float>()

    /** Enters those in view with [movers], each at the copy of the world that is seen */
    fun show(movers: Movers, time: Float, targetX: Float, fog: FogTexture, isVisible: SightTest) = guarded { enter(movers, time, targetX, fog, isVisible) }

    private fun enter(movers: Movers, time: Float, targetX: Float, fog: FogTexture, isVisible: SightTest) {
        inSight.clear()
        steaming.clear()
        sailing.clear()
        for (i in shown.indices) {
            val convoy = shown[i]
            // A train comes whole or not at all
            if (inSight.size >= MOST) break
            if (!isVisible(grid.wrapNear(convoy.x, targetX), convoy.z, convoy.reach + 0.3f)) continue
            for (k in convoy.vehicles.indices) {
                val vehicle = convoy.vehicles[k]
                vehicle.find(vehicle.distance(time))
                val near = grid.wrapNear(vehicle.foundX, targetX)
                if (!isVisible(near, vehicle.foundZ, 0.3f)) continue
                val tile = grid.tileAt(grid.wrapNear(vehicle.foundX, (grid.minX + grid.maxX) / 2), vehicle.foundZ)
                if (tile < 0 || !fog.isInView(tile)) continue
                vehicle.tile = tile
                inSight.add(vehicle)
                if (k == 0 && convoy.hasEngine) steaming.add(vehicle)
                if (convoy.shipLength > 0f) sailing[vehicle] = convoy.shipLength
                if (inSight.size > sightOffsets.size) sightOffsets = sightOffsets.copyOf(sightOffsets.size * 2)
                sightOffsets[inSight.size - 1] = near - vehicle.foundX
                movers.add(vehicle, near - vehicle.foundX)
            }
        }
    }

    /** The ships of the last [show] with their lengths */
    fun eachShip(time: Float, action: (Walker, offsetX: Float, length: Float) -> Unit) = guarded {
        for (i in inSight.indices) sailing[inSight[i]]?.let { length -> if (!inSight[i].isHidden(time)) action(inSight[i], sightOffsets[i], length) }
    }

    /** Those of the last [show] that burn coal */
    fun eachEngine(time: Float, action: (Walker, Float) -> Unit) = guarded {
        for (i in inSight.indices) if (inSight[i] in steaming && !inSight[i].isHidden(time)) action(inSight[i], sightOffsets[i])
    }

    companion object {
        /** In view at once */
        const val MOST = 90
        /** On the whole map: a huge one with a hundred cities in the last era has about 400 */
        private const val MOST_KNOWN = 1200
        /** In tiles */
        private const val LONGEST = 14
        private const val SCALE = 1.35f
        /** From one car to the next */
        private const val CAR = 0.216f
        private const val LANE = 0.030f
        private const val SEA_LANE = 0.22f
        /** The longest way to another nation, see [SeaLanes.from] */
        private const val OVERSEAS = 90f
        /** So far from the quay ships are out of sight: those that lie there are part of the city */
        private const val HARBOUR = 0.70f
        /** By era: larger than life, like all that moves, or they would be specks at the usual distance */
        private val SHIP_SCALES = floatArrayOf(2.9f, 2.9f, 3.0f, 2.8f, 2.6f, 2.6f, 2.5f)
        /** By era: oars, one sail, three masts, clippers, steam, diesel */
        private val SHIP_SPEEDS = floatArrayOf(0.055f, 0.055f, 0.055f, 0.065f, 0.085f, 0.080f, 0.090f)
    }
}
