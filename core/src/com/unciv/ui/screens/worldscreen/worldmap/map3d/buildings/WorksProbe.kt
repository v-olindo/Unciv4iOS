package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import kotlin.math.hypot
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowCasters
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField

/** Builds single improvements without a screen, for tests and for keeping count of what they cost */
object WorksProbe {
    class Built(val near: Int, val far: Int, val ground: Int, val fingerprint: List<Int>)

    val lands = Works.Land.entries.map { it.name }

    /** A barbarian camp or, with [shore] null, ancient ruins. [before] is built first by the same hands, and not counted. */
    fun buildWild(grid: HexGrid3D, field: TerrainField, tile: Int, land: String, shore: Int?, before: String? = null): Built {
        val site = Site(grid, field).apply { moveTo(tile) }
        val buildings = BuildingBatch(ShadowCasters())
        val ground = GroundBatch(field, grid)
        val works = Works(site, buildings, ground, Countryside(grid, field))
        if (before != null) works.build(before, null, "EastAsia", 5, Tints.PLAIN, isDesert = false, isPillaged = false) { _, _, _, _ -> }
        val (nearBefore, farBefore) = buildings.measure()
        val (groundBefore, _) = ground.measure()
        site.moveTo(tile)
        works.taken.clear()
        var trees = 0
        if (shore != null) works.encampment(Works.Land.valueOf(land), shore)
        else works.ancientRuins(Works.Land.valueOf(land)) { x, y, z, size -> trees = trees * 31 + (x + y * 3 + z * 7 + size).toRawBits() }
        val (near, far, look) = buildings.measure()
        val (triangles, lie) = ground.measure()
        return Built(near - nearBefore, far - farBefore, triangles - groundBefore, listOf(look, lie, trees))
    }

    /** Corners of all moving parts of an improvement at a moment, as they go to the graphics card */
    fun movingParts(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, resource: String?, culture: String, era: Int, isPillaged: Boolean, times: List<Float>, isWorked: Boolean = true): List<Int> {
        // As TileDecorator does
        val buildings = BuildingBatch(ShadowCasters()).apply { if (isPillaged) charring = 0.80f }
        val works = Works(Site(grid, field).apply { moveTo(tile) }, buildings, GroundBatch(field, grid), Countryside(grid, field))
        works.isWorked = isWorked
        works.improvementOf = { improvement }
        works.build(improvement, resource, culture, era, Tints.PLAIN, isDesert = false, isPillaged = isPillaged) { _, _, _, _ -> }
        if (works.movers.isEmpty()) return emptyList()
        val writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX)
        return times.map { time ->
            writer.clear()
            for (mover in works.movers) mover.write(writer, time, 0f)
            writer.fingerprint()
        }
    }

    /**
     *  Fields of a tile, as far as the land allows them.
     *  @return Corners of all plots in use, x and z in turn, in world coordinates close to the tile
     */
    fun plots(grid: HexGrid3D, field: TerrainField, tile: Int, improvementOf: (Int) -> String?): List<List<Float>> {
        val country = Countryside(grid, field)
        val ground = GroundBatch(field, grid)
        val works = Works(Site(grid, field).apply { moveTo(tile) }, BuildingBatch(ShadowCasters()), ground, country)
        works.improvementOf = improvementOf
        val fields = Fields(Site(grid, field).apply { moveTo(tile) }, works, ground, country)
        return country.plotsOf(tile).mapNotNull { fields.fitting(it) }.map { plot -> (0 until 8).map { if (it % 2 == 0) plot.x[it / 2] else plot.z[it / 2] } }
    }

    class Canal(val wayOut: Int, val ends: List<List<Float>>)

    /** Canals through all tiles where [isFarm]: the side they lead to, or -1, and x and z of both ends of all parts, relative to the middle of the tile; feeders and ponds are left out */
    fun canals(grid: HexGrid3D, field: TerrainField, isFarm: (Int) -> Boolean): List<Canal> {
        val irrigation = Countryside(grid, field).irrigation!!
        return (0 until grid.size).map { tile ->
            val ditches = irrigation.ditches(tile, isFarm).filter { it.kind == Irrigation.Kind.Canal || it.kind == Irrigation.Kind.Mouth }
            Canal(irrigation.wayOut(tile), ditches.map { listOf(it.x0, it.z0, it.x1, it.z1) })
        }
    }

    /** Something on a road or a railway. [places]: x, y and z of its middle at each moment asked for, null while it is hidden. */
    class Vehicle(val isTrain: Boolean, val places: List<Triple<Float, Float, Float>?>)
    /** A piece of road or railway with x, z, the direction and the height of each point, in world coordinates close to its tile */
    class Piece(val tile: Int, val isRail: Boolean, val from: Int, val to: Int, val points: List<List<Float>>)

    private fun ways(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>, broken: Set<Int> = emptySet()) =
        Ways(grid, field, broken::contains) { if (it in cities) WayKind.City else if (it in rails) WayKind.Rail else if (it in roads) WayKind.Road else WayKind.None }
            .also { ways -> field.groundworks = Earthworks(grid).apply { update(ways, field) {} } }

    /** One stretch of a road, a railway or a trodden track in the open: how steep it is at most, and how much higher it comes than the higher one of its ends */
    class Climb(val tile: Int, val kind: String, val slope: Float, val rise: Float)

    /** All of them on a map. [kinds]: by tile "Road", "Rail", "City" or nothing. [isWorked]: where somebody has a yard */
    fun climbs(grid: HexGrid3D, field: TerrainField, kinds: List<String?>, isWorked: (Int) -> Boolean): List<Climb> {
        fun all(kind: String) = kinds.indices.filter { kinds[it] == kind }.toSet()
        val ways = ways(grid, field, all("City"), all("Road"), all("Rail"))
        val found = ArrayList<Climb>()
        fun add(tile: Int, kind: String, points: List<FloatArray>) {
            var slope = 0f
            for ((a, b) in points.zipWithNext()) slope = maxOf(slope, kotlin.math.abs(b[1] - a[1]) / hypot(b[0] - a[0], b[2] - a[2]).coerceAtLeast(0.02f))
            found.add(Climb(tile, kind, slope, points.maxOf { it[1] } - maxOf(points[0][1], points.last()[1])))
        }
        val tracks = Tracks(grid, field, ways, isWorked)
        val sample = TerrainField.Sample()
        for (tile in kinds.indices) {
            if (kinds[tile] == "Road" || kinds[tile] == "Rail") for (strand in ways.strands(tile)) {
                // Inside of a hill nobody sees it
                var points = ArrayList<FloatArray>()
                for (i in 0..strand.size) if (i < strand.size && !strand.isInTunnel(i) && !strand.isOnBridge(i)) points.add(floatArrayOf(strand.x(i), strand.y(i), strand.z(i))) else {
                    if (points.size > 1) add(tile, if (strand.isRail) "rail" else "road", points)
                    points = ArrayList()
                }
            }
            if (isWorked(tile)) for (track in tracks.from(tile, 0f, 0.12f)) {
                val points = ArrayList<FloatArray>()
                for ((a, b) in track.zipWithNext()) for (i in 0..4) {
                    val x = a[0] + (b[0] - a[0]) * i / 5
                    val z = a[1] + (b[1] - a[1]) * i / 5
                    val worldX = grid.wrapNear(grid.x[tile] + x, (grid.minX + grid.maxX) / 2)
                    val there = grid.tileAt(worldX, grid.z[tile] + z)
                    if (there >= 0) points.add(floatArrayOf(x, field.surfaceHeight(there, grid.wrapNear(worldX, grid.x[there]), grid.z[tile] + z, sample), z))
                }
                add(tile, "track", points)
            }
        }
        return found
    }

    /** Unpacks every model there is. @return the most bytes that were unpacked at any time, the limit, and whether the first was packed away meanwhile and came back the same */
    fun unpackAll(): Triple<Int, Int, Boolean> {
        Prefabs.forget()
        val first = Prefabs[Prefabs.names().first { it.endsWith("/palace@=1") }]!!
        val before = first.near
        val most = Prefabs.names().maxOf { name ->
            Prefabs[name]!!.let { check(it.near.x.isNotEmpty() && it.far.x.isNotEmpty()) { "$name is empty" } }
            Prefabs.unpackedBytes
        }
        val after = first.near
        return Triple(most, Prefabs.MOST_UNPACKED, after !== before && after.x.contentEquals(before.x) && after.uv.contentEquals(before.uv) && after.indices.contentEquals(before.indices))
    }

    /** Every model with how many faces it has from afar and from high above, and whether these are in order */
    fun faces(): List<Triple<String, Pair<Int, Int>, Boolean>> = Prefabs.names().map { name ->
        val prefab = Prefabs[name]!!
        Triple(name, prefab.far.indices.size / 3 to prefab.distant.indices.size / 3, prefab.distant.indices.all { (it.toInt() and 0xFFFF) < prefab.distant.x.size })
    }

    /** Sea lanes between harbours of one owner, as places in the world, and where ships are at some moments; null while one lies in a harbour */
    fun shipping(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, ice: Set<Int>, times: List<Float>, eraNumber: Int = 5): Pair<List<List<Pair<Float, Float>>>, List<Pair<Float, Float>?>> {
        val traffic = Traffic(grid)
        traffic.update(ways(grid, field, cities, emptySet(), emptySet()), isSea = { field.isWater(it) && it !in ice }) { Traffic.Town("NorthEurope", Eras.shown(eraNumber), "Us") }
        while (!traffic.isComplete) traffic.advance(100)
        return traffic.shownLanes.map { line -> List(line.size / 5) { line[it * 5] to line[it * 5 + 2] } } to
            traffic.all.flatMap { ship -> times.map { time ->
                ship.find(ship.distance(time))
                if (ship.isHidden(time)) null else ship.foundX to ship.foundZ
            } }
    }

    /** Whose harbours are open at each step, one after another on the same map. @return how many sea lanes there are after each, or null where traffic has given up */
    fun harboursOverTime(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, steps: List<Set<Int>>, failsAt: Int = -1): List<Int?> {
        val traffic = Traffic(grid)
        val ways = ways(grid, field, cities, emptySet(), emptySet())
        return steps.mapIndexed { n, open ->
            traffic.update(ways, isSea = { if (n == failsAt) error("A test") else field.isWater(it) }) { Traffic.Town("NorthEurope", 3, if (it in open) "Us" else null) }
            // Changes come while it is still looking
            traffic.advance(0)
            for (i in 0..grid.size) if (!traffic.isComplete) traffic.advance(100)
            if (traffic.hasFailed) null else traffic.shownLanes.size
        }
    }

    /** @param nations Whose each city is
     *  @param capitals Those where ships from abroad can land
     *  @return the first and the last city of each lane, and how many ships fly the flag of each nation */
    fun overseas(grid: HexGrid3D, field: TerrainField, nations: Map<Int, String>, ports: Set<Int>, capitals: Set<Int>, home: String?, partners: List<String>): Pair<List<Pair<Int, Int>>, Map<String, Int>> {
        val flags = nations.values.distinct().associateWith { Tints(Paint(1f, 1f, 1f), Paint(1f, 1f, 1f), Paint(1f, 0f, 0f), Paint(1f, 0f, 0f)) }
        val traffic = Traffic(grid)
        traffic.update(ways(grid, field, nations.keys, emptySet(), emptySet()), isSea = { field.isWater(it) }, trade = home?.let { Traffic.Trade(it, partners) }) { tile ->
            nations[tile]?.let { Traffic.Town("NorthEurope", 3, port = if (tile in ports) it else null, roads = if (tile in capitals) it else null, flag = flags.getValue(it)) }
        }
        for (i in 0..grid.size) if (!traffic.isComplete) traffic.advance(100)
        fun cityAt(x: Float, z: Float) = nations.keys.minByOrNull { hypot(grid.wrapNear(x, grid.x[it]) - grid.x[it], z - grid.z[it]) }!!
        return traffic.shownLanes.map { cityAt(it[0], it[2]) to cityAt(it[it.size - 5], it[it.size - 3]) } to flags.mapValues { (_, flag) -> traffic.all.count { it.tints === flag } }
    }

    fun traffic(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>, era: Int, times: List<Float>, broken: Set<Int> = emptySet()): List<Vehicle> {
        val traffic = Traffic(grid)
        traffic.update(ways(grid, field, cities, roads, rails, broken)) { Traffic.Town("NorthEurope", era) }
        while (!traffic.isComplete) traffic.advance(100)
        return traffic.all.map { vehicle -> Vehicle(vehicle.isTrain, times.map { time ->
            vehicle.find(vehicle.distance(time))
            if (vehicle.isHidden(time)) null else Triple(vehicle.foundX, vehicle.foundY, vehicle.foundZ)
        }) }
    }

    /** Every bridge from both of its tiles. For its end on the tile: how high it is and how high the ground there, how steep it is, and the steepest piece of what leads up to it where that is heaped up */
    class Crossing(val tile: Int, val side: Int, val deck: Float, val bank: Float, val otherDeck: Float, val steepness: Float, val ramp: Float)

    fun crossings(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>): List<Crossing> {
        val ways = ways(grid, field, cities, roads, rails)
        val sample = TerrainField.Sample()
        return (0 until grid.size).flatMap { tile -> (0 until 6).filter { ways.isRail(tile, it) || ways.isRoad(tile, it) }.mapNotNull { side ->
            val bridge = ways.bridge(tile, side) ?: return@mapNotNull null
            val share = 0.5f - (Ways.BRIDGE + 0.05f) / HexGrid3D.SQRT3
            val x = HexGrid3D.NEIGHBOR_X[side] * share
            val z = HexGrid3D.NEIGHBOR_Z[side] * share
            fun land(x: Float, z: Float) = field.surfaceHeight(tile, grid.x[tile] + x, grid.z[tile] + z, sample)
            var ramp = 0f
            for (strand in ways.strands(tile)) if (strand.to == side || strand.from == side) for (i in 1 until strand.size) if (!strand.isOnBridge(i) && !strand.isOnBridge(i - 1)) {
                val isHeaped = (i - 1..i).all { strand.y(it) > land(strand.x(it), strand.z(it)) + 0.03f }
                if (isHeaped) ramp = maxOf(ramp, kotlin.math.abs(strand.y(i) - strand.y(i - 1)) / kotlin.math.hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1)))
            }
            Crossing(tile, side, bridge.near, land(x, z), bridge.far, kotlin.math.abs(bridge.far - bridge.near) / (2 * Ways.BRIDGE), ramp)
        } }
    }

    /** A way on a hill: [summit] is the least distance to its top outside of tunnels, [steepest] its slope, [step] the most the ground beside and under it differs from its bed, [tunnel] how many points are inside, [depth] of the deepest cut, [below] how far under the top it is where it comes closest */
    class Pass(val tile: Int, val isRail: Boolean, val summit: Float, val steepest: Float, val step: Float, val tunnel: Int, val depth: Float, val isEven: Boolean, val topAt: Float, val ways: Int, val below: Float)

    fun passes(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>): List<Pass> {
        val ways = ways(grid, field, cities, roads, rails)
        val sample = TerrainField.Sample()
        return (0 until grid.size).filter { field.isHill(it) && it !in cities }.flatMap { tile ->
            var top = -1f; var low = 9f; var topX = 0f; var topZ = 0f
            for (u in -10..10) for (v in -10..10) {
                val x = u * 0.0625f; val z = v * 0.0625f
                if (x * x + z * z > 0.6f * 0.6f) continue
                val height = field.naturalHeight(tile, grid.x[tile] + x, grid.z[tile] + z, sample)
                if (height > top) { top = height; topX = x; topZ = z }
                low = minOf(low, height)
            }
            ways.strands(tile).map { strand ->
                var summit = 9f; var steepest = 0f; var step = 0f; var tunnel = 0; var depth = 0f
                for (i in 0 until strand.size) {
                    if (strand.isInTunnel(i)) { tunnel++; continue }
                    val isLeaving = intArrayOf(strand.from, strand.to).any { it >= 0 && kotlin.math.hypot(strand.x(i) - HexGrid3D.NEIGHBOR_X[it] / 2, strand.z(i) - HexGrid3D.NEIGHBOR_Z[it] / 2) < 0.35f }
                    if (!isLeaving) summit = minOf(summit, kotlin.math.hypot(strand.x(i) - topX, strand.z(i) - topZ))
                    if (strand.isOnBridge(i)) continue
                    if (i > 0) steepest = maxOf(steepest, kotlin.math.abs(strand.y(i) - strand.y(i - 1)) / kotlin.math.hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1)))
                    if (i in 2 until strand.size - 2) for (side in listOf(-0.08f, 0f, 0.08f)) step = maxOf(step, kotlin.math.abs(field.surfaceHeight(tile, grid.x[tile] + strand.x(i) - strand.dz(i) * side, grid.z[tile] + strand.z(i) + strand.dx(i) * side, sample) - strand.y(i)))
                    depth = maxOf(depth, field.naturalHeight(tile, grid.x[tile] + strand.x(i), grid.z[tile] + strand.z(i), sample) - strand.y(i))
                }
                Pass(tile, strand.isRail, summit, steepest, step, tunnel, depth, top - low < 0.14f, kotlin.math.hypot(topX, topZ), ways.strands(tile).size,
                    (0 until strand.size).filter { !strand.isInTunnel(it) }.minByOrNull { kotlin.math.hypot(strand.x(it) - topX, strand.z(it) - topZ) }?.let { top - strand.y(it) } ?: 9f)
            }
        }
    }

    /** All that is drawn of roads and railways */
    fun pieces(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>): List<Piece> {
        val ways = ways(grid, field, cities, roads, rails)
        return (0 until grid.size).flatMap { tile ->
            if (tile in cities) (0 until 6).filter { ways.isRail(tile, it) || ways.isRoad(tile, it) }.flatMap { ways.intoCity(tile, it, 0.45f) } else ways.strands(tile)
        }.map { strand -> Piece(strand.tile, strand.isRail, strand.from, strand.to, List(strand.size) { listOf(grid.x[strand.tile] + strand.x(it), grid.z[strand.tile] + strand.z(it), strand.dx(it), strand.dz(it), strand.y(it), if (strand.isInTunnel(it)) 1f else 0f) }) }
    }

    /** Where the buildings of an improvement stand, from the middle of its tile, x and z in turn; null if there is no model for it */
    fun buildingsOf(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, culture: String, era: Int): List<Pair<Float, Float>>? {
        val works = Works(Site(grid, field).apply { moveTo(tile) }, BuildingBatch(ShadowCasters()), GroundBatch(field, grid), Countryside(grid, field))
        works.improvementOf = { improvement }
        if (!works.build(improvement, null, culture, era, Tints.PLAIN, isDesert = false, isPillaged = false) { _, _, _, _ -> }) return null
        return works.taken.map { it.x to it.z }
    }

    /** How many of the things on a tile stand on a road through it, and how many there are; null if there is no model for it */
    fun onRoad(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, culture: String, era: Int, roads: Set<Int>): Pair<Int, Int>? {
        val ways = ways(grid, field, emptySet(), roads, emptySet())
        val works = Works(Site(grid, field).apply { moveTo(tile) }, BuildingBatch(ShadowCasters()), GroundBatch(field, grid), Countryside(grid, field))
        works.improvementOf = { improvement }
        works.roads = ways.strands(tile).flatMap { strand -> List(strand.size) { floatArrayOf(strand.x(it), strand.z(it)) } }
        if (!works.build(improvement, null, culture, era, Tints.PLAIN, isDesert = false, isPillaged = false) { _, _, _, _ -> }) return null
        return works.taken.count { box -> works.roads.any { box.touches(it[0], it[1], 0.05f) } } to works.taken.size
    }

    /** @return null if there is no model for it */
    fun build(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, resource: String?, culture: String, era: Int, isDesert: Boolean = false, isPillaged: Boolean = false, progress: Float = 1f): Built? {
        val site = Site(grid, field).apply { moveTo(tile) }
        val buildings = BuildingBatch(ShadowCasters())
        val ground = GroundBatch(field, grid)
        val works = Works(site, buildings, ground, Countryside(grid, field))
        works.progress = progress
        works.improvementOf = { improvement }
        var trees = 0
        if (!works.build(improvement, resource, culture, era, Tints.PLAIN, isDesert, isPillaged) { x, y, z, size -> trees = trees * 31 + (x + y * 3 + z * 7 + size).toRawBits() }) return null
        val (near, far, look) = buildings.measure()
        val (triangles, lie) = ground.measure()
        return Built(near, far, triangles, listOf(look, lie, trees))
    }
}
