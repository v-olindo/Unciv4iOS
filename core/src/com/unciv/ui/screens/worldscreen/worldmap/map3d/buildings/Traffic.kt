package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.FogTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import kotlin.math.hypot

/**
 *  Carts on the roads and trains on the railways between cities that lie next to each other on them. They go to and fro along ways that depend only on the map,
 *  so a place always looks the same at the same time. Nothing of this means anything in the game: it shows which cities are connected.
 */
internal class Traffic(private val grid: HexGrid3D, private val field: TerrainField) {
    /** What the player knows of a tile. [rail]: also has a railway. [culture] and [era] of whose road it is, for cities. */
    class Stop(val isCity: Boolean, val isRoad: Boolean, val isRail: Boolean, val culture: String, val era: Int)

    private val vehicles = ArrayList<Walker>()
    private val engines = ArrayList<Walker>()
    private var known = 0
    private val sample = TerrainField.Sample()

    val engineCount get() = engines.size
    val all: List<Walker> get() = vehicles

    /** To be called when anything may have changed. [stopAt]: null where there is no road, or nobody has been. */
    fun update(stopAt: (Int) -> Stop?) {
        val stops = arrayOfNulls<Stop>(grid.size)
        var signature = 1
        for (tile in 0 until grid.size) stopAt(tile)?.let {
            stops[tile] = it
            signature = (signature * 31 + tile) * 31 + (if (it.isCity) 1 + it.culture.hashCode() * 8 + it.era * 131 else 0) + (if (it.isRail) 4 else 0) + (if (it.isRoad) 2 else 0)
        }
        if (signature == known) return
        known = signature
        vehicles.clear()
        engines.clear()
        for (tile in stops.indices) if (stops[tile]?.isCity == true) for (route in routesFrom(tile, stops)) {
            if (vehicles.size >= MOST) return
            send(route, stops)
        }
    }

    /** The shortest way to each city that is reached before any other, as tiles from one to the other. Only to those counted later, or each would be found twice. */
    private fun routesFrom(start: Int, stops: Array<Stop?>): List<IntArray> {
        val from = HashMap<Int, Int>()
        from[start] = -1
        var edge = listOf(start)
        val routes = ArrayList<IntArray>()
        for (step in 1..LONGEST) {
            val next = ArrayList<Int>()
            for (tile in edge) for (k in 0 until 6) {
                val beside = grid.neighbors[tile * 6 + k]
                if (beside < 0 || beside in from) continue
                val stop = stops[beside] ?: continue
                from[beside] = tile
                if (!stop.isCity) next.add(beside)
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

    private fun send(route: IntArray, stops: Array<Stop?>) {
        val isRail = route.all { stops[it]!!.isRail || stops[it]!!.isCity } && route.any { stops[it]!!.isRail }
        val xs = ArrayList<Float>()
        val zs = ArrayList<Float>()
        val tiles = ArrayList<Int>()
        // Copies of the world lie side by side: go on from the last tile
        var centerX = grid.x[route[0]]
        val sides = IntArray(route.size) { -1 }
        for (i in 0 until route.size - 1) sides[i] = (0 until 6).first { grid.neighbors[route[i] * 6 + it] == route[i + 1] }
        fun add(tile: Int, x: Float, z: Float) { xs.add(centerX + x); zs.add(grid.z[tile] + z); tiles.add(tile) }
        for (i in route.indices) {
            val tile = route[i]
            val out = sides[i]
            val back = if (i == 0) -1 else (sides[i - 1] + 3) % 6
            if (i == 0) for (step in 1..3) add(tile, NEIGHBOR_X[out] / 2 * step / 3, NEIGHBOR_Z[out] / 2 * step / 3)
            else if (i == route.size - 1) for (step in 2 downTo 1) add(tile, NEIGHBOR_X[back] / 2 * step / 3, NEIGHBOR_Z[back] / 2 * step / 3)
            else {
                // As the road is drawn: in a curve if it only passes through, else by way of the middle
                val roads = (0 until 6).filter { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && stops[it] != null && (!isRail || stops[it]!!.isRail || stops[it]!!.isCity) } }
                if (roads.size == 2) RoadPaths.paths(listOf(back, out), null)[0].let { path -> for (step in 2 until path.size step 2) add(tile, path[step][0], path[step][1]) }
                else {
                    for (step in 2 downTo 0) add(tile, NEIGHBOR_X[back] / 2 * step / 3, NEIGHBOR_Z[back] / 2 * step / 3)
                    for (step in 1..3) add(tile, NEIGHBOR_X[out] / 2 * step / 3, NEIGHBOR_Z[out] / 2 * step / 3)
                }
            }
            if (out >= 0) centerX += NEIGHBOR_X[out]
        }
        // There on one side of the road and back on the other
        val count = xs.size
        val way = FloatArray(count * 6)
        val lane = if (isRail) 0f else 0.030f
        for (i in 0 until count) {
            val a = maxOf(0, i - 1)
            val b = minOf(count - 1, i + 1)
            val dx = xs[b] - xs[a]
            val dz = zs[b] - zs[a]
            val length = hypot(dx, dz).coerceAtLeast(0.0001f)
            for (isBack in booleanArrayOf(false, true)) {
                val side = if (isBack) -lane else lane
                val x = xs[i] - dz / length * side
                val z = zs[i] + dx / length * side
                val at = (if (isBack) 2 * count - 1 - i else i) * 3
                way[at] = x
                way[at + 1] = field.surfaceHeight(tiles[i], grid.wrapNear(x, grid.x[tiles[i]]), z, sample) + 0.014f
                way[at + 2] = z
            }
        }
        val home = stops[route[0]]!!
        val era = maxOf(home.era, stops[route.last()]!!.era)
        val half = lengthOf(way, 0, count)
        // Not among the houses, and no train where there are no rails
        fun gate(stop: Stop) = if (isRail && !stop.isRail) HexGrid3D.HALF_ROW else 0.62f
        val fromGate = gate(home)
        val toGate = gate(stops[route.last()]!!)
        fun drive(name: String, start: Float, scale: Float, speed: Float, isSmall: Boolean): Walker {
            val prefab = Prefabs[Works.MODELS.find(name, home.culture, era)!!]!!
            val turnAround = lengthOf(way, count, count + 1)
            val hidden = floatArrayOf(0f, fromGate, half - toGate, half + turnAround + toGate, 2 * half + turnAround - fromGate, 2 * half + 2 * turnAround + 1f)
            return Walker(prefab, Tints.PLAIN, scale, way, speed, start, isSmall = isSmall, hidden = hidden).also { vehicles.add(it) }
        }
        val chance = Noise3D.hash(route[0], route.last(), 401)
        if (isRail) {
            // At first all are on their way, not all in town
            val start = (0.15f + 0.22f * chance) * 2 * half
            val engine = drive("engine", start, 1.35f, 0.34f, false)
            if (era < 6) engines.add(engine)
            for (i in 1..3) drive(if (chance < 0.5f) "car" else "truckload", start - 0.012f - i * 0.182f, 1.35f, 0.34f, false)
        } else for (i in 0..minOf(2, route.size / 4)) drive("cart", (0.10f + 0.12f * chance + i * 0.29f) * 2 * half, 1.35f, if (era >= 5) 0.20f else 0.09f, true)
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
        for (i in vehicles.indices) {
            val vehicle = vehicles[i]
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
        for (i in inSight.indices) if (inSight[i] in engines && !inSight[i].isHidden(time)) action(inSight[i], sightOffsets[i])
    }

    companion object {
        /** On the whole map */
        private const val MOST = 90
        /** In tiles */
        private const val LONGEST = 14
    }
}
