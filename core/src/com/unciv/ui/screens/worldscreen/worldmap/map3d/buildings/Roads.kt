package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import kotlin.math.atan2
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.round

/** Draws [Ways] as textured ribbons, with what belongs to them: bridges, stations, buffer stops and level crossings */
internal class Roads(private val ground: GroundBatch, private val buildings: BuildingBatch, private val grid: HexGrid3D, private val ways: Ways, private val era: Int, private val culture: String) {

    fun add(tile: Int) {
        val strands = ways.strands(tile)
        // Rails over roads
        for (strand in strands.sortedBy { it.isRail }) ribbon(strand, isStartSoft = strand.from < 0 && (!strand.isRail || strand.to < 0), isEndSoft = strand.to < 0)
        for (strand in strands) if (strand.isRail && strand.from < 0 && strand.to >= 0) buffer(strand)
        for (side in 0 until 6) if (ways.isRail(tile, side) || ways.isRoad(tile, side)) bridge(tile, side)
        val rails = strands.filter { it.isRail }
        for (road in strands) if (!road.isRail) for (rail in rails) cross(road, rail)
        ways.station(tile)?.let { put(tile, "halt", it.x, it.z, it.y, it.turn, SCALE) }
    }

    /** @param startAt How far from the middle its streets begin, by direction */
    fun addToCity(tile: Int, startAt: (Float) -> Float) {
        for (side in 0 until 6) {
            if (!ways.isRail(tile, side) && !ways.isRoad(tile, side)) continue
            val strands = ways.intoCity(tile, side, startAt(atan2(NEIGHBOR_Z[side], NEIGHBOR_X[side])))
            for (strand in strands) ribbon(strand, isStartSoft = false, isEndSoft = false)
            for (strand in strands) if (strand.isRail) buffer(strand)
            bridge(tile, side)
        }
    }

    private fun ribbon(strand: Ways.Strand, isStartSoft: Boolean, isEndSoft: Boolean) {
        // Where a column of points lies, and what part of the texture. The rails are drawn closer together than they are painted, as wide apart as the wheels.
        val places = if (strand.isRail) RAIL_PLACES else ROAD_PLACES
        val across = if (strand.isRail) RAIL_ACROSS else ROAD_ACROSS
        val columns = across.size
        if (!ground.hasRoomFor(strand.size * columns)) return
        val strip = Prefabs.strip(if (strand.isRail) "rails" else "road")
        val repeats = GroundBatch.repeatsPerUnit(if (strand.isRail) 0.15f else RoadPaths.HALF_WIDTH * 2)
        var length = 0f
        for (i in 1 until strand.size) length += hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1))
        // A whole number of sleepers, so that they go on evenly on the next tile
        val even = length * repeats
        val stretch = max(1f, round(even * SLEEPERS)) / SLEEPERS / even
        var u = 0f
        var first = 0
        for (i in 0 until strand.size) {
            if (i > 0) u += hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1)) * repeats * stretch
            val isFaded = isStartSoft && i == 0 || isEndSoft && i == strand.size - 1
            for (c in 0 until columns) {
                val side = places[c]
                val x = strand.x(i) - strand.dz(i) * side
                val z = strand.z(i) + strand.dx(i) * side
                // The bed is level from one side to the other, its verge runs out into the grass
                val isVerge = c == 0 || c == columns - 1
                val land = ground.height(strand.tile, x, z)
                val lift = if (isVerge) max(0f, strand.y(i) - land) * 0.6f else max(strand.y(i), land) - land
                val id = ground.vertex(strand.tile, x, z, strip, u, across[c], PAINT, if (isVerge || isFaded) 0f else 1f, lift + if (strand.isRail) 0.008f else 0.004f)
                if (i == 0 && c == 0) first = id
            }
        }
        for (i in 0 until strand.size - 1) for (c in 0 until columns - 1) {
            val a = first + i * columns + c
            ground.triangle(a, a + 1, a + columns)
            ground.triangle(a + 1, a + columns + 1, a + columns)
        }
    }

    private fun put(tile: Int, name: String, x: Float, z: Float, y: Float, turn: Float, scale: Float, scaleX: Float = scale) {
        val prefab = Prefabs[Works.MODELS.find(name, culture, era) ?: return] ?: return
        buildings.add(prefab, grid.x[tile] + x, y, grid.z[tile] + z, turn, Tints.PLAIN, scaleX, scale, scale)
    }

    /** At the end of a track, looking along it from outside */
    private fun buffer(strand: Ways.Strand) = put(strand.tile, "buffer", strand.x(0), strand.z(0), strand.y(0) + 0.008f, atan2(-strand.dz(0), strand.dx(0)), GAUGE)

    /** Drawn by one of the two tiles, or by the only one that is known */
    private fun bridge(tile: Int, side: Int) {
        val beside = grid.neighbors[tile * 6 + side]
        if (beside < tile && ways.kind(beside) != WayKind.None) return
        val deck = ways.bridge(tile, side) ?: return
        put(tile, if (ways.isRail(tile, side)) "railbridge" else "bridge", NEIGHBOR_X[side] / 2, NEIGHBOR_Z[side] / 2, deck, atan2(-NEIGHBOR_Z[side], NEIGHBOR_X[side]), 1f, Ways.BRIDGE * 2 / 0.7f)
    }

    /** Boards between the rails where a road leads over them */
    private fun cross(road: Ways.Strand, rail: Ways.Strand) {
        var least = 0.055f
        var at = -1
        for (i in 0 until rail.size) for (k in 0 until road.size) {
            val distance = hypot(rail.x(i) - road.x(k), rail.z(i) - road.z(k))
            if (distance < least) {
                least = distance
                at = i
            }
        }
        // Not where they run along each other
        if (at > 1 && at < rail.size - 2) put(rail.tile, "crossing", rail.x(at), rail.z(at), rail.y(at) + 0.008f, atan2(-rail.dz(at), rail.dx(at)), GAUGE)
    }

    companion object {
        private val ROAD_ACROSS = floatArrayOf(0f, 0.16f, 0.84f, 1f)
        private val ROAD_PLACES = FloatArray(4) { (ROAD_ACROSS[it] * 2 - 1) * RoadPaths.HALF_WIDTH }
        /** Edge of the ballast, ends of the sleepers, rails */
        private val RAIL_ACROSS = floatArrayOf(0f, 0.16f, 0.29f, 0.705f, 0.84f, 1f)
        private val RAIL_PLACES = floatArrayOf(-0.085f, -0.058f, -0.030f, 0.030f, 0.058f, 0.085f)
        private val PAINT = Paint(1f, 1f, 1f)
        /** In one repeat of the atlas */
        private const val SLEEPERS = 64f
        private const val SCALE = 1.35f
        /** Of all that has to fit the rails */
        const val GAUGE = 1.6f
    }
}

/** Where roads run on a tile. Knows nothing of drawing. */
object RoadPaths {
    private const val STEPS = 12
    /** Of the widest road, with its verge */
    const val HALF_WIDTH = 0.115f

    /** Where roads run on a tile, x and z of points along each
     *  @param sides The tile's sides they lead to */
    fun paths(sides: List<Int>, startAt: ((Float) -> Float)?): List<List<FloatArray>> {
        // Passing through, it takes the bend in a curve
        if (startAt == null && sides.size == 2) return listOf(List(STEPS + 1) { floatArrayOf(bend(NEIGHBOR_X, sides, it), bend(NEIGHBOR_Z, sides, it)) })
        return sides.mapNotNull { k ->
            val endX = NEIGHBOR_X[k] / 2
            val endZ = NEIGHBOR_Z[k] / 2
            val start = if (startAt == null) 0f else startAt(atan2(endZ, endX)) / hypot(endX, endZ)
            if (start > 0.97f) null else List(STEPS / 2 + 1) { (start + (1 - start) * it * 2 / STEPS).let { at -> floatArrayOf(endX * at, endZ * at) } }
        }
    }

    private fun bend(neighbor: FloatArray, sides: List<Int>, step: Int): Float {
    val t = step / STEPS.toFloat()
    return neighbor[sides[0]] / 2 * (1 - t) * (1 - t) + neighbor[sides[1]] / 2 * t * t
    }
}
