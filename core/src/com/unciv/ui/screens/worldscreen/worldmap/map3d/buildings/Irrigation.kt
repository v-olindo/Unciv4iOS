package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.hypot

/**
 *  Where canals lead through level land: from some places inland the shortest way to the next river or coast, straight as long as possible.
 *  Ways that meet go on as one, so that they form trees with their roots in the water. Found once for the whole map; only farms that need water dig their part.
 */
internal class Irrigation(private val grid: HexGrid3D, private val field: TerrainField, private val country: Countryside) {
    enum class Kind { Canal, Feeder, Mouth, Pond }
    /** From ([x0], [z0]) to ([x1], [z1]), relative to the middle of the tile, along the edges of plots or of blocks of them. A mouth goes on into the river or the sea. */
    class Ditch(val x0: Float, val z0: Float, val x1: Float, val z1: Float, val kind: Kind) {
        /** Of the width of the water */
        val half get() = when (kind) { Kind.Feeder -> 0.013f; Kind.Pond -> 0.085f; else -> 0.022f }
        fun moved(x: Float, z: Float) = Ditch(x0 + x, z0 + z, x1 + x, z1 + z, kind)
    }

    /** Side of the tile on which the way to the water goes on; -1 where there is none */
    private val way = IntArray(grid.size) { -1 }
    private val isCanal = BooleanArray(grid.size)

    init {
        val distance = IntArray(grid.size) { -1 }
        var edge = ArrayList<Int>()
        for (tile in 0 until grid.size) if (isLevel(tile)) {
            val sides = (0 until 6).filter { k -> field.hasRiverOn(tile, k) || grid.neighbors[tile * 6 + k].let { it >= 0 && field.isWater(it) } }
            if (sides.isEmpty()) continue
            distance[tile] = 0
            way[tile] = sides[(Noise3D.hash(tile, 0, 281) * sides.size).toInt()]
            edge.add(tile)
        }
        for (step in 1..LONGEST) {
            val next = ArrayList<Int>()
            for (from in edge) for (k in 0 until 6) {
                val tile = grid.neighbors[from * 6 + k]
                if (tile < 0 || distance[tile] >= 0 || !isLevel(tile)) continue
                distance[tile] = step
                next.add(tile)
            }
            for (tile in next) {
                val sides = (0 until 6).filter { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && distance[it] == step - 1 } }
                // Straight on if possible
                way[tile] = sides.maxByOrNull { k -> (if (way[grid.neighbors[tile * 6 + k]] == k) 1f else 0f) + 0.5f * Noise3D.hash(tile, k, 282) }!!
            }
            edge = next
        }
        for (tile in 0 until grid.size) if (distance[tile] >= 2 && Noise3D.hash(tile, 0, 283) < SHARE) {
            var at = tile
            while (!isCanal[at]) {
                isCanal[at] = true
                if (distance[at] > 0) at = grid.neighbors[at * 6 + way[at]]
            }
        }
    }

    private fun isLevel(tile: Int) = !field.isWater(tile) && !field.isHill(tile) && !field.isMountain(tile)

    /** Side of the tile to which its canal leads, or -1 without one */
    fun wayOut(tile: Int) = if (isCanal[tile]) way[tile] else -1

    private class Place(val x: Float, val z: Float)

    /** The corner of plots closest to a place, in world coordinates */
    private fun cornerNear(x: Float, z: Float): Place {
        val block = country.blockAt(x, z)
        val u = block.u(x, z) / block.width
        val v = block.v(x, z) / block.depth
        var best: Place? = null
        var least = Float.MAX_VALUE
        for (column in floor(u).toInt()..floor(u).toInt() + 1) for (row in floor(v).toInt()..floor(v).toInt() + 1) {
            val distance = hypot((column - u) * block.width, (row - v) * block.depth)
            if (distance >= least) continue
            val place = Place(block.worldX(column * block.width, row * block.depth), block.worldZ(column * block.width, row * block.depth))
            if (country.blockAt(place.x, place.z) !== block) continue
            least = distance
            best = place
        }
        return best ?: Place(x, z)
    }

    /** Where the canal of a tile goes over into the next: the same place for both */
    private fun crossing(tile: Int) = cornerNear(grid.x[tile] + NEIGHBOR_X[way[tile]] / 2, grid.z[tile] + NEIGHBOR_Z[way[tile]] / 2)

    /** Along the edges of plots, with right angles; from one block to another along the balk between them */
    private fun lead(from: Place, to: Place, add: (Place, Place) -> Unit) {
        val a = country.blockAt(from.x, from.z)
        val b = country.blockAt(to.x, to.z)
        if (a === b) {
            fun corner(u: Place, v: Place) = Place(a.worldX(a.u(u.x, u.z), a.v(v.x, v.z)), a.worldZ(a.u(u.x, u.z), a.v(v.x, v.z)))
            val first = corner(to, from)
            val turn = if (country.blockAt(first.x, first.z) === a) first else corner(from, to)
            add(from, turn)
            add(turn, to)
            return
        }
        // Straight from both ends to the balk, whichever way is the shortest
        fun side(x: Float, z: Float) = ((x - b.x) * (x - b.x) + (z - b.z) * (z - b.z) - (x - a.x) * (x - a.x) - (z - a.z) * (z - a.z))
        fun ends(at: Place, block: Countryside.Block) = (0 until 4).mapNotNull { way ->
            val x = if (way == 0) block.cos else if (way == 1) -block.cos else if (way == 2) block.sin else -block.sin
            val z = if (way == 0) -block.sin else if (way == 1) block.sin else if (way == 2) block.cos else -block.cos
            val here = side(at.x, at.z)
            val change = side(at.x + x, at.z + z) - here
            val t = if (abs(change) < 0.001f) -1f else -here / change
            if (t in 0f..2f) Place(at.x + x * t, at.z + z * t) else null
        }
        var best: Pair<Place, Place>? = null
        var least = Float.MAX_VALUE
        for (start in ends(from, a)) for (end in ends(to, b)) {
            val length = hypot(start.x - from.x, start.z - from.z) + hypot(end.x - start.x, end.z - start.z) + hypot(to.x - end.x, to.z - end.z)
            // Water does not turn back sharply
            fun turns(a: Place, b: Place, c: Place) = if ((b.x - a.x) * (c.x - b.x) + (b.z - a.z) * (c.z - b.z) < -0.001f) 1.5f else 0f
            val cost = length + turns(from, start, end) + turns(start, end, to)
            if (cost < least) { least = cost; best = start to end }
        }
        val (start, end) = best ?: return add(from, to)
        add(from, start)
        add(start, end)
        add(end, to)
    }

    /** The nearest water along the edges of plots; null if it is too far */
    private fun shore(from: Place): Place? {
        val block = country.blockAt(from.x, from.z)
        for (step in 1..24) for (way in 0 until 4) {
            val u = if (way == 0) step * 0.05f else if (way == 1) step * -0.05f else 0f
            val v = if (way == 2) step * 0.05f else if (way == 3) step * -0.05f else 0f
            val x = from.x + u * block.cos + v * block.sin
            val z = from.z - u * block.sin + v * block.cos
            val tile = country.tileAt(x, z)
            if (tile < 0) continue
            field.sample(tile, grid.wrapNear(x, grid.x[tile]), z, sample, heightOnly = true)
            if (sample.height < 0f || sample.river < 0.40f) return Place(x, z)
        }
        return null
    }
    private val sample = TerrainField.Sample()

    /**
     *  Its canal, what comes from the next tiles, and one short feeder.
     *  @param isDug Whether there are farms on a tile that dig. Where they end, so does the canal, in a pond.
     */
    fun ditches(tile: Int, isDug: (Int) -> Boolean): List<Ditch> {
        if (!isCanal[tile]) return emptyList()
        val found = ArrayList<Ditch>()
        fun add(from: Place, to: Place, kind: Kind) {
            if (hypot(to.x - from.x, to.z - from.z) > 0.02f) found.add(Ditch(from.x - grid.x[tile], from.z - grid.z[tile], to.x - grid.x[tile], to.z - grid.z[tile], kind))
        }
        fun pond(at: Place) = found.add(Ditch(at.x - grid.x[tile] - 0.02f, at.z - grid.z[tile], at.x - grid.x[tile] + 0.02f, at.z - grid.z[tile], Kind.Pond))

        val out = way[tile]
        val next = grid.neighbors[tile * 6 + out]
        val isMouth = field.hasRiverOn(tile, out) || next >= 0 && field.isWater(next)
        val end = if (isMouth) cornerNear(grid.x[tile] + NEIGHBOR_X[out] * 0.24f, grid.z[tile] + NEIGHBOR_Z[out] * 0.24f) else crossing(tile)
        val starts = ArrayList<Place>()
        for (k in 0 until 6) {
            val from = grid.neighbors[tile * 6 + k]
            if (from < 0 || !isCanal[from] || way[from] != (k + 3) % 6 || k == out || !isDug(from)) continue
            // On a map without edges the other tile may be written down far away
            crossing(from).let { starts.add(Place(it.x - grid.x[from] + grid.x[tile] + NEIGHBOR_X[k], it.z)) }
        }
        if (starts.isEmpty()) cornerNear(grid.x[tile] - NEIGHBOR_X[out] * 0.12f, grid.z[tile] - NEIGHBOR_Z[out] * 0.12f).let {
            starts.add(it)
            pond(it)
        }
        for (start in starts) lead(start, end) { a, b -> add(a, b, Kind.Canal) }
        if (isMouth) {
            val shore = shore(end)
            if (shore != null) add(end, shore, Kind.Mouth) else pond(end)
        } else if (!isDug(next)) pond(end)
        if (Noise3D.hash(tile, 0, 284) < 0.6f) {
            // Along one plot to its next corner
            val block = country.blockAt(starts[0].x, starts[0].z)
            val isUp = abs((end.x - starts[0].x) * block.cos - (end.z - starts[0].z) * block.sin) > abs((end.x - starts[0].x) * block.sin + (end.z - starts[0].z) * block.cos)
            val length = (if (isUp) block.depth else block.width) * if (Noise3D.hash(tile, 0, 285) < 0.5f) 1 else -1
            val to = if (isUp) Place(starts[0].x + length * block.sin, starts[0].z + length * block.cos) else Place(starts[0].x + length * block.cos, starts[0].z - length * block.sin)
            if (country.blockAt(to.x, to.z) === block) add(starts[0], to, Kind.Feeder)
        }
        return found
    }

    companion object {
        /** In tiles from the water */
        private const val LONGEST = 6
        /** Of all tiles from which a canal starts */
        private const val SHARE = 0.10f
    }
}
