package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.Constants
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round
import kotlin.math.sin

/** Draws [Ways] as textured ribbons, with what belongs to them: bridges, stations, buffer stops and level crossings */
internal class Roads(private val ground: GroundBatch, private val buildings: BuildingBatch, private val grid: HexGrid3D, private val ways: Ways, private val era: Int, private val culture: String) {

    fun add(tile: Int) {
        val strands = ways.strands(tile)
        val isBroken = ways.isBroken(tile)
        for (strand in strands) embank(strand)
        val mouths = ArrayList<FloatArray>()
        for (strand in strands) portals(strand, mouths)
        // Rails over roads
        val station = ways.station(tile)
        val isTorn = ways.isWarTorn(tile)
        for (strand in strands.sortedBy { it.isRail }) {
            val isStartDead = ways.endsAlone(strand, 0)
            val isEndDead = ways.endsAlone(strand, strand.size - 1)
            val isTrack = !strand.isRail && isLeftover(strand)
            // Torn up by a war it is lost in the grass. Else it ends where carts can turn, and from there a track goes on to whoever lives here.
            ribbon(strand, isStartSoft = strand.from < 0 && (!strand.isRail || strand.to < 0) && (isTorn || !isStartDead), isEndSoft = strand.to < 0 && (isTorn || !isEndDead),
                holes = if (isBroken) holesIn(strand) else emptyList(), isStartDead = isTorn && isStartDead, isEndDead = isTorn && isEndDead, isTrack = isTrack)
            if (!isTorn) {
                if (isStartDead) turningPlace(strand, 0, isTrack)
                if (isEndDead) turningPlace(strand, strand.size - 1, isTrack)
            }
        }
        for (strand in strands) if (strand.isRail && strand.from < 0 && strand.to >= 0) buffer(strand)
        for (side in 0 until 6) if (ways.isRail(tile, side) || ways.isRoad(tile, side)) bridge(tile, side)
        val rails = strands.filter { it.isRail }
        for (road in strands) if (!road.isRail) for (rail in rails) cross(road, rail)
        buildings.charring = if (isBroken) 0.7f else 0f
        station?.let { put(tile, "halt", it.x, it.z, it.y, it.turn, SCALE) }
        buildings.charring = 0f
        if (isBroken) for (strand in strands) wreck(strand)
    }

    /** A road that leads no farther than from one tile to the next. Nobody would lay asphalt for that. */
    private fun isLeftover(strand: Ways.Strand): Boolean {
        if (strand.from >= 0 && strand.to >= 0) return false
        val side = max(strand.from, strand.to)
        if (side < 0) return true
        val beside = grid.neighbors[strand.tile * 6 + side]
        return ways.kind(beside) != WayKind.City && ways.roadSides(strand.tile).size == 1 && ways.roadSides(beside).size == 1
    }

    /** @param startAt How far from the middle its streets begin, by direction */
    fun addToCity(tile: Int, startAt: (Float) -> Float) {
        for (side in 0 until 6) {
            if (!ways.isRail(tile, side) && !ways.isRoad(tile, side)) continue
            val strands = ways.intoCity(tile, side, startAt(atan2(NEIGHBOR_Z[side], NEIGHBOR_X[side])))
            for (strand in strands) embank(strand)
            for (strand in strands) ribbon(strand, isStartSoft = false, isEndSoft = false)
            for (strand in strands) if (strand.isRail) buffer(strand)
            bridge(tile, side)
        }
    }

    private fun ribbon(strand: Ways.Strand, isStartSoft: Boolean, isEndSoft: Boolean, holes: List<Int> = emptyList(), isStartDead: Boolean = false, isEndDead: Boolean = false, isTrack: Boolean = false) {
        // Where a column of points lies, and what part of the texture. The rails are drawn closer together than they are painted, as wide apart as the wheels.
        val places = if (strand.isRail) RAIL_PLACES else ROAD_PLACES
        val across = if (strand.isRail) RAIL_ACROSS else ROAD_ACROSS
        val columns = across.size
        if (!ground.hasRoomFor(strand.size * columns)) return
        val (material, paint) = surface(strand.isRail, isTrack, strand.tile)
        val strip = stripOf(material)
        val isDirt = isTrack && era >= 4
        val repeats = GroundBatch.repeatsPerUnit(if (strand.isRail) 0.15f else RoadPaths.HALF_WIDTH * 2)
        var length = 0f
        for (i in 1 until strand.size) length += hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1))
        // A whole number of sleepers, so that they go on evenly on the next tile
        val even = length * repeats
        val stretch = max(1f, round(even * SLEEPERS)) / SLEEPERS / even
        var u = 0f
        var gone = 0f
        var first = 0
        for (i in 0 until strand.size) {
            if (i > 0) gone += hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1))
            if (i > 0) u += hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1)) * repeats * stretch
            // The last of a road is hardly more than a track. By length, as points lie closer together on hills.
            val whole = min(1f, min(if (isStartDead) gone / WORN else 1f, if (isEndDead) (length - gone) / WORN else 1f))
            val width = (0.55f + 0.45f * whole) * if (isDirt) 0.62f else 1f
            val isFaded = isStartSoft && i == 0 || isEndSoft && i == strand.size - 1 || holes.any { abs(it - i) <= 1 }
            for (c in 0 until columns) {
                val side = places[c] * width
                val x = strand.x(i) - strand.dz(i) * side
                val z = strand.z(i) + strand.dx(i) * side
                // The bed is level from one side to the other, its verge runs out into the grass
                val isVerge = c == 0 || c == columns - 1
                val land = ground.height(strand.tile, x, z)
                val lift = if (isVerge) max(0f, strand.y(i) - land - 0.03f) else max(strand.y(i), land) - land
                val id = ground.vertex(strand.tile, x, z, strip, u, across[c], paint, if (isVerge || isFaded) 0f else whole, lift + if (strand.isRail) 0.008f else 0.004f)
                if (i == 0 && c == 0) first = id
            }
        }
        // Bridges have a surface of their own
        for (i in 0 until strand.size - 1) if ((!strand.isOnBridge(i) || !strand.isOnBridge(i + 1)) && !(strand.isInTunnel(i) && strand.isInTunnel(i + 1))) for (c in 0 until columns - 1) {
            val a = first + i * columns + c
            ground.nearTriangle(a, a + 1, a + columns)
            ground.nearTriangle(a + 1, a + columns + 1, a + columns)
        }
        // From high above without verges and with fewer bends
        fun isDrawn(i: Int) = (!strand.isOnBridge(i) || !strand.isOnBridge(i + 1)) && !(strand.isInTunnel(i) && strand.isInTunnel(i + 1))
        var from = 0
        while (from < strand.size - 1) {
            if (!isDrawn(from)) { from++; continue }
            var to = from + 1
            while (to < strand.size - 1 && to - from < 4 && isDrawn(to)) to++
            val a = first + from * columns + 1
            val b = first + to * columns + 1
            ground.farTriangle(a, a + columns - 3, b)
            ground.farTriangle(a + columns - 3, b + columns - 3, b)
            from = to
        }
    }

    /** Earth heaped up on both sides where the bed lies higher than the land */
    private fun embank(strand: Ways.Strand) {
        val half = if (strand.isRail) 0.060f else 0.082f
        val strip = Prefabs.strip("dirt")
        val repeats = GroundBatch.repeatsPerUnit(0.2f)
        for (side in intArrayOf(-1, 1)) {
            val heights = FloatArray(strand.size) { strand.y(it) - ground.height(strand.tile, strand.x(it) - strand.dz(it) * half * side, strand.z(it) + strand.dx(it) * half * side) }
            if (heights.none { it > HEAP } || !ground.hasRoomFor(strand.size * 2)) continue
            var first = 0
            for (i in 0 until strand.size) for (isToe in booleanArrayOf(false, true)) {
                val out = side * if (isToe) half + 0.03f + max(0f, heights[i]) * 1.1f else half
                val x = strand.x(i) - strand.dz(i) * out
                val z = strand.z(i) + strand.dx(i) * out
                val lift = if (isToe) 0f else max(0f, heights[i])
                val id = ground.vertex(strand.tile, x, z, strip, i * 0.09f * repeats, if (isToe) 0.95f else 0.15f, EARTH, if (isToe || heights[i] <= 0f) 0f else 1f, lift)
                if (i == 0 && !isToe) first = id
            }
            for (i in 0 until strand.size - 1) {
                if (max(heights[i], heights[i + 1]) < HEAP || strand.isOnBridge(i) && strand.isOnBridge(i + 1)) continue
                val a = first + i * 2
                ground.nearTriangle(a, a + 1, a + 2)
                ground.nearTriangle(a + 1, a + 3, a + 2)
            }
        }
    }

    /** Where a way goes into the hill */
    private fun portals(strand: Ways.Strand, mouths: ArrayList<FloatArray>) {
        for (i in 1 until strand.size) if (strand.isInTunnel(i) != strand.isInTunnel(i - 1)) {
            // Looking outwards
            val isOut = strand.isInTunnel(i - 1)
            val at = if (isOut) i - 1 else i
            // At a junction several tracks come out of the same one
            if (mouths.any { hypot(it[0] - strand.x(at), it[1] - strand.z(at)) < 0.12f }) continue
            mouths.add(floatArrayOf(strand.x(at), strand.z(at)))
            val turn = atan2(-strand.dz(at), strand.dx(at)) + if (isOut) 0f else PI.toFloat()
            put(strand.tile, "portal", strand.x(at), strand.z(at), strand.y(at), turn, 1f)
        }
    }

    /** Where something has been torn out of a way, as points along it: neither at its ends nor on a bridge */
    private fun holesIn(strand: Ways.Strand): List<Int> {
        val free = (2 until strand.size - 2).filter { i -> (-2..2).none { strand.isOnBridge(i + it) || strand.isInTunnel(i + it) } }
        if (free.isEmpty()) return emptyList()
        val count = if (free.size > 8) 3 else if (free.size > 3) 2 else 1
        return (0 until count).map { free[((it + 0.2f + 0.6f * Noise3D.hash(strand.tile, strand.from * 7 + strand.to, 405 + it)) / count * free.size).toInt().coerceIn(free.indices)] }
    }

    private fun wreck(strand: Ways.Strand) {
        for ((n, i) in holesIn(strand).withIndex()) {
            val turn = atan2(-strand.dz(i), strand.dx(i))
            patch(strand.tile, strand.x(i), strand.z(i), strand.y(i))
            // In turns what is left of it, and what has done it
            if (n % 2 == 0) put(strand.tile, if (strand.isRail) "tornrails" else "tornroad", strand.x(i), strand.z(i), strand.y(i) + 0.006f, turn, SCALE)
            else put(strand.tile, "crater", strand.x(i), strand.z(i), strand.y(i) + 0.004f, turn * 3, SCALE)
        }
    }

    /** A round place with the surface of the road and a line around it, on gravel, and what shows that it is meant to end here */
    private fun turningPlace(strand: Ways.Strand, at: Int, isTrack: Boolean) {
        val tile = strand.tile
        val x = strand.x(at)
        val z = strand.z(at)
        val y = strand.y(at)
        // Where the road comes from
        val back = if (at == 0) atan2(strand.dz(0), strand.dx(0)) else atan2(-strand.dz(at), -strand.dx(at))
        val radius = if (isTrack) Ways.TURNING * 0.6f else Ways.TURNING
        patch(tile, x, z, y, radius / 0.11f, GRAVEL)
        if (!ground.hasRoomFor(ROUND * 3 + 1)) return
        // Before asphalt a yard of trodden earth
        val isPaved = era >= 5 && !isTrack
        val (material, paint) = if (isPaved) surface(false, isTrack, tile) else "dirt" to GRAVEL
        val strip = stripOf(material)
        val repeats = GroundBatch.repeatsPerUnit(RoadPaths.HALF_WIDTH * 2)
        fun corner(angle: Float, reach: Float, across: Float, alpha: Float): Int {
            val dx = cos(angle) * reach
            val dz = sin(angle) * reach
            return ground.vertex(tile, x + dx, z + dz, strip, (dx + 1f) * repeats, if (isPaved) across else 0.5f + dz / 0.6f, paint, alpha, max(0f, y - ground.height(tile, x + dx, z + dz)) + 0.011f)
        }
        // The line at the rim is that beside the road, and open where the road comes in
        val middle = corner(0f, 0f, PLAIN, 1f)
        for (i in 0 until ROUND) {
            val angle = back + (i + 0.5f) * 2 * PI.toFloat() / ROUND
            corner(angle, radius * 0.84f, PLAIN, 1f)
            corner(angle, radius, if (!isPaved || cos(angle - back) > 0.90f) PLAIN else 0.16f, if (isPaved) 1f else 0.7f)
            corner(angle, radius + if (isPaved) 0.03f else 0.07f, if (isPaved) 0f else PLAIN, 0f)
        }
        for (i in 0 until ROUND) {
            val a = middle + 1 + i * 3
            val b = middle + 1 + (i + 1) % ROUND * 3
            ground.nearTriangle(middle, b, a)
            for (ring in 0..1) {
                ground.nearTriangle(a + ring, b + ring, a + ring + 1)
                ground.nearTriangle(b + ring, b + ring + 1, a + ring + 1)
            }
        }
        if (isTrack) return
        // Tracks come from the middle of other tiles, so it stands between two of these directions: of those ahead the one nearer to the viewer, as houses are farther back
        val ahead = back + PI.toFloat()
        val aside = (0 until 6).map { atan2(NEIGHBOR_Z[it], NEIGHBOR_X[it]) + PI.toFloat() / 6 }.filter { cos(it - ahead) > 0.5f }.maxByOrNull { sin(it) } ?: ahead
        val reach = radius + 0.045f
        put(tile, "roadend", x + cos(aside) * reach, z + sin(aside) * reach, max(y, ground.height(tile, x + cos(aside) * reach, z + sin(aside) * reach)), atan2(-cos(aside), -sin(aside)), SCALE)
    }

    private fun stripOf(material: String) = when (material) {
        "rails" -> Materials.of(culture, era, "rail")
        "stoneroad" -> Materials.of(culture, era, "road_paved")
        "road" -> Materials.of(culture, era, "road")
        "asphalt" -> Materials.of(culture, era, "road_asphalt")
        else -> null
    } ?: Prefabs.strip(material)

    /** Material and colour of a way */
    private fun surface(isRail: Boolean, isTrack: Boolean, tile: Int): Pair<String, Paint> {
        val material = if (isRail) "rails" else if (era >= 5 && !isTrack) "asphalt" else if (era in 1..3) "stoneroad" else "road"
        // Beaten sand is darker than what the wind has blown there. In the age of coal roads are of broken stone.
        val paint = if (isTrack && era >= 4) Works.TRACK else if (!isRail && era == 4) BROKEN_STONE else if (!isRail && era == 0 && grid.tileMap.tileList[tile].baseTerrain == Constants.desert) ON_SAND else PAINT
        return material to paint
    }

    /** Churned earth */
    private fun patch(tile: Int, x: Float, z: Float, y: Float, size: Float = 1f, paint: Paint = CHURNED) {
        if (!ground.hasRoomFor(PATCH + 1)) return
        val strip = Prefabs.strip("dirt")
        val repeats = GroundBatch.repeatsPerUnit(0.36f)
        fun corner(dx: Float, dz: Float, alpha: Float) = ground.vertex(tile, x + dx, z + dz, strip, (dx + 1f) * repeats, 0.5f + dz / 0.40f / size, paint, alpha, max(0f, y - ground.height(tile, x + dx, z + dz)) + 0.009f)
        val middle = corner(0f, 0f, 1f)
        for (i in 0 until PATCH) {
            val angle = i * 2 * PI.toFloat() / PATCH
            val reach = size * (0.15f + 0.045f * Noise3D.hash(tile, i, (x * 100).toInt()))
            corner(cos(angle) * reach, sin(angle) * reach, 0f)
        }
        for (i in 0 until PATCH) ground.nearTriangle(middle, middle + 1 + (i + 1) % PATCH, middle + 1 + i)
    }

    private fun put(tile: Int, name: String, x: Float, z: Float, y: Float, turn: Float, scale: Float, scaleX: Float = scale, slope: Float = 0f) {
        val prefab = Prefabs[Works.MODELS.find(name, culture, era) ?: return] ?: return
        buildings.add(prefab, grid.x[tile] + x, y, grid.z[tile] + z, turn, Tints.PLAIN, scaleX, scale, scale, slope = slope)
    }

    /** At the end of a track, looking along it from outside */
    private fun buffer(strand: Ways.Strand) = put(strand.tile, "buffer", strand.x(0), strand.z(0), strand.y(0) + 0.008f, atan2(-strand.dz(0), strand.dx(0)), GAUGE)

    /** Drawn by one of the two tiles, or by the only one that is known */
    private fun bridge(tile: Int, side: Int) {
        val beside = grid.neighbors[tile * 6 + side]
        if (beside < tile && ways.kind(beside) != WayKind.None) return
        val bridge = ways.bridge(tile, side) ?: return
        put(tile, if (ways.isRail(tile, side)) "railbridge" else "bridge", NEIGHBOR_X[side] / 2, NEIGHBOR_Z[side] / 2, (bridge.near + bridge.far) / 2, atan2(-NEIGHBOR_Z[side], NEIGHBOR_X[side]), 1f, Ways.BRIDGE * 2 / 0.7f, (bridge.far - bridge.near) / (2 * Ways.BRIDGE))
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
        /** Length over which a road that just stops wears out */
        private const val WORN = 0.48f
        /** Corners of a turning place, and what part of a road's surface has no lines */
        private const val ROUND = 18
        private const val PLAIN = 0.42f
        /** Of a place where carts turn */
        private val GRAVEL = Paint(0.80f, 0.77f, 0.72f)
        private val ROAD_ACROSS = floatArrayOf(0f, 0.16f, 0.84f, 1f)
        private val ROAD_PLACES = FloatArray(4) { (ROAD_ACROSS[it] * 2 - 1) * RoadPaths.HALF_WIDTH }
        /** Edge of the ballast, ends of the sleepers, rails */
        private val RAIL_ACROSS = floatArrayOf(0f, 0.16f, 0.29f, 0.705f, 0.84f, 1f)
        private val RAIL_PLACES = floatArrayOf(-0.085f, -0.058f, -0.030f, 0.030f, 0.058f, 0.085f)
        private val PAINT = Paint(1f, 1f, 1f)
        private val ON_SAND = Paint(0.74f, 0.66f, 0.58f)
        private val BROKEN_STONE = Paint(0.80f, 0.86f, 0.98f)
        private val EARTH = Paint(0.74f, 0.74f, 0.52f)
        private val CHURNED = Paint(0.56f, 0.47f, 0.38f)
        /** Less than this above the land needs no bank */
        private const val HEAP = 0.015f
        private const val PATCH = 11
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
