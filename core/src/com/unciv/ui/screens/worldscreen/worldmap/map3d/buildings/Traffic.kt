package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.FogTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import kotlin.math.hypot
import kotlin.math.max

/**
 *  Carts on the roads and trains on the railways between cities that lie next to each other on them. They go to and fro along [Ways], where these are drawn and nowhere else:
 *  a train from station to station as far as the rails reach, a cart as far as the road does. Where they are depends only on the map and the time.
 *  Nothing of this means anything in the game: it shows which cities are connected.
 */
internal class Traffic(private val grid: HexGrid3D) {
    /** Whose city it is */
    class Town(val culture: String, val era: Int)

    private var vehicles = ArrayList<Walker>()
    private var engines = ArrayList<Walker>()
    /** Those of before, until all of the new ones are known */
    private var shownVehicles = vehicles
    private var shownEngines = engines
    private val driven = HashSet<Long>()
    private var known = 0

    val engineCount get() = shownEngines.size
    val all: List<Walker> get() = shownVehicles

    /** To be called when anything may have changed */
    fun update(ways: Ways, townAt: (Int) -> Town?) {
        ways.refresh()
        val towns = arrayOfNulls<Town>(grid.size)
        var signature = 1
        for (tile in 0 until grid.size) {
            val kind = ways.kind(tile)
            if (kind == WayKind.None) continue
            if (kind == WayKind.City) towns[tile] = townAt(tile)
            signature = ((signature * 31 + tile) * 31 + kind.ordinal * 2 + (if (ways.isBroken(tile)) 1 else 0)) * 31 + (towns[tile]?.let { it.culture.hashCode() * 8 + it.era } ?: 0)
        }
        if (signature == known) return
        known = signature
        vehicles = ArrayList()
        engines = ArrayList()
        driven.clear()
        this.ways = ways
        this.towns = towns
        waiting = 0
    }

    private var ways: Ways? = null
    private var towns = arrayOfNulls<Town>(0)
    /** The next city whose ways have to be looked at */
    private var waiting = 0
    val isComplete get() = waiting >= towns.size || vehicles.size >= MOST

    /** Finds the routes of some more cities, as many as fit into this time. All at once would take too long on a large map. */
    fun advance(milliseconds: Int) {
        if (shownVehicles === vehicles && isComplete) return
        val ways = ways ?: return
        val end = System.nanoTime() + milliseconds * 1000000L
        while (!isComplete && System.nanoTime() < end) {
            val tile = waiting++
            if (towns[tile] == null) continue
            for (route in routesFrom(tile, ways)) if (vehicles.size < MOST) send(route, ways, towns)
        }
        if (isComplete || shownVehicles.isEmpty()) {
            shownVehicles = vehicles
            shownEngines = engines
        }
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

    private fun model(name: String, home: Town, era: Int) = Prefabs[Works.MODELS.find(name, home.culture, era)!!]!!

    /** An engine and up to three cars, as many as the stretch has room for */
    private fun runTrain(line: FloatArray, home: Town, era: Int, seed: Int) {
        val way = FloatArray(line.size / 5 * 3) { line[it / 3 * 5 + it % 3] + if (it % 3 == 1) 0.012f else 0f }
        val length = lengthOf(way, 0, way.size / 3)
        val cars = ((length - 1.0f) / CAR).toInt().coerceIn(0, 3)
        if (length < 1.2f) return
        val chance = Noise3D.hash(seed, way.size, 401)
        // Between the buffers, with the last car at one end and the engine at the other
        val rear = 0.145f + if (cars > 0) 0.012f + cars * CAR else 0f
        val front = way.copyOf()
        fun add(name: String, lag: Float) = Walker(model(name, home, era), Tints.PLAIN, Roads.GAUGE, front, 0.36f, 8f + 12f * chance, isSmall = false, shuttle = rear, lag = lag + 0.135f).also { vehicles.add(it) }
        val engine = add("engine", 0f)
        if (era < 6) engines.add(engine)
        for (i in 1..cars) add(if (chance < 0.5f) "car" else "truckload", 0.012f + i * CAR)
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
        for (i in 0..minOf(2, (last - first) / 4)) vehicles.add(Walker(
            model("cart", home, era), Tints.PLAIN, SCALE, way, if (era >= 5) 0.20f else 0.09f, (0.10f + 0.12f * chance + i * 0.29f) * whole, hidden = hidden.toFloatArray()
        ))
    }

    private fun lengthOf(way: FloatArray, from: Int, to: Int): Float {
        var length = 0f
        for (i in from + 1 until to) length += hypot(way[i * 3] - way[i * 3 - 3], way[i * 3 + 2] - way[i * 3 - 1])
        return length
    }

    private val inSight = ArrayList<Walker>()
    private var sightOffsets = FloatArray(8)

    /** Enters those in view with [movers], each at the copy of the world that is seen */
    fun show(movers: Movers, time: Float, targetX: Float, fog: FogTexture, isVisible: (x: Float, z: Float) -> Boolean) {
        inSight.clear()
        for (i in shownVehicles.indices) {
            val vehicle = shownVehicles[i]
            vehicle.find(vehicle.distance(time))
            val near = grid.wrapNear(vehicle.foundX, targetX)
            if (!isVisible(near, vehicle.foundZ)) continue
            val tile = grid.tileAt(grid.wrapNear(vehicle.foundX, (grid.minX + grid.maxX) / 2), vehicle.foundZ)
            if (tile < 0 || !fog.isInView(tile)) continue
            vehicle.tile = tile
            inSight.add(vehicle)
            if (inSight.size > sightOffsets.size) sightOffsets = sightOffsets.copyOf(sightOffsets.size * 2)
            sightOffsets[inSight.size - 1] = near - vehicle.foundX
            movers.add(vehicle, near - vehicle.foundX)
        }
    }

    /** Those of the last [show] that burn coal */
    fun eachEngine(time: Float, action: (Walker, Float) -> Unit) {
        for (i in inSight.indices) if (inSight[i] in shownEngines && !inSight[i].isHidden(time)) action(inSight[i], sightOffsets[i])
    }

    companion object {
        /** On the whole map */
        private const val MOST = 90
        /** In tiles */
        private const val LONGEST = 14
        private const val SCALE = 1.35f
        /** From one car to the next */
        private const val CAR = 0.216f
        private const val LANE = 0.030f
    }
}
