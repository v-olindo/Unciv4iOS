package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.AmountAt
import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityBuilder
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TestAt
import com.unciv.ui.screens.worldscreen.worldmap.map3d.lengthOf
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.random.Random

/**
 *  Where everything in a city goes. Knows nothing of drawing, so it can be tested alone. Coordinates are relative to the tile's middle.
 *
 *  Streets come first: a grid turned to the lie of the land, bent for cities that grew without a plan. Houses line them, back to back,
 *  nearest to the centre first until the people are housed. The outline follows from that, so no two cities have the same, and walls follow it.
 *
 *  @param houses Sizes of the plans to choose from, small and rural ones first
 *  @param bend How far streets stray from straight lines
 *  @param isWalled Walls keep a city together. Without them it frays: lanes run out into the country with a house here and there, each with its garden.
 *  @param roadSides Sides of the tile that roads lead to. They go on as streets, through a gate each if there are walls.
 *  @param railSides Those of them over which a railway comes: it needs more room
 *  @param density How much further out than usual the largest houses stand, in world units
 *  @param character What sets this city apart from others
 *  @param cost How much people would rather not live at a place, in world units further from the centre. [NOWHERE] or more: nobody does.
 *  @param crowding How many more houses there are than usual: small ones stand closer
 *  @param isLand Whether something can stand there
 */
class CityPlan(
    private val random: Random, private val population: Int, private val centre: Size, private val centreZ: Float, houses: List<Size>, private val bend: Float, private val turn: Float,
    private val isWalled: Boolean = true, private val roadSides: List<Int> = emptyList(), private val density: Float = 0f, private val character: CityCharacter? = null, private val cost: AmountAt = AmountAt { _, _ -> 0f },
    private val crowding: Float = 1f, val railSides: List<Int> = emptyList(), private val isLand: TestAt
) {
    class Size(val name: String, val width: Float, val depth: Float)

    /** @param rank 0 in the middle, 1 at the edge of the city */
    class Lot(val x: Float, val z: Float, val turn: Float, val house: Size, val scaleX: Float, val scaleZ: Float, val rank: Float) {
        /** The ground it stands on */
        val box = Box(x, z, turn, house.width * scaleX / 2, house.depth * scaleZ / 2)
    }

    class Box(val x: Float, val z: Float, val turn: Float, val halfWidth: Float, val halfDepth: Float) {
        private val c = cos(turn)
        private val s = sin(turn)
        fun distance(atX: Float, atZ: Float): Float {
            val dx = atX - x
            val dz = atZ - z
            return lengthOf(max(0f, abs(dx * c - dz * s) - halfWidth), max(0f, abs(dx * s + dz * c) - halfDepth))
        }
        /** Whether a circle touches it */
        fun touches(atX: Float, atZ: Float, radius: Float) = distance(atX, atZ) < radius
    }

    private fun Box.corners() = listOf(-1 to -1, 1 to -1, -1 to 1, 1 to 1).map { (a, b) ->
        floatArrayOf(x + a * halfWidth * cos(turn) + b * halfDepth * sin(turn), z - a * halfWidth * sin(turn) + b * halfDepth * cos(turn))
    }

    private val plans = houses
    private val taken = ArrayList<Box>()
    private val phase = character?.phase ?: (random.nextFloat() * 6f)
    /** Cities stretch along a valley, a road or the shore */
    private val stretch = character?.stretch ?: (random.nextFloat() * 0.25f + 0.28f)
    private val stretchAngle = character?.stretchAngle ?: (random.nextFloat() * PI.toFloat())
    private val patchiness = character?.patchiness ?: if (isWalled) 0.07f else 0.12f
    val lots = ArrayList<Lot>()
    /** Ways out into the country, x and z of points along each */
    val lanes = ArrayList<List<FloatArray>>()
    /** Those of the [lanes] that are no roads of the map */
    val paths = ArrayList<List<FloatArray>>()
    /** Behind the houses at the lanes */
    val gardens = ArrayList<Box>()
    /** Distance of the outline from the middle, in equal steps of angle, beginning at +x and turning towards +z */
    val outline = FloatArray(OUTLINE_POINTS)

    /** From the city's own directions (v is towards the viewer) to the map's */
    private fun mapX(u: Float, v: Float) = u * cos(turn) + v * sin(turn) + bendAt(v * 1.9f + phase)
    private fun mapZ(u: Float, v: Float) = -u * sin(turn) + v * cos(turn) + bendAt(u * 2.2f + phase * 2)
    private fun bendAt(at: Float) = bend * (sin(at * 1.7f) + 0.5f * sin(at * 3.9f + 1f))

    /** Keeps an area free of houses: wonders, public buildings */
    fun reserve(x: Float, z: Float, turn: Float, width: Float, depth: Float) {
        taken.add(Box(x, z, turn, width / 2 + 0.012f, depth / 2 + 0.012f))
    }

    private val columns = floatArrayOf(-0.97f, -0.65f, -0.33f, 0f, 0.34f, 0.65f, 0.97f).also { for (i in it.indices) it[i] *= character?.blocks ?: 1f }
    private val rows = floatArrayOf(-0.99f, -0.69f, -0.39f, -0.09f, 0.21f, 0.51f, 0.81f).also { for (i in it.indices) it[i] *= character?.blocks ?: 1f }

    /** Finds room for a public building near the centre and reserves it.
     *  @return null if there is none, else x, z and the direction it faces */
    fun place(width: Float, depth: Float): FloatArray? {
        var best: FloatArray? = null
        var bestScore = Float.MAX_VALUE
        for (i in 0 until columns.size - 1) for (k in 0 until rows.size - 1) {
            val u = (columns[i] + columns[i + 1]) / 2
            val v = (rows[k] + rows[k + 1]) / 2
            val x = mapX(u, v)
            val z = mapZ(u, v)
            val distance = lengthOf(x, z)
            // To the sides of the avenue, where nothing hides it
            val score = distance + abs(abs(u) - 0.35f) * 0.3f - v * 0.35f
            if (score >= bestScore || distance > 0.80f) continue
            val radius = min(width, depth) / 2
            val reach = max(0f, max(width, depth) / 2 - radius)
            val alongX = if (width > depth) cos(turn) else sin(turn)
            val alongZ = if (width > depth) -sin(turn) else cos(turn)
            if ((-1..1).any { step -> !isFree(x + alongX * reach * step, z + alongZ * reach * step, radius, centreMargin = 0.01f) }) continue
            if (!isDry(x, z, turn, width, depth)) continue
            bestScore = score
            best = floatArrayOf(x, z, turn)
        }
        best?.let { reserve(it[0], it[1], turn, width, depth) }
        return best
    }

    /**
     *  Finds room as near as possible to a place and reserves it
     *  @param step How closely it looks
     *  @return null if there is none, else x, z and the direction it faces
     */
    fun placeNear(width: Float, depth: Float, wishX: Float, wishZ: Float, facing: Float = turn, step: Float = 0.075f, isAllowed: TestAt = TestAt { _, _ -> true }): FloatArray? {
        val alongX = cos(facing)
        val alongZ = sin(facing)
        for (i in 0..(0.51f / (step * step)).toInt()) {
            val angle = i * 2.39996f
            val out = step * sqrt(i.toFloat())
            val x = wishX + cos(angle) * out
            val z = wishZ + sin(angle) * out
            val halfWidth = width / 2
            val halfDepth = depth / 2
            var isFree = true
            // By number, as this is asked hundreds of thousands of times
            var corner = 0
            while (isFree && corner < 9) {
                val a = corner / 3 - 1
                val b = corner % 3 - 1
                val px = x + a * halfWidth * alongX + b * halfDepth * alongZ
                val pz = z - a * halfWidth * alongZ + b * halfDepth * alongX
                isFree = isOnTile(px, pz, 0.86f) && cost(px, pz) < NOWHERE && isFree(px, pz, 0.015f)
                corner++
            }
            if (!isFree || !isAllowed(x, z) || !isDry(x, z, facing, width, depth)) continue
            reserve(x, z, facing, width, depth)
            return floatArrayOf(x, z, facing)
        }
        return null
    }

    /**
     *  Where wonders stand, and reserves it. Each has its usual place, unless there is a river or the sea. Then it moves as little as possible,
     *  but not onto the usual place of another one, so that they stay where they are when more are built.
     *  @return x, z and size of each
     */
    fun wonderSites(count: Int): List<FloatArray> {
        val usual = CityBuilder.WONDER_X.indices.map { floatArrayOf(CityBuilder.WONDER_X[it], CityBuilder.WONDER_Z[it], 1f) }
        val isGood = usual.map { isDry(it[0], it[1], 0f, WONDER_WIDTH, WONDER_DEPTH) && isClearOfRails(it[0], it[1], WONDER_WIDTH, WONDER_DEPTH) }
        val sites = usual.take(count).toMutableList()
        for (i in 0 until count) if (isGood[i]) reserve(sites[i][0], sites[i][1], 0f, WONDER_WIDTH, WONDER_DEPTH)
        for (i in 0 until count) {
            if (isGood[i]) continue
            // Else anywhere behind the palace. Where there is little room it may lean over the bank a bit, see [CityBuilder.quay].
            var found: FloatArray? = null
            for (size in floatArrayOf(1f, 0.75f, 0.6f)) for (isAnywhere in booleanArrayOf(false, true)) if (found == null)
                found = placeNear(WONDER_WIDTH * size, WONDER_DEPTH * size, if (isAnywhere) 0f else usual[i][0], if (isAnywhere) -0.55f else usual[i][1], facing = 0f, step = 0.03f) { x, z ->
                    (isAnywhere || lengthOf(x - usual[i][0], z - usual[i][1]) < WONDER_MOVES) &&
                        usual.indices.none { k -> isGood[k] && k >= count && abs(usual[k][0] - x) < WONDER_WIDTH && abs(usual[k][1] - z) < WONDER_DEPTH }
                }
                    // A little smaller is better than in the water
                    ?.let { floatArrayOf(it[0], it[1], if (size < 0.7f) 0.76f else 1f) }
            if (found != null) sites[i] = found else reserve(sites[i][0], sites[i][1], 0f, WONDER_WIDTH, WONDER_DEPTH)
        }
        for ((x, z, _) in sites) reserve(x, z + (WONDER_DEPTH + WONDER_APRON) / 2, 0f, WONDER_WIDTH, WONDER_APRON)
        return sites
    }

    /** Whether no train runs or stops in a place */
    fun isClearOfRails(x: Float, z: Float, width: Float, depth: Float): Boolean {
        fun isIn(px: Float, pz: Float, room: Float) = abs(px - x) < width / 2 + room && abs(pz - z) < depth / 2 + room
        if (rails.stations.any { isIn(it.x, it.z, 0.10f) }) return false
        for (side in rails.ends) for (i in 0..4) (mix(Ways.RAIL_END, HexGrid3D.HALF_ROW, i / 4f) / HexGrid3D.SQRT3).let { if (isIn(NEIGHBOR_X[side] * it, NEIGHBOR_Z[side] * it, 0.07f)) return false }
        for ((a, b) in rails.through) TownRails.lineOf(a, b).let { line -> for (i in line.indices step Ways.STRIDE) if (isIn(line[i], line[i + 1], 0.07f)) return false }
        return true
    }

    /** Whether one gets there from the square without crossing a railway, or the yard of a station. Streets have their own crossings, and beyond the line the country begins. */
    private fun isBeforeRails(x: Float, z: Float): Boolean {
        if (rails.through.isEmpty() && rails.ends.isEmpty()) return true
        val from = squareEdge(atan2(z, x))
        val to = lengthOf(x, z)
        val steps = max(1, ((to - from) / 0.04f).toInt() + 1)
        return (0..steps).all { i -> (mix(from, to, i / steps.toFloat()) / to).let { isClearOfRails(x * it, z * it, 0.05f, 0.05f) } }
    }

    /** As far as it goes before it comes to a railway */
    private fun stoppedAtRails(street: List<FloatArray>): List<FloatArray> {
        if (isWalled || rails.through.isEmpty() && rails.ends.isEmpty()) return street
        val kept = arrayListOf(street[0])
        for ((a, b) in street.zipWithNext()) {
            val steps = (lengthOf(b[0] - a[0], b[1] - a[1]) / 0.02f).toInt() + 1
            for (i in 1..steps) {
                val x = mix(a[0], b[0], i / steps.toFloat())
                val z = mix(a[1], b[1], i / steps.toFloat())
                if (!isClearOfRails(x, z, 0.05f, 0.05f)) return if (i > 1) kept + floatArrayOf(mix(a[0], b[0], (i - 1f) / steps), mix(a[1], b[1], (i - 1f) / steps)) else if (kept.size > 1) kept else kept + b
            }
            kept.add(b)
        }
        return kept
    }

    /** A strip along one of the streets that run away from the viewer, kept free of houses: for a canal
     *  @return points along its middle */
    fun reserveStreet(column: Int, width: Float): List<FloatArray> {
        val points = ArrayList<FloatArray>()
        for (i in 0..12) {
            val v = -0.80f + i * 1.6f / 12
            val x = mapX(columns[column], v)
            val z = mapZ(columns[column], v)
            if (!isOnTile(x, z, 0.84f) || !isLand(x, z) || cost(x, z) >= NOWHERE || taken.any { it.touches(x, z, width / 2) } || centreBox.touches(x, z, width / 2)) {
                if (points.size > 3) break
                points.clear()
            } else points.add(floatArrayOf(x, z))
        }
        if (points.size < 4) return emptyList()
        for (i in 0 until points.size - 1) {
            val (ax, az) = points[i]
            val (bx, bz) = points[i + 1]
            taken.add(Box((ax + bx) / 2, (az + bz) / 2, atan2(bx - ax, bz - az), width / 2, lengthOf(bx - ax, bz - az) / 2 + 0.01f))
        }
        return points
    }

    private val centreBox = Box(0f, centreZ, turn, centre.width / 2, centre.depth / 2)
    /** Where the avenue begins, along the city's own direction */
    val frontOfSquare = centreZ + centre.depth / 2 - 0.05f
    /** Roads through the city, from the square in the middle to the edge of the tile */
    internal val rails = TownRails(railSides, isWalled)
    private val roads = if (isWalled) emptyList() else RoadPaths.paths(roadSides.filter { rails.throughOf(it) == null }, ::squareEdge) +
        rails.through.map { (a, b) -> TownRails.lineOf(a, b).let { line -> List(line.size / Ways.STRIDE) { floatArrayOf(line[it * Ways.STRIDE], line[it * Ways.STRIDE + 1]) } } } + rails.crossings.map { toStation(it) }

    /** A street from the square to where a line runs past it */
    private fun toStation(crossing: FloatArray): List<FloatArray> {
        val length = lengthOf(crossing[0], crossing[1])
        val near = min(squareEdge(atan2(crossing[1], crossing[0])) / length, 0.8f)
        return List(4) { mix(near, 0.96f, it / 3f).let { at -> floatArrayOf(crossing[0] * at, crossing[1] * at) } }
    }
    /** The same within walls, by side. The one from the front is the avenue. */
    private val streetSides = if (isWalled) roadSides.filter { it != FRONT || it in railSides } else emptyList()
    private val streets = streetSides.map { RoadPaths.paths(listOf(it), ::squareEdge) }
    /** Direction in which the avenue leaves the town, 0 towards the viewer: to the road if one comes in from there, and clear of a railway */
    private val way = if (FRONT in railSides) (if (turn < 0f) -1 else 1) * max(abs(turn), BESIDE_RAILWAY) else if (FRONT in roadSides) 0f else turn
    val isAvenueBent get() = way != turn

    /** From the square to the edge of the tile, x and z of each point */
    val avenue: List<FloatArray> = stoppedAtRails(if (!isAvenueBent) List(9) { mix(frontOfSquare, 0.98f, it / 8f).let { v -> floatArrayOf(v * sin(turn), v * cos(turn)) } } else {
        val x = frontOfSquare * sin(turn)
        val z = frontOfSquare * cos(turn)
        val straight = frontOfSquare + 0.27f
        List(7) { (it / 6f).let { t -> floatArrayOf((1 - t) * (1 - t) * x + 2 * t * (1 - t) * (x + 0.09f * sin(turn)) + t * t * straight * sin(way), (1 - t) * (1 - t) * z + 2 * t * (1 - t) * (z + 0.09f) + t * t * straight * cos(way)) } } +
            List(4) { mix(straight, 0.98f, (it + 1) / 4f).let { at -> floatArrayOf(at * sin(way), at * cos(way)) } }
    })
    /** From the middle: the edge of the tile, unless a railway comes before it */
    val avenueEnd = avenue.last().let { lengthOf(it[0], it[1]) }

    /** @param startShare,endShare How firm it is at both ends: 0 where it is lost in the grass. [isLane]: out into the country, where nobody lays stones */
    class Street(val points: List<FloatArray>, val halfWidth: Float, val startShare: Float, val endShare: Float, val isLane: Boolean = false)

    /** All streets within the town, for those who pave them and those who lay every stone. To be asked when the town is laid out. */
    val streetLines: List<Street> by lazy {
        val found = ArrayList<Street>()
        // Without a road that goes on from there it is lost in the grass before the houses end, or right behind the gate
        val gate = if (isWalled) ring.gates.first { it.isMain } else null
        val to = if (gate != null) lengthOf(gate.x, gate.z) + (if (gate.side >= 0) 0.02f else 0.16f) else min(reach(PI.toFloat() / 2 - turn) + 0.12f, avenueEnd)
        found.add(Street(avenue.filterIndexed { i, it -> i == 0 || lengthOf(it[0], it[1]) < to }.let { it + listOf(it.last().let { last -> (to / lengthOf(last[0], last[1]).coerceAtLeast(0.01f)).let { far -> floatArrayOf(last[0] * far, last[1] * far) } }) },
            STREET_HALF, 1f, if (gate != null && gate.side >= 0) 1f else 0f))
        // From the other gates to the square
        if (isWalled) for (other in ring.gates) if (!other.isMain && other.side !in railSides) {
            val length = lengthOf(other.x, other.z)
            val near = squareEdge(atan2(other.z, other.x)) / length
            val isRoad = other.side >= 0
            val far = 1f + (if (isRoad) 0.02f else 0.14f) / length
            if (near < 0.95f) found.add(Street((0..5).map { mix(near, far, it / 5f).let { at -> floatArrayOf(other.x * at, other.z * at) } }, if (isRoad) STREET_HALF else 0.036f, if (isRoad) 1f else 0f, if (isRoad) 1f else 0f))
        }
        // To the stations
        for (lane in stationStreets) found.add(Street(lane, STREET_HALF, 1f, 1f))
        for (side in rails.ends) {
            val near = squareEdge(atan2(NEIGHBOR_Z[side], NEIGHBOR_X[side]))
            if (near < Ways.RAIL_END - 0.05f) found.add(Street(listOf(near, Ways.RAIL_END - 0.01f).map { floatArrayOf(NEIGHBOR_X[side] / HexGrid3D.SQRT3 * it, NEIGHBOR_Z[side] / HexGrid3D.SQRT3 * it) }, STREET_HALF, 1f, 0.3f))
        }
        for (lane in paths) found.add(Street(lane, LANE / 2, 0f, if (lane.size == 9) 0.6f else 0f, isLane = true))
        found
    }

    /** In the nation's colours, from the palace along the avenue: where it begins and where it ends. Nobody lays stones over it. */
    var carpet: Pair<FloatArray, FloatArray>? = null
    fun isOnCarpet(x: Float, z: Float, room: Float) = carpet?.let { (from, to) -> laneDistance(listOf(from, to), x, z) < CARPET + room } ?: false

    /** Whether it lies on the square, which has its own paving */
    fun isOnSquare(x: Float, z: Float) = centreBox.touches(x, z, 0.004f)

    /** How far the square around the landmark reaches in a direction */
    fun squareEdge(angle: Float): Float {
        var at = 0f
        while (at < 0.8f && centreBox.touches(cos(angle) * at, sin(angle) * at, 0.05f)) at += 0.02f
        return at
    }

    private fun isFree(x: Float, z: Float, radius: Float, centreMargin: Float = 0.015f): Boolean {
        if (centreBox.touches(x, z, radius + centreMargin) || isMuster(x, z, radius)) return false
        // The avenue
        if (isAvenueBent) { if (laneDistance(avenue, x, z) < radius + AVENUE / 2) return false } else {
            val u = x * cos(turn) - z * sin(turn)
            val v = x * sin(turn) + z * cos(turn)
            if (v > 0f && abs(u) < radius + AVENUE / 2) return false
        }
        for (i in streets.indices) for (street in streets[i]) if (laneDistance(street, x, z) < radius + if (streetSides[i] in railSides) RAIL_ROOM else STREET_ROOM) return false
        return taken.none { it.touches(x, z, radius) } && roads.none { laneDistance(it, x, z) < RoadPaths.HALF_WIDTH * 0.8f + radius }
    }

    private fun isDry(x: Float, z: Float, turn: Float, width: Float, depth: Float): Boolean {
        for (a in -1..1) for (b in -1..1) {
            val u = a * width * 0.55f
            val v = b * depth * 0.55f
            if (!isLand(x + u * cos(turn) + v * sin(turn), z - u * sin(turn) + v * cos(turn))) return false
        }
        return true
    }

    /** Lines the streets with houses. To be called after everything else has its place. */
    fun settle() {
        lineStreets()
        fillUp()
    }

    /** The first half of [settle], as all of it takes a while in a large city */
    fun lineStreets() {
        val found = ArrayList<Lot>()
        if (character?.layout == CityCharacter.Layout.Radial) rings(found)
        else for (i in 0 until columns.size - 1) for (k in 0 until rows.size - 1) {
            val left = columns[i] + STREET / 2
            val right = columns[i + 1] - STREET / 2
            val back = rows[k] + STREET / 2
            val front = rows[k + 1] - STREET / 2
            fill(left, right, front, isFacingFront = true, found)
            fill(left, right, back, isFacingFront = false, found)
        }
        found.sortBy { it.rank }
        val isShaped = character != null && (character.arms > 0 || character.layout == CityCharacter.Layout.Strung) && population < 16
        val count = min(4 + (population * (if (isShaped) 0.86f else 1f) * (if (isWalled) 1.6f else 1.45f) * crowding).toInt(), 90)
        val edge = found.getOrNull(count - 1)?.rank ?: found.lastOrNull()?.rank ?: 1f
        for (lot in found.take(count)) lots.add(Lot(lot.x, lot.z, lot.turn, lot.house, lot.scaleX, lot.scaleZ, lot.rank / edge))
        trace()
        // Filling up would make every town round
        hasGaps = !isShaped
    }

    private var hasGaps = false
    /** After [lineStreets]: small houses in the gaps, and along the ways out
     *  @param yards See [fillYards] */
    fun fillUp(yards: List<Size> = emptyList(), mostYards: Int = 0) {
        // Any kind first, then small ones in what is left
        if (crowding > 1f) for (kind in plans.drop(1).shuffled(random) + plans.drop(1).shuffled(random)) fillGaps(kind, 2)
        fillYards(yards, mostYards)
        if (hasGaps || crowding > 1f) fillGaps(plans.first(), ((3 + population * 0.8f) * crowding * crowding).toInt())
        if (!isWalled) outskirts()
    }

    /** Houses in circles around the square, back to back, with streets like spokes between them */
    private fun rings(found: ArrayList<Lot>) {
        val spokes = 6 + (phase * 10).toInt() % 3
        for (ring in 0..4) for (isOuter in booleanArrayOf(false, true)) {
            val streetRadius = 0.36f + ring * 0.29f * (character?.blocks ?: 1f) + (if (isOuter) 0.25f else 0f)
            if (streetRadius > 1.1f) continue
            for (spoke in 0 until spokes) {
                val sector = 2 * PI.toFloat() / spokes
                var angle = PI.toFloat() / 2 - turn + spoke * sector + (STREET * 0.7f) / streetRadius
                val end = PI.toFloat() / 2 - turn + (spoke + 1) * sector - (STREET * 0.7f) / streetRadius
                while (true) {
                    val closeness = 1.05f + density - streetRadius
                    val plan = plans[(closeness * plans.size + random.nextFloat() * 3.2f - 1.8f).toInt().coerceIn(0, plans.size - 1)]
                    val scaleZ = random.nextFloat() * 0.12f + 0.90f
                    val radius = if (isOuter) streetRadius - plan.depth * scaleZ / 2 else streetRadius + plan.depth * scaleZ / 2
                    val half = (plan.width / 2 + GAP) / radius
                    if (angle + 2 * half > end + half * 0.3f) break
                    angle += half
                    val x = cos(angle) * radius
                    val z = sin(angle) * radius
                    val outward = atan2(x, z)
                    angle += half
                    addLot(x, z, if (isOuter) outward else outward + PI.toFloat(), plan, 0.94f, scaleZ, found)
                }
            }
        }
    }

    private fun addLot(x: Float, z: Float, facing: Float, plan: Size, scaleX: Float, scaleZ: Float, found: ArrayList<Lot>) {
        // Whether or not it can stand: the others must not change because of it
        val chance = random.nextFloat()
        if (!isOnTile(x, z)) return
        val dislike = cost(x, z)
        if (dislike >= NOWHERE) return
        val half = plan.width * scaleX / 2
        val depth = plan.depth * scaleZ
        val radius = min(half, depth / 2) * 0.9f
        val reach = max(half, depth / 2) - radius
        val alongX = if (half > depth / 2) cos(facing) else sin(facing)
        val alongZ = if (half > depth / 2) -sin(facing) else cos(facing)
        if ((-1..1).any { !isFree(x + alongX * reach * it, z + alongZ * reach * it, radius) }) return
        if (!isDry(x, z, facing, half * 2, depth)) return
        // Fills up unevenly: a quarter grows here, a field stays there
        val along = cos(2 * (atan2(z, x) - stretchAngle))
        val arms = if (character == null || character.arms == 0) 0f else character.armLength * cos(character.arms * (atan2(z, x) - stretchAngle))
        val rank = lengthOf(x, z - 0.05f) * (1 - (if (arms == 0f) stretch * along else arms)) + patchiness * sin(x * 5f + phase) * cos(z * 4f + phase) + chance * (if (isWalled) 0.05f else 0.12f) + dislike
        found.add(Lot(x, z, facing, plan, scaleX, scaleZ, rank))
    }

    private fun outskirts() {
        var left = 2 + min(population / 2, 10)
        lanes.addAll(roads)
        val directions = (0 until max(1, 4 - roads.size)).map { turn + it * PI.toFloat() / 2 + (if (it == 0) 0f else random.nextFloat() * 0.7f - 0.35f) }
        for ((k, direction) in directions.withIndex()) {
            // Not where the town itself does not reach out to
            if (k > 0 && character != null && character.stretch > 0.7f && cos(2 * (PI.toFloat() / 2 - direction - stretchAngle)) < 0f) continue
            val alongX = sin(direction)
            val alongZ = cos(direction)
            val from = reach(atan2(alongZ, alongX)) - 0.10f
            val sway = random.nextFloat() * 0.16f - 0.08f
            val lane = ArrayList<FloatArray>()
            for (i in 0..8) {
                val at = mix(from, 0.98f, i / 8f)
                val aside = if (k == 0) 0f else sway * sin((at - from) * 5f)
                val x = alongX * at + alongZ * aside
                val z = alongZ * at - alongX * aside
                if (!isLand(x, z) || cost(x, z) >= NOWHERE || !isBeforeRails(x, z)) break
                lane.add(floatArrayOf(x, z))
            }
            if (lane.size > 2 && lanes.none { other -> lane.drop(2).any { laneDistance(other, it[0], it[1]) < 0.12f } }) {
                lanes.add(lane)
                paths.add(lane)
            }
        }
        // The first houses along a lane before the last ones
        for (step in 1..7) for (lane in lanes) for (side in intArrayOf(-1, 1)) {
            if (left <= 0 || random.nextInt(8) < step - 1) continue
            val a = lane.getOrNull(step - 1) ?: continue
            val b = lane.getOrNull(step) ?: continue
            val length = lengthOf(b[0] - a[0], b[1] - a[1])
            // To the side of the lane
            val sideX = -(b[1] - a[1]) / length * side
            val sideZ = (b[0] - a[0]) / length * side
            val plan = plans[random.nextInt(min(3, plans.size))]
            val facing = atan2(-sideX, -sideZ) + random.nextFloat() * 0.4f - 0.2f
            val shift = random.nextFloat()
            val out = LANE / 2 + plan.depth / 2 + 0.02f + random.nextFloat() * 0.03f
            val x = mix(a[0], b[0], shift) + sideX * out
            val z = mix(a[1], b[1], shift) + sideZ * out
            if (!isOnTile(x, z) || isMuster(x, z, plan.width / 2) || cost(x, z) >= NOWHERE || !isOpen(x, z, plan.width / 2) || gardens.any { it.touches(x, z, plan.width / 2) } || lanes.any { isNearLane(it, x, z, plan.depth / 2) }) continue
            if (!isDry(x, z, facing, plan.width, plan.depth)) continue
            lots.add(Lot(x, z, facing, plan, 0.95f, 0.95f, 1f))
            left--
            val back = plan.depth / 2 + 0.075f
            val gardenX = x + sideX * back
            val gardenZ = z + sideZ * back
            if (isOnTile(gardenX, gardenZ) && isDry(gardenX, gardenZ, facing, plan.width, 0.11f) && isOpen(gardenX, gardenZ, 0.05f) && lanes.none { isNearLane(it, gardenX, gardenZ, 0.05f) })
                gardens.add(Box(gardenX, gardenZ, facing, plan.width * 0.62f, 0.055f))
        }
    }

    /** Nobody walks there */
    fun isRailway(lane: List<FloatArray>) = lane !in paths && railSides.any { lengthOf(lane.last()[0] - NEIGHBOR_X[it] / 2, lane.last()[1] - NEIGHBOR_Z[it] / 2) < 0.02f }
    /** Streets from the square to stations beside lines that run through */
    val stationStreets get() = rails.crossings.map { toStation(it) }

    private fun isNearLane(lane: List<FloatArray>, x: Float, z: Float, distance: Float) = laneDistance(lane, x, z) < LANE / 2 + distance


    private val built by lazy { lots.map { it.box } + taken + centreBox }

    /** Whether none of the [lanes] comes near */
    fun isOffRoad(x: Float, z: Float, distance: Float) = lanes.none { isNearLane(it, x, z, distance) } && streets.indices.none { i -> streets[i].any { isNearLane(it, x, z, distance + if (streetSides[i] in railSides) 0.06f else 0.08f) } } && !(isWalled && isAvenueBent && isNearLane(avenue, x, z, distance + 0.08f))

    /** How far it is from here to where people walk: next to a building, public place or lane */
    fun awayFromPeople(x: Float, z: Float) = min(built.minOf { it.distance(x, z) }, lanes.minOfOrNull { laneDistance(it, x, z) - LANE * 0.2f } ?: Float.MAX_VALUE)

    /** Small houses in whatever room is left between the others: nobody keeps ground inside a city empty */
    private fun fillGaps(small: Size, most: Int) {
        val radius = min(small.width, small.depth) * 0.46f
        val reach = (small.width - small.depth) / 2 + 0.01f
        var left = most
        var v = -0.90f
        while (v < 0.85f) {
            var u = -0.90f
            while (u < 0.90f && left > 0) {
                u += 0.045f
                val x = mapX(u, v)
                val z = mapZ(u, v)
                if (lengthOf(x, z) > reach(atan2(z, x)) - (if (crowding > 1f) 0.06f else 0.10f) || !isOnTile(x, z) || isMuster(x, z, radius) || cost(x, z) >= NOWHERE) continue
                // Not one after the other from the back to the front
                if (most < 3 && random.nextInt(12) > 0) continue
                val isAcross = random.nextInt(3) == 0
                val direction = if (isAcross) turn + PI.toFloat() / 2 else if (random.nextBoolean()) turn else turn + PI.toFloat()
                val stepX = cos(direction) * reach
                val stepZ = sin(direction) * reach
                if (!isOpen(x - stepX, z + stepZ, radius) || !isOpen(x, z, radius) || !isOpen(x + stepX, z - stepZ, radius)) continue
                if (!isDry(x, z, direction, small.width, small.depth)) continue
                lots.add(Lot(x, z, direction, small, random.nextFloat() * 0.2f + 0.85f, random.nextFloat() * 0.2f + 0.9f, 0.9f))
                left--
            }
            v += 0.06f
        }
    }

    /**
     *  What people do outside: yards of potters, pens and stacks in the room between the houses. They are among the [lots] from then on.
     *  @param kinds Each in turn, so that there is some of everything
     */
    private fun fillYards(kinds: List<Size>, most: Int) {
        if (kinds.isEmpty()) return
        val places = ArrayList<FloatArray>()
        var v = -0.90f
        while (v < 0.85f) {
            var u = -0.90f
            while (u < 0.90f) {
                val x = mapX(u, v)
                val z = mapZ(u, v)
                // Those in front are seen best
                if (lengthOf(x, z) < reach(atan2(z, x)) - 0.07f) places.add(floatArrayOf(x, z, lengthOf(x, z) - 0.25f * z + random.nextFloat() * 0.5f))
                u += 0.05f
            }
            v += 0.05f
        }
        places.sortBy { it[2] }
        var next = random.nextInt(kinds.size)
        var done = 0
        for ((x, z, _) in places) {
            if (done == most) break
            val kind = kinds[next % kinds.size]
            val radius = min(kind.width, kind.depth) * 0.47f
            val along = (kind.width - kind.depth).coerceAtLeast(0f) / 2
            val facing = turn + random.nextFloat() * 0.5f - 0.25f
            if (!isOnTile(x, z) || isMuster(x, z, radius) || cost(x, z) >= NOWHERE) continue
            if ((-1..1).any { !isOpen(x + along * it * cos(facing), z - along * it * sin(facing), radius) } || !isDry(x, z, facing, kind.width, kind.depth)) continue
            lots.add(Lot(x, z, facing, kind, 1f, 1f, 0.95f))
            next++
            done++
        }
    }

    private fun fill(left: Float, right: Float, streetV: Float, isFacingFront: Boolean, found: ArrayList<Lot>) {
        val room = right - left
        val chosen = ArrayList<Size>()
        var width = 0f
        // Grand houses in the middle, cottages at the edge
        val closeness = 1.05f + density - lengthOf((left + right) / 2, streetV)
        while (true) {
            val wish = (closeness * plans.size + random.nextFloat() * 3.2f - 1.8f).toInt().coerceIn(0, plans.size - 1)
            val plan = plans[wish]
            if (width + plan.width * 0.6f > room) break
            chosen.add(plan)
            width += plan.width + GAP
        }
        if (chosen.isEmpty()) return
        val scale = (room / width).coerceIn(0.80f, 1.14f)
        var u = left + (room - width * scale) / 2
        for (plan in chosen) {
            val half = plan.width * scale / 2
            val scaleZ = random.nextFloat() * 0.12f + 0.90f
            val depth = plan.depth * scaleZ
            val centreU = u + half
            val centreV = if (isFacingFront) streetV - depth / 2 else streetV + depth / 2
            u += (plan.width + GAP) * scale
            val x = mapX(centreU, centreV)
            val z = mapZ(centreU, centreV)
            // Turns with the street
            val ahead = 0.03f
            val along = atan2(-(mapZ(centreU + ahead, centreV) - mapZ(centreU - ahead, centreV)), mapX(centreU + ahead, centreV) - mapX(centreU - ahead, centreV))
            addLot(x, z, if (isFacingFront) along else along + PI.toFloat(), plan, scale, scaleZ, found)
        }
    }

    /** Draws a line around everything */
    private fun trace() {
        outline.fill(0.30f)
        fun include(x: Float, z: Float) {
            val distance = lengthOf(x, z)
            val angle = atan2(z, x)
            for (i in outline.indices) {
                val at = i * 2 * PI.toFloat() / OUTLINE_POINTS
                val away = abs(atan2(sin(at - angle), cos(at - angle)))
                // Not only right behind it, but a rounded area around it
                if (away < 0.36f) outline[i] = max(outline[i], (distance + MARGIN) * (1 - away * away * 0.9f))
            }
        }
        fun corners(x: Float, z: Float, turn: Float, halfWidth: Float, halfDepth: Float) {
            for (a in intArrayOf(-1, 1)) for (b in intArrayOf(-1, 1))
                include(x + a * halfWidth * cos(turn) + b * halfDepth * sin(turn), z - a * halfWidth * sin(turn) + b * halfDepth * cos(turn))
        }
        for (lot in lots) corners(lot.x, lot.z, lot.turn, lot.house.width * lot.scaleX / 2, lot.house.depth * lot.scaleZ / 2)
        for (box in taken) corners(box.x, box.z, box.turn, box.halfWidth, box.halfDepth)
        corners(centreBox.x, centreBox.z, centreBox.turn, centreBox.halfWidth, centreBox.halfDepth)
        // The shore, and the end of the tile
        for (i in outline.indices) {
            val angle = i * 2 * PI.toFloat() / OUTLINE_POINTS
            var reach = 0.25f
            while (reach < min(outline[i], 0.95f) && isLand(cos(angle) * (reach + 0.04f), sin(angle) * (reach + 0.04f))) reach += 0.02f
            outline[i] = min(outline[i], reach)
        }
        val before = outline.copyOf()
        for (i in outline.indices) outline[i] = min(before[i], (before[(i + 1) % OUTLINE_POINTS] + 2 * before[i] + before[(i + OUTLINE_POINTS - 1) % OUTLINE_POINTS]) / 4 + 0.015f)
    }

    /** Whether nothing has been put there, neither a house nor anything else */
    fun isOpen(x: Float, z: Float, radius: Float): Boolean =
        isFree(x, z, radius) && lots.none { it.box.touches(x, z, radius) }

    /** Distance of the outline in any direction */
    fun reach(angle: Float): Float {
        val at = (angle / (2 * PI.toFloat())).mod(1f) * OUTLINE_POINTS
        val i = at.toInt() % OUTLINE_POINTS
        val t = at - at.toInt()
        return outline[i] * (1 - t) + outline[(i + 1) % OUTLINE_POINTS] * t
    }

    /**
     *  Corners of the city walls, x and z of each: the shortest way around everything, without very short stretches. The gate goes between the
     *  last and the first, where the avenue leaves the city.
     */
    fun wallCorners(): List<FloatArray> = ring.corners

    /** To be asked for when everything has its place */
    internal val ring by lazy { enclose() }

    private fun enclose(): TownRing {
        val gateX = sin(way)
        val gateZ = cos(way)
        val points = ArrayList<FloatArray>()
        for (lot in lots) points.addAll(Box(lot.x, lot.z, lot.turn, lot.house.width * lot.scaleX / 2, lot.house.depth * lot.scaleZ / 2).corners())
        for (box in taken) points.addAll(box.corners())
        points.addAll(centreBox.corners())
        for (point in points) {
            // Room for a lane along the inside
            val distance = lengthOf(point[0], point[1]).coerceAtLeast(0.01f)
            val further = (distance + WALL_DISTANCE) / distance
            point[0] *= further
            point[1] *= further
        }
        // The front is wide enough for the gate
        val front = points.filter { abs(it[0] * gateZ - it[1] * gateX) < 0.28f }.maxOf { it[0] * gateX + it[1] * gateZ }.let { near -> if (FRONT in roadSides && FRONT !in railSides) min(points.maxOf { it[0] * gateX + it[1] * gateZ }, near + 0.24f) else near }
        for (side in intArrayOf(-1, 1)) points.add(floatArrayOf(gateX * front + gateZ * GATE_HALF_WIDTH * side, gateZ * front - gateX * GATE_HALF_WIDTH * side))
        // So it is where a road comes in, and the wall turns to face it
        val houses = points.toList()
        for (side in streetSides) {
            val dx = NEIGHBOR_X[side] / HexGrid3D.SQRT3
            val dz = NEIGHBOR_Z[side] / HexGrid3D.SQRT3
            val near = houses.filter { abs(it[0] * dz - it[1] * dx) < 0.24f && it[0] * dx + it[1] * dz > 0f }.maxOfOrNull { it[0] * dx + it[1] * dz } ?: 0.35f
            val reach = min(houses.maxOf { it[0] * dx + it[1] * dz }, near + 0.24f)
            for (way in intArrayOf(-1, 1)) points.add(floatArrayOf(dx * reach + dz * GATE_HALF_WIDTH * way, dz * reach - dx * GATE_HALF_WIDTH * way))
        }

        // Convex hull, by walking around it
        points.sortWith(compareBy({ it[0] }, { it[1] }))
        fun half(sorted: List<FloatArray>): ArrayList<FloatArray> {
            val chain = ArrayList<FloatArray>()
            for (point in sorted) {
                while (chain.size > 1) {
                    val a = chain[chain.size - 2]
                    val b = chain[chain.size - 1]
                    if ((b[0] - a[0]) * (point[1] - a[1]) - (b[1] - a[1]) * (point[0] - a[0]) > 0f) break
                    chain.removeAt(chain.size - 1)
                }
                chain.add(point)
            }
            chain.removeAt(chain.size - 1)
            return chain
        }
        val hull = ArrayList(half(points) + half(points.asReversed()))
        // A tower every few steps would be too many: leave out short stretches, and let the walls next to them run on until they meet
        while (hull.size > 5) {
            fun length(i: Int) = lengthOf(hull[(i + 1) % hull.size][0] - hull[i][0], hull[(i + 1) % hull.size][1] - hull[i][1])
            var isDone = true
            for (i in hull.indices.sortedBy(::length)) {
                if (length(i) > SHORTEST_WALL) break
                val next = (i + 1) % hull.size
                val meeting = meeting(hull[(i + hull.size - 1) % hull.size], hull[i], hull[(i + 2) % hull.size], hull[next]) ?: continue
                if (lengthOf(meeting[0] - (hull[i][0] + hull[next][0]) / 2, meeting[1] - (hull[i][1] + hull[next][1]) / 2) > MAX_WALL_SHIFT) continue
                hull[i] = meeting
                hull.removeAt(next)
                isDone = false
                break
            }
            if (isDone) break
        }
        // Begin after the side the avenue crosses
        val gate = hull.indices.firstOrNull { i ->
            val from = hull[i]
            val to = hull[(i + 1) % hull.size]
            val fromSide = from[0] * gateZ - from[1] * gateX
            val toSide = to[0] * gateZ - to[1] * gateX
            fromSide * toSide <= 0f && (from[0] + to[0]) * gateX + (from[1] + to[1]) * gateZ > 0f
        } ?: 0
        val corners = hull.indices.map { hull[(gate + 1 + it) % hull.size] }
        val gates = ArrayList<TownRing.Gate>()
        fun length(i: Int) = lengthOf(corners[(i + 1) % corners.size][0] - corners[i][0], corners[(i + 1) % corners.size][1] - corners[i][1])
        fun addGate(i: Int, wish: Float, side: Int, isMain: Boolean) {
            val a = corners[i]
            val b = corners[(i + 1) % corners.size]
            val length = length(i)
            val room = min(0.5f, GATE_ROOM / length)
            val share = wish.coerceIn(room, 1 - room)
            // Two cannot stand in each other
            if (gates.any { it.stretch == i && abs(it.share - share) * length < 2 * GATE_ROOM }) return
            var dx = (b[1] - a[1]) / length
            var dz = -(b[0] - a[0]) / length
            if (dx * (a[0] + b[0]) + dz * (a[1] + b[1]) < 0f) { dx = -dx; dz = -dz }
            gates.add(TownRing.Gate(i, share, mix(a[0], b[0], share), mix(a[1], b[1], share), dx, dz, side, isMain))
        }
        /** Where the way out in some direction crosses the walls: number of the stretch, and where on it */
        fun crossing(dx: Float, dz: Float): Pair<Int, Float> {
            for (i in corners.indices) {
                val a = corners[i]
                val b = corners[(i + 1) % corners.size]
                val from = a[0] * dz - a[1] * dx
                val to = b[0] * dz - b[1] * dx
                if (from * to > 0f || from == to) continue
                val t = from / (from - to)
                if (mix(a[0], b[0], t) * dx + mix(a[1], b[1], t) * dz > 0f) return i to t
            }
            return corners.size - 1 to 0.5f
        }
        addGate(corners.size - 1, crossing(gateX, gateZ).let { if (it.first == corners.size - 1) it.second else 0.5f }, if (FRONT in roadSides && FRONT !in railSides) FRONT else -1, true)
        for (side in streetSides) crossing(NEIGHBOR_X[side], NEIGHBOR_Z[side]).let { addGate(it.first, it.second, side, false) }
        // The longest of the others have gates too, if the city is one of many gates
        val open = corners.indices.filter { i -> gates.none { it.stretch == i } && length(i) > 2 * GATE_ROOM + 0.20f }.sortedByDescending(::length)
        for (i in open.take(max(0, (character?.sideGates ?: 0) - streetSides.size))) addGate(i, 0.5f, -1, false)
        return TownRing(corners, gates)
    }

    /** Where the lines from a through b and from c through d cross, beyond b and d */
    private fun meeting(a: FloatArray, b: FloatArray, c: FloatArray, d: FloatArray): FloatArray? {
        val abX = b[0] - a[0]
        val abZ = b[1] - a[1]
        val cdX = d[0] - c[0]
        val cdZ = d[1] - c[1]
        val cross = abX * cdZ - abZ * cdX
        if (abs(cross) < 1e-5f) return null
        val t = ((c[0] - a[0]) * cdZ - (c[1] - a[1]) * cdX) / cross
        val u = ((c[0] - a[0]) * abZ - (c[1] - a[1]) * abX) / cross
        return if (t < 1f || u < 1f) null else floatArrayOf(a[0] + abX * t, a[1] + abZ * t)
    }

    companion object {
        /** Room for a wonder */
        private const val WONDER_WIDTH = 0.44f
        private const val WONDER_DEPTH = 0.42f
        /** Open ground before it, so that no house hides its foot */
        private const val WONDER_APRON = 0.09f
        /** At most, for a dry place */
        private const val WONDER_MOVES = 0.55f
        const val OUTLINE_POINTS = 36
        const val STREET = 0.042f
        const val AVENUE = 0.11f
        const val GAP = 0.003f
        private const val MARGIN = 0.05f
        private const val STREET_HALF = 0.056f
        /** Half of its width */
        const val CARPET = 0.036f
        const val LANE = 0.07f
        const val NOWHERE = 10f
        private const val MAX_REACH = 0.79f

        /** How far a place is from the middle of a lane */
        fun laneDistance(lane: List<FloatArray>, x: Float, z: Float): Float {
            var best = Float.MAX_VALUE
            for (i in 0 until lane.size - 1) {
                val (ax, az) = lane[i]
                val dx = lane[i + 1][0] - ax
                val dz = lane[i + 1][1] - az
                val t = (((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)).coerceIn(0f, 1f)
                best = min(best, lengthOf(x - ax - dx * t, z - az - dz * t))
            }
            return best
        }

        /** Where the garrison stands before the gate (GARRISON_POSTS of the units): nothing tall is to hide it, fields are welcome. Reaches onto the next
         *  tile, for before walls they stand further out. From the middle of the city. */
        fun isMuster(x: Float, z: Float, radius: Float) = z + radius > 0.72f && z - radius < 1.15f && x + radius > -0.75f && x - radius < 0.60f

        /** Clear of the tile's edges, the nearest of which are 0.87 away */
        fun isOnTile(x: Float, z: Float, reach: Float = MAX_REACH) = max(abs(z), abs(x) * HexGrid3D.HALF_ROW + abs(z) / 2) < reach
        private const val WALL_DISTANCE = 0.055f
        private const val MAX_WALL_SHIFT = 0.16f
        private const val SHORTEST_WALL = 0.29f
        private const val GATE_HALF_WIDTH = 0.17f
        /** Of a wall, to each side of the middle of a gate */
        private const val GATE_ROOM = 0.16f
        /** From the middle of a street, or of a railway, to the houses */
        private const val STREET_ROOM = 0.070f
        private const val RAIL_ROOM = 0.095f
        /** The side of the tile that looks at the viewer */
        const val FRONT = 4
        /** Radians: from a railway that comes in from the front to the avenue */
        private const val BESIDE_RAILWAY = 0.74f
    }
}
