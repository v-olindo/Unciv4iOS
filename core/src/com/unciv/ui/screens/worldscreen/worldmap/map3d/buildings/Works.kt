package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 *  Improvements of the land, put together from the "works" models of tools/buildings3d and textured fields.
 *  The middle of a tile and its front stay low, because units stand there.
 */
internal class Works(private val site: Site, private val buildings: BuildingBatch, private val ground: GroundBatch, private val country: Countryside) {
    private val random get() = site.random
    /** Where something else will stand. Fields and fences stay away. */
    var isKeptOut: (Float, Float) -> Boolean = { _, _ -> false }
    /** What is on another tile, as far as the player knows */
    var improvementOf: (tile: Int) -> String? = { null }
    /** Places on the roads through this tile */
    var roads: List<FloatArray> = emptyList()
    /** Where the way from here to the rest of the world leaves the tile, if there is one */
    var wayOut: FloatArray? = null
    /** Fenced land where animals may walk, see [Herd][com.unciv.ui.screens.worldscreen.worldmap.map3d.Herd] */
    val paddocks = ArrayList<FloatArray>()
    private var plantTree: (Float, Float, Float, Float) -> Unit = { _, _, _, _ -> }
    /** What has been built, for others to keep their distance */
    val taken = ArrayList<CityPlan.Box>()

    /**
     *  @param culture Of the owner: farmhouses look like the houses in the city
     *  @param plantTree Draws a tree at a world position with a size
     *  @return false if there is no model, for instance for improvements from mods
     */
    fun build(name: String, resource: String?, culture: String, era: Int, tints: Tints, isDesert: Boolean, isPillaged: Boolean, plantTree: (Float, Float, Float, Float) -> Unit): Boolean {
        this.culture = culture
        this.era = era
        this.tints = tints
        this.plantTree = plantTree
        when (name) {
            "Farm" -> Fields(site, this, ground, country).farm(resource, isDesert, isPillaged)
            "Pasture" -> Fields(site, this, ground, country).pasture(resource, isDesert, isPillaged)
            "Plantation" -> Fields(site, this, ground, country).plantation(resource, isDesert, isPillaged)
            "Mine" -> mine(resource)
            "Quarry" -> quarry(resource)
            "Lumber mill" -> lumberMill()
            "Camp" -> camp()
            "Trading post" -> tradingPost()
            "Fort" -> stronghold("fort", 1.75f)
            "Citadel" -> stronghold("citadel", 1.9f)
            "Fishing Boats" -> {
                float("fisher", -0.36f, -0.16f, 1.9f, site.between(1.8f, 2.6f))
                float("fisher", 0.38f, 0.12f, 1.75f, site.between(-1.1f, -0.4f))
                float("catch", 0.04f, -0.40f, 1.6f, site.between(-0.4f, 0.4f))
            }
            "Academy" -> greatWork("academy", 1.75f, isPaved = era in 1..3)
            "Landmark" -> greatWork("landmark", 1.75f, isPaved = false)
            "Manufactory" -> greatWork("manufactory", 1.75f, isPaved = false)
            "Customs house" -> greatWork("customs", 1.75f, isPaved = false)
            "Holy site" -> holySite()
            "Moai" -> put("moai", 0f, -0.30f, 1.9f)
            "Oil well" -> {
                yard(0f, -0.08f, 0.46f, "spoil", if (era >= 6) Paint(1.10f, 1.02f, 0.88f) else Paint(0.62f, 0.58f, 0.54f))
                put("oil", 0f, -0.14f, 1.75f, site.between(-0.15f, 0.15f))
                track(0f, 0.10f)
            }
            "Offshore Platform" -> float("rig", 0f, -0.16f, 1.75f, 0f)
            "Terrace farm" -> terraces()
            "Polder" -> Fields(site, this, ground, country).polder(isPillaged)
            "City ruins" -> cityRuins()
            else -> return false
        }
        return true
    }

    fun encampment() {
        yard(0f, -0.04f, 0.56f, "dirt", DUST)
        val radius = 0.62f
        val count = 13
        for (i in 0 until count) {
            // Open towards the viewer
            val from = PI.toFloat() * (0.5f + 0.13f) + i * PI.toFloat() * (2 - 0.26f) / count
            val to = from + PI.toFloat() * (2 - 0.26f) / count
            piece("palisade", cos(from) * radius, sin(from) * radius, cos(to) * radius, sin(to) * radius, 1.6f)
        }
        for (side in intArrayOf(-1, 1)) put("lookout", 0.32f * side, 0.55f, 1.5f)
        put("warband", 0f, -0.08f, 1.75f)
    }

    fun ancientRuins() = put("ancient", 0f, -0.16f, 1.9f)

    //region Placing

    var culture = ""
        private set
    var era = 0
        private set
    private var tints = Tints.PLAIN

    private fun model(name: String): Prefab = Prefabs[MODELS.find(name, culture, era)!!]!!

    /** Height of the ground, also beyond the tile's edge */
    fun ground(localX: Float, localZ: Float): Float {
        // Most places are well inside
        if (abs(localX) < 0.45f && abs(localZ) < 0.80f) return site.ground(localX, localZ)
        val x = site.x + localX
        val z = site.z + localZ
        val tile = country.tileAt(x, z)
        return if (tile < 0) site.ground(localX, localZ) else site.field.surfaceHeight(tile, site.grid.wrapNear(x, site.grid.x[tile]), z, site.sample)
    }

    /** Whether the land is dry, and nobody else's: not a street, a mountain or another kind of works */
    fun isFree(localX: Float, localZ: Float): Boolean {
        val tile = country.tileAt(site.x + localX, site.z + localZ)
        if (tile < 0 || tile != site.tile && !isOpen(tile)) return false
        return ground(localX, localZ) > 0.03f && site.sample.river > 0.62f && !isKeptOut(localX, localZ)
    }
    /** Draw less where it is hardly missed: Economy quality */
    var isSparing = false
    /** Whether fields may reach a little into another tile */
    var isOpen: (tile: Int) -> Boolean = { true }

    fun isOnRoad(localX: Float, localZ: Float, distance: Float = 0.12f) = roads.any { hypot(it[0] - localX, it[1] - localZ) < distance }

    fun tree(localX: Float, localZ: Float, size: Float) {
        if (isSparing && site.chance(0.5f)) return
        if (isFree(localX, localZ) && !isOnRoad(localX, localZ) && hypot(localX, localZ) > 0.22f && taken.none { it.touches(localX, localZ, 0.05f) })
            plantTree(site.x + localX, ground(localX, localZ), site.z + localZ, size)
    }

    /** Trodden path from a yard to the nearest road or neighbour */
    fun track(fromX: Float, fromZ: Float) {
        val end = roads.minByOrNull { hypot(it[0] - fromX, it[1] - fromZ) } ?: wayOut ?: return
        val length = hypot(end[0] - fromX, end[1] - fromZ)
        if (length < 0.15f) return
        val bend = site.between(-0.16f, 0.16f) * length
        ground.lane(site.tile, (0..6).map {
            val t = it / 6f
            val sway = 4 * t * (1 - t) * bend
            floatArrayOf(mix(fromX, end[0], t) - (end[1] - fromZ) / length * sway, mix(fromZ, end[1], t) + (end[0] - fromX) / length * sway)
        }, Prefabs.strip("road"), 0.055f, WHITE, 0.2f, if (roads.isEmpty()) 0f else 0.9f)
    }

    /** @param isPlaced Others keep away from it */
    fun put(name: String, localX: Float, localZ: Float, scale: Float, turn: Float = 0f, own: Tints = tints, isSmall: Boolean = false, isPlaced: Boolean = true) =
        place(model(name), localX, localZ, scale, turn, own, isSmall, isPlaced)

    private fun place(prefab: Prefab, localX: Float, localZ: Float, scale: Float, turn: Float, own: Tints, isSmall: Boolean = false, isPlaced: Boolean = true) {
        val reach = max(prefab.width, prefab.depth) * scale * 0.35f
        var low = Float.MAX_VALUE
        var high = -Float.MAX_VALUE
        for (a in intArrayOf(-1, 1)) for (b in intArrayOf(-1, 1)) {
            val height = ground(localX + a * reach, localZ + b * reach)
            low = min(low, height)
            high = max(high, height)
        }
        if (low < 0.005f && high < 0.03f) return
        if (isPlaced) taken.add(CityPlan.Box(localX, localZ, turn, prefab.width * scale / 2, prefab.depth * scale / 2))
        // From afar small things are gone, and a baked shadow would stay behind as a stain
        buildings.add(prefab, site.x + localX, max(max((low + high) / 2, high - 0.07f), ground(localX, localZ) - 0.01f), site.z + localZ, turn, own, scale, isSmall = isSmall, isCasting = !isSmall)
    }

    private fun float(name: String, localX: Float, localZ: Float, scale: Float, turn: Float) =
        buildings.add(model(name), site.x + localX, 0f, site.z + localZ, turn, tints, scale, isCasting = false)

    /** A house like those in the city */
    fun house(plan: String, localX: Float, localZ: Float, turn: Float, scale: Float = 1.55f) =
        place(CulturalModels(culture, era)[plan]!!, localX, localZ, scale, turn, if (era == 0 || era == 1 && culture == "NorthEurope") thatched else tints)
    /** The oldest houses have straw on them, whatever the colour of the roofs that came later */
    private val thatched get() = Tints(tints.paints[1], STRAW, tints.paints[3], tints.paints[4])

    /** A length of fence, hedge or wall between two places, following the ground */
    fun piece(name: String, x0: Float, z0: Float, x1: Float, z1: Float, height: Float, isSmall: Boolean = false) {
        val middleX = (x0 + x1) / 2
        val middleZ = (z0 + z1) / 2
        val y = (ground(x0, z0) + ground(x1, z1)) / 2
        if (y < 0.02f || site.sample.river < 0.5f || isKeptOut(middleX, middleZ) || isOnRoad(middleX, middleZ, 0.15f)) return
        buildings.add(model(name), site.x + middleX, y, site.z + middleZ, atan2(-(z1 - z0), x1 - x0), tints, hypot(x1 - x0, z1 - z0) / PIECE_LENGTH, height, height, isSmall)
    }

    /** Bare ground that fades into the grass */
    fun yard(localX: Float, localZ: Float, size: Float, material: String, paint: Paint) {
        // Blended ground costs more than anything standing on it
        val radius = if (isSparing) size * 0.80f else size
        val strip = Prefabs.strip(material)
        // A narrower strip is drawn larger, along it as well as across
        val repeats = GroundBatch.repeatsPerUnit(YARD_STRIP) * (strip.bottom - strip.top) * 2048 / 48
        // Rows of half a strip counted from the middle, so that the turning points of the mirroring lie on corners
        val step = YARD_STRIP / 2
        val half = (radius * 1.16f / step).toInt() + 1
        val columns = 2 * half
        if (!ground.hasRoomFor((columns + 1) * (columns + 1))) return
        var first = -1
        val wobble = site.angle()
        val isSeen = BooleanArray((columns + 1) * (columns + 1))
        for (row in 0..columns) for (column in 0..columns) {
            val dx = (column - half) * step
            val dz = (row - half) * step
            val direction = atan2(dz, dx)
            // Ragged, in tongues along the ways out
            val edge = radius * (0.92f + 0.13f * sin(direction * 3 + wobble) + 0.09f * sin(direction * 5 + wobble * 2) + 0.07f * sin(direction * 8 - wobble))
            val alpha = ((edge - hypot(dx, dz)) / (radius * 0.45f) + 0.3f).coerceIn(0f, 1f) * 0.95f
            isSeen[row * (columns + 1) + column] = alpha > 0f
            // Mirrored every other time across the strip, so that there is no seam
            val across = (dz / YARD_STRIP + 8f).mod(2f)
            val id = ground.vertex(site.tile, localX + dx, localZ + dz, strip, (dx + 1f) * repeats, if (across > 1f) 2f - across else across, paint, alpha)
            if (first < 0) first = id
        }
        for (row in 0 until columns) for (column in 0 until columns) {
            val at = row * (columns + 1) + column
            val a = first + at
            if (isSeen[at] || isSeen[at + columns + 1] || isSeen[at + 1]) ground.triangle(a, a + columns + 1, a + 1)
            if (isSeen[at + 1] || isSeen[at + columns + 1] || isSeen[at + columns + 2]) ground.triangle(a + 1, a + columns + 1, a + columns + 2)
        }
    }

    /** One field, given by its middle and size along and across the furrows */
    private fun field(localX: Float, localZ: Float, turn: Float, length: Float, depth: Float, material: String, paint: Paint) {
        val columns = max(2, (length / 0.12f).toInt())
        val rows = max(1, (depth / FIELD_STRIP + 0.4f).toInt())
        if (!ground.hasRoomFor((columns + 1) * (rows * 2)) || isKeptOut(localX, localZ)) return
        taken.add(CityPlan.Box(localX, localZ, turn, length / 2, depth / 2))
        val strip = Prefabs.strip(material)
        val c = cos(turn)
        val s = sin(turn)
        val shift = random.nextFloat()
        val repeats = GroundBatch.repeatsPerUnit(depth / rows)
        for (row in 0 until rows) {
            var before = -1
            for (column in 0..columns) {
                val u = (column / columns.toFloat() - 0.5f) * length
                fun corner(v: Float, across: Float) = ground.vertex(site.tile, localX + u * c + v * s, localZ - u * s + v * c, strip, shift + (u + length / 2) * repeats, across, paint, 1f)
                val near = corner((0.5f - row / rows.toFloat()) * depth, 0f)
                corner((0.5f - (row + 1f) / rows) * depth, 1f)
                if (before >= 0) {
                    ground.triangle(before, near, before + 1)
                    ground.triangle(near, near + 1, before + 1)
                }
                before = near
            }
        }
    }

    //endregion

    /** Dug into the slope behind, with what is dug out all around, and the trees gone for props and fuel */
    private fun mine(resource: String?) {
        val ore = ORE[resource] ?: Paint(0.62f, 0.54f, 0.48f)
        val own = Tints(WHITE, ore, tints.paints[3], tints.paints[4])
        val dirty = if (resource == "Coal" || era in 4..5) Paint(0.66f, 0.62f, 0.60f) else Paint(0.94f, 0.84f, 0.72f)
        // One patch only: blended ground is dearer than anything standing on it
        yard(0f, -0.02f, 0.60f, "spoil", ore.towards(dirty, 0.80f).shade(0.92f))
        val isBrine = resource == "Salt" && culture == "EastAsia" && era < 5
        put(if (isBrine) "brine" else "mine", 0f, -0.14f, 2.05f, site.between(-0.12f, 0.12f), own)
        if (era < 5) for (side in intArrayOf(-1, 1)) put("stumps", side * site.between(0.56f, 0.70f), site.between(-0.10f, 0.34f), 1.3f, site.angle(), isSmall = true)
        if (era in 1..4) put("logs", site.between(-0.50f, -0.40f), 0.34f, 1.0f, site.between(-0.5f, 0.5f), isSmall = true)
        track(0f, 0.24f)
    }

    /** A row of plants or a tunnel, made half a unit long */
    fun row(name: String, localX: Float, localZ: Float, turn: Float, length: Float, scale: Float, own: Tints, isSmall: Boolean = false) {
        if (!isFree(localX, localZ) || isOnRoad(localX, localZ)) return
        buildings.add(model(name), site.x + localX, ground(localX, localZ), site.z + localZ, turn, own, length / 0.5f, scale, scale, isSmall)
    }

    private fun quarry(resource: String?) {
        val stone = if (resource == "Marble") Paint(0.84f, 0.82f, 0.79f) else Paint(0.76f, 0.67f, 0.55f)
        yard(0f, 0f, 0.56f, "spoil", stone.shade(1.12f))
        put("quarry", 0f, -0.18f, 1.75f, site.between(-0.12f, 0.12f), Tints(stone, stone, tints.paints[3], tints.paints[4]))
        track(0f, 0.24f)
    }

    /** A clearing in the wood */
    private fun lumberMill() {
        yard(0f, -0.10f, 0.40f, "dirt", DUST.shade(0.86f))
        val side = if (site.chance(0.5f)) 1f else -1f
        put("sawmill", -0.12f * side, -0.32f, 1.7f, 0.1f * side)
        put("logs", 0.36f * side, -0.18f, 1.4f, 0.3f)
        put("harvester", -0.36f * side, 0.06f, 1.4f, if (side > 0) -0.4f else 2.8f)
        if (era in 1..5) put("planks", 0.18f * side, -0.06f, 1.5f, 0.2f)
        site.scatter(5, 0.34f, 0.62f) { x, z -> if (taken.none { it.touches(x, z, 0.06f) }) put("stumps", x, z, 1.35f, site.angle(), isSmall = true) }
        track(0f, -0.02f)
    }

    private fun camp() {
        yard(0f, -0.16f, 0.32f, "dirt", DUST.shade(0.90f))
        if (model("lodge").name.contains('@')) put("lodge", -0.12f, -0.32f, 1.7f, 0.2f)
        else {
            put("lodge", -0.32f, -0.28f, 1.4f, 0.5f)
            put("lodge", 0.00f, -0.42f, 1.5f, 0f)
            put("lodge", 0.30f, -0.30f, 1.3f, -0.5f)
        }
        if (era < 6) put("racks", 0.04f, -0.10f, 1.6f)
        put("logs", 0.40f, -0.10f, 0.9f, 0.8f, isSmall = true)
        track(0f, -0.06f)
    }

    private fun tradingPost() {
        val side = if (site.chance(0.5f)) 1f else -1f
        yard(0f, -0.14f, 0.44f, "dirt", DUST.shade(0.92f))
        put("post", 0.06f * side, -0.22f, 1.6f, site.between(-0.12f, 0.12f))
        if (era in 1..5) {
            house(if (era < 3) "house" else "row", -0.44f * side, -0.26f, 0.35f * side, 1.35f)
            house("house", 0.48f * side, -0.20f, -0.4f * side, 1.3f)
            Fields(site, this, ground, country).gardens(0.3f)
        }
        if (era < 5) {
            put("wagon", 0.36f * side, 0.06f, 1.6f, 0.6f * side, isSmall = true)
            put("well", -0.40f * side, 0.04f, 1.4f, isSmall = true)
        }
        track(0f, 0.02f)
        site.scatter(4, 0.56f, 0.86f) { x, z -> if (taken.none { it.touches(x, z, 0.10f) }) tree(x, z, site.between(0.15f, 0.22f)) }
    }

    private fun greatWork(name: String, scale: Float, isPaved: Boolean) {
        if (isPaved || era == 0) yard(0f, -0.14f, 0.44f, if (isPaved) "paving" else "dirt", if (isPaved) WHITE else DUST.shade(0.92f))
        put(name, 0f, -0.22f, scale)
        track(0f, 0.04f)
        when (name) {
            // Students' and scholars' houses under trees; workers in rows close by; a landmark stands in its park
            "academy" -> hamlet(3, 0.35f, 8)
            "manufactory" -> hamlet(5, 0.35f, 2)
            "customs" -> hamlet(4, 0.25f, 3)
            else -> hamlet(0, 0f, 11)
        }
    }

    /** What gathers around a large building: some houses facing it, gardens, trees */
    private fun hamlet(houses: Int, gardens: Float, trees: Int) {
        val start = site.angle()
        var built = 0
        for (i in 0 until 14) {
            if (built == houses) break
            val angle = start + i * 2.39996f
            val x = cos(angle) * site.between(0.56f, 0.70f)
            val z = sin(angle) * site.between(0.50f, 0.62f)
            // Low in front of the units, and with a view of the thing
            if (z > 0.45f || !isFree(x, z) || isOnRoad(x, z, 0.20f) || taken.any { it.touches(x, z, 0.15f) }) continue
            built++
            yard(x, z, 0.15f, "dirt", DUST.shade(0.92f))
            house(if (era in 3..5 && site.chance(0.5f)) "house" else "cottage", x, z, atan2(-x, -(z + 0.2f)) * 0.6f, 1.25f)
        }
        if (gardens > 0f) Fields(site, this, ground, country).gardens(gardens)
        site.scatter(trees, 0.52f, 0.88f) { x, z -> if (taken.none { it.touches(x, z, 0.10f) }) tree(x, z, site.between(0.14f, 0.22f)) }
    }

    /** All trees cut down for a clear view, a way to the gate, a few huts of those who live from the garrison */
    private fun stronghold(name: String, scale: Float) {
        val side = if (site.chance(0.5f)) 1f else -1f
        // A culture with forts of its own builds its citadels like them, only larger
        val isOwn = era in 1..4 && MODELS.find("fort", culture, era)!!.startsWith("works/$culture/")
        put(if (isOwn) "fort" else name, 0f, -0.06f, scale)
        track(0f, 0.34f)
        if (era < 6) {
            for ((x, z) in arrayOf(0.62f * side to 0.06f, 0.58f * side to 0.30f)) if (isFree(x, z) && !isOnRoad(x, z, 0.18f)) {
                yard(x, z, 0.14f, "dirt", DUST.shade(0.90f))
                house("cottage", x, z, -0.5f * side, 1.2f)
            }
            Fields(site, this, ground, country).gardens(0.22f)
        }
        site.scatter(5, 0.60f, 0.86f) { x, z -> if (taken.none { it.touches(x, z, 0.06f) } && isFree(x, z)) put("stumps", x, z, 1.1f, site.angle(), isSmall = true) }
    }

    /** The shrine of whoever lives here, in a grove, with a paved way to it */
    private fun holySite() {
        if (era < 2 && culture in CHURCHGOERS) yard(0f, -0.20f, 0.34f, "dirt", DUST) else yard(0f, -0.20f, 0.36f, "paving", Paint(1f, 0.96f, 0.88f))
        if (culture == "SouthAsia") put("holy", 0f, -0.20f, 1.75f)
        // Their temples are churches, which came later: before that a ring of stones
        else if (era < 2 && culture in CHURCHGOERS) place(Prefabs["works/landmark"]!!, 0f, -0.22f, 1.75f, 0f, tints)
        else place(CulturalModels(culture, era)["temple"]!!, 0f, -0.26f, 1.9f, 0f, tints)
        track(0f, 0f)
        for (i in 0..8) {
            val angle = PI.toFloat() * (0.92f + 1.16f * i / 8)
            tree(cos(angle) * 0.56f, sin(angle) * 0.50f - 0.06f, site.between(0.17f, 0.24f))
        }
    }

    private fun terraces() {
        // Walls and strips of crops around the slope, open towards the viewer
        for (ring in 0..3) {
            val radius = 0.82f - ring * 0.17f
            val count = 13 - ring * 2
            for (i in 0 until count) {
                val from = PI.toFloat() * (0.93f + 1.14f * i / count)
                val to = PI.toFloat() * (0.93f + 1.14f * (i + 1) / count)
                fun x(a: Float, r: Float) = cos(a) * r
                fun z(a: Float, r: Float) = sin(a) * r * 0.88f
                piece("drystone", x(from, radius), z(from, radius), x(to, radius), z(to, radius), 1.9f)
                val middle = (from + to) / 2
                val inside = radius - 0.075f
                field(x(middle, inside), z(middle, inside), atan2(-(z(to, inside) - z(from, inside)), x(to, inside) - x(from, inside)), hypot(x(to, inside) - x(from, inside), z(to, inside) - z(from, inside)) * 1.04f, 0.115f,
                    if ((ring + i / 3) % 3 == 0) "wheat" else "crops", WHITE)
            }
        }
        house("cottage", 0.12f, -0.08f, 0.2f, 1.3f)
        put("barn", -0.18f, -0.04f, 1.1f, -0.2f)
    }

    private fun cityRuins() {
        yard(0f, -0.06f, 0.78f, "dirt", Paint(0.52f, 0.48f, 0.44f))
        site.scatter(9, 0.16f, 0.66f) { x, z -> put("razed", x, z, site.between(1.1f, 1.5f), site.angle()) }
    }

    companion object {
        val MODELS = WorkModels { Prefabs[it] != null }
        /** Length of the models that [piece] stretches */
        private const val PIECE_LENGTH = 0.2f
        private const val FIELD_STRIP = 0.24f
        private const val YARD_STRIP = 0.22f
        private val WHITE = Paint(1f, 1f, 1f)
        private val CHURCHGOERS = setOf("NorthEurope", "EastEurope", "America")
        private val STRAW = Paint(0.88f, 0.76f, 0.54f)
        private val DUST = Paint(0.98f, 0.92f, 0.80f)

        /** Rows of what, and the colour of flower or fruit */
        val PLANTS = mapOf(
            "Wine" to ("vines" to Paint(0.44f, 0.26f, 0.56f)), "Cotton" to ("bushes" to Paint(1.10f, 1.10f, 1.08f)), "Dyes" to ("bushes" to Paint(0.62f, 0.36f, 0.86f)),
            "Spices" to ("bushes" to Paint(1.0f, 0.44f, 0.22f)), "Silk" to ("orchard" to Paint(1.0f, 0.98f, 0.88f)), "Incense" to ("bushes" to Paint(1.0f, 0.90f, 0.56f)),
            "Sugar" to ("canes" to WHITE), "Citrus" to ("orchard" to Paint(1.10f, 0.64f, 0.18f)), "Bananas" to ("palms" to Paint(1.10f, 0.92f, 0.28f)), "Cocoa" to ("orchard" to Paint(0.76f, 0.38f, 0.22f)),
        )
        private val ORE = mapOf(
            "Iron" to Paint(0.80f, 0.46f, 0.36f), "Coal" to Paint(0.26f, 0.26f, 0.28f), "Copper" to Paint(0.62f, 0.86f, 0.70f), "Gold Ore" to Paint(1.15f, 0.90f, 0.36f), "Silver" to Paint(1.06f, 1.08f, 1.14f),
            "Gems" to Paint(0.76f, 0.44f, 1.0f), "Salt" to Paint(1.15f, 1.12f, 1.10f), "Aluminum" to Paint(0.94f, 0.98f, 1.04f), "Uranium" to Paint(0.70f, 1.05f, 0.48f),
        )
        /** Resources whose plants an improvement draws itself */
        fun drawsResource(improvement: String?, resource: String?) = improvement == "Plantation" && resource in PLANTS || improvement == "Farm" && resource == "Wheat" || improvement == "Pasture" && (resource == "Cattle" || resource == "Sheep" || resource == "Horses") || improvement == "Mine" && resource in ORE ||
            improvement == "Quarry" && (resource == "Marble" || resource == "Stone") || (improvement == "Oil well" || improvement == "Offshore Platform") && resource == "Oil"
    }
}
