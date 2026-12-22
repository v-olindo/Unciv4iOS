package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.JsonReader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CulturalModels
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.GroundBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefab
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefabs
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Tints
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.view.ForeignCityView
import kotlin.math.PI
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 *  Cities. How one looks follows from who built it (culture), how old it is (era), how large it is (population), what has been built in it and
 *  the land it stands on. [CityPlan] says where things go; the buildings themselves are [Prefabs].
 */
internal class CityBuilder(private val site: Site, private val props: PropBuilder, private val buildings: BuildingBatch, private val ground: GroundBatch) {
    private val random get() = site.random

    /**
     *  @param walls,roofs Each house takes one at random; the first roof is the usual one
     *  @param bend How crooked the streets are
     */
    private class Style(
        val walls: List<Paint>, val roofs: List<Paint>, val bend: Float, val floor: String, val floorPaint: Paint, val trees: List<String>,
        /** Of the industrial age, if walls change by then */
        val brick: List<Paint> = emptyList()
    )

    /** Where roads into the city end: at its edge, by direction */
    var roadsFrom: (Float) -> Float = { 0f }
        private set

    /** @param roadSides Sides of the tile that roads lead to */
    fun build(city: ForeignCityView, roadSides: List<Int>) {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val style = STYLES.getValue(culture)
        val era = city.owningCiv().getEraNumber()
        val population = city.getPopulationCount()
        val first = Paint(city.getNationOuterColor())
        val second = Paint(city.getCivInnerColor())
        val wonders = Wonders.of(city)
        val owned = city.getCity().cityConstructions.getBuiltBuildings().flatMap { listOfNotNull(it.name, it.replaces) }.toSet()
        val set = CulturalModels(culture, era)
        val old = CulturalModels(culture, min(era, 5))

        val centre = set["centre"]!!
        // Larger than life: from afar it tells one city from another
        val centreScale = if (city.isCapital()) 1.32f else 1.14f
        val turn = turnOf(site.tile)
        val isWalled = hasWalls(city) && era < 5
        val plan = CityPlan(
            random, population, CityPlan.Size("centre", centre.width * centreScale, centre.depth * centreScale), CENTRE_Z,
            // Towers rise in the middle, among and before the houses of old
            (if (era < 6) HOUSES.map { set[it]!! } else HOUSES.take(if (population < 20) 3 else 2).map { old[it]!! } + TOWERS.map { set[it]!! })
                .map { CityPlan.Size(it.name, it.width * HOUSE_SCALE, it.depth * HOUSE_SCALE) }, style.bend, turn, isWalled, roadSides, if (era < 6) 0f else min(0.42f, population / 80f), costOfLiving(), ::isLand
        )
        for (slot in wonders.indices) plan.reserve(WONDER_X[slot], WONDER_Z[slot], 0f, 0.40f, 0.38f)
        val civic = ArrayList<Pair<Prefab, FloatArray>>()
        for ((prefab, names) in CIVIC) {
            if (names.none { it in owned }) continue
            if (civic.size == MAX_CIVIC) break
            val model = set[prefab] ?: Prefabs["works/$prefab"] ?: continue
            plan.place(model.width * CIVIC_SCALE, model.depth * CIVIC_SCALE)?.let { civic.add(model to it) }
        }
        plan.settle()
        roadsFrom = if (isWalled) { angle -> plan.reach(angle) - 0.03f } else plan::squareEdge

        pave(plan, style, turn, isWalled, era, farmedReach(population))
        val plain = Tints(style.walls[0], style.roofs[0], first, second)
        put(centre, 0f, CENTRE_Z, turn, plain, centreScale, centreScale * 1.10f)
        for ((model, at) in civic) put(model, at[0], at[1], at[2], plain, CIVIC_SCALE)
        for ((slot, wonder) in wonders.withIndex()) put(Wonders.model(wonder)!!, WONDER_X[slot], WONDER_Z[slot], 0f, plain)
        for (lot in plan.lots) {
            val tone = site.between(0.88f, 1.08f)
            val roof = style.roofs[if (site.chance(0.55f)) 0 else random.nextInt(style.roofs.size)]
            val isTower = lot.house.name.startsWith("common/")
            val walls = if (isTower) MODERN_WALLS else if (era in 4..5 && style.brick.isNotEmpty()) style.brick else style.walls
            val tints = Tints(walls.random(random).shade(tone), roof.shade(site.between(0.84f, 1.10f)), first, second)
            // Towers rise towards the middle, the higher the larger the city is
            val height = if (isTower) site.between(0.62f, 0.86f) + (0.45f + min(population, 40) * 0.012f) * (1 - lot.rank) else site.between(0.88f, 1.06f) + 0.10f * (1 - lot.rank)
            put(Prefabs[lot.house.name]!!, lot.x, lot.z, lot.turn, tints, HOUSE_SCALE * lot.scaleX, HOUSE_SCALE * height, HOUSE_SCALE * lot.scaleZ, standIn = if (isTower || lot.rank < 0.4f) null else standIn(culture))
        }
        if (isWalled) walls(plan, set, plain, turn)
        hinterland(plan, population, set, plain, turn, isWalled)
        trees(plan, style)
        for (garden in plan.gardens) patch(garden.x, garden.z, garden.turn, garden.halfWidth * 2, garden.halfDepth * 2, Prefabs.strip(if (site.chance(0.6f)) "garden" else "crops"), WHITE)
        if ("Aqueduct" in owned && culture == "Mediterranean" && era in 1..3) aqueduct(plan, set, plain)
        harbour(set, plain, hasHarbor = "Harbor" in owned || "Seaport" in owned || "Lighthouse" in owned || population > 5, hasLight = "Lighthouse" in owned)
    }

    private fun isLand(localX: Float, localZ: Float): Boolean {
        site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
        return site.sample.height > 0.03f && site.sample.river > 0.60f
    }

    private fun put(prefab: Prefab, localX: Float, localZ: Float, turn: Float, tints: Tints, scaleX: Float = 1f, scaleY: Float = scaleX, scaleZ: Float = scaleX, standIn: Prefab? = null) {
        // Stands level, on a height between that of its corners
        val reachX = prefab.width * scaleX * 0.4f
        val reachZ = prefab.depth * scaleZ * 0.4f
        var low = Float.MAX_VALUE
        var high = -Float.MAX_VALUE
        for (a in intArrayOf(-1, 1)) for (b in intArrayOf(-1, 1)) {
            val height = site.ground(localX + a * reachX * cos(turn) + b * reachZ * sin(turn), localZ - a * reachX * sin(turn) + b * reachZ * cos(turn))
            low = min(low, height)
            high = max(high, height)
        }
        buildings.add(prefab, site.x + localX, max((low + high) / 2, high - 0.05f), site.z + localZ, turn, tints, scaleX, scaleY, scaleZ, standIn = standIn)
    }

    /** People like to live at the water, and not on a slope */
    private fun costOfLiving(): (Float, Float) -> Float {
        val shore = ArrayList<FloatArray>()
        for (k in -5..5) for (i in -5..5) if (hypot(i * 0.2f, k * 0.2f) < 1.1f && !isLand(i * 0.2f, k * 0.2f)) shore.add(floatArrayOf(i * 0.2f, k * 0.2f))
        return { x, z ->
            val slope = slope(x, z)
            if (slope > MAX_SLOPE) CityPlan.NOWHERE else 0.28f * max(0f, slope - 0.20f) + (if (shore.isEmpty()) 0f else 0.55f * shore.minOf { hypot(it[0] - x, it[1] - z) }.coerceAtMost(0.8f))
        }
    }

    private fun slope(x: Float, z: Float) = hypot(height(x + 0.06f, z) - height(x - 0.06f, z), height(x, z + 0.06f) - height(x, z - 0.06f)) / 0.12f

    /**
     *  Trodden earth around everything people use, and in the middle of older and larger places stones on top of it. It ends where the houses do,
     *  not at a line.
     */
    private fun pave(plan: CityPlan, style: Style, turn: Float, isWalled: Boolean, era: Int, farmed: Float) {
        val walls = if (isWalled) plan.wallCorners() else emptyList()
        val c = cos(turn)
        val s = sin(turn)
        // Darker than the walls, so that houses stand out from it
        val dust = (if (style.floor == "dirt") style.floorPaint else EARTH).shade(0.90f)
        // Every pixel of this is drawn on top of the ground, so it must not reach further than it can be seen, nor lie under stones
        val hasStones = style.floor != "dirt" && (era > 0 || isWalled)
        fun stones(near: Float, distance: Float) = if (!hasStones) 0f else smoothStep(0.045f, 0f, near) * (if (isWalled || era > 3) 1f else smoothStep(0.72f, 0.38f, distance))
        val reach = min(farmed, 1.24f)
        layer(turn, 24, 1.32f, Prefabs.strip("dirt"), dust, 0f, { x, z ->
            val distance = hypot(x, z)
            val noise = Noise3D.value((site.x + x) * 5f, (site.z + z) * 5f, 52)
            val near = if (distance > 1.05f) 1f else (if (isWalled) insideDistance(walls, x, z) else plan.awayFromPeople(x, z))
            if (stones(near + 0.03f, distance) > 0.99f) UNDER_STONES
            else max(smoothStep(0.125f, 0.015f, near + 0.05f * (noise - 0.5f)) * 0.94f, (0.40f + 0.44f * noise) * smoothStep(reach, 0.72f, distance) - 0.07f)
        })
        if (hasStones) layer(turn, PAVING_COLUMNS, 1f, Prefabs.strip(style.floor), style.floorPaint.shade(0.84f).towards(COBBLES.shade(0.84f), 0.35f), 0.002f) { x, z ->
            val distance = hypot(x, z)
            if (distance > 0.99f) 0f
            else stones((if (isWalled) insideDistance(walls, x, z) else plan.awayFromPeople(x, z)) + 0.05f * (Noise3D.value((site.x + x) * 9f, (site.z + z) * 9f, 51) - 0.5f), distance)
        }
        // The avenue, and the road beyond the gate
        val from = CENTRE_Z + 0.18f
        val to = min(plan.reach(PI.toFloat() / 2 - turn) + 0.12f, 0.98f)
        ground.lane(site.tile, (0..8).map { mix(from, to, it / 8f).let { v -> floatArrayOf(v * s, v * c) } }, Prefabs.strip("paving"), 0.056f, WHITE, 1f, 0f)
        for (lane in plan.paths) ground.lane(site.tile, lane, Prefabs.strip("road"), CityPlan.LANE / 2, WHITE, 0f, if (lane.size == 9) 0.6f else 0f)
    }

    /** How far outside of the walls a place is, negative inside */
    private fun insideDistance(corners: List<FloatArray>, x: Float, z: Float): Float {
        var most = -1f
        for (i in corners.indices) {
            val a = corners[i]
            val b = corners[(i + 1) % corners.size]
            val length = hypot(b[0] - a[0], b[1] - a[1])
            var normalX = (b[1] - a[1]) / length
            var normalZ = -(b[0] - a[0]) / length
            if (normalX * a[0] + normalZ * a[1] < 0) {
                normalX = -normalX
                normalZ = -normalZ
            }
            most = max(most, normalX * (x - a[0]) + normalZ * (z - a[1]))
        }
        return most
    }

    /** @param columns Of points, along each side
     *  @param half How far it reaches from the middle; may go beyond the tile
     *  @param alphaAt How opaque it is, by place. Nothing is drawn where all around is [UNDER_STONES]. */
    private fun layer(turn: Float, columns: Int, half: Float, strip: Prefabs.Strip, paint: Paint, lift: Float, alphaAt: (Float, Float) -> Float) {
        val size = columns + 1
        if (!ground.hasRoomFor(size * size)) return
        val step = 2 * half / columns
        // Of the strip's width: a quarter, so that it turns around on a line of points
        val repeats = GroundBatch.repeatsPerUnit(step * 4)
        val shift = random.nextFloat()
        val c = cos(turn)
        val s = sin(turn)
        fun x(i: Int) = (-half + i % size * step) * c + (-half + i / size * step) * s
        fun z(i: Int) = -(-half + i % size * step) * s + (-half + i / size * step) * c
        val alphas = FloatArray(size * size) { alphaAt(x(it), z(it)) }
        val ids = IntArray(size * size) { -1 }
        fun id(i: Int): Int {
            if (ids[i] < 0) {
                // Every other row is mirrored, so that the strip carries on without a seam
                val across = (i / size / 4f) % 2f
                ids[i] = ground.vertexAnywhere(site.tile, x(i), z(i), strip, i % size * step * repeats + shift, if (across > 1f) 2f - across else across, paint, alphas[i].coerceIn(0f, 1f), lift)
            }
            return ids[i]
        }
        for (k in 0 until columns) for (i in 0 until columns) {
            val a = k * size + i
            val b = a + size
            if (max(max(alphas[a], alphas[a + 1]), max(alphas[b], alphas[b + 1])) <= 0.02f) continue
            if (min(min(alphas[a], alphas[a + 1]), min(alphas[b], alphas[b + 1])) == UNDER_STONES) continue
            ground.triangle(id(a), id(b), id(a + 1))
            ground.triangle(id(a + 1), id(b), id(b + 1))
        }
    }

    /**
     *  Houses of a large city on a tile next to it, in line with its streets.
     *  @param side Which neighbour of the city's tile this is
     *  @param isFree Whether nothing else is within a distance of a place
     */
    fun suburb(city: ForeignCityView, cityTile: Int, side: Int, isFree: (Float, Float, Float) -> Boolean, reserve: (CityPlan.Box) -> Unit) {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val style = STYLES.getValue(culture)
        val era = city.owningCiv().getEraNumber()
        val set = CulturalModels(culture, min(era, 5))
        val tints = Paint(city.getNationOuterColor()) to Paint(city.getCivInnerColor())
        val turn = turnOf(cityTile)
        val c = cos(turn)
        val s = sin(turn)
        val offsetX = HexGrid3D.NEIGHBOR_X[side]
        val offsetZ = HexGrid3D.NEIGHBOR_Z[side]
        val houses = listOf("cottage", "house", "house", "row").map { set[it]!! }
        // Blocks of flats between the towers of the middle and the houses further out
        val blocks = if (era < 6) houses else CulturalModels("", era).let { modern -> listOf("house", "row", "courtyard").map { modern[it]!! } }
        val road = Prefabs.strip("road")
        val random = random
        for (row in -5..5) {
            // Streets lie two rows of houses apart
            val v = row * 0.30f + 0.06f
            val lane = ArrayList<FloatArray>()
            var firstHouse = -1
            var lastHouse = -1
            fun close() {
                // As far as people live along it
                if (firstHouse >= 0) ground.lane(site.tile, ArrayList(lane.subList(max(0, firstHouse - 1), min(lane.size, lastHouse + 2))), road, 0.030f, WHITE, 0.5f, 0.5f)
                lane.clear()
                firstHouse = -1
            }
            var u = -1.6f
            while (u < 1.6f) {
                val width = 0.155f
                u += width
                val x = u * c + v * s - offsetX
                val z = -u * s + v * c - offsetZ
                val distance = hypot(u, v)
                val isHere = max(kotlin.math.abs(z), kotlin.math.abs(x) * HexGrid3D.HALF_ROW + kotlin.math.abs(z) / 2) < 0.90f
                if (!isHere || distance > suburbReach(city) || !isLand(x, z) || !isFree(x, z, 0.03f)) {
                    close()
                    continue
                }
                lane.add(floatArrayOf(x, z))
                for (face in intArrayOf(-1, 1)) {
                    // Thins out
                    if (random.nextFloat() < smoothStep(0.90f, suburbReach(city) + 0.05f, distance) * 0.65f + 0.07f) continue
                    val house = (if (random.nextFloat() < smoothStep(1.25f, 0.95f, distance)) blocks else houses).random(random)
                    val scale = HOUSE_SCALE * site.between(0.86f, 0.98f)
                    val out = (0.036f + house.depth * scale / 2) * face
                    val houseX = x + out * s
                    val houseZ = z + out * c
                    val radius = house.depth * scale / 2
                    if (!CityPlan.isOnTile(houseX, houseZ) || hypot(houseX, houseZ) < 0.32f || !isLand(houseX, houseZ) || !isFree(houseX, houseZ, radius)) continue
                    val walls = if (era in 4..8 && style.brick.isNotEmpty()) style.brick else style.walls
                    put(house, houseX, houseZ, (if (face > 0) turn + PI.toFloat() else turn) + site.between(-0.07f, 0.07f), Tints(walls.random(random).shade(site.between(0.9f, 1.08f)), style.roofs.random(random), tints.first, tints.second), scale * min(1f, width / (house.width * scale)), scale, scale, standIn(culture))
                    reserve(CityPlan.Box(houseX, houseZ, turn, house.width * scale / 2, house.depth * scale / 2))
                    if (firstHouse < 0) firstHouse = lane.size - 1
                    lastHouse = lane.size - 1
                    if (site.chance(0.30f)) site.at(houseX + 0.10f * s * face, houseZ + 0.10f * c * face) { atX, y, atZ -> tree(style, atX, y, atZ, site.between(0.09f, 0.14f)) }
                }
            }
            close()
        }
    }

    private fun walls(plan: CityPlan, set: CulturalModels, tints: Tints, turn: Float) {
        val wall = set["wall"] ?: return
        val tower = set["tower"] ?: return
        val gate = set["gate"] ?: return
        val corners = plan.wallCorners()
        val halfGate = (gate.width / 2 - 0.02f) * WALL_SCALE
        fun stretch(x0: Float, z0: Float, x1: Float, z1: Float) {
            val length = hypot(x1 - x0, z1 - z0)
            if (length < 0.02f) return
            val pieces = max(1, (length / 0.22f + 0.5f).toInt())
            // Outside is on the far side from the middle
            var normalX = (z1 - z0) / length
            var normalZ = -(x1 - x0) / length
            if (normalX * (x0 + x1) + normalZ * (z0 + z1) < 0) {
                normalX = -normalX
                normalZ = -normalZ
            }
            for (i in 0 until pieces) {
                val fromX = mix(x0, x1, i / pieces.toFloat())
                val fromZ = mix(z0, z1, i / pieces.toFloat())
                val toX = mix(x0, x1, (i + 1f) / pieces)
                val toZ = mix(z0, z1, (i + 1f) / pieces)
                val y = (site.ground(fromX, fromZ) + site.ground(toX, toZ)) / 2
                buildings.add(wall, site.x + (fromX + toX) / 2, max(y, 0.01f), site.z + (fromZ + toZ) / 2, atan2(normalX, normalZ), tints, length / pieces / wall.width, WALL_SCALE, WALL_SCALE)
            }
        }
        for (i in 0 until corners.size - 1) stretch(corners[i][0], corners[i][1], corners[i + 1][0], corners[i + 1][1])
        val ends = listOf(corners.first(), corners.last()).sortedBy { it[0] * cos(turn) - it[1] * sin(turn) }
        val left = ends[0]
        val right = ends[1]
        val width = hypot(right[0] - left[0], right[1] - left[1])
        // Where the avenue crosses
        val leftSide = left[0] * cos(turn) - left[1] * sin(turn)
        val rightSide = right[0] * cos(turn) - right[1] * sin(turn)
        val share = (leftSide / (leftSide - rightSide)).coerceIn(halfGate / width, 1 - halfGate / width)
        val middleX = mix(left[0], right[0], share)
        val middleZ = mix(left[1], right[1], share)
        val alongX = (right[0] - left[0]) / width
        val alongZ = (right[1] - left[1]) / width
        for (corner in corners) {
            // The gate has towers of its own
            if (hypot(corner[0] - middleX, corner[1] - middleZ) < halfGate + 0.09f) continue
            buildings.add(tower, site.x + corner[0], max(site.ground(corner[0], corner[1]), 0.01f), site.z + corner[1], atan2(corner[0], corner[1]), tints, WALL_SCALE)
        }
        stretch(left[0], left[1], middleX - alongX * halfGate, middleZ - alongZ * halfGate)
        stretch(middleX + alongX * halfGate, middleZ + alongZ * halfGate, right[0], right[1])
        buildings.add(gate, site.x + middleX, max(site.ground(middleX, middleZ), 0.01f), site.z + middleZ, atan2(alongZ, alongX).let { -it }, tints, WALL_SCALE)
    }

    private fun tree(style: Style, x: Float, y: Float, z: Float, size: Float) = when (style.trees.random(random)) {
        "cypress" -> props.conifer(x, y, z, size * 1.15f, CYPRESS, site.angle())
        "pine" -> props.umbrellaPine(x, y, z, size * 1.2f, Flora.PINE.shade(1.25f), site.angle(), random)
        "palm" -> props.palm(x, y, z, size * 1.3f, site.angle())
        else -> props.broadleaf(x, y, z, size, Flora.OAK.shade(site.between(0.8f, 1.1f)), site.angle(), random)
    }

    /** In yards and squares, and outside the walls */
    private fun trees(plan: CityPlan, style: Style) {
        site.scatter(70, 0.10f, 0.97f) { localX, localZ ->
            val edge = plan.reach(atan2(localZ, localX))
            val distance = hypot(localX, localZ)
            if (distance > edge - 0.05f && distance < edge + 0.11f) return@scatter
            if (!plan.isOpen(localX, localZ, 0.035f)) return@scatter
            // The gate stays in view
            if (localZ > edge && kotlin.math.abs(localX) < 0.30f) return@scatter
            if (distance > edge && site.chance(0.55f)) return@scatter
            site.at(localX, localZ) { x, y, z -> tree(style, x, y, z, site.between(0.11f, 0.17f)) }
        }
    }

    /** Gardens, orchards, paddocks and sheds on the rest of the city's own tile, and shrubs on slopes too steep for houses */
    private fun hinterland(plan: CityPlan, population: Int, set: CulturalModels, tints: Tints, turn: Float, isWalled: Boolean) {
        val walls = if (isWalled) plan.wallCorners() else emptyList()
        site.scatter(130, 0.30f, 0.95f) { x, z ->
            if (slope(x, z) > 0.80f && plan.isOpen(x, z, 0.02f) && plan.isOffRoad(x, z, 0.02f)) site.at(x, z) { atX, y, atZ -> props.bush(atX, y, atZ, site.between(0.030f, 0.060f), Flora.OAK.shade(site.between(0.8f, 1.15f)), random) }
        }
        plots(0f, 0f, farmedReach(population), set, tints, turn, { x, z, radius ->
            // The way to the gate stays free
            (z < 0f || kotlin.math.abs(x * cos(turn) - z * sin(turn)) > 0.10f + radius) && plan.isOpen(x, z, radius) && plan.isOffRoad(x, z, radius) && (!isWalled || insideDistance(walls, x, z) > 0.055f + radius)
        }) { plan.reserve(it.x, it.z, it.turn, it.halfWidth * 2, it.halfDepth * 2) }
    }

    /** The same on a tile next to the city's
     *  @param side Which neighbour of the city's tile this is */
    fun surroundings(city: ForeignCityView, cityTile: Int, side: Int, isFree: (Float, Float, Float) -> Boolean, reserve: (CityPlan.Box) -> Unit) {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val tints = usualTints(culture, Paint(city.getNationOuterColor()), Paint(city.getCivInnerColor()))
        plots(HexGrid3D.NEIGHBOR_X[side], HexGrid3D.NEIGHBOR_Z[side], farmedReach(city.getPopulationCount()), CulturalModels(culture, city.owningCiv().getEraNumber()), tints, turnOf(cityTile), isFree, reserve)
    }

    /** @param offsetX,offsetZ From the city to this tile
     *  @param reach How far from the city's middle people till the land */
    private fun plots(offsetX: Float, offsetZ: Float, reach: Float, set: CulturalModels, tints: Tints, turn: Float, isFree: (Float, Float, Float) -> Boolean, reserve: (CityPlan.Box) -> Unit) {
        val orchard = Prefabs["works/orchard"]!!
        val fence = Prefabs["works/fence"]!!
        val leaves = Tints(WHITE, Paint(0.92f, 0.46f, 0.26f), WHITE, WHITE)
        var orchards = 0
        var sheds = 0
        site.scatter(150, 0.08f, 0.98f) { x, z ->
            val distance = hypot(x + offsetX, z + offsetZ)
            // Fewer the further out
            if (distance > reach || random.nextFloat() < smoothStep(1.0f, reach + 0.1f, distance) * 0.85f || slope(x, z) > 0.6f) return@scatter
            // Large ones first, small ones in what is left
            val size = site.between(0.65f, 1.15f)
            val width = 0.32f * size
            val depth = 0.19f * size
            val direction = turn + site.between(-0.25f, 0.25f) + (if (site.chance(0.35f)) PI.toFloat() / 2 else 0f)
            val c = cos(direction)
            val s = sin(direction)
            for (a in -1..1) for (b in -1..1) {
                val px = x + a * width / 2 * c + b * depth / 2 * s
                val pz = z - a * width / 2 * s + b * depth / 2 * c
                if (!CityPlan.isOnTile(px, pz, 0.86f) || !isLand(px, pz) || !isFree(px, pz, 0.014f)) return@scatter
            }
            reserve(CityPlan.Box(x, z, direction, width / 2, depth / 2))
            when (random.nextInt(10)) {
                0, 1 -> if (orchards++ < 3) {
                    patch(x, z, direction, width, depth, Prefabs.strip("garden"), Paint(0.92f, 0.92f, 0.86f))
                    for (row in intArrayOf(-1, 1)) put(orchard, x + row * depth * 0.24f * s, z + row * depth * 0.24f * c, direction, leaves, width / orchard.width * 0.9f, 0.9f, 0.7f)
                }
                2, 3 -> for (side in 0..3) {
                    // A paddock
                    val isLong = side % 2 == 0
                    val out = (if (isLong) depth else width) / 2 * (if (side < 2) 1 else -1)
                    val px = x + (if (isLong) out * s else out * c)
                    val pz = z + (if (isLong) out * c else -out * s)
                    buildings.add(fence, site.x + px, site.ground(px, pz), site.z + pz, if (isLong) direction else direction + PI.toFloat() / 2, tints, (if (isLong) width else depth) / fence.width, 1.1f, 1.1f, isSmall = true, isCasting = false)
                }
                4 -> if (sheds++ < 2) put(if (site.chance(0.5f)) Prefabs["works/barn"]!! else set["cottage"]!!, x, z, direction, tints, HOUSE_SCALE * 0.85f)
                else -> patch(x, z, direction, width, depth, Prefabs.strip(FIELDS.random(random)), WHITE.shade(site.between(0.78f, 0.96f)))
            }
        }
    }

    /** What to draw instead of an ordinary house from afar, where only its size and colours are left. Tents and huts keep their shape. */
    private fun standIn(culture: String) = when (culture) {
        "NearEast", "Egypt" -> Prefabs["common/far-flat"]
        "Steppe", "SubSaharan", "Oceania", "NorthAmerica" -> null
        else -> Prefabs["common/far-gabled"]
    }

    /** A field: one strip of the atlas, following the ground */
    private fun patch(x: Float, z: Float, turn: Float, width: Float, depth: Float, strip: Prefabs.Strip, paint: Paint) {
        if (!ground.hasRoomFor(15)) return
        val c = cos(turn)
        val s = sin(turn)
        val shift = random.nextFloat()
        var first = -1
        for (row in 0..2) for (column in 0..4) {
            val u = (column / 4f - 0.5f) * width
            val v = (0.5f - row / 2f) * depth
            val id = ground.vertex(site.tile, x + u * c + v * s, z - u * s + v * c, strip, shift + column / 4f * width * GroundBatch.repeatsPerUnit(depth), row / 2f, paint, 1f)
            if (first < 0) first = id
        }
        for (row in 0..1) for (column in 0..3) {
            val a = first + row * 5 + column
            ground.triangle(a, a + 1, a + 5)
            ground.triangle(a + 1, a + 6, a + 5)
        }
    }

    /** Comes in from the country at the back */
    private fun aqueduct(plan: CityPlan, set: CulturalModels, tints: Tints) {
        val piece = set["aqueduct"] ?: return
        for (degrees in intArrayOf(205, 335, 180, 0)) {
            val angle = degrees * PI.toFloat() / 180
            val from = plan.reach(angle) - 0.10f
            val length = 1.02f - from
            if (length < 0.10f || !isLand(cos(angle) * 0.95f, sin(angle) * 0.95f)) continue
            val count = max(1, (length / 0.30f + 0.5f).toInt())
            for (i in 0 until count) {
                val at = from + (i + 0.5f) * length / count
                buildings.add(piece, site.x + cos(angle) * at, max(site.ground(0f, 0f), site.ground(cos(angle) * at, sin(angle) * at)), site.z + sin(angle) * at, -angle, tints, length / count / piece.width, WALL_SCALE, WALL_SCALE)
            }
            return
        }
    }

    /** Quay, jetties and ships where the sea is next door */
    private fun harbour(set: CulturalModels, tints: Tints, hasHarbor: Boolean, hasLight: Boolean) {
        for (k in HARBOUR_SIDES) {
            val neighbor = site.grid.neighbors[site.tile * 6 + k]
            if (neighbor < 0 || !site.field.isWater(neighbor)) continue
            val dx = HexGrid3D.NEIGHBOR_X[k] / HexGrid3D.HALF_ROW / 2
            val dz = HexGrid3D.NEIGHBOR_Z[k] / HexGrid3D.HALF_ROW / 2
            val turn = atan2(dx, dz)
            var shore = 0.5f
            while (shore < 1.15f && height(dx * shore, dz * shore) > 0f) shore += 0.02f
            fun add(name: String, along: Float, out: Float, y: Float = 0f, turned: Float = 0f) =
                buildings.add(set[name]!!, site.x + dx * (shore + out) + dz * along, y, site.z + dz * (shore + out) - dx * along, turn + turned, tints, HARBOUR_SCALE, isCasting = false)
            if (hasHarbor) add("quay", 0f, 0.01f)
            if (hasLight) put(set["lighthouse"]!!, dx * (shore - 0.03f) + dz * -0.36f, dz * (shore - 0.03f) + dx * 0.36f, 0f, tints, LIGHTHOUSE_SCALE)
            add("jetty", 0.10f, 0.02f)
            if (hasHarbor) add("jetty", -0.12f, 0.02f)
            add("merchantman", 0.18f, 0.16f)
            if (hasHarbor) add("merchantman", -0.05f, 0.20f, turned = PI.toFloat())
            return
        }
    }

    private fun height(localX: Float, localZ: Float): Float {
        site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
        return site.sample.height
    }

    companion object {
        /** More than opaque */
        private const val UNDER_STONES = 2f
        /** Points of the pavement of a city, along each side */
        private const val PAVING_COLUMNS = 32
        /** Nobody builds where it is steeper */
        private const val MAX_SLOPE = 1.4f

        /** How far from its middle a city's people till the land */
        fun farmedReach(population: Int) = 1.02f + 0.48f * min(1f, population / 12f)

        /** Of a city's streets, the same for the tiles around it */
        private fun turnOf(tile: Int) = (kotlin.random.Random(tile * 7919 + 3).nextFloat() - 0.5f) * 0.6f

        /** How large a city is beyond its own tile, 0 to 1 */
        private fun sprawl(city: ForeignCityView): Float {
            val era = city.owningCiv().getEraNumber()
            if (era < 4 || city.getPopulationCount() < 13 || era < 5 && hasWalls(city)) return 0f
            return ((city.getPopulationCount() - 10) / 20f + (era - 4) * 0.08f).coerceIn(0.1f, 1f)
        }
        /** On how many of the tiles around it houses of the city stand */
        fun suburbCount(city: ForeignCityView) = kotlin.math.ceil(sprawl(city) * 6).toInt()
        private fun suburbReach(city: ForeignCityView) = 1.26f + 0.14f * sprawl(city)
        /** Whether a place, relative to a city, is among its suburbs */
        fun isSuburban(city: ForeignCityView, x: Float, z: Float) = hypot(x, z) < suburbReach(city)

        /** More than a Palace has */
        fun hasWalls(city: ForeignCityView) = city.getCity().cityConstructions.getBuiltBuildings().any { it.cityStrength > 3 }

        /** Everything that decides how a city looks */
        fun signature(city: ForeignCityView): Int {
            var hash = city.getPopulationCount()
            hash = hash * 31 + city.owningCiv().getEraNumber()
            hash = hash * 31 + city.getNationName().hashCode()
            hash = hash * 31 + (if (city.isCapital()) 1 else 0)
            hash = hash * 31 + (if (hasWalls(city)) 1 else 0)
            for (building in city.getCity().cityConstructions.getBuiltBuildings()) hash = hash * 31 + building.name.hashCode()
            return hash
        }

        private val cultures: Map<String, String> by lazy {
            val map = HashMap(CITY_STATES)
            val file = Gdx.files.internal("${UnitModels.FOLDER}/Cultures.json")
            if (file.exists()) for (culture in JsonReader().parse(file)) for (nation in culture) map[nation.asString()] = culture.name
            map
        }

        /** Of those who live around here, for what they build outside of their cities */
        fun cultureOf(nation: String?) = cultures[nation].takeIf { it in STYLES } ?: "Mediterranean"

        fun usualTints(culture: String, first: Paint, second: Paint) = STYLES.getValue(culture).run { Tints(walls[0], roofs[0], first, second) }

        /** The founder's, so that a conquered city keeps its character */
        private fun cultureOf(city: ForeignCityView): String? {
            val style = city.owningCiv().getStyle()
            val founder = city.getCity().foundingCivObject?.nation?.name
            return cultures[founder] ?: if (style.isNotEmpty()) style else cultures[city.getNationName()]
        }

        /** Centre of the landmark, a little behind the middle: a garrison stands in front of it */
        private const val CENTRE_Z = -0.12f
        /** Larger than life, to be told apart on a phone */
        private const val HOUSE_SCALE = 1.34f
        private const val CIVIC_SCALE = 1.22f
        private const val WALL_SCALE = 1.35f
        private const val HARBOUR_SCALE = 1.25f
        private const val LIGHTHOUSE_SCALE = 1.9f
        private val HARBOUR_SIDES = intArrayOf(5, 3, 4, 0, 2, 1)
        /** The corners at the front come first: a banner covers those at the back */
        val WONDER_X = floatArrayOf(0.62f, -0.62f, -0.58f, 0.58f)
        val WONDER_Z = floatArrayOf(0.22f, 0.22f, -0.34f, -0.34f)

        /** From the edge of the city to its middle */
        private val HOUSES = listOf("cottage", "house", "courtyard", "villa", "row", "tenement")
        /** Later, from the edge to the middle */
        private val TOWERS = listOf("house", "courtyard", "row", "villa", "tenement", "tenement")
        private val FIELDS = listOf("crops", "crops", "wheat", "soil", "garden")
        /** What is shown of a city's buildings: model, and the buildings it stands for. The first in the list get the best places. */
        private val CIVIC = listOf(
            "keep" to listOf("Castle"), "arena" to listOf("Colosseum"), "university" to listOf("University"), "factory" to listOf("Factory"), "temple" to listOf("Temple", "Cathedral", "Mosque", "Pagoda", "Monastery"),
            "market" to listOf("Market"), "stadium" to listOf("Stadium"), "theatre" to listOf("Theatre", "Opera House", "Museum"), "library" to listOf("Library", "Public School"),
            "bank" to listOf("Bank", "Stock Exchange"), "power" to listOf("Nuclear Plant"), "airport" to listOf("Military Base"), "lab" to listOf("Research Lab"), "hospital" to listOf("Hospital", "Medical Lab"),
            "granary" to listOf("Granary"), "workshop" to listOf("Workshop", "Forge"), "baths" to listOf("Aqueduct"), "windmill" to listOf("Windmill"), "mast" to listOf("Broadcast Tower"), "solar" to listOf("Solar Plant"), "monument" to listOf("Monument", "Shrine"),
        )
        /** More would leave no room for people */
        private const val MAX_CIVIC = 8

        private fun shades(vararg paints: Paint) = paints.toList()
        private val CYPRESS = Paint(0.17f, 0.27f, 0.13f)
        private val WHITE = Paint(1f, 1f, 1f)
        val MARBLE = Paint(0.90f, 0.88f, 0.83f)
        val TERRACOTTA = Paint(0.66f, 0.33f, 0.21f)
        val GOLD = Paint(0.86f, 0.66f, 0.24f)
        val MUDBRICK = Paint(0.70f, 0.54f, 0.37f)
        val VERMILION = Paint(0.66f, 0.19f, 0.13f)
        val TIMBER = Paint(0.42f, 0.29f, 0.17f)
        val THATCH = Paint(0.62f, 0.50f, 0.29f)

        private val MODERN_WALLS = shades(Paint(1.02f, 1.04f, 1.06f), Paint(0.86f, 0.98f, 1.10f), Paint(0.98f, 0.92f, 0.82f), Paint(0.80f, 0.90f, 0.94f), Paint(1.0f, 0.86f, 0.72f))
        private val RED_BRICK = shades(Paint(0.96f, 0.60f, 0.48f), Paint(1.0f, 0.72f, 0.56f), Paint(0.86f, 0.52f, 0.42f), Paint(1.02f, 0.88f, 0.72f))
        private val STUCCO = shades(Paint(1.02f, 0.92f, 0.76f), Paint(0.98f, 0.80f, 0.60f), Paint(1.0f, 0.97f, 0.92f), Paint(0.94f, 0.84f, 0.80f))
        private val TILES = shades(Paint(0.90f, 0.52f, 0.36f), Paint(0.98f, 0.68f, 0.48f), Paint(0.78f, 0.42f, 0.30f), Paint(0.92f, 0.74f, 0.55f))
        private val STRAW = shades(Paint(0.96f, 0.80f, 0.54f), Paint(0.84f, 0.70f, 0.48f), Paint(0.74f, 0.64f, 0.48f))
        private val CLAY = shades(Paint(0.98f, 0.82f, 0.60f), Paint(0.92f, 0.74f, 0.52f), Paint(1.0f, 0.90f, 0.74f), Paint(0.86f, 0.68f, 0.48f))
        private val EARTH = Paint(1.02f, 0.94f, 0.80f)
        private val COBBLES = Paint(0.92f, 0.90f, 0.86f)

        private val STYLES = hashMapOf(
            "Mediterranean" to Style(
                shades(Paint(0.96f, 0.88f, 0.74f), Paint(0.95f, 0.80f, 0.58f), Paint(0.92f, 0.70f, 0.52f), Paint(0.98f, 0.94f, 0.87f), Paint(0.88f, 0.78f, 0.62f)),
                TILES, 0f, "cobbles", Paint(1.02f, 0.95f, 0.82f), listOf("cypress", "cypress", "pine", "olive")
            ),
            "NearEast" to Style(CLAY, shades(Paint(1f, 1f, 1f)), 0.055f, "dirt", EARTH, listOf("palm", "palm", "cypress"), STUCCO),
            "Egypt" to Style(CLAY + shades(Paint(1.04f, 1.0f, 0.92f)), shades(Paint(1f, 1f, 1f)), 0.02f, "dirt", Paint(1.10f, 1.02f, 0.86f), listOf("palm"), STUCCO),
            "NorthEurope" to Style(
                shades(Paint(1.02f, 0.97f, 0.86f), Paint(1.0f, 0.90f, 0.72f), Paint(1.04f, 1.02f, 0.98f), Paint(0.96f, 0.80f, 0.66f)),
                shades(Paint(0.80f, 0.50f, 0.38f), Paint(0.66f, 0.42f, 0.34f), Paint(0.58f, 0.60f, 0.66f), Paint(0.88f, 0.62f, 0.46f)), 0.06f, "cobbles", COBBLES, listOf("oak"), RED_BRICK
            ),
            "EastEurope" to Style(
                shades(Paint(0.84f, 0.66f, 0.47f), Paint(0.72f, 0.56f, 0.42f), Paint(0.94f, 0.78f, 0.56f)),
                shades(Paint(0.64f, 0.54f, 0.46f), Paint(0.52f, 0.62f, 0.54f), Paint(0.70f, 0.44f, 0.36f)), 0.03f, "dirt", Paint(0.94f, 0.90f, 0.82f), listOf("cypress", "oak"), STUCCO
            ),
            "EastAsia" to Style(
                shades(Paint(1.02f, 0.99f, 0.93f), Paint(0.98f, 0.92f, 0.80f), Paint(0.92f, 0.84f, 0.74f)),
                shades(Paint(0.50f, 0.54f, 0.60f), Paint(0.58f, 0.60f, 0.64f), Paint(0.40f, 0.46f, 0.52f), Paint(0.44f, 0.60f, 0.54f)), 0f, "paving", Paint(0.90f, 0.87f, 0.80f), listOf("pine", "oak"), RED_BRICK
            ),
            "SouthAsia" to Style(
                shades(Paint(1.02f, 0.86f, 0.62f), Paint(0.98f, 0.72f, 0.56f), Paint(1.04f, 0.98f, 0.88f), Paint(0.94f, 0.80f, 0.60f)),
                TILES.map { it.shade(0.92f) }, 0.045f, "dirt", Paint(1.02f, 0.86f, 0.70f), listOf("palm", "oak"), STUCCO
            ),
            "Oceania" to Style(shades(Paint(0.96f, 0.82f, 0.60f), Paint(0.84f, 0.70f, 0.50f)), STRAW, 0.07f, "dirt", Paint(1.06f, 1.0f, 0.84f), listOf("palm"), STUCCO),
            "Steppe" to Style(
                shades(Paint(1.04f, 1.01f, 0.94f), Paint(0.96f, 0.91f, 0.82f)), shades(Paint(1.02f, 0.97f, 0.86f), Paint(0.90f, 0.82f, 0.70f), Paint(0.98f, 0.94f, 0.90f)),
                0.08f, "dirt", Paint(0.92f, 0.88f, 0.72f), listOf("oak"), RED_BRICK
            ),
            "SubSaharan" to Style(CLAY.map { it.towards(Paint(0.90f, 0.62f, 0.42f), 0.5f) }, STRAW, 0.07f, "dirt", Paint(1.08f, 0.88f, 0.66f), listOf("oak", "palm"), STUCCO),
            "America" to Style(
                shades(Paint(0.96f, 0.60f, 0.48f), Paint(1.0f, 0.70f, 0.54f), Paint(1.06f, 1.04f, 1.0f), Paint(0.90f, 0.80f, 0.66f)),
                shades(Paint(0.62f, 0.56f, 0.52f), Paint(0.54f, 0.58f, 0.64f), Paint(0.70f, 0.52f, 0.42f)), 0f, "cobbles", COBBLES, listOf("oak"), RED_BRICK
            ),
            "NorthAmerica" to Style(
                shades(Paint(0.80f, 0.64f, 0.48f), Paint(0.70f, 0.56f, 0.42f)), shades(Paint(0.76f, 0.62f, 0.48f), Paint(0.66f, 0.54f, 0.42f)), 0.07f, "dirt", Paint(0.94f, 0.88f, 0.74f), listOf("oak", "cypress"), RED_BRICK
            ),
            "Mesoamerica" to Style(
                shades(Paint(1.06f, 1.02f, 0.94f), Paint(1.0f, 0.86f, 0.68f), Paint(0.96f, 0.62f, 0.48f)), STRAW, 0.03f, "paving", Paint(1.04f, 0.99f, 0.88f), listOf("palm", "oak"), STUCCO
            ),
            "Andes" to Style(shades(Paint(0.94f, 0.88f, 0.78f), Paint(0.86f, 0.80f, 0.72f)), STRAW, 0.03f, "cobbles", Paint(0.96f, 0.92f, 0.82f), listOf("oak"), STUCCO),
        )

        /** City-states have no entry in Cultures.json, which is about units */
        private val CITY_STATES = mapOf(
            "Antwerp" to "NorthEurope", "Belgrade" to "EastEurope", "Bratislava" to "EastEurope", "Brussels" to "NorthEurope", "Bucharest" to "EastEurope", "Budapest" to "EastEurope",
            "Byblos" to "NearEast", "Cahokia" to "NorthAmerica", "Cape Town" to "NorthEurope", "Colombo" to "SouthAsia", "Copenhagen" to "NorthEurope", "Dublin" to "NorthEurope",
            "Edinburgh" to "NorthEurope", "Florence" to "Mediterranean", "Geneva" to "NorthEurope", "Genoa" to "Mediterranean", "Hanoi" to "EastAsia", "Helsinki" to "NorthEurope",
            "Jakarta" to "SouthAsia", "Jerusalem" to "NearEast", "Kabul" to "NearEast", "Kathmandu" to "SouthAsia", "Kiev" to "EastEurope", "Kuala Lumpur" to "SouthAsia", "Kyzyl" to "Steppe",
            "La Venta" to "Mesoamerica", "Lhasa" to "EastAsia", "Lisbon" to "Mediterranean", "Lourenço Marques" to "SubSaharan", "Malacca" to "SouthAsia", "Manila" to "SouthAsia",
            "Marrakech" to "NearEast", "Milan" to "Mediterranean", "Mogadishu" to "SubSaharan", "Mombasa" to "SubSaharan", "Monaco" to "Mediterranean", "Oslo" to "NorthEurope", "Panama City" to "Mesoamerica",
            "Prague" to "NorthEurope", "Quebec City" to "NorthEurope", "Ragusa" to "Mediterranean", "Riga" to "EastEurope", "Rio de Janeiro" to "Mediterranean", "Samarkand" to "NearEast", "Hong Kong" to "EastAsia",
            "Sidon" to "NearEast", "Singapore" to "SouthAsia", "Sofia" to "EastEurope", "Stockholm" to "NorthEurope", "Sydney" to "NorthEurope", "Tyre" to "NearEast", "Ur" to "NearEast",
            "Valletta" to "Mediterranean", "Vancouver" to "NorthAmerica", "Vatican City" to "Mediterranean", "Venice" to "Mediterranean", "Vilnius" to "EastEurope", "Warsaw" to "EastEurope", "Wellington" to "Oceania",
            "Wittenberg" to "NorthEurope", "Yerevan" to "NearEast", "Zanzibar" to "SubSaharan", "Zurich" to "NorthEurope", "Almaty" to "Steppe", "Ormus" to "NearEast", "M'Banza-Kongo" to "SubSaharan",
        )
    }
}
