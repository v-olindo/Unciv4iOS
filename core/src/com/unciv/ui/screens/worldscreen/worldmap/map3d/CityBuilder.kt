package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.JsonReader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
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

    fun build(city: ForeignCityView) {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val style = STYLES.getValue(culture)
        val era = city.owningCiv().getEraNumber()
        val population = city.getPopulationCount()
        val first = Paint(city.getNationOuterColor())
        val second = Paint(city.getCivInnerColor())
        val wonders = Wonders.of(city)
        val owned = city.getCity().cityConstructions.getBuiltBuildings().flatMap { listOfNotNull(it.name, it.replaces) }.toSet()
        val set = SetOf(culture, era)
        val old = SetOf(culture, min(era, 5))

        val centre = set["centre"]!!
        val centreScale = if (city.isCapital()) 1.25f else 1.05f
        val turn = site.between(-0.30f, 0.30f)
        val plan = CityPlan(
            random, population, CityPlan.Size("centre", centre.width * centreScale, centre.depth * centreScale), CENTRE_Z,
            // Towers rise in the middle, among and before the houses of old
            (if (era < 6) HOUSES.map { set[it]!! } else HOUSES.take(4).map { old[it]!! } + HOUSES.drop(1).map { set[it]!! })
                .map { CityPlan.Size(it.name, it.width * HOUSE_SCALE, it.depth * HOUSE_SCALE) }, style.bend, turn, ::isLand
        )
        for (slot in wonders.indices) plan.reserve(WONDER_X[slot], WONDER_Z[slot], 0f, 0.40f, 0.38f)
        val civic = ArrayList<Pair<Prefab, FloatArray>>()
        for ((prefab, names) in CIVIC) {
            if (names.none { it in owned }) continue
            if (civic.size == MAX_CIVIC) break
            val model = set[prefab] ?: continue
            plan.place(model.width * CIVIC_SCALE, model.depth * CIVIC_SCALE)?.let { civic.add(model to it) }
        }
        plan.settle()
        roadsFrom = { angle -> plan.reach(angle) - 0.03f }

        pave(plan, style, turn)
        val plain = Tints(style.walls[0], style.roofs[0], first, second)
        put(centre, 0f, CENTRE_Z, turn, plain, centreScale)
        for ((model, at) in civic) put(model, at[0], at[1], at[2], plain, CIVIC_SCALE)
        for ((slot, wonder) in wonders.withIndex()) put(Wonders.model(wonder)!!, WONDER_X[slot], WONDER_Z[slot], 0f, plain)
        for (lot in plan.lots) {
            val tone = site.between(0.88f, 1.08f)
            val roof = style.roofs[if (site.chance(0.55f)) 0 else random.nextInt(style.roofs.size)]
            val isTower = lot.house.name.startsWith("common/")
            val walls = if (isTower) MODERN_WALLS else if (era in 4..5 && style.brick.isNotEmpty()) style.brick else style.walls
            val tints = Tints(walls.random(random).shade(tone), roof.shade(site.between(0.84f, 1.10f)), first, second)
            put(Prefabs[lot.house.name]!!, lot.x, lot.z, lot.turn, tints, HOUSE_SCALE * lot.scaleX, HOUSE_SCALE * (site.between(0.88f, 1.06f) + 0.10f * (1 - lot.rank)), HOUSE_SCALE * lot.scaleZ)
        }
        if (hasWalls(city) && era < 5) walls(plan, set, plain, turn)
        trees(plan, style)
        fields(plan, style, set, plain, turn)
        if ("Aqueduct" in owned && culture == "Mediterranean" && era in 1..3) aqueduct(plan, set, plain)
        harbour(set, plain, hasHarbor = "Harbor" in owned || "Seaport" in owned || "Lighthouse" in owned || population > 5)
    }

    /** The models of a culture at some time. "name@4" is used from era 4 on, "name@0" only in era 0. What it does not have, everybody or the Mediterranean has. */
    private class SetOf(private val culture: String, private val era: Int) {
        operator fun get(name: String): Prefab? {
            for (from in era downTo min(era, 1)) (Prefabs["$culture/$name@$from"] ?: Prefabs["common/$name@$from"])?.let { return it }
            return Prefabs["$culture/$name"] ?: Prefabs["common/$name"] ?: Prefabs["Mediterranean/$name"]
        }
    }

    private fun isLand(localX: Float, localZ: Float): Boolean {
        site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
        return site.sample.height > 0.03f && site.sample.river > 0.60f
    }

    private fun put(prefab: Prefab, localX: Float, localZ: Float, turn: Float, tints: Tints, scaleX: Float = 1f, scaleY: Float = scaleX, scaleZ: Float = scaleX) {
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
        buildings.add(prefab, site.x + localX, max((low + high) / 2, high - 0.05f), site.z + localZ, turn, tints, scaleX, scaleY, scaleZ)
    }

    /** Streets and yards: trodden earth or stones, up to the outline of the city */
    private fun pave(plan: CityPlan, style: Style, turn: Float) {
        val strip = Prefabs.strip(style.floor)
        val columns = 22
        val step = 2f / columns
        val row = step * 3
        val c = cos(turn)
        val s = sin(turn)
        if (!ground.hasRoomFor((columns + 1) * (columns + 1) * 2)) return
        val repeats = GroundBatch.repeatsPerUnit(row)
        val shiftU = random.nextFloat()
        val ids = IntArray((columns + 1) * (columns + 1))
        val alphas = FloatArray(ids.size)
        for (k in 0..columns) for (i in 0..columns) {
            val u = -1f + i * step
            val v = -1f + k * step
            val x = u * c + v * s
            val z = -u * s + v * c
            val distance = hypot(x, z)
            val edge = plan.reach(atan2(z, x))
            val alpha = smoothStep(edge + 0.045f, edge - 0.035f, distance)
            // Every other row is mirrored, so that the strip carries on without a seam
            val across = (k / 3f) % 2f
            alphas[k * (columns + 1) + i] = alpha
            ids[k * (columns + 1) + i] = ground.vertex(site.tile, x, z, strip, (u + 1f) * repeats + shiftU, if (across > 1f) 2f - across else across, style.floorPaint, alpha)
        }
        for (k in 0 until columns) for (i in 0 until columns) {
            val a = k * (columns + 1) + i
            val b = a + columns + 1
            if (alphas[a] + alphas[a + 1] + alphas[b] + alphas[b + 1] <= 0f) continue
            ground.triangle(ids[a], ids[b], ids[a + 1])
            ground.triangle(ids[a + 1], ids[b], ids[b + 1])
        }
        // The avenue, and the road beyond the gate
        val paving = Prefabs.strip("paving")
        val from = CENTRE_Z + 0.18f
        val to = min(plan.reach(PI.toFloat() / 2 - turn) + 0.12f, 0.98f)
        var last = -1
        for (i in 0..8) {
            val v = mix(from, to, i / 8f)
            val fade = smoothStep(to, to - 0.12f, v)
            val left = ground.vertex(site.tile, -0.05f * c + v * s, 0.05f * s + v * c, paving, v * GroundBatch.repeatsPerUnit(0.10f), 0f, WHITE, fade, 0.003f)
            ground.vertex(site.tile, 0.05f * c + v * s, -0.05f * s + v * c, paving, v * GroundBatch.repeatsPerUnit(0.10f), 1f, WHITE, fade, 0.003f)
            if (last >= 0) {
                ground.triangle(last, left, last + 1)
                ground.triangle(last + 1, left, left + 1)
            }
            last = left
        }
    }

    private fun walls(plan: CityPlan, set: SetOf, tints: Tints, turn: Float) {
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

    /** Plots and a farm or two where the city has left room on its tile */
    private fun fields(plan: CityPlan, style: Style, set: SetOf, tints: Tints, turn: Float) {
        val farm = set["cottage"]!!
        for (i in 0 until 14) {
            val angle = i * 2 * PI.toFloat() / 14 + 0.2f
            val width = site.between(0.20f, 0.30f)
            val at = plan.reach(angle) + 0.25f
            if (at > 0.93f) continue
            val x = cos(angle) * at
            val z = sin(angle) * at
            if (!isLand(x * 1.12f, z * 1.12f) || !isLand(x, z) || !plan.isOpen(x, z, 0.09f)) continue
            plan.reserve(x, z, turn, width, 0.15f)
            if (i % 4 == 3) {
                put(farm, x, z, turn + site.between(-0.4f, 0.4f), tints, HOUSE_SCALE * 0.9f)
                continue
            }
            val strip = Prefabs.strip(listOf("crops", "wheat", "soil").random(random))
            patch(x, z, turn + site.between(-0.25f, 0.25f), width, 0.15f, strip, WHITE)
        }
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
    private fun aqueduct(plan: CityPlan, set: SetOf, tints: Tints) {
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
    private fun harbour(set: SetOf, tints: Tints, hasHarbor: Boolean) {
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
        private val HARBOUR_SIDES = intArrayOf(5, 3, 4, 0, 2, 1)
        /** The corners at the front come first: a banner covers those at the back */
        val WONDER_X = floatArrayOf(0.62f, -0.62f, -0.58f, 0.58f)
        val WONDER_Z = floatArrayOf(0.22f, 0.22f, -0.34f, -0.34f)

        /** From the edge of the city to its middle */
        private val HOUSES = listOf("cottage", "house", "courtyard", "villa", "row", "tenement")
        /** What is shown of a city's buildings: model, and the buildings it stands for. The first in the list get the best places. */
        private val CIVIC = listOf(
            "keep" to listOf("Castle"), "arena" to listOf("Colosseum"), "university" to listOf("University"), "factory" to listOf("Factory"), "temple" to listOf("Temple", "Cathedral", "Mosque", "Pagoda", "Monastery"),
            "market" to listOf("Market"), "stadium" to listOf("Stadium"), "theatre" to listOf("Theatre", "Opera House", "Museum"), "library" to listOf("Library", "Public School"),
            "bank" to listOf("Bank", "Stock Exchange"), "power" to listOf("Nuclear Plant"), "airport" to listOf("Military Base"), "lab" to listOf("Research Lab"), "hospital" to listOf("Hospital", "Medical Lab"),
            "granary" to listOf("Granary"), "baths" to listOf("Aqueduct"), "mast" to listOf("Broadcast Tower"), "solar" to listOf("Solar Plant"), "monument" to listOf("Monument", "Shrine"),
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
