package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.Constants
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityBuilder
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt

/** Draws [Ways] as textured ribbons, with what belongs to them: bridges, stations, buffer stops and level crossings */
internal class Roads(private val ground: GroundBatch, private val buildings: BuildingBatch, private val grid: HexGrid3D, private val ways: Ways, private val era: Int, private val culture: String) {

    /** Who keeps the roads of another tile, by era. Null if nothing is known about it. */
    var eraOf: (tile: Int) -> Int? = { null }
    /** The same for the culture of its owner */
    var cultureOf: (tile: Int) -> String? = { null }

    fun add(tile: Int) {
        val strands = ways.strands(tile)
        val isBroken = ways.isBroken(tile)
        for (strand in strands) embank(strand)
        if (!isBroken) for (strand in strands) retain(strand, strands)
        val mouths = ArrayList<FloatArray>()
        for (strand in strands) portals(strand, mouths)
        // Rails over roads
        val station = ways.station(tile)
        // Trodden all around it
        station?.let { patch(tile, it.x - it.awayX * 0.02f, it.z - it.awayZ * 0.02f, it.y - 0.01f, 1.55f, GRAVEL) }
        val isTorn = ways.isWarTorn(tile)
        // Where three or more roads meet, one surface with round corners takes the place of their ends
        val roads = strands.filter { !it.isRail }
        val fork = if (isBroken || roads.count { it.from >= 0 && it.to >= 0 } < 2 || roads.flatMap { listOf(it.from, it.to) }.distinct().size < 3) null else RoadFork(roads, KERB)
        if (fork != null) {
            for (strand in roads) distantRibbon(strand)
            for (arm in fork.arms) ribbon(arm.strand, isStartSoft = false, isEndSoft = false, part = if (arm.first < arm.last) arm.first..arm.last + 1 else arm.last - 1..arm.first)
            crossroads(fork, roads)
        }
        // Routes of trains that share a track, or cross, are laid as one
        val tracks = strands.filter { it.isRail }
        for (strand in roads + tracks) {
            if (fork != null && !strand.isRail || strand.isRail && tracks.size > 1) continue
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
        // Before the door of something large, room for all who come there
        if (roads.isNotEmpty()) ways.groundOf(tile)?.let { ground -> if (roads.any { it.from < 0 && hypot(it.x(0) - ground.meetingX, it.z(0) - ground.meetingZ) < 0.01f }) patch(tile, ground.meetingX, ground.meetingZ, roads[0].y(0), 1.25f, GRAVEL) }
        if (!isBroken) for (side in 0 until 6) if (ways.isRoad(tile, side)) roads.firstOrNull { it.from == side || it.to == side }?.let { changeSurface(it, side) }
        if (tracks.size > 1) trackWork(tracks)
        if (tracks.size > 1 && !isBroken) for ((n, side) in (0 until 6).filter { ways.isRail(tile, it) }.withIndex()) furnish(tracks.first { it.from == side || it.to == side }, side, n == 0)
        for (strand in strands) if (strand.isRail && strand.from < 0 && strand.to >= 0) buffer(strand)
        for (side in 0 until 6) if (ways.isRail(tile, side) || ways.isRoad(tile, side)) bridge(tile, side)
        val rails = strands.filter { it.isRail }
        for (road in strands) if (!road.isRail) for (rail in rails) cross(road, rail)
        buildings.charring = if (isBroken) 0.7f else 0f
        station?.let { put(tile, "halt", it.x, it.z, it.y, it.turn, SCALE) }
        buildings.charring = 0f
        if (isBroken) for (strand in strands) wreck(strand)
    }

    /** The same for close views, see [TrackModel]. What is torn up stays as it is. @param plan,ring Of the town that is there */
    fun model(tile: Int, model: TrackModel, pieces: WayPieces, plan: CityPlan?, ring: TownRing?): Sequence<Unit> = sequence {
        val strands = if (plan == null) ways.strands(tile) else (0 until 6).filter { ways.isRail(tile, it) || ways.isRoad(tile, it) }.flatMap { side ->
            ways.intoCity(tile, side, startOf(ring, plan, side)).filter { it.isRail || !ways.isRail(tile, side) }
        }
        for (strand in strands) { strand.isFirstDeckFirm = isDeckFirm(tile, strand.from, strand.isRail); strand.isLastDeckFirm = isDeckFirm(tile, strand.to, strand.isRail) }
        val tracks = strands.filter { it.isRail }
        val roads = strands.filter { !it.isRail }
        if (plan == null && tracks.isNotEmpty()) for (step in model.rails(tracks) { strand, isLast -> (if (isLast) strand.to else strand.from).let { it >= 0 && ways.isOneLine(tile, it) } }) yield(step)
        if (plan != null) for (track in tracks) for (step in model.rails(listOf(track)) { _, _ -> false }) yield(step)
        if (plan == null && tracks.size > 1) for (side in 0 until 6) if (ways.isRail(tile, side)) model.rods(tracks.first { it.from == side || it.to == side }.let { it }, tracks.first { it.from == side || it.to == side }.from == side)
        // Yards, stations and crossings have a ground of their own
        val ends = roads.flatMap { road -> listOf(0, road.size - 1).filter { ways.endsAlone(road, it) }.map { floatArrayOf(road.x(it), road.z(it), if (isLeftover(road)) Ways.TURNING * 0.6f else Ways.TURNING) } }
        val station = ways.station(tile)
        fun isFree(x: Float, z: Float) = ends.none { hypot(it[0] - x, it[1] - z) < it[2] } && (station == null || hypot(station.x - x, station.z - z) > 0.17f) &&
            tracks.none { track -> CityPlan.laneDistance(linesOf(track), x, z) < 0.105f }
        if (ring != null) for (gate in ring.gates) if (hasForecourt(tile, gate, plan!!) && surface(false, gate.side < 0, tile).first == "stoneroad") {
            val lanes = roads.map { linesOf(it) }
            model.pave(List(FORECOURT_STEPS + 1) { forecourtAt(gate, it, 0f) }, ground.height(tile, gate.x, gate.z), gate.dx, gate.dz, { x, z -> lanes.none { CityPlan.laneDistance(it, x, z) < KERB + 0.022f } }) { false }
            yield(Unit)
        }
        fun kindOf(material: String) = when (material) { "stoneroad" -> TrackModel.Surface.Slabs; "asphalt" -> TrackModel.Surface.Asphalt; else -> TrackModel.Surface.Dirt }
        if (plan != null) for (step in streets(tile, model, pieces, plan, roads.map { linesOf(it) }, ::isFree)) yield(step)
        if (roads.isEmpty()) return@sequence
        pieces.paint = surface(false, roads.all { isLeftover(it) }, tile).second
        // Around the ground of something large they come together: there only the first of them is laid
        val ground = if (plan == null) ways.groundOf(tile) else null
        if (ground != null && roads.any { it.from < 0 && it.to >= 0 }) {
            val kind = kindOf(surface(false, false, tile).first)
            fun isBeside(others: List<Ways.Strand>, x: Float, z: Float, distance: Float) = others.any { CityPlan.laneDistance(linesOf(it), x, z) < distance }
            fun fromDoor(x: Float, z: Float) = hypot(x - ground.meetingX, z - ground.meetingZ)
            for ((n, road) in roads.withIndex()) for (step in model.road(road, kind, 1f, { x, z -> isFree(x, z) && !isBeside(roads.subList(0, n), x, z, KERB * 0.9f) && (kind != TrackModel.Surface.Slabs || fromDoor(x, z) > DOOR) },
                { x, z -> isFree(x, z) && fromDoor(x, z) > DOOR + 0.01f && !isBeside(roads - road, x, z, KERB - 0.008f) && !isBeside(roads.subList(0, n), x, z, KERB + 0.012f) })) yield(step)
            if (kind == TrackModel.Surface.Slabs) model.pave(List(16) { (it * PI.toFloat() / 8).let { angle -> floatArrayOf(ground.meetingX + cos(angle) * DOOR, ground.meetingZ + sin(angle) * DOOR) } }, roads[0].y(0), (ground.meetingX - ground.x) / (ground.radius + Ground.BESIDE), (ground.meetingZ - ground.z) / (ground.radius + Ground.BESIDE), { _, _ -> true }) { false }
            return@sequence
        }
        val fork = if (plan != null || roads.count { it.from >= 0 && it.to >= 0 } < 2 || roads.flatMap { listOf(it.from, it.to) }.distinct().size < 3) null else RoadFork(roads, KERB)
        pieces.paint = surface(false, roads.all { isLeftover(it) }, tile).second
        if (fork != null) for (step in model.fork(fork, roads, kindOf(surface(false, false, tile).first), ::isFree)) yield(step)
        else for (road in roads) isLeftover(road).let { isTrack ->
            for (step in model.road(road, kindOf(surface(false, isTrack, tile).first), if (isTrack && era >= 4) 0.62f else 1f, ::isFree)) yield(step)
        }
    }

    /** Every stone of the streets in a town, each up to the one that was laid before it */
    private fun streets(tile: Int, model: TrackModel, pieces: WayPieces, plan: CityPlan, roads: List<List<FloatArray>>, isFree: (Float, Float) -> Boolean): Sequence<Unit> = sequence {
        val stations = ways.townRails(tile).stations
        // Of a platform with what stands on it, and the yard behind it
        fun isAtStation(x: Float, z: Float) = stations.any { abs((x - it.x) * it.awayZ - (z - it.z) * it.awayX) < 0.19f && abs((x - it.x) * it.awayX + (z - it.z) * it.awayZ) < 0.13f }
        val lines = plan.streetLines
        /** Whether a road goes on from there */
        fun isMet(end: FloatArray) = roads.any { CityPlan.laneDistance(it, end[0], end[1]) < 0.05f }
        for ((n, street) in lines.withIndex()) {
            val (surface, paint) = CityBuilder.paving(culture, era, street.isLane) ?: continue
            val points = ArrayList<Float>()
            val isEarthen = surface == TrackModel.Surface.Dirt
            val whole = street.points.zipWithNext { a, b -> hypot(b[0] - a[0], b[1] - a[1]) }.sum()
            var gone = 0f
            for ((i, a) in street.points.withIndex()) {
                val b = street.points.getOrNull(i + 1)
                val before = street.points[max(0, i - 1)]
                val after = b ?: a
                val length = if (b == null) 0f else hypot(b[0] - a[0], b[1] - a[1])
                val steps = if (b == null) 1 else max(1, (length / 0.03f).toInt())
                for (k in 0 until steps) {
                    val t = k / steps.toFloat()
                    val x = mix(a[0], after[0], t)
                    val z = mix(a[1], after[1], t)
                    val fromX = if (k == 0) before[0] else a[0]
                    val fromZ = if (k == 0) before[1] else a[1]
                    val reach = hypot(after[0] - fromX, after[1] - fromZ).coerceAtLeast(1e-4f)
                    // Earth is not cut off at its end, but worn down to what lies around it
                    val end = min(if (isEarthen && !isMet(street.points.first())) gone + length * t else 1f, if (isEarthen && !isMet(street.points.last())) whole - gone - length * t else 1f)
                    val sunk = 0.020f * (1f - smoothStep(0f, LOOSE_END, end))
                    points.addAll(listOf(x, z, (after[0] - fromX) / reach, (after[1] - fromZ) / reach, max(0f, ground.height(tile, x, z)) - sunk, 0f))
                }
                gone += length
            }
            // Where it is lost in the grass nobody has laid a stone
            val (first, last) = street.points.first() to street.points.last()
            fun isAtEnd(x: Float, z: Float) = !isEarthen && (street.startShare < 0.5f && hypot(x - first[0], z - first[1]) < LAST_STONE || street.endShare < 0.5f && hypot(x - last[0], z - last[1]) < LAST_STONE)
            fun isOpen(x: Float, z: Float) = !plan.isOnSquare(x, z) && !plan.isOnCarpet(x, z, 0.010f) && !isAtEnd(x, z) && !isAtStation(x, z) && isFree(x, z) && lines.subList(0, n).none { CityPlan.laneDistance(it.points, x, z) < it.halfWidth + 0.004f }
            fun isAtRoad(x: Float, z: Float) = roads.any { CityPlan.laneDistance(it, x, z) < KERB }
            pieces.paint = paint
            for (step in model.road(Ways.Strand(tile, -1, -1, false, points.toFloatArray()), surface, street.halfWidth / KERB, { x, z -> isOpen(x, z) && !isAtRoad(x, z) },
                // No kerb across the mouth of another street
                { x, z -> isOpen(x, z) && roads.none { CityPlan.laneDistance(it, x, z) < KERB + 0.01f } && lines.none { it !== street && CityPlan.laneDistance(it.points, x, z) < it.halfWidth + 0.01f } }, hasPosts = false)) yield(step)
        }
    }

    /** Whether modelled stones and rails can go on over the bridge on a side of the tile: if it is paved with the same, and not of boards or open girders */
    private fun isDeckFirm(tile: Int, side: Int, isRail: Boolean): Boolean {
        if (side < 0 || ways.bridge(tile, side) == null) return false
        val beside = grid.neighbors[tile * 6 + side]
        val era = max(era, eraOf(beside) ?: era)
        // One of them has built it, see [bridge]
        val culture = if (beside < tile) cultureOf(beside) ?: culture else culture
        return Bridges.surfaceOf(Bridges.typeOf(isRail, era, culture), era) == "deck-" + surface(isRail, false, tile).first && (isRail || era < 5)
    }

    private fun linesOf(strand: Ways.Strand) = lines.getOrPut(strand) { List(strand.size) { floatArrayOf(strand.x(it), strand.z(it)) } }
    private val lines = HashMap<Ways.Strand, List<FloatArray>>()

    /** Where a road begins in a town, from its middle: at the gate, as it goes on as a street within walls, or else at the square */
    private fun startOf(ring: TownRing?, plan: CityPlan, side: Int): Float {
        val gate = ring?.gateOf(side)
        return if (gate != null) hypot(gate.x, gate.z) else plan.squareEdge(atan2(NEIGHBOR_Z[side], NEIGHBOR_X[side]))
    }

    /** A road that leads no farther than from one tile to the next. Nobody would lay asphalt for that. */
    private fun isLeftover(strand: Ways.Strand): Boolean {
        if (strand.from >= 0 && strand.to >= 0) return false
        val side = max(strand.from, strand.to)
        if (side < 0) return true
        val beside = grid.neighbors[strand.tile * 6 + side]
        return ways.kind(beside) != WayKind.City && ways.roadSides(strand.tile).size == 1 && ways.roadSides(beside).size == 1
    }

    /** Roads up to the gate, or to the square of a town without walls; railways up to their station */
    fun addToCity(tile: Int, plan: CityPlan, ring: TownRing?) {
        if (ring != null) for (gate in ring.gates) if (hasForecourt(tile, gate, plan)) forecourt(tile, gate)
        for (side in 0 until 6) {
            if (!ways.isRail(tile, side) && !ways.isRoad(tile, side)) continue
            val strands = ways.intoCity(tile, side, startOf(ring, plan, side))
            for (strand in strands) embank(strand)
            // To a station leads a street of the town
            for (strand in strands) if (strand.isRail || !ways.isRail(tile, side)) ribbon(strand, isStartSoft = false, isEndSoft = false)
            for (strand in strands) if (strand.isRail && strand.from < 0) buffer(strand)
            bridge(tile, side)
        }
        val rails = ways.townRails(tile)
        val tracks = ways.beds(tile).filter { it.isRail }
        // As high as the track beside it
        fun levelAt(x: Float, z: Float): Float {
            var least = 9f
            var y = 0f
            for (track in tracks) for (i in 0 until track.size) hypot(track.x(i) - x, track.z(i) - z).let { if (it < least) { least = it; y = track.y(i) } }
            return y
        }
        for (it in rails.stations) put(tile, "halt", it.x, it.z, levelAt(it.x, it.z), it.turn, SCALE)
        for ((x, z, dx, dz) in rails.platforms) put(tile, "platform", x, z, levelAt(x, z), atan2(-dz, dx), SCALE)
        for ((x, z, dx, dz) in rails.crossings) put(tile, "footway", x, z, levelAt(x, z) + FURNITURE, atan2(-dz, dx), GAUGE)
    }

    private fun hasForecourt(tile: Int, gate: TownRing.Gate, plan: CityPlan) = gate.side !in plan.railSides && (gate.side < 0 || ways.bridge(tile, gate.side) == null)

    /** The outline of a forecourt, from one side of the gate to the other, [more] wider than it is paved */
    private fun forecourtAt(gate: TownRing.Gate, n: Int, more: Float): FloatArray {
        val wide = if (gate.side >= 0) 0.150f else 0.105f
        val deep = if (gate.side >= 0) 0.215f else 0.150f
        val angle = PI.toFloat() * n / FORECOURT_STEPS
        val along = -cos(angle) * (wide + more)
        // Flat sides, so that it is as wide as the gate at the wall
        val out = sqrt(sin(angle)) * (deep + more) - 0.01f
        return floatArrayOf(gate.x + gate.dz * along + gate.dx * out, gate.z - gate.dx * along + gate.dz * out)
    }

    /** Where carts wait before a gate the ground is worn, or paved, wider than the road that comes in there. It reaches right up to the wall. */
    private fun forecourt(tile: Int, gate: TownRing.Gate) {
        val hasRoad = gate.side >= 0
        val (material, paint) = surface(false, !hasRoad, tile)
        // Before there are roads, of the same earth as the path around the walls
        val isEarth = era == 0 && !hasRoad
        val (fill, tint) = if (isEarth) Prefabs.strip("dirt") to (if (paint === ON_SAND) paint else EARTHEN) else fillOf(material, paint)
        val wide = if (hasRoad) 0.150f else 0.105f
        val deep = if (hasRoad) 0.215f else 0.150f
        if (!ground.hasRoomFor(FORECOURT_STEPS * 30)) return
        fun at(n: Int, more: Float) = forecourtAt(gate, n, more)
        val y = ground.height(tile, gate.x, gate.z)
        for (n in 0 until FORECOURT_STEPS) {
            val a = at(n, 0f)
            val b = at(n + 1, 0f)
            ground.area(tile, floatArrayOf(gate.x - gate.dx * 0.01f, a[0], b[0]), floatArrayOf(gate.z - gate.dz * 0.01f, a[1], b[1]), floatArrayOf(y - 1f, y - 1f, y - 1f), fill, AREA_STRIP, tint, 0.0042f)
        }
        val strip = Prefabs.strip("dirt")
        var first = -1
        for (n in 0..FORECOURT_STEPS) for (c in 0..1) {
            // Over the edge of the stones, as earth is carried onto them
            val place = at(n, if (c == 0) -0.012f else 0.060f)
            val id = ground.vertex(tile, place[0], place[1], strip, n * 0.05f, 0.3f + 0.2f * c, if (isEarth) tint else GRAVEL, if (c == 0) 1f else 0f, 0.0044f)
            if (first < 0) first = id
        }
        for (n in 0 until FORECOURT_STEPS) {
            val a = first + n * 2
            ground.nearTriangle(a, a + 1, a + 2)
            ground.nearTriangle(a + 1, a + 3, a + 2)
        }
    }

    /** For a place without a direction: stones, or earth */
    private fun fillOf(material: String, paint: Paint) = when (material) {
        "stoneroad" -> (Materials.of(culture, era, "road_paved") ?: Prefabs.strip("paving")) to Paint(paint.r * 0.93f, paint.g * 0.915f, paint.b * 0.895f)
        else -> (Materials.of(culture, era, "road_plain") ?: Prefabs.strip("dirt")) to Paint(paint.r * 0.98f, paint.g * 0.99f, paint.b * 1.0f)
    }

    private fun ribbon(strand: Ways.Strand, isStartSoft: Boolean, isEndSoft: Boolean, holes: List<Int> = emptyList(), isStartDead: Boolean = false, isEndDead: Boolean = false, isTrack: Boolean = false,
        /** Of its points, if only some of it is to be seen from nearby; what is seen from afar is up to the caller then */
        part: IntRange? = null) {
        // Where a column of points lies, and what part of the texture. The rails are drawn closer together than they are painted, as wide apart as the wheels.
        val places = if (strand.isRail) RAIL_PLACES else ROAD_PLACES
        val across = if (strand.isRail) RAIL_ACROSS else ROAD_ACROSS
        val columns = across.size
        if (!ground.hasRoomFor(strand.size * columns)) return
        val (material, paint) = surface(strand.isRail, isTrack, strand.tile)
        val strip = stripOf(material)
        val isDirt = isTrack && era >= 4
        val isWading = strand.from >= 0 && ways.isFord(strand.tile, strand.from) || strand.to >= 0 && ways.isFord(strand.tile, strand.to)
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
                // A hair over the edge of the tile, or the grass shows between two pieces
                val over = if (i == 0 && strand.from >= 0) -OVERLAP else if (i == strand.size - 1 && strand.to >= 0) OVERLAP else 0f
                val x = strand.x(i) - strand.dz(i) * side + strand.dx(i) * over
                val z = strand.z(i) + strand.dx(i) * side + strand.dz(i) * over
                // The bed is level from one side to the other, its verge runs out into the grass
                val isVerge = c == 0 || c == columns - 1
                val land = ground.height(strand.tile, x, z)
                val lift = if (land > strand.y(i) + BURIED) strand.y(i) - land else if (isVerge) max(0f, strand.y(i) - land - 0.03f) else max(strand.y(i), land) - land
                val id = ground.vertex(strand.tile, x, z, strip, u, across[c], paint, if (isVerge || isFaded) 0f else whole * if (isWading) ground.dryness(strand.tile, x, z) else 1f, lift + if (strand.isRail) 0.008f else 0.004f)
                if (i == 0 && c == 0) first = id
            }
        }
        // Bridges have a surface of their own, but the land may swallow the end of one
        fun isOnDeck(i: Int) = strand.isOnBridge(i) && ground.height(strand.tile, strand.x(i), strand.z(i)) < strand.y(i) + 0.004f
        for (i in 0 until strand.size - 1) if ((part == null || i >= part.first && i < part.last) && (!isOnDeck(i) || !isOnDeck(i + 1)) && !(strand.isInTunnel(i) && strand.isInTunnel(i + 1))) for (c in 0 until columns - 1) {
            val a = first + i * columns + c
            ground.nearTriangle(a, a + 1, a + columns)
            ground.nearTriangle(a + 1, a + columns + 1, a + columns)
        }
        if (part != null) return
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

    /**
     *  Where the next tile has another kind of road, as at a border, one runs out over the other instead of ending at a line.
     *  The newer one begins where it is well made, and the older one is carried onto it by wheels.
     */
    private fun changeSurface(strand: Ways.Strand, side: Int) {
        val beside = grid.neighbors[strand.tile * 6 + side]
        val other = eraOf(beside) ?: return
        val (material, paint) = surface(false, false, beside, other)
        // Drawn on one side of the edge only: on the newer road
        if (other >= era || isLeftover(strand) || surface(false, false, strand.tile).first == material) return
        val strip = stripOf(material, other)
        val columns = ROAD_ACROSS.size
        if (!ground.hasRoomFor(7 * columns)) return
        val repeats = GroundBatch.repeatsPerUnit(RoadPaths.HALF_WIDTH * 2)
        val isFromStart = strand.from == side
        var gone = 0f
        var before = -1
        for (n in 0 until strand.size) {
            val i = if (isFromStart) n else strand.size - 1 - n
            if (strand.isOnBridge(i) || strand.isInTunnel(i)) return
            if (n > 0) (if (isFromStart) i - 1 else i + 1).let { gone += hypot(strand.x(i) - strand.x(it), strand.z(i) - strand.z(it)) }
            val cover = (1f - gone / CHANGE).coerceIn(0f, 1f)
            var id = 0
            for (c in 0 until columns) {
                val x = strand.x(i) - strand.dz(i) * ROAD_PLACES[c]
                val z = strand.z(i) + strand.dx(i) * ROAD_PLACES[c]
                id = ground.vertex(strand.tile, x, z, strip, gone * repeats, ROAD_ACROSS[c], paint, if (c == 0 || c == columns - 1) 0f else cover, max(0f, strand.y(i) - ground.height(strand.tile, x, z)) + 0.005f)
            }
            if (before >= 0) for (c in 0 until columns - 1) {
                val a = before + c
                val b = id - columns + 1 + c
                ground.nearTriangle(a, if (isFromStart) a + 1 else b, if (isFromStart) b else a + 1)
                ground.nearTriangle(a + 1, if (isFromStart) b + 1 else b, if (isFromStart) b else b + 1)
            }
            before = id - columns + 1
            if (cover == 0f) return
        }
    }

    /** A way as it is seen from high above, without verges and with fewer bends */
    private fun distantRibbon(strand: Ways.Strand) {
        val isRail = strand.isRail
        val places = if (isRail) RAIL_PLACES else ROAD_PLACES
        val across = if (isRail) RAIL_ACROSS else ROAD_ACROSS
        val inner = intArrayOf(1, across.size - 2)
        if (!ground.hasRoomFor(strand.size)) return
        val (material, paint) = surface(isRail, false, strand.tile)
        val strip = stripOf(material)
        val repeats = GroundBatch.repeatsPerUnit(if (isRail) 0.15f else RoadPaths.HALF_WIDTH * 2)
        fun isDrawn(i: Int) = (!strand.isOnBridge(i) || !strand.isOnBridge(i + 1)) && !(strand.isInTunnel(i) && strand.isInTunnel(i + 1))
        var u = 0f
        var from = 0
        fun pair(i: Int): Int {
            var id = 0
            for (c in inner) {
                val x = strand.x(i) - strand.dz(i) * places[c]
                val z = strand.z(i) + strand.dx(i) * places[c]
                val land = ground.height(strand.tile, x, z)
                id = ground.vertex(strand.tile, x, z, strip, u, across[c], paint, 1f, (if (land > strand.y(i) + BURIED) strand.y(i) else max(strand.y(i), land)) - land + if (isRail) 0.008f else 0.004f)
            }
            return id - 1
        }
        while (from < strand.size - 1) {
            if (!isDrawn(from)) { from++; continue }
            var to = from + 1
            while (to < strand.size - 1 && to - from < 4 && isDrawn(to)) to++
            val a = pair(from)
            u += hypot(strand.x(to) - strand.x(from), strand.z(to) - strand.z(from)) * repeats
            val b = pair(to)
            ground.farTriangle(a, a + 1, b)
            ground.farTriangle(a + 1, b + 1, b)
            from = to
        }
    }

    /** The surface between the arms of a fork, with a verge, or a kerb, or a white line that goes around its corners */
    private fun crossroads(fork: RoadFork, roads: List<Ways.Strand>) {
        val tile = roads[0].tile
        val (material, paint) = surface(false, false, tile)
        val strip = stripOf(material)
        val kerbs = fork.kerbs
        if (!ground.hasRoomFor(kerbs.size * 40)) return
        fun lift(x: Float, z: Float, y: Float) = max(0f, y - ground.height(tile, x, z)) + 0.0045f
        // What is inside has no direction: stones, or earth
        val (fill, tint) = if (material == "asphalt") null to paint else fillOf(material, paint)
        fun inner(kerb: RoadFork.Kerb, by: Float) = floatArrayOf(kerb.x - kerb.nx * by, kerb.z - kerb.nz * by, kerb.y)
        // A mouth is open up to its middle, so nothing is taken from there
        val rim = kerbs.map { inner(it, if (it.isMouth) 0f else RIM) }
        for (n in kerbs.indices) {
            val a = rim[n]
            val b = rim[(n + 1) % kerbs.size]
            if (hypot(a[0] - b[0], a[1] - b[1]) < 0.0005f) continue
            if (fill == null) {
                val middle = ground.vertex(tile, fork.x, fork.z, strip, 0f, PLAIN, paint, 1f, lift(fork.x, fork.z, fork.y))
                val first = ground.vertex(tile, a[0], a[1], strip, 0f, PLAIN, paint, 1f, lift(a[0], a[1], a[2]))
                ground.vertex(tile, b[0], b[1], strip, 0.05f, PLAIN, paint, 1f, lift(b[0], b[1], b[2]))
                ground.nearTriangle(middle, first, first + 1)
            } else ground.area(tile, floatArrayOf(fork.x, a[0], b[0]), floatArrayOf(fork.z, a[1], b[1]), floatArrayOf(fork.y, a[2], b[2]), fill, AREA_STRIP, tint, 0.0045f)
        }
        // Around it what a road has at its sides: the same columns as in [ribbon]
        val repeats = GroundBatch.repeatsPerUnit(RoadPaths.HALF_WIDTH * 2)
        var u = 0f
        var before = -1
        for (n in 0..kerbs.size) {
            val kerb = kerbs[n % kerbs.size]
            val last = kerbs[(n + kerbs.size - 1) % kerbs.size]
            if (kerb.isMouth) { before = -1; continue }
            if (last.isMouth && n > 0) before = -1
            u += hypot(kerb.x - last.x, kerb.z - last.z) * repeats
            val verge = RoadPaths.HALF_WIDTH - KERB
            var id = 0
            for (c in 0..2) {
                val out = if (c == 0) verge else if (c == 1) 0f else -RIM
                val x = kerb.x + kerb.nx * out
                val z = kerb.z + kerb.nz * out
                id = ground.vertex(tile, x, z, strip, u, if (c == 0) 0f else if (c == 1) ROAD_ACROSS[1] else ROAD_ACROSS[1] + RIM / (RoadPaths.HALF_WIDTH * 2), paint, if (c == 0) 0f else 1f, lift(x, z, if (c == 0) kerb.y - 0.03f else kerb.y))
            }
            if (before >= 0) for (c in 0..1) {
                ground.nearTriangle(before + c, id - 2 + c, before + c + 1)
                ground.nearTriangle(id - 2 + c, id - 1 + c, before + c + 1)
            }
            before = id - 2
        }
        if (material == "road") for (road in roads) ruts(road, fork)
    }

    /** The lines that wheels have worn from one arm to another */
    private fun ruts(road: Ways.Strand, fork: RoadFork) {
        val columns = RUTS.size
        if (!ground.hasRoomFor(road.size * columns)) return
        val (material, paint) = surface(false, false, road.tile)
        val strip = stripOf(material)
        val repeats = GroundBatch.repeatsPerUnit(RoadPaths.HALF_WIDTH * 2)
        val from = fork.arms.first { it.side == road.from }
        val to = fork.arms.first { it.side == road.to }
        fun depth(arm: RoadFork.Arm, i: Int) = (arm.x - road.x(i)) * (arm.x - fork.x) + (arm.z - road.z(i)) * (arm.z - fork.z)
        var u = 0f
        var before = -1
        for (i in 0 until road.size) {
            if (i > 0) u += hypot(road.x(i) - road.x(i - 1), road.z(i) - road.z(i - 1)) * repeats
            // Somewhat beyond the mouths, where they become those of the arm
            if (depth(from, i) < -0.03f || depth(to, i) < -0.03f) { before = -1; continue }
            var id = 0
            for (c in 0 until columns) {
                val side = (RUTS[c] * 2 - 1) * RoadPaths.HALF_WIDTH
                val x = road.x(i) - road.dz(i) * side
                val z = road.z(i) + road.dx(i) * side
                id = ground.vertex(road.tile, x, z, strip, u, RUTS[c], paint, if (c == 0 || c == columns - 1) 0f else 0.62f, max(0f, road.y(i) - ground.height(road.tile, x, z)) + 0.005f)
            }
            if (before >= 0) for (c in 0 until columns - 1) {
                ground.nearTriangle(before + c, before + c + 1, id - columns + 1 + c)
                ground.nearTriangle(before + c + 1, id - columns + 2 + c, id - columns + 1 + c)
            }
            before = id - columns + 1
        }
    }

    /** Several tracks that join or cross: one bed of stones for all, then the sleepers, then the rails */
    private fun trackWork(tracks: List<Ways.Strand>) {
        for (track in tracks) distantRibbon(track)
        val work = TrackWork(tracks)
        val tile = tracks[0].tile
        for (track in tracks) ballast(track, work)
        val strip = stripOf("rails")
        // The baked track has its sleepers elsewhere
        val isBaked = strip !== Prefabs.strip("rails")
        val sleeperFrom = if (isBaked) 0.27f else SLEEPER_FROM
        val sleeperWide = if (isBaked) 0.46f else SLEEPER_WIDE
        fun point(x: Float, z: Float, y: Float, u: Float, v: Float, lift: Float): Int {
            val land = ground.height(tile, x, z)
            return ground.vertex(tile, x, z, strip, u, v, PAINT, 1f, max(y, land) - land + lift)
        }
        // Where a track has none beside it, it is like any other
        for (bed in work.plain) for (c in 1 until RAIL_PLACES.size) bed(bed, { if (it == 0) RAIL_PLACES[c - 1] else RAIL_PLACES[c] }, RAIL_ACROSS[c - 1], RAIL_ACROSS[c], c == 1, c == RAIL_PLACES.size - 1, tile, strip)
        for (row in work.beds) bed(row, null, 0.36f, 0.64f, false, false, tile, strip)
        for ((n, it) in work.single().withIndex()) {
            if (!ground.hasRoomFor(4)) return
            // One out of the texture, whichever; only its middle, so that it can be as long as it needs to be
            val u = (n % 8 + sleeperFrom) / SLEEPERS
            val half = TrackWork.PITCH * sleeperWide / 2
            var first = 0
            for (c in 0..3) {
                val along = if (c < 2) -half else half
                val aside = if (c % 2 == 0) -it.left else it.right
                val x = it.x + it.dx * along - it.dz * aside
                val z = it.z + it.dz * along + it.dx * aside
                val id = point(x, z, it.y, u + if (c < 2) 0f else sleeperWide / SLEEPERS, if (c % 2 == 0) 0.36f else 0.64f, 0.009f)
                if (c == 0) first = id
            }
            ground.nearTriangle(first, first + 1, first + 2)
            ground.nearTriangle(first + 1, first + 3, first + 2)
        }
        for (rail in work.rails) if (!rail.isPlain) {
            if (!ground.hasRoomFor(rail.size * 2)) return
            var before = -1
            var u = 0f
            for (i in 0 until rail.size) {
                val x = rail.points[i * 4]
                val z = rail.points[i * 4 + 1]
                val a = max(0, i - 1) * 4
                val b = min(rail.size - 1, i + 1) * 4
                var dx = rail.points[b] - rail.points[a]
                var dz = rail.points[b + 1] - rail.points[a + 1]
                hypot(dx, dz).coerceAtLeast(1e-6f).let { dx /= it; dz /= it }
                if (i > 0) u += hypot(x - rail.points[i * 4 - 4], z - rail.points[i * 4 - 3]) * 0.6f
                val half = RAIL_SPAN * 0.1446f * rail.points[i * 4 + 3]
                // The flank that is in the shade is part of the texture: always on the same side of the track
                val id = point(x + dz * half, z - dx * half, rail.points[i * 4 + 2], u, RAIL_TOP - RAIL_SPAN, 0.011f)
                point(x - dz * half, z + dx * half, rail.points[i * 4 + 2], u, RAIL_TOP + RAIL_SPAN, 0.011f)
                if (before >= 0) {
                    ground.nearTriangle(before, before + 1, id)
                    ground.nearTriangle(before + 1, id + 1, id)
                }
                before = id
            }
        }
    }

    /** One lane of a row of sleepers, with the texture of a track. From its left end to the right one, or between [places] that are the same all along. */
    private inline fun bed(bed: TrackWork.Bed, noinline places: ((Int) -> Float)?, from: Float, to: Float, isLeftVerge: Boolean, isRightVerge: Boolean, tile: Int, strip: Prefabs.Strip) {
        if (!ground.hasRoomFor(bed.size * 2)) return
        var before = -1
        for (k in 0 until bed.size) {
            val at = k * 7
            val x = bed.sections[at]; val z = bed.sections[at + 1]; val dx = bed.sections[at + 2]; val dz = bed.sections[at + 3]
            val u = (bed.first % 64 + k * TrackWork.PER_SECTION) / SLEEPERS
            var id = 0
            for (c in 0..1) {
                val aside = if (places != null) places(c) else if (c == 0) -bed.sections[at + 5] else bed.sections[at + 6]
                val px = x - dz * aside
                val pz = z + dx * aside
                val land = ground.height(tile, px, pz)
                val isVerge = c == 0 && isLeftVerge || c == 1 && isRightVerge
                id = ground.vertex(tile, px, pz, strip, u, if (c == 0) from else to, PAINT, if (isVerge) 0f else 1f, if (isVerge) max(0f, bed.sections[at + 4] - land - 0.03f) else max(bed.sections[at + 4], land) - land + 0.009f)
            }
            if (before >= 0) {
                ground.nearTriangle(before, before + 1, id - 1)
                ground.nearTriangle(before + 1, id, id - 1)
            }
            before = id - 1
        }
    }

    /** Beside the blades with which tracks part the lever or motor that moves them, and a signal before the first of them */
    private fun furnish(track: Ways.Strand, side: Int, hasSignal: Boolean) {
        val at = if (track.from == side) 1 else track.size - 2
        if (track.isOnBridge(at) || track.isInTunnel(at)) return
        // Looking into the junction
        val way = if (track.from == side) 1f else -1f
        val dx = track.dx(at) * way
        val dz = track.dz(at) * way
        put(track.tile, "switch", track.x(at), track.z(at), track.y(at) + FURNITURE, atan2(-dz, dx), GAUGE)
        if (!hasSignal) return
        val x = track.x(at) - dx * 0.05f + dz * SIGNAL_BESIDE
        val z = track.z(at) - dz * 0.05f - dx * SIGNAL_BESIDE
        // Its arm points away from the track, as the map is seen
        put(track.tile, "signal", x, z, max(track.y(at) - 0.01f, ground.height(track.tile, x, z)), if (x < track.x(at)) PI.toFloat() else 0f, 1.25f)
    }

    /** Broken stone without a track on it */
    private fun ballast(track: Ways.Strand, work: TrackWork) {
        val columns = BED_PLACES.size
        if (!ground.hasRoomFor(track.size * columns)) return
        val strip = Materials.of(culture, era, "rail_ballast") ?: Prefabs.strip("spoil")
        val repeats = GroundBatch.repeatsPerUnit(0.15f)
        var u: Float
        val gone = FloatArray(track.size)
        var first = 0
        for (i in 0 until track.size) {
            if (i > 0) gone[i] = gone[i - 1] + hypot(track.x(i) - track.x(i - 1), track.z(i) - track.z(i - 1))
            u = gone[i] * repeats
            for (c in 0 until columns) {
                val isVerge = c == 0 || c == columns - 1
                val x = track.x(i) - track.dz(i) * BED_PLACES[c]
                val z = track.z(i) + track.dx(i) * BED_PLACES[c]
                val land = ground.height(track.tile, x, z)
                val id = ground.vertex(track.tile, x, z, strip, u, BED_ACROSS[c], BALLAST, if (isVerge) 0f else 1f, if (isVerge) max(0f, track.y(i) - land - 0.03f) else max(track.y(i), land) - land + 0.007f)
                if (i == 0 && c == 0) first = id
            }
        }
        // Plain track brings its own
        val own = work.rails.filter { it.isPlain && it.side == 1 && work.routes[it.route].strand === track }
        for (i in 0 until track.size - 1) if ((!track.isOnBridge(i) || !track.isOnBridge(i + 1)) && !(track.isInTunnel(i) && track.isInTunnel(i + 1)) && own.none { it.from < gone[i] - 0.005f && it.to > gone[i + 1] + 0.005f }) for (c in 0 until columns - 1) {
            val a = first + i * columns + c
            ground.nearTriangle(a, a + 1, a + columns)
            ground.nearTriangle(a + 1, a + columns + 1, a + columns)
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
                if (max(heights[i], heights[i + 1]) < HEAP || strand.isOnBridge(i) || strand.isOnBridge(i + 1)) continue
                val a = first + i * 2
                ground.nearTriangle(a, a + 1, a + 2)
                ground.nearTriangle(a + 1, a + 3, a + 2)
            }
        }
    }

    /** On a slope: a wall that carries the way where the land falls away beside it, and one at the foot of the slope where that rises. Nobody built them for the first roads. */
    private fun retain(strand: Ways.Strand, all: List<Ways.Strand>) {
        if (era == 0 || isLeftover(strand)) return
        val route = TrackWork.Route(strand)
        val count = (route.length / WALL_PIECE).roundToInt()
        if (count < WALL_RUN) return
        val beside = if (strand.isRail) 0.092f else 0.108f
        val length = route.length / count
        for (side in intArrayOf(-1, 1)) {
            val places = FloatArray(count) { beside }
            // By how much the land is higher beside the way, or lower. 0 if it is neither, or something is in the way
            val rises = FloatArray(count) { n ->
                route.goTo((n + 0.5f) * length)
                if (route.isHidden || strand.isOnBridge(min(strand.size - 1, n * strand.size / count)) || strand.isInTunnel(min(strand.size - 1, n * strand.size / count))) return@FloatArray 0f
                fun rise(out: Float) = ground.height(strand.tile, route.x - route.dz * side * out, route.z + route.dx * side * out) - route.y
                // Where the slope begins
                var out = beside
                while (out < FARTHEST_WALL && abs(rise(out)) < 0.012f) out += 0.01f
                val x = route.x - route.dz * side * out
                val z = route.z + route.dx * side * out
                if (out >= FARTHEST_WALL || all.any { it !== strand && CityPlan.laneDistance(linesOf(it), x, z) < beside + 0.03f }) return@FloatArray 0f
                places[n] = out
                // and how much higher or lower it is a step further
                rise(out + 0.055f).let { if (abs(it) < (if (it < 0f) LEAST_FALL else LEAST_RISE)) 0f else it }
            }
            var n = 0
            while (n < count) {
                var end = n
                while (end < count && rises[end] != 0f && (rises[end] > 0f) == (rises[n] > 0f)) end++
                if (end - n >= WALL_RUN) for (i in n until end) {
                    val isCut = rises[i] > 0f
                    val model = Prefabs[Works.MODELS.find(if (isCut) "revetment" else "retaining", culture, era) ?: return] ?: return
                    route.goTo(i * length)
                    val before = route.y
                    route.goTo((i + 1) * length)
                    val slope = (route.y - before) / length
                    route.goTo((i + 0.5f) * length)
                    // In line with those before and after it
                    val away = (places[max(n, i - 1)] + 2 * places[i] + places[min(end - 1, i + 1)]) / 4
                    val outX = -route.dz * side
                    val outZ = route.dx * side
                    // The open side of the model is its +z: away from the way if that is carried, towards it at the foot of a slope
                    val facing = if (isCut) -1f else 1f
                    val high = if (isCut) ((rises[i] + 0.012f) / 0.066f).coerceIn(0.45f, 1.5f) else ((0.035f - rises[i]) / 0.12f).coerceIn(0.45f, 1.7f)
                    val turn = atan2(outX * facing, outZ * facing)
                    // Along its own x the way goes up or down, whichever way the model is turned
                    val along = cos(turn) * route.dx - sin(turn) * route.dz
                    buildings.add(model, grid.x[strand.tile] + route.x + outX * away, route.y + 0.004f, grid.z[strand.tile] + route.z + outZ * away, turn, Tints.PLAIN, length / WALL_PIECE * 1.04f, high, 1f, isCasting = false, slope = if (along > 0f) slope else -slope)
                }
                n = max(end, n + 1)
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

    /** Of physical materials, where the culture has one for it */
    private fun stripOf(material: String, era: Int = this.era) = when (material) {
        "rails" -> Materials.of(culture, era, "rail")
        "stoneroad" -> Materials.of(culture, era, "road_paved")
        "road" -> Materials.of(culture, era, "road")
        "asphalt" -> Materials.of(culture, era, "road_asphalt")
        else -> null
    } ?: Prefabs.strip(material)

    /** Material and colour of a way */
    private fun surface(isRail: Boolean, isTrack: Boolean, tile: Int, era: Int = this.era): Pair<String, Paint> {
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
    private fun buffer(strand: Ways.Strand) = put(strand.tile, "buffer", strand.x(0), strand.z(0), strand.y(0) + FURNITURE, atan2(-strand.dz(0), strand.dx(0)), GAUGE)

    /** Drawn by one of the two tiles, or by the only one that is known */
    private fun bridge(tile: Int, side: Int) {
        val beside = grid.neighbors[tile * 6 + side]
        if (beside < tile && ways.kind(beside) != WayKind.None) return
        if (ways.isFord(tile, side)) put(tile, "ford", NEIGHBOR_X[side] / 2, NEIGHBOR_Z[side] / 2, Bridges.WATERLINE, atan2(-NEIGHBOR_Z[side], NEIGHBOR_X[side]), 1f)
        val bridge = ways.bridge(tile, side) ?: return
        val isRail = ways.isRail(tile, side)
        // Whoever knows more about it has built it
        val era = max(era, eraOf(beside) ?: era)
        val dx = NEIGHBOR_X[side] / HexGrid3D.SQRT3
        val dz = NEIGHBOR_Z[side] / HexGrid3D.SQRT3
        val turn = atan2(-dz, dx)
        for (it in Bridges.pieces(bridge, Bridges.typeOf(isRail, era, culture), era)) {
            var prefab = Prefabs["works/${it.name}"] ?: Prefabs[Works.MODELS.find(it.name, culture, era) ?: continue] ?: continue
            if (Materials.isOn) for (way in SURFACES) if (it.name.startsWith("deck-$way")) prefab = prefab.resurfaced(Prefabs.strip(way), stripOf(way, era))
            buildings.add(prefab, grid.x[tile] + NEIGHBOR_X[side] / 2 + dx * it.at, it.y, grid.z[tile] + NEIGHBOR_Z[side] / 2 + dz * it.at,
                if (it.turned) turn + PI.toFloat() else turn, Tints.PLAIN, it.stretch, it.stretchY, it.stretchZ, isCasting = false, slope = it.slope)
        }
        val posts = max(1, ((bridge.waterTo - bridge.waterFrom) / 0.09f).toInt())
        for (i in 0..posts) {
            val at = bridge.waterFrom + (bridge.waterTo - bridge.waterFrom) * i / posts
            buildings.cast(grid.x[tile] + NEIGHBOR_X[side] / 2 + dx * at, grid.z[tile] + NEIGHBOR_Z[side] / 2 + dz * at, if (isRail) 0.055f else 0.075f, bridge.height(at))
        }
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
        if (at > 1 && at < rail.size - 2) put(rail.tile, "crossing", rail.x(at), rail.z(at), rail.y(at) + FURNITURE, atan2(-rail.dz(at), rail.dx(at)), GAUGE)
    }

    companion object {
        private const val OVERLAP = 0.003f
        /** Of ways, as strips of the atlas */
        private val SURFACES = arrayOf("rails", "stoneroad", "road", "asphalt")
        /** With so much land above it a way is inside of the mountain, and must not lie on the slope over it */
        private const val BURIED = 0.10f
        private const val FORECOURT_STEPS = 10
        /** Radius of the place before the door of something large */
        private const val DOOR = 0.15f
        /** Length over which one kind of road turns into another */
        private const val CHANGE = 0.34f
        /** Length over which a road that just stops wears out */
        private const val WORN = 0.48f
        /** Corners of a turning place, and what part of a road's surface has no lines */
        private const val ROUND = 18
        private const val PLAIN = 0.42f
        /** Of a place where carts turn */
        private val EARTHEN = Paint(0.78f, 0.66f, 0.50f)
        private val GRAVEL = Paint(0.80f, 0.77f, 0.72f)
        private val ROAD_ACROSS = floatArrayOf(0f, 0.16f, 0.84f, 1f)
        private val ROAD_PLACES = FloatArray(4) { (ROAD_ACROSS[it] * 2 - 1) * RoadPaths.HALF_WIDTH }
        /** Edge of the ballast, ends of the sleepers, rails */
        private val RAIL_ACROSS = floatArrayOf(0f, 0.16f, 0.29f, 0.705f, 0.84f, 1f)
        private val RAIL_PLACES = floatArrayOf(-0.085f, -0.058f, -0.030f, 0.030f, 0.058f, 0.085f)
        private val BED_PLACES = floatArrayOf(-0.085f, -0.064f, 0f, 0.064f, 0.085f)
        /** As large as the stones of plain track, turning around in the middle */
        private val BED_ACROSS = floatArrayOf(0.13f, 0.34f, 0.98f, 0.34f, 0.13f)
        private val PAINT = Paint(1f, 1f, 1f)
        /** Makes of [RoadPaths.HALF_WIDTH] the road without its verge, as in [ROAD_ACROSS] */
        private const val KERB = RoadPaths.HALF_WIDTH * 0.68f
        /** How much of the inside of a fork's corner is drawn like the side of a road */
        private const val RIM = 0.030f
        /** How wide a strip of the atlas lies on a place where roads meet */
        private const val AREA_STRIP = 0.23f
        /** Columns of the part of a road that wheels have worn */
        private val RUTS = floatArrayOf(0.20f, 0.30f, 0.70f, 0.80f)
        /** The bed of plain track, as the texture of it has it */
        private val BALLAST = Paint(0.93f, 0.945f, 0.98f)
        /** In the texture of a track, as shares of the distance between sleepers: where one begins, and how wide it is */
        private const val SLEEPER_FROM = 0.20f
        private const val SLEEPER_WIDE = 0.475f
        /** The same, across it: the middle of a rail, and half of what belongs to it */
        private const val RAIL_TOP = 0.3062f
        private const val RAIL_SPAN = 0.042f
        private val ON_SAND = Paint(0.74f, 0.66f, 0.58f)
        private val BROKEN_STONE = Paint(0.80f, 0.86f, 0.98f)
        private val EARTH = Paint(0.74f, 0.74f, 0.52f)
        private val CHURNED = Paint(0.56f, 0.47f, 0.38f)
        /** Less than this above the land needs no bank */
        private const val HEAP = 0.015f
        /** Length of a piece of retaining wall, how many make one worth building, and how much lower or higher the land has to be */
        private const val WALL_PIECE = 0.1f
        private const val WALL_RUN = 3
        private const val LEAST_FALL = 0.046f
        private const val FARTHEST_WALL = 0.21f
        private const val LEAST_RISE = 0.045f
        private const val PATCH = 11
        /** In one repeat of the atlas */
        private const val SLEEPERS = 64f
        private const val SCALE = 1.35f
        /** From the middle of a track to a signal */
        private const val SIGNAL_BESIDE = 0.125f
        /** Of the rails above the height of a way, as in tools/tracks3d/track.py; and where the ground of furniture modelled for them lies */
        const val RAIL_LEVEL = 0.0225f
        private const val LOOSE_END = 0.10f
        /** So far before its end a street of stone stops that leads nowhere: at the gate, if there is one */
        private const val LAST_STONE = 0.17f
        private const val FURNITURE = 0.0160f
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
