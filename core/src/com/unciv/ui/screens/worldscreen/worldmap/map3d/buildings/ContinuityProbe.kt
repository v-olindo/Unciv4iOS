package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max

/** Junctions and edges of towns without a map or a screen, for tests */
object ContinuityProbe {
    const val GAUGE = 2 * TrackWork.HALF_GAUGE

    /** [points]: x, z and the direction there */
    class Curve(val from: Int, val to: Int, val points: List<FloatArray>)
    /** [points]: x and z */
    class Line(val points: List<FloatArray>, val isGuard: Boolean)
    class Gate(val x: Float, val z: Float, val dx: Float, val dz: Float, val side: Int, val isMain: Boolean)
    /** [fields]: x and z of four corners each */
    class Land(val wild: List<FloatArray>, val fields: List<FloatArray>, val fromWalls: (Float, Float) -> Float)

    private fun strands(sides: List<Int>, isRail: Boolean) = Ways.pairs(sides).map { (a, b) -> Ways.Strand(0, a, b, isRail, Ways.flat(a, b, isRail, sides)) }

    fun railways(sides: List<Int>) = strands(sides, true).map { strand -> Curve(strand.from, strand.to, List(strand.size) { floatArrayOf(strand.x(it), strand.z(it), strand.dx(it), strand.dz(it)) }) }

    /** A railway over several tiles in a row, as it goes from each to the next over one of its [sides], in the coordinates of the first */
    fun chain(sides: List<Int>): List<Curve> {
        // Tile n lies behind side n - 1
        fun exits(tile: Int) = listOfNotNull(sides.getOrNull(tile - 1)?.let { (it + 3) % 6 }, sides.getOrNull(tile))
        val easing = Easing({ tile, side -> if (side == sides.getOrNull(tile)) tile + 1 else tile - 1 }, ::exits) { _, _ -> false }
        var x = 0f
        var z = 0f
        return (1 until sides.size).map { n ->
            x += NEIGHBOR_X[sides[n - 1]]
            z += NEIGHBOR_Z[sides[n - 1]]
            val (from, to) = exits(n)
            val points = easing.points(n, from, to)
            Curve(from, to, List(points.size / Ways.STRIDE) { i -> floatArrayOf(x + points[i * Ways.STRIDE], z + points[i * Ways.STRIDE + 1], points[i * Ways.STRIDE + 2], points[i * Ways.STRIDE + 3]) })
        }
    }

    fun rails(sides: List<Int>) = TrackWork(strands(sides, true)).rails.map { rail -> Line(List(rail.size) { floatArrayOf(rail.points[it * 4], rail.points[it * 4 + 1]) }, rail.isGuard) }

    fun sleepers(sides: List<Int>) = TrackWork(strands(sides, true)).sleepers.map { Line(listOf(floatArrayOf(it.x + it.dz * it.left, it.z - it.dx * it.left), floatArrayOf(it.x - it.dz * it.right, it.z + it.dx * it.right)), false) }

    /** On stretches where a track has no other beside it */
    fun plainSleepers(sides: List<Int>) = TrackWork(strands(sides, true)).plain.sumOf { (it.size - 1) * TrackWork.PER_SECTION }

    /** x and z of the points around a fork, from its middle, and 1 where an arm begins */
    fun fork(sides: List<Int>) = RoadFork(strands(sides, false), RoadPaths.HALF_WIDTH * 0.68f).run { kerbs.map { floatArrayOf(it.x - x, it.z - z, if (it.isMouth) 1f else 0f) } }

    fun gates(plan: CityPlan) = plan.ring.gates.map { Gate(it.x, it.z, it.dx, it.dz, it.side, it.isMain) }

    /** x and z of a road and its directions, from one side of a tile to the door of something that stands there on a round ground of its own */
    fun roadAround(x: Float, z: Float, radius: Float, door: Float, side: Int): Curve {
        val points = Ground(x, z, radius, x + kotlin.math.cos(door) * radius, z + kotlin.math.sin(door) * radius).road(side)
        return Curve(side, -1, List(points.size / Ways.STRIDE) { floatArrayOf(points[it * Ways.STRIDE], points[it * Ways.STRIDE + 1], points[it * Ways.STRIDE + 2], points[it * Ways.STRIDE + 3]) })
    }

    /** What becomes of railways that come into a town over these sides: lines that run through as x and z of their points, the sides of those that end there, and its stations and platforms as x and z */
    class Arrival(val through: List<Line>, val ends: List<Int>, val stations: List<FloatArray>, val platforms: List<FloatArray>)
    fun arrival(sides: List<Int>, isWalled: Boolean) = TownRails(sides, isWalled).run {
        Arrival(through.map { (a, b) -> TownRails.lineOf(a, b).let { line -> Line(List(line.size / Ways.STRIDE) { floatArrayOf(line[it * Ways.STRIDE], line[it * Ways.STRIDE + 1]) }, false) } }, ends,
            stations.map { floatArrayOf(it.x, it.z, it.turn) }, platforms)
    }

    /** All railways in a town without walls */
    fun townTracks(sides: List<Int>) = arrival(sides, false).run { through + ends.map { side -> Line(listOf(Ways.RAIL_END, 0.866f).map { floatArrayOf(NEIGHBOR_X[side] / 1.732f * it, NEIGHBOR_Z[side] / 1.732f * it) }, false) } }

    /** What may grow and be sown on the tile next to a walled town, on a grid all over it. [side]: which of the town's neighbours it is */
    fun besideTown(plan: CityPlan, side: Int): Land {
        val clearing = Clearing()
        clearing.add(plan.ring, -NEIGHBOR_X[side], -NEIGHBOR_Z[side])
        val wild = ArrayList<FloatArray>()
        for (i in -20..20) for (k in -20..20) if (clearing.isClear(i * 0.05f, k * 0.05f, 0f)) wild.add(floatArrayOf(i * 0.05f, k * 0.05f))
        return Land(wild, sown(clearing), clearing::fromWalls)
    }

    /** Fields on a tile with a junction, and the places its ways pass */
    fun fieldsBeside(sides: List<Int>, isRail: Boolean): Pair<List<FloatArray>, List<FloatArray>> {
        val strands = strands(sides, isRail)
        val clearing = Clearing()
        for (strand in strands) clearing.add(strand, 0f, 0f)
        return sown(clearing) to strands.flatMap { strand -> List(strand.size) { floatArrayOf(strand.x(it), strand.z(it)) } }
    }

    private fun sown(clearing: Clearing): List<FloatArray> {
        val fields = ArrayList<FloatArray>()
        for (shift in 0..3) for (i in -2..2) for (k in -2..2) {
            val x = i * 0.54f + shift * 0.13f
            val z = k * 0.46f + shift * 0.11f
            val plot = Countryside.Plot(0, 0, floatArrayOf(x - 0.25f, x + 0.25f, x + 0.25f, x - 0.25f), floatArrayOf(z - 0.21f, z - 0.21f, z + 0.21f, z + 0.21f))
            clearing.fit(plot, 0f, 0f)?.let { fit -> fields.add(FloatArray(8) { if (it % 2 == 0) fit.x[it / 2] else fit.z[it / 2] }) }
        }
        return fields
    }

    fun isInside(field: FloatArray, x: Float, z: Float): Boolean {
        var out = -9f
        for (i in 0 until 4) {
            val k = (i + 1) % 4
            val dx = field[k * 2] - field[i * 2]
            val dz = field[k * 2 + 1] - field[i * 2 + 1]
            out = max(out, ((x - field[i * 2]) * dz - (z - field[i * 2 + 1]) * dx) / hypot(dx, dz).coerceAtLeast(1e-5f))
        }
        return out < 0f
    }

    fun distance(line: Line, x: Float, z: Float): Float {
        var least = Float.MAX_VALUE
        for ((a, b) in line.points.zipWithNext()) {
            val dx = b[0] - a[0]
            val dz = b[1] - a[1]
            val t = (((x - a[0]) * dx + (z - a[1]) * dz) / max(1e-9f, dx * dx + dz * dz)).coerceIn(0f, 1f)
            least = minOf(least, hypot(x - a[0] - dx * t, z - a[1] - dz * t))
        }
        return least
    }

    /** Whether one goes through the other, and not only touches it with its end */
    fun areCrossing(one: Line, other: Line): Boolean {
        for ((a, b) in one.points.zipWithNext()) for ((c, d) in other.points.zipWithNext()) {
            val cross = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if (abs(cross) < 1e-9f) continue
            val s = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / cross
            val t = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / cross
            if (s !in 0f..1f || t !in 0f..1f) continue
            val x = a[0] + (b[0] - a[0]) * s
            val z = a[1] + (b[1] - a[1]) * s
            fun isEnd(line: Line) = listOf(line.points.first(), line.points.last()).any { hypot(it[0] - x, it[1] - z) < 0.012f }
            if (!isEnd(one) && !isEnd(other)) return true
        }
        return false
    }
}
