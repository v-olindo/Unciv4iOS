package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityBuilder
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import java.util.PriorityQueue
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/**
 *  Trodden tracks from the yards of those who work the land: to the road through their tile, or else to a city or road next to them and to some of their neighbours.
 *  In the hills they go around the summit and never climb more than they have to; where there is no such way there is no track.
 *  @param isWorked Whether somebody who has a yard works a tile, as far as the player knows
 */
internal class Tracks(private val grid: HexGrid3D, private val field: TerrainField, private val ways: Ways, private val isWorked: (tile: Int) -> Boolean) {
    /** The walls of the town on a tile, if it has any: a track ends at the path that runs along them */
    var ringOf: (tile: Int) -> TownRing? = { null }

    private val sample = TerrainField.Sample()

    /** All tracks from a place on a tile, as x and z of their points relative to its middle */
    fun from(tile: Int, x: Float, z: Float): List<List<FloatArray>> {
        val rails = railPoints(tile, 0f, 0f)
        if (rails.isNotEmpty() && roadPoints(tile, 0f, 0f).isEmpty()) return listOfNotNull(toRails(tile, x, z, rails))
        val own = roadPoints(tile, 0f, 0f)
        if (own.isNotEmpty()) {
            // Where a road just stops, it is because of this place
            val goal = ways.strands(tile).firstNotNullOfOrNull { deadEnd(it) } ?: own.nearest(x, z)
            return listOfNotNull(route(tile, x, z, goal[0], goal[1]))
        }
        val lanes = (0 until 6).filter { isLane(tile, it) }.mapNotNull { k ->
            val endX = NEIGHBOR_X[k] / 2
            val endZ = NEIGHBOR_Z[k] / 2
            route(tile, x, z, endX, endZ) ?: route(tile, NOMINAL_X, NOMINAL_Z, endX, endZ)
        }
        // Two of them would be a way over the hill
        if (isHilly(tile) && lanes.isNotEmpty()) return lanes
        return listOfNotNull(toRoad(tile, x, z)) + lanes
    }

    /** To a city or a road on the next tile */
    private fun toRoad(tile: Int, x: Float, z: Float): List<FloatArray>? {
        val open = (0 until 6).filter { beside(tile, it) >= 0 && !field.hasRiverOn(tile, it) }
        open.firstOrNull { ways.kind(beside(tile, it)) == WayKind.City }?.let { k ->
            val ring = ringOf(beside(tile, k)) ?: return route(tile, x, z, NEIGHBOR_X[k] * 0.56f, NEIGHBOR_Z[k] * 0.56f)
            // To the gate if it is not far around the corner
            val gate = ring.gates.map { floatArrayOf(NEIGHBOR_X[k] + it.x + it.dx * 0.16f, NEIGHBOR_Z[k] + it.z + it.dz * 0.16f) }.minByOrNull { hypot(it[0] - x, it[1] - z) }
            if (gate != null && hypot(gate[0], gate[1]) < 1.02f) route(tile, x, z, gate[0], gate[1])?.let { return it }
            return ring.before(x - NEIGHBOR_X[k], z - NEIGHBOR_Z[k], CityBuilder.PATH_BEFORE_WALL).let { route(tile, x, z, NEIGHBOR_X[k] + it[0], NEIGHBOR_Z[k] + it[1]) }
        }
        val points = open.flatMap { k -> roadPoints(beside(tile, k), NEIGHBOR_X[k], NEIGHBOR_Z[k]) }
        if (points.isEmpty()) return toRails(tile, x, z, open.flatMap { k -> railPoints(beside(tile, k), NEIGHBOR_X[k], NEIGHBOR_Z[k]) })
        return points.nearest(0f, 0f).let { route(tile, x, z, it[0], it[1]) }
    }

    /** Up to the ballast, where wagons are loaded */
    private fun toRails(tile: Int, x: Float, z: Float, points: List<FloatArray>): List<FloatArray>? {
        val goal = points.nearestOrNull(x, z) ?: return null
        // Behind the platform
        val beside = ALONGSIDE + 0.022f
        val length = hypot(goal[0] - x, goal[1] - z)
        if (length < beside + 0.15f) return null
        return route(tile, x, z, goal[0] - (goal[0] - x) / length * beside, goal[1] - (goal[1] - z) / length * beside)
    }

    /** Where goods are loaded, if the track from a place on a tile ends at a railway: x, z, and from the rails to there as x and z */
    fun loadingPlace(tile: Int, x: Float, z: Float): FloatArray? {
        if (roadPoints(tile, 0f, 0f).isNotEmpty()) return null
        val own = railPoints(tile, 0f, 0f)
        val open = if (own.isNotEmpty()) emptyList() else (0 until 6).filter { beside(tile, it) >= 0 && !field.hasRiverOn(tile, it) }
        // They go there first, see [toRoad]
        if (open.any { ways.kind(beside(tile, it)) == WayKind.City || roadPoints(beside(tile, it), 0f, 0f).isNotEmpty() }) return null
        val points = own + open.flatMap { k -> railPoints(beside(tile, k), NEIGHBOR_X[k], NEIGHBOR_Z[k]) }
        val rail = points.nearestOrNull(x, z) ?: return null
        if (toRails(tile, x, z, points) == null) return null
        val length = hypot(x - rail[0], z - rail[1])
        val dx = (x - rail[0]) / length
        val dz = (z - rail[1]) / length
        return floatArrayOf(rail[0] + dx * ALONGSIDE, rail[1] + dz * ALONGSIDE, dx, dz)
    }

    private fun railPoints(tile: Int, x: Float, z: Float): List<FloatArray> =
        if (ways.kind(tile) != WayKind.Rail) emptyList()
        else ways.strands(tile).filter { it.isRail }.flatMap { track -> (0 until track.size).filter { !track.isInTunnel(it) && !track.isOnBridge(it) }.map { floatArrayOf(x + track.x(it), z + track.z(it)) } }

    /** Whether a way of any kind passes a tile or one next to it, so that whoever works there gets his goods away */
    fun isServed(tile: Int) = ways.kind(tile) != WayKind.None || (0 until 6).any { ways.kind(beside(tile, it)) != WayKind.None && !field.hasRiverOn(tile, it) }

    /** Whoever lives behind others goes over their land: over that of the first of them who has a way himself */
    private fun isNeeded(tile: Int, side: Int): Boolean {
        fun helps(k: Int) = beside(tile, k).let { it >= 0 && !field.hasRiverOn(tile, k) && isWorked(it) && isServed(it) }
        return helps(side) && !isServed(tile) && (0 until side).none(::helps)
    }

    /** Whether there is a track over one side of a tile. The same from both, or it would end at the edge. It depends on these two tiles only, or a change would reach tiles that do not know of it. */
    private fun isLane(tile: Int, side: Int) = mayBeLane(tile, side) && isOpen(tile, side) && isOpen(beside(tile, side), (side + 3) % 6)

    /** As far as can be said without looking for a way */
    private fun mayBeLane(tile: Int, side: Int): Boolean {
        val there = beside(tile, side)
        if (there < 0 || field.hasRiverOn(tile, side) || !isWorked(tile) || !isWorked(there) || hasWay(tile) || hasWay(there)) return false
        return Noise3D.hash(min(tile, there), max(tile, there), 431) < NEIGHBORLY || isNeeded(tile, side) || isNeeded(there, (side + 3) % 6)
    }

    /** Of those that [from] will ask [isOpen] about and that take a while to find out about: to [explore] one at a time, so that no frame has to wait for all of them */
    fun unexplored(tile: Int): List<Int> {
        val tiles = ArrayList<Int>()
        if (!isWorked(tile) || hasWay(tile)) return tiles
        for (side in 0 until 6) if (mayBeLane(tile, side)) {
            if (tiles.isEmpty()) tiles.add(tile)
            tiles.add(beside(tile, side))
        }
        return tiles.filter { known[it]?.version != field.versionAt(it) }
    }

    fun explore(tile: Int) { isOpen(tile, 0) }

    /** To be called when the land may have been dug up in another way since */
    fun forgetHeights() = surveys.clear()

    private class Known(val version: Int, val sides: Int)
    private val known = HashMap<Int, Known>()

    /** Whether the middle of a side can be reached. From a hill only the easiest one counts. */
    private fun isOpen(tile: Int, side: Int): Boolean {
        val version = field.versionAt(tile)
        var last = known[tile]
        if (last == null || last.version != version) {
            val lengths = FloatArray(6) { k -> route(tile, NOMINAL_X, NOMINAL_Z, NEIGHBOR_X[k] / 2, NEIGHBOR_Z[k] / 2)?.let(::lengthOf) ?: Float.MAX_VALUE }
            val best = lengths.indices.minByOrNull { lengths[it] }!!
            last = Known(version, lengths.indices.filter { lengths[it] < Float.MAX_VALUE && (it == best || !isHilly(tile)) }.sumOf { 1 shl it })
            known[tile] = last
        }
        return last.sides and (1 shl side) != 0
    }

    private fun beside(tile: Int, side: Int) = grid.neighbors[tile * 6 + side]
    private fun hasRoad(tile: Int) = ways.kind(tile) == WayKind.Road || ways.kind(tile) == WayKind.City || ways.roadSides(tile).isNotEmpty()
    /** Who has one on his own land needs no lane over that of others */
    private fun hasWay(tile: Int) = ways.kind(tile) == WayKind.Rail || hasRoad(tile)
    private fun isHilly(tile: Int) = tile >= 0 && (field.isHill(tile) || field.isMountain(tile))
    private fun List<FloatArray>.nearestOrNull(x: Float, z: Float) = minByOrNull { hypot(it[0] - x, it[1] - z) }
    private fun List<FloatArray>.nearest(x: Float, z: Float) = minByOrNull { hypot(it[0] - x, it[1] - z) }!!
    private fun lengthOf(points: List<FloatArray>) = points.zipWithNext().sumOf { (a, b) -> hypot(b[0] - a[0], b[1] - a[1]).toDouble() }.toFloat()

    private fun roadPoints(tile: Int, x: Float, z: Float): List<FloatArray> =
        if (ways.kind(tile) == WayKind.City || ways.kind(tile) == WayKind.None) emptyList()
        else ways.strands(tile).filter { !it.isRail }.flatMap { road -> (0 until road.size).filter { !road.isInTunnel(it) && !road.isOnBridge(it) }.map { floatArrayOf(x + road.x(it), z + road.z(it)) } }

    private fun deadEnd(strand: Ways.Strand): FloatArray? = if (ways.endsAlone(strand, 0)) floatArrayOf(strand.x(0), strand.z(0)) else if (ways.endsAlone(strand, strand.size - 1)) floatArrayOf(strand.x(strand.size - 1), strand.z(strand.size - 1)) else null

    /** Null if there is no gentle way */
    private fun route(tile: Int, fromX: Float, fromZ: Float, toX: Float, toZ: Float): List<FloatArray>? {
        val length = hypot(toX - fromX, toZ - fromZ)
        if (length < 0.15f) return null
        bent(tile, fromX, fromZ, toX, toZ, length).let { if (isGentle(tile, it)) return it }
        return Search(tile, fromX, fromZ, toX, toZ).find()?.takeIf { isGentle(tile, it) }
    }

    /** Nobody walks quite straight */
    private fun bent(tile: Int, fromX: Float, fromZ: Float, toX: Float, toZ: Float, length: Float): List<FloatArray> {
        val bend = (Noise3D.hash(tile, (toX * 100).roundToInt(), (toZ * 100).roundToInt()) * 0.32f - 0.16f) * length
        return (0..6).map {
            val t = it / 6f
            val sway = sin(t * PI.toFloat()) * bend
            floatArrayOf(mix(fromX, toX, t) - (toZ - fromZ) / length * sway, mix(fromZ, toZ, t) + (toX - fromX) / length * sway)
        }
    }

    private fun height(tile: Int, x: Float, z: Float): Float {
        val worldX = grid.wrapNear(grid.x[tile] + x, (grid.minX + grid.maxX) / 2)
        val there = grid.tileAt(worldX, grid.z[tile] + z)
        return if (there < 0) Float.NaN else field.surfaceHeight(there, grid.wrapNear(worldX, grid.x[there]), grid.z[tile] + z, sample)
    }

    /** Neither steep anywhere nor higher than where it has to go */
    fun isGentle(tile: Int, points: List<FloatArray>): Boolean {
        val most = max(height(tile, points[0][0], points[0][1]), height(tile, points.last()[0], points.last()[1])) + CLIMB
        for ((a, b) in points.zipWithNext()) {
            val length = hypot(b[0] - a[0], b[1] - a[1])
            val steps = (length / 0.025f).toInt() + 1
            var before = height(tile, a[0], a[1])
            for (i in 1..steps) {
                val here = height(tile, mix(a[0], b[0], i / steps.toFloat()), mix(a[1], b[1], i / steps.toFloat()))
                // Also not a number
                if (!(here > SHORE && here <= most && abs(here - before) <= length / steps * STEEPEST + 0.0006f)) return false
                before = here
            }
        }
        return true
    }

    /** Heights around a tile, at the places of a [Search] and halfway between them. All searches on a tile are about the same places, and finding out how high they are is most of the work. */
    private inner class Survey(private val tile: Int) {
        val version = field.versionAt(tile)
        private val heights = FloatArray(HALVES * HALVES) { Float.POSITIVE_INFINITY }
        /** @param column,row In half cells */
        fun heightAt(column: Int, row: Int): Float {
            val n = column + row * HALVES
            if (heights[n] == Float.POSITIVE_INFINITY) heights[n] = height(tile, (column - SIZE / 2 * 2) * (CELL / 2), (row - SIZE / 2 * 2) * (CELL / 2))
            return heights[n]
        }
    }

    /** The one used longest ago comes first. Not a class of its own with removeEldestEntry: Kotlin gives that methods which RoboVM's map does not have. */
    private val surveys = LinkedHashMap<Int, Survey>(16, 0.75f, true)
    private fun surveyOf(tile: Int): Survey {
        surveys[tile]?.let { if (it.version == field.versionAt(tile)) return it }
        val new = Survey(tile)
        surveys[tile] = new
        if (surveys.size > MOST_SURVEYS) surveys.remove(surveys.keys.first())
        return new
    }

    /** The easiest way over a grid of places */
    private inner class Search(private val tile: Int, private val fromX: Float, private val fromZ: Float, private val toX: Float, private val toZ: Float) {
        private val survey = surveyOf(tile)
        private fun x(n: Int) = (n % SIZE - SIZE / 2) * CELL
        private fun z(n: Int) = (n / SIZE - SIZE / 2) * CELL
        private fun place(x: Float, z: Float) = (x / CELL).roundToInt().coerceIn(-SIZE / 2, SIZE / 2) + SIZE / 2 + ((z / CELL).roundToInt().coerceIn(-SIZE / 2, SIZE / 2) + SIZE / 2) * SIZE
        private fun heightAt(n: Int) = survey.heightAt(n % SIZE * 2, n / SIZE * 2)

        private inner class Step(val place: Int, val cost: Float)

        fun find(): List<FloatArray>? {
            val start = place(fromX, fromZ)
            val goal = place(toX, toZ)
            val most = max(height(tile, fromX, fromZ), height(tile, toX, toZ)) + CLIMB
            val costs = FloatArray(SIZE * SIZE) { Float.MAX_VALUE }
            val before = IntArray(SIZE * SIZE) { -1 }
            val open = PriorityQueue<Step>(64) { a, b -> a.cost.compareTo(b.cost) }
            costs[start] = 0f
            open.add(Step(start, 0f))
            while (open.isNotEmpty()) {
                val step = open.poll()!!
                if (step.place == goal) break
                if (step.cost > costs[step.place]) continue
                val column = step.place % SIZE
                val row = step.place / SIZE
                val here = heightAt(step.place)
                for (move in MOVES) {
                    val c = column + move[0]
                    val r = row + move[1]
                    if (c !in 0 until SIZE || r !in 0 until SIZE) continue
                    val next = c + r * SIZE
                    val height = heightAt(next)
                    // Not a number where the world ends
                    if (!(height > SHORE && height <= most)) continue
                    val length = hypot(move[0].toFloat(), move[1].toFloat()) * CELL
                    val slope = abs(height - here) / length
                    // The middle of a long step may be higher
                    if (slope > STEEPEST * 0.85f || abs(survey.heightAt(c + column, r + row) - (height + here) / 2) > 0.02f) continue
                    val cost = step.cost + length * (1f + 9f * slope * slope)
                    if (cost >= costs[next]) continue
                    costs[next] = cost
                    before[next] = step.place
                    open.add(Step(next, cost))
                }
            }
            if (before[goal] < 0) return null
            val places = ArrayList<FloatArray>()
            places.add(floatArrayOf(toX, toZ))
            var at = before[goal]
            while (at != start && at >= 0) { places.add(floatArrayOf(x(at), z(at))); at = before[at] }
            places.add(floatArrayOf(fromX, fromZ))
            places.reverse()
            return smooth(places)
        }

        /** Without the corners, as far as the land allows it */
        private fun smooth(places: List<FloatArray>): List<FloatArray> {
            val soft = List(places.size) { i -> if (i == 0 || i == places.size - 1) places[i] else FloatArray(2) { (places[i - 1][it] + 2 * places[i][it] + places[i + 1][it]) / 4 } }
            return if (isGentle(tile, soft)) soft else places
        }
    }

    companion object {
        /** From the middle of a railway to that of a loading platform, see tools/ways3d/hills.py */
        private const val ALONGSIDE = 0.100f
        /** Share of neighbours with a track between them */
        private const val NEIGHBORLY = 0.36f
        /** Rise per length */
        const val STEEPEST = 0.45f
        /** Above the higher one of its ends */
        const val CLIMB = 0.05f
        private const val SHORE = 0.03f
        /** About where a yard is, to find out whether there is a way at all */
        private const val NOMINAL_X = 0f
        private const val NOMINAL_Z = 0.12f
        private const val CELL = 0.10f
        /** Reaches onto the next tiles */
        private const val SIZE = 35
        private const val HALVES = 2 * SIZE - 1
        /** A tile, those next to it, and a few of the ones before */
        private const val MOST_SURVEYS = 12
        private val MOVES = (-2..2).flatMap { x -> (-2..2).map { z -> intArrayOf(x, z) } }.filter { (x, z) -> (x != 0 || z != 0) && !(x % 2 == 0 && z % 2 == 0) }
    }
}
