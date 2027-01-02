package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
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
    /** Where walls and roads are */
    var clearing = Clearing()
    /** What is on another tile, as far as the player knows */
    var improvementOf: (tile: Int) -> String? = { null }
    /** Places on the roads through this tile */
    var roads: List<FloatArray> = emptyList()
    /** Where the way from here to the rest of the world leaves the tile, if there is one */
    var wayOut: FloatArray? = null
    /** The tracks that begin at a place, see [Tracks.from] */
    /** See [Tracks.loadingPlace] */
    var loadingPlace: (x: Float, z: Float) -> FloatArray? = { _, _ -> null }
    var tracksFrom: (x: Float, z: Float) -> List<List<FloatArray>> = { _, _ -> emptyList() }
        set(value) {
            field = value
            tracks = null
        }
    private var tracks: List<List<FloatArray>>? = null
    /** Fenced land where animals may walk, see [Herd][com.unciv.ui.screens.worldscreen.worldmap.map3d.Herd] */
    val paddocks = ArrayList<FloatArray>()
    /** Parts that turn go here instead of into the buildings */
    var movers: MutableList<Moving> = ArrayList()
    /** What smokes */
    var fumes: MutableList<Fume> = ArrayList()
    /** Whether people of the city work here, as far as the player knows. Nobody else does, and half of the land lies fallow. */
    var isWorked = true
    /** How much of it has been built, 0 to 1. Until it is finished nobody lives here. */
    var progress = 1f
    private val isFinished get() = progress >= 1f
    private var isPillaged = false
    /** Somebody is at work and can be seen */
    val isBusy get() = isWorked && isFinished && !isPillaged
    enum class Land { Mild, Desert, Cold, Jungle }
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
        this.isPillaged = isPillaged
        val isLand = name == "Farm" || name == "Pasture" || name == "Plantation"
        if (progress < BEGUN && !isLand && (MODELS.find(MAIN[name] ?: name, culture, era) != null || name in MAIN)) {
            stakeOut()
            return true
        }
        if (!isFinished) buildings.rise = 0.25f + 0.62f * progress
        val isKnown = construct(name, resource, isDesert, isPillaged)
        buildings.rise = 1f
        if (isKnown && !isFinished && !isLand) supply(0.42f, 0.16f)
        return isKnown
    }

    private fun construct(name: String, resource: String?, isDesert: Boolean, isPillaged: Boolean): Boolean {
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
                boat(-0.36f, -0.16f, 1.9f)
                boat(0.38f, 0.12f, 1.75f)
                float("catch", 0.04f, -0.40f, 1.6f, site.between(-0.4f, 0.4f))
                landing()
            }
            "Academy" -> greatWork("academy", 1.75f, isPaved = era in 1..3)
            "Landmark" -> greatWork("landmark", 1.75f, isPaved = false)
            "Manufactory" -> greatWork("manufactory", 1.75f, isPaved = false)
            "Customs house" -> greatWork("customs", 1.75f, isPaved = false)
            "Holy site" -> holySite()
            "Moai" -> moai()
            "Oil well" -> {
                yard(0f, -0.08f, 0.46f, "spoil", if (era >= 6) Paint(1.10f, 1.02f, 0.88f) else Paint(0.62f, 0.58f, 0.54f))
                put("oil", 0f, -0.14f, 1.75f, site.between(-0.15f, 0.15f))
                track(0f, 0.10f)
            }
            "Offshore Platform" -> float("rig", 0f, -0.16f, 1.75f, 0f)
            "Terrace farm" -> terraces()
            "Polder" -> Fields(site, this, ground, country).polder(isPillaged)
            "City ruins" -> cityRuins(isDesert)
            else -> return false
        }
        return true
    }

    /**
     *  Barbarians live as the land has it: tents of hides, goat hair, turf or leaves behind trunks or thorns; no two camps alike.
     *  @param shore Side on which the sea is, or -1. Those by the sea have come by boat.
     */
    fun encampment(land: Land, shore: Int) {
        belongToNobody()
        yard(0f, -0.02f, 0.54f, "dirt", if (land == Land.Desert) Paint(1.12f, 1.02f, 0.86f) else if (land == Land.Cold) Paint(0.84f, 0.80f, 0.76f) else DUST.shade(0.86f))
        // Never quite round, and never finished
        val wall = if (land == Land.Desert) "thorn" else "stockade"
        val count = 16
        val wobble = site.angle()
        fun reach(i: Int) = 0.62f + 0.06f * sin(i * 2 * PI.toFloat() / count * 2 + wobble) + 0.03f * sin(i * 2 * PI.toFloat() / count * 5 + wobble)
        for (i in 0 until count) {
            // The gate faces the viewer; here and there something is missing
            val middle = (i + 0.5f) * 2 * PI.toFloat() / count
            if (abs(middle - PI.toFloat() / 2) < 0.34f || site.chance(0.10f)) continue
            val from = i * 2 * PI.toFloat() / count
            val to = (i + 1) * 2 * PI.toFloat() / count
            piece(wall, cos(from) * reach(i), sin(from) * reach(i) * 0.92f, cos(to) * reach(i + 1), sin(to) * reach(i + 1) * 0.92f, if (land == Land.Desert) 1.7f else 1.75f)
        }
        val tent = when (land) {
            Land.Desert -> "hovel-desert"
            Land.Cold -> "hovel-cold"
            Land.Jungle -> "hovel-jungle"
            Land.Mild -> "hovel"
        }
        for (i in 0..4) {
            val angle = PI.toFloat() * (1.04f + 0.23f * i) + site.between(-0.06f, 0.06f)
            put(tent, cos(angle) * 0.40f, sin(angle) * 0.34f, site.between(1.35f, 1.75f) * if (i == 2) 1.2f else 1f, atan2(-cos(angle), -sin(angle)) * 0.7f)
        }
        put("warfire", site.between(-0.05f, 0.05f), -0.02f, 1.5f, site.angle())
        at(0f, -0.02f, 0.05f) { x, y, z -> fumes.add(Fume(site.tile, x, y, z, 0.075f, Fume.Kind.Wood)) }
        put("trophies", -0.26f, 0.30f, 1.5f, 0.35f)
        put("loot", 0.30f, 0.16f, 1.35f, site.between(-0.5f, 0.3f))
        if (land != Land.Desert) put("lookout", 0.24f, 0.52f, 1.4f)
        if (shore >= 0) {
            // Down to where the sand gets wet
            val x = HexGrid3D.NEIGHBOR_X[shore] / HexGrid3D.SQRT3
            val z = HexGrid3D.NEIGHBOR_Z[shore] / HexGrid3D.SQRT3
            var out = 0.62f
            while (out < 1.05f && ground(x * out, z * out) > 0.035f) out += 0.03f
            put("raider", x * out - z * 0.12f, z * out + x * 0.12f, 1.7f, atan2(-z, x) + 0.3f)
        }
        // They live off the land around them
        site.scatter(6, 0.74f, 0.94f) { x, z -> if (land != Land.Desert && taken.none { it.touches(x, z, 0.05f) } && isFree(x, z)) put("stumps", x, z, 1.2f, site.angle(), isSmall = true) }
    }

    /** Or it would look like what happened to be built before */
    private fun belongToNobody() {
        culture = ""
        era = 0
        tints = Tints.PLAIN
    }

    /** What people built who are long forgotten; the land says who they were. Around it their walls, and trees on them. */
    fun ancientRuins(land: Land, plantTree: (Float, Float, Float, Float) -> Unit) {
        belongToNobody()
        this.plantTree = plantTree
        val main = when (land) {
            Land.Desert -> "ruin-colossus"
            Land.Jungle -> "ruin-pyramid"
            Land.Cold -> if (site.chance(0.5f)) "ruin-barrow" else "ruin-stones"
            Land.Mild -> listOf("ruin-temple", "ruin-temple", "ruin-stones", "ruin-barrow").random(random)
        }
        yard(0f, -0.10f, 0.50f, "dirt", if (land == Land.Desert) Paint(1.14f, 1.02f, 0.84f) else Paint(0.74f, 0.72f, 0.56f))
        put(main, 0f, -0.16f, 1.9f, site.between(-0.25f, 0.25f))
        val isBuilt = main == "ruin-temple" || main == "ruin-pyramid" || main == "ruin-colossus"
        site.scatter(if (isBuilt) 5 else 2, 0.56f, 0.76f) { x, z ->
            if (z < 0.5f && isFree(x, z) && taken.none { it.touches(x, z, 0.14f) }) put(if (isBuilt && site.chance(0.65f)) "foundation" else "blocks", x, z, 1.4f, site.angle())
        }
        put("blocks", site.between(-0.3f, 0.3f), 0.34f, 1.4f, site.angle(), isSmall = true)
        site.scatter(if (land == Land.Desert || land == Land.Cold) 2 else 8, 0.50f, 0.88f) { x, z -> tree(x, z, site.between(0.15f, 0.26f)) }
    }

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
    fun isFree(localX: Float, localZ: Float) = !heightIfFree(localX, localZ).isNaN()

    /** Height of the ground, or NaN where it is not [free][isFree] */
    fun heightIfFree(localX: Float, localZ: Float): Float {
        val tile = country.tileAt(site.x + localX, site.z + localZ)
        if (tile < 0 || tile != site.tile && !isOpen(tile)) return Float.NaN
        val height = ground(localX, localZ)
        return if (height > 0.03f && site.sample.river > 0.62f && !isKeptOut(localX, localZ) && clearing.isClearOfWalls(localX, localZ)) height else Float.NaN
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

    /** Keeps the tracks from a yard free of what is planted from now on */
    fun reserveTracks(fromX: Float, fromZ: Float) {
        tracks = tracksFrom(fromX, fromZ).also { roads = roads + it.flatten() }
    }

    /** Trodden paths from a yard to the nearest road, or to neighbours that have one to here */
    fun track(fromX: Float, fromZ: Float) {
        for (points in tracks ?: tracksFrom(fromX, fromZ)) ground.lane(site.tile, points, Prefabs.strip("road"), 0.050f, TRACK, 0.2f, 0.8f, isBeaten = true)
        tracks = null
        if (progress >= 1f && !isPillaged) loadingPlace(fromX, fromZ)?.let { (x, z, dx, dz) ->
            val model = Prefabs[MODELS.find("loading", culture, era) ?: return@let] ?: return@let
            buildings.add(model, site.x + x, ground(x, z) + 0.006f, site.z + z, atan2(-dx, -dz), tints, 1f, isCasting = false)
            taken.add(CityPlan.Box(x, z, atan2(-dx, -dz), 0.08f, 0.03f))
        }
    }

    /** @param isPlaced Others keep away from it */
    fun put(name: String, localX: Float, localZ: Float, scale: Float, turn: Float = 0f, own: Tints = tints, isSmall: Boolean = false, isPlaced: Boolean = true) =
        place(model(name), localX, localZ, scale, turn, own, isSmall, isPlaced)

    /** What a model covers. Its own middle need not be that of its place. */
    private fun boxOf(prefab: Prefab, localX: Float, localZ: Float, scale: Float, turn: Float): CityPlan.Box {
        val middleX = (prefab.minX + prefab.maxX) / 2 * scale
        val middleZ = (prefab.minZ + prefab.maxZ) / 2 * scale
        return CityPlan.Box(localX + middleX * cos(turn) + middleZ * sin(turn), localZ - middleX * sin(turn) + middleZ * cos(turn), turn, prefab.width * scale / 2, prefab.depth * scale / 2)
    }

    /** How far the last thing had to move out of the way of a road, x, z and share of its size */
    private var aside = IN_PLACE

    /** The nearest place where something does not stand on a road, for what is large perhaps not in full size. Null if there is none. */
    private fun makeRoom(prefab: Prefab, localX: Float, localZ: Float, scale: Float, turn: Float): FloatArray? {
        if (roads.isEmpty() && clearing.isEmpty) return IN_PLACE
        for (share in SHARES) {
            val halfWidth = prefab.width * scale * share / 2
            val halfDepth = prefab.depth * scale * share / 2
            if (share < 1f && min(halfWidth, halfDepth) < 0.08f) return null
            for (step in 0..9) for (i in 0 until if (step == 0) 1 else 12) {
                val moveX = cos(i * PI.toFloat() / 6) * step * 0.06f
                val moveZ = sin(i * PI.toFloat() / 6) * step * 0.06f
                val x = localX + moveX
                val z = localZ + moveZ
                if (step > 0 && (hypot(x, z) + min(halfWidth, halfDepth) > 0.84f || !isFree(x, z))) continue
                val box = boxOf(prefab, x, z, scale * share, turn)
                if (roads.any { box.touches(it[0], it[1], 0.075f) } || !clearing.isClear(box)) continue
                // Not into each other either
                if (step > 0 && taken.any { it.touches(x, z, min(halfWidth, halfDepth)) }) continue
                return floatArrayOf(moveX, moveZ, share)
            }
        }
        return null
    }

    private fun place(prefab: Prefab, wishX: Float, wishZ: Float, wishScale: Float, turn: Float, own: Tints, isSmall: Boolean = false, isPlaced: Boolean = true) {
        // What belongs to something else stays with it
        aside = if (isPlaced) makeRoom(prefab, wishX, wishZ, wishScale, turn) ?: if (min(prefab.width, prefab.depth) * wishScale < 0.30f) return else IN_PLACE else IN_PLACE
        val localX = wishX + aside[0]
        val localZ = wishZ + aside[1]
        val scale = wishScale * aside[2]
        val reach = max(prefab.width, prefab.depth) * scale * 0.35f
        var low = Float.MAX_VALUE
        var high = -Float.MAX_VALUE
        for (a in intArrayOf(-1, 1)) for (b in intArrayOf(-1, 1)) {
            val height = ground(localX + a * reach, localZ + b * reach)
            low = min(low, height)
            high = max(high, height)
        }
        if (low < 0.005f && high < 0.03f) return
        if (isPlaced) taken.add(boxOf(prefab, localX, localZ, scale, turn))
        val y = max(max((low + high) / 2, high - 0.07f), ground(localX, localZ) - 0.01f)
        if (isFinished && !isPillaged) CHIMNEYS[prefab.name]?.let { places ->
            for (it in places) fumes.add(Fume(site.tile, site.x + localX + (it.x * cos(turn) + it.z * sin(turn)) * scale, y + it.y * scale, site.z + localZ + (-it.x * sin(turn) + it.z * cos(turn)) * scale, it.size, it.kind))
        }
        if (!isFinished) {
            if (isSmall) return
            // Poles around what is large enough
            if (prefab.width * prefab.depth * scale * scale > 0.05f && prefab.height > 0.05f) MODELS.find("scaffold", culture, era)?.let {
                val middleX = (prefab.minX + prefab.maxX) / 2 * scale
                val middleZ = (prefab.minZ + prefab.maxZ) / 2 * scale
                val rise = buildings.rise
                buildings.rise = 1f
                buildings.add(Prefabs[it]!!, site.x + localX + middleX * cos(turn) + middleZ * sin(turn), y, site.z + localZ - middleX * sin(turn) + middleZ * cos(turn), turn, Tints.PLAIN,
                    min(prefab.width * scale, 0.34f) * 10, min(prefab.height * scale * (rise + 0.2f), 0.26f) * 9, min(prefab.depth * scale, 0.28f) * 10, isCasting = false)
                buildings.rise = rise
            }
        }
        if (isFinished) MOVING[prefab.name]?.let { parts ->
            for (part in parts) movers.add(Mover(
                Prefabs[part.name]!!, site.x + localX + (part.x * cos(turn) + part.z * sin(turn)) * scale, y + part.y * scale, site.z + localZ + (-part.x * sin(turn) + part.z * cos(turn)) * scale,
                turn + part.turn, scale, part.motion, site.angle(), isBroken = buildings.charring > 0f
            ))
        }
        // From afar small things are gone, and a baked shadow would stay behind as a stain
        buildings.add(prefab, site.x + localX, y, site.z + localZ, turn, if (own === tints && CulturalModels.isOfOneEra(prefab)) thatched else own, scale, isSmall = isSmall, isCasting = !isSmall)
    }

    /** The first things on a new site: pegs and cords, timber and stone, and those who dig */
    private fun stakeOut() {
        yard(0f, -0.10f, 0.34f, "dirt", DUST.shade(0.86f))
        val turn = site.between(-0.2f, 0.2f)
        put("stakes", 0f, -0.24f, 2.1f, turn)
        put("stakes", -0.34f, 0.10f, 1.2f, turn + 0.2f)
        supply(0.36f, 0.10f)
    }

    private fun supply(localX: Float, localZ: Float) {
        put("material", localX, localZ, 1.5f, site.between(-0.5f, 0.5f), isSmall = false)
        put("hoist", localX - 0.14f, localZ - 0.30f, if (era < 5) 1.7f else 1.6f, site.angle(), isSmall = false)
        walk(localX - 0.06f, localZ, -0.06f, -0.06f)
        walk(-localX, localZ + 0.04f, -0.08f, -0.10f)
    }

    /** Somebody who goes to and fro between two places on the land, with a rest at each end */
    fun walk(fromX: Float, fromZ: Float, toX: Float, toZ: Float) {
        if (isSparing || !isFree(fromX, fromZ) || !isFree(toX, toZ)) return
        val points = 4
        val way = FloatArray(points * 2 * 3)
        for (i in 0 until points * 2) {
            val t = if (i < points) i / (points - 1f) else (2 * points - 1 - i) / (points - 1f)
            val x = mix(fromX, toX, t)
            val z = mix(fromZ, toZ, t)
            way[i * 3] = site.x + x
            way[i * 3 + 1] = ground(x, z) + 0.004f
            way[i * 3 + 2] = site.z + z
        }
        movers.add(Walker(model("hand"), Tints.PLAIN, 1.9f, way, 0.065f, site.random.nextFloat() * 2f, rest = 0.95f))
    }

    /** A team that goes up and down a field, given as a place by the share of its width and depth */
    fun team(name: String, scale: Float, at: (s: Float, t: Float) -> FloatArray) {
        val places = arrayOf(0.14f to 0.20f, 0.86f to 0.20f, 0.86f to 0.41f, 0.14f to 0.41f, 0.14f to 0.62f, 0.86f to 0.62f, 0.86f to 0.82f, 0.14f to 0.82f)
        val way = FloatArray(places.size * 2 * 3)
        // With a place half way, as the land is not quite level
        for (i in 0 until places.size * 2) {
            val from = places[i / 2]
            val to = places[(i / 2 + 1) % places.size]
            val place = if (i % 2 == 0) at(from.first, from.second) else at((from.first + to.first) / 2, (from.second + to.second) / 2)
            way[i * 3] = site.x + place[0]
            way[i * 3 + 1] = ground(place[0], place[1]) + 0.004f
            way[i * 3 + 2] = site.z + place[1]
        }
        movers.add(Walker(model(name), Tints.PLAIN, scale, way, if (era < 5) 0.045f else 0.075f, site.random.nextFloat() * 3f))
    }

    /** Goes around its net */
    private fun boat(localX: Float, localZ: Float, scale: Float) {
        if (isPillaged || !isFinished) return float("fisher", localX, localZ, scale, site.angle())
        val turn = site.angle()
        val points = 14
        val way = FloatArray(points * 3)
        for (i in 0 until points) {
            val a = i * 2 * PI.toFloat() / points
            val x = cos(a) * 0.185f
            val z = sin(a) * 0.135f
            way[i * 3] = site.x + localX + x * cos(turn) + z * sin(turn)
            way[i * 3 + 2] = site.z + localZ - x * sin(turn) + z * cos(turn)
        }
        if (MODELS.find("net", culture, era) != null) float("net", localX, localZ, 1.15f, turn)
        movers.add(Walker(model("fisher"), tints, scale, way, 0.022f, site.random.nextFloat() * 3f, sway = 0.10f, isSmall = false))
    }

    private fun float(name: String, localX: Float, localZ: Float, scale: Float, turn: Float) =
        buildings.add(model(name), site.x + localX, 0f, site.z + localZ, turn, tints, scale, isCasting = false)

    /** The first era, and the second of cultures that have Classical models */
    val isEarly get() = era == 0 || era == 1 && CulturalModels.hasClassical(culture)

    /** A house like those in the city */
    fun house(plan: String, localX: Float, localZ: Float, turn: Float, scale: Float = 1.55f) =
        CulturalModels(culture, era)[plan]!!.let { place(it, localX, localZ, scale, turn, if (era == 0 || era == 1 && !isEarly && culture == "NorthEurope" || CulturalModels.isOfOneEra(it)) thatched else tints) }
    /** The oldest houses have straw on them, whatever the colour of the roofs that came later */
    private val thatched get() = Tints(tints.paints[1], STRAW, tints.paints[3], tints.paints[4])

    /** Where the boats come home to: on the nearest shore, the viewer's side last, as what stands there would hide the boats. Not before a town, which has a harbour. */
    private fun landing() {
        if (progress < 1f) return
        for (side in intArrayOf(1, 2, 0, 3, 5, 4)) {
            val beside = site.grid.neighbors[site.tile * 6 + side]
            if (beside < 0 || site.field.isWater(beside) || site.field.isMountain(beside) || site.grid.tileMap.tileList[beside].isCityCenter()) continue
            val dx = HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.SQRT3
            val dz = HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.SQRT3
            var out = 0.45f
            while (out < 1.05f && site.field.surfaceHeight(site.tile, site.x + dx * out, site.z + dz * out, site.sample) < 0.012f) out += 0.01f
            if (out > 1.02f) continue
            val model = Prefabs[MODELS.find("landing", culture, era) ?: return] ?: return
            buildings.add(model, site.x + dx * out, 0.034f, site.z + dz * out, atan2(-dx, -dz), tints, 1.25f, isCasting = false)
            return
        }
    }

    /** A length of fence, hedge or wall between two places, following the ground */
    fun piece(name: String, x0: Float, z0: Float, x1: Float, z1: Float, height: Float, isSmall: Boolean = false) {
        val middleX = (x0 + x1) / 2
        val middleZ = (z0 + z1) / 2
        val y = (ground(x0, z0) + ground(x1, z1)) / 2
        if (min(ground(x0, z0), ground(x1, z1)) < 0.055f || y < 0.02f || site.sample.river < 0.5f || isKeptOut(middleX, middleZ) || isOnRoad(middleX, middleZ, 0.15f) || !clearing.isClearOfWalls(x0, z0) || !clearing.isClearOfWalls(x1, z1)) return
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
            if (isSeen[at] || isSeen[at + columns + 1] || isSeen[at + 1]) ground.nearTriangle(a, a + columns + 1, a + 1)
            if (isSeen[at + 1] || isSeen[at + columns + 1] || isSeen[at + columns + 2]) ground.nearTriangle(a + 1, a + columns + 1, a + columns + 2)
            if (row % 2 != 0 || column % 2 != 0) continue
            // From high above in steps twice as large
            val down = 2 * (columns + 1)
            if (isSeen[at] || isSeen[at + down] || isSeen[at + 2]) ground.farTriangle(a, a + down, a + 2)
            if (isSeen[at + 2] || isSeen[at + down] || isSeen[at + down + 2]) ground.farTriangle(a + 2, a + down, a + down + 2)
        }
    }

    /** One field, given by its middle and size along and across the furrows */
    private fun field(localX: Float, localZ: Float, turn: Float, length: Float, depth: Float, material: String, paint: Paint) {
        val columns = max(2, (length / 0.12f).toInt())
        val rows = max(1, (depth / FIELD_STRIP + 0.4f).toInt())
        if (!ground.hasRoomFor((columns + 1) * (rows * 2)) || isKeptOut(localX, localZ)) return
        val box = CityPlan.Box(localX, localZ, turn, length / 2, depth / 2)
        if (roads.any { box.touches(it[0], it[1], 0.07f) }) return
        taken.add(box)
        val strip = Prefabs.strip(material)
        val c = cos(turn)
        val s = sin(turn)
        val shift = random.nextFloat()
        val repeats = GroundBatch.repeatsPerUnit(depth / rows)
        var first = -1
        for (row in 0 until rows) {
            var before = -1
            for (column in 0..columns) {
                val u = (column / columns.toFloat() - 0.5f) * length
                fun corner(v: Float, across: Float) = ground.vertex(site.tile, localX + u * c + v * s, localZ - u * s + v * c, strip, shift + (u + length / 2) * repeats, across, paint, 1f)
                val near = corner((0.5f - row / rows.toFloat()) * depth, 0f)
                corner((0.5f - (row + 1f) / rows) * depth, 1f)
                if (before >= 0) {
                    ground.nearTriangle(before, near, before + 1)
                    ground.nearTriangle(near, near + 1, before + 1)
                }
                if (first < 0) first = near
                before = near
            }
        }
        ground.farStrip(first, columns, rows, if (site.field.isHill(site.tile)) 1 else columns)
    }

    //endregion

    /** Dug into the slope behind, with what is dug out all around, and the trees gone for props and fuel */
    private fun mine(resource: String?) {
        val ore = ORE[resource] ?: Paint(0.62f, 0.54f, 0.48f)
        val own = Tints(WHITE, ore, tints.paints[3], tints.paints[4])
        val dirty = if (resource == "Coal" && era >= 3) Paint(0.80f, 0.76f, 0.72f) else Paint(0.94f, 0.84f, 0.72f)
        val isBrine = resource == "Salt" && culture == "EastAsia" && era < 5
        // A late country has mines on every other hill. If all of them were pits, it would look like the moon.
        val wish = UNDERGROUND[resource] ?: if (resource != null) 0 else kind
        if (era >= 6 && !isBrine) when (wish) {
            1 -> return underground("colliery", 1.7f, own)
            2 -> return underground("drift", 1.75f, own)
            // No room for a pit: an older one with a red headframe, which is still something else than those beside it
            else -> if (isTooSteep()) return underground("headframe", 1.8f, own)
        }
        // Before, some still work as their fathers did
        val name = if (isBrine) "brine" else if (era in 4..5 && resource == null && kind == 0) "mine@${era - 1}" else "mine"
        // One patch only: blended ground is dearer than anything standing on it
        yard(0f, -0.02f, 0.60f, "spoil", ore.towards(dirty, 0.86f).shade(1.04f))
        // Each age by what is seen of it from far away: rings of pale rock, straw cones in a row, wheels, a tall engine house, a red tower
        val isPitted = !isBrine && (isEarly || era == 2)
        if (isEarly && !isBrine) firstMine(own)
        else put(name, 0f, if (isPitted) -0.28f else -0.12f, if (isBrine) 2.05f else if (isPitted) 1.7f else if (era in 1..5) 2.5f else 2.2f, site.between(-0.12f, 0.12f), own)
        if (isPitted) for ((i, at) in (if (isEarly) PITS else SEAM).withIndex()) {
            val x = at.first + site.between(-0.04f, 0.04f)
            val z = at.second + site.between(-0.04f, 0.04f)
            if (hypot(x, z) > 0.16f && !isOnRoad(x, z, 0.14f) && (!isEarly || taken.none { it.touches(x, z, 0.06f) })) put("shaft", x, z, if (i % 3 == 0) 1.55f else 1.3f, site.angle(), own)
        }
        if (era < 5) for (side in intArrayOf(-1, 1)) put("stumps", side * site.between(0.56f, 0.70f), site.between(-0.10f, 0.34f), 1.3f, site.angle(), isSmall = true)
        if (era in 1..4) put("logs", site.between(-0.50f, -0.40f), 0.34f, 1.0f, site.between(-0.5f, 0.5f), isSmall = true)
        track(0f, 0.24f)
        if (isBusy && era < 6) {
            walk(-0.04f, 0.06f, 0.30f, 0.20f)
            walk(0.05f, 0.10f, -0.32f, 0.22f)
        }
    }

    /** Its face is cut into a slope, so it needs one that rises behind it and is nearly level before it. Without, they dig from above. */
    private fun firstMine(own: Tints) {
        var bestX = 0f
        var bestZ = -0.28f
        var least = Float.MAX_VALUE
        var levelX = 0f
        var levelZ = 0f
        var leastUneven = Float.MAX_VALUE
        for (x in floatArrayOf(0f, -0.20f, 0.20f)) for (step in 0..6) {
            val z = -0.28f + step * 0.09f
            val floor = ground(x, z)
            val uneven = maxOf(abs(ground(x - 0.18f, z) - floor), abs(ground(x + 0.18f, z) - floor), abs(ground(x, z + 0.10f) - floor))
            val missing = maxOf(floor - ground(x, z - 0.34f), floor - ground(x - 0.26f, z - 0.22f), floor - ground(x + 0.26f, z - 0.22f), floor - ground(x - 0.30f, z - 0.06f), floor - ground(x + 0.30f, z - 0.06f), 0f)
            val fault = max(uneven, missing * 1.5f) + 0.02f * abs(x)
            if (uneven < leastUneven) {
                leastUneven = uneven
                levelX = x
                levelZ = z
            }
            if (fault < least) {
                least = fault
                bestX = x
                bestZ = z
            }
        }
        if (least < FACE_FAULT) put("mine", bestX, bestZ, 1.7f, 0f, own) else put("diggings", levelX, levelZ, 1.4f, 0f, own)
    }

    /** For a pit: its rim would stand out of the slope */
    private fun isTooSteep(): Boolean {
        val around = floatArrayOf(ground(-0.44f, -0.10f), ground(0.44f, -0.10f), ground(0f, 0.06f), ground(-0.3f, -0.4f), ground(0.3f, -0.4f))
        return around.maxOrNull()!! - around.minOrNull()!! > PIT_SLOPE
    }

    /** One of three, and never the same for two tiles side by side */
    private val kind: Int get() = site.grid.tileMap.tileList[site.tile].position.let { (it.x + it.y).mod(3) }

    /** What is dug out leaves through a shaft, and the hill keeps its grass */
    private fun underground(name: String, scale: Float, own: Tints) {
        yard(0f, -0.04f, 0.36f, "dirt", DUST.shade(0.90f))
        put(name, 0f, -0.14f, scale * site.between(0.92f, 1.06f), site.between(-0.4f, 0.4f), own)
        track(0f, 0.12f)
    }

    /** A row of plants or a tunnel, made half a unit long */
    fun row(name: String, localX: Float, localZ: Float, turn: Float, length: Float, scale: Float, own: Tints, isSmall: Boolean = false) {
        if (progress < BEGUN) return
        // Where a road leads through there is a gap
        val pieces = (length / ROW_PIECE + 0.5f).toInt().coerceIn(1, 8)
        fun isClear(i: Int): Boolean {
            val along = ((i + 0.5f) / pieces - 0.5f) * length
            val x = localX + along * cos(turn)
            val z = localZ - along * sin(turn)
            return isFree(x, z) && !isOnRoad(x, z, 0.13f + length / pieces / 2)
        }
        var first = 0
        while (first < pieces) {
            if (!isClear(first)) { first++; continue }
            var end = first + 1
            while (end < pieces && isClear(end)) end++
            val middle = ((first + end) / 2f / pieces - 0.5f) * length
            plant(name, localX + middle * cos(turn), localZ - middle * sin(turn), turn, length * (end - first) / pieces, scale, own, isSmall)
            first = end
        }
    }

    private fun plant(name: String, localX: Float, localZ: Float, turn: Float, length: Float, scale: Float, own: Tints, isSmall: Boolean) {
        // Planted young
        val rise = buildings.rise
        buildings.rise = 1f
        buildings.add(model(name), site.x + localX, ground(localX, localZ), site.z + localZ, turn, own, length / 0.5f, scale * min(1f, 0.2f + 0.8f * progress * progress), scale, isSmall)
        buildings.rise = rise
    }

    private fun quarry(resource: String?) {
        val stone = if (resource == "Marble") Paint(0.88f, 0.86f, 0.83f) else Paint(0.84f, 0.79f, 0.70f)
        yard(0f, 0f, 0.56f, "spoil", stone.shade(1.12f))
        val turn = hillside(tracksFrom(0f, 0.24f).also { tracks = it }, Tints(stone, stone, tints.paints[3], tints.paints[4]))
        put("quarry", 0f, -0.18f, 1.75f, turn ?: site.between(-0.12f, 0.12f), Tints(stone, stone, tints.paints[3], tints.paints[4]))
        track(0f, 0.24f)
        if (isBusy) walk(-0.16f, 0.12f, 0.26f, 0.20f)
    }

    /**
     *  The living rock that a quarry is cut into, round three sides of the pit: cut stone does not lie on a meadow.
     *  Turned a little if a way would run through it, and left out where every way of standing is in one.
     *  @return how it is turned
     */
    private fun hillside(paths: List<List<FloatArray>>, rock: Tints): Float? {
        if (progress < 1f) return null
        val kept = roads + paths.flatten()
        // All of it, or else what is behind and on one side: the left one, or that mirrored
        for (sides in 0..2) for (turn in floatArrayOf(0.06f, -0.45f, 0.45f, -0.9f, 0.9f)) {
            val model = Prefabs[MODELS.find(if (sides == 0) "quarry-face" else "quarry-side", culture, era) ?: return null] ?: return null
            val isClear = ((if (sides == 2) -1 else -4)..(if (sides == 1) 1 else 4)).all { n ->
                val angle = n * 0.46f
                // As the piece is made: an arc that is open in front
                val alongX = 0.30f * sin(angle) * FACE
                val alongZ = -0.245f * cos(angle) * FACE
                val x = alongX * cos(turn) + alongZ * sin(turn)
                val z = -0.10f - alongX * sin(turn) + alongZ * cos(turn)
                isFree(x, z) && kept.none { hypot(it[0] - x, it[1] - z) < 0.15f }
            }
            if (!isClear) continue
            var low = Float.MAX_VALUE
            for (n in 0..5) low = min(low, ground(0.40f * cos(n * 1.05f), -0.16f + 0.36f * sin(n * 1.05f)))
            val isMirrored = sides == 2
            buildings.add(model, site.x, low - 0.004f, site.z - 0.10f, turn + if (isMirrored) PI.toFloat() else 0f, rock, FACE, FACE, if (isMirrored) -FACE else FACE)
            return turn
        }
        return null
    }

    /** A clearing in the wood */
    private fun lumberMill() {
        yard(0f, -0.10f, if (era < 2) 0.52f else 0.40f, "dirt", DUST.shade(0.86f))
        val side = if (site.chance(0.5f)) 1f else -1f
        // The later ones have their logs in the yard
        val isWhole = era !in 2..5
        put("sawmill", if (isWhole) 0f else -0.12f * side, if (isWhole) -0.24f else -0.32f, if (era < 2) 2.0f else 1.7f, 0.1f * side)
        if (era < 2) {
            house("house", 0.46f * side, 0.10f, -0.5f * side, 1.4f)
            put("planks", 0.10f * side, 0.16f, 1.6f, 0.2f)
            put("logs", -0.46f * side, 0.16f, 1.5f, 0.5f)
        }
        if (!isWhole) put("logs", 0.36f * side, -0.18f, 1.4f, 0.3f)
        put("harvester", -0.36f * side, 0.06f, 1.4f, if (side > 0) -0.4f else 2.8f)
        if (era in 2..5) put("planks", 0.18f * side, -0.06f, 1.5f, 0.2f)
        site.scatter(5, 0.34f, 0.62f) { x, z -> if (taken.none { it.touches(x, z, 0.06f) }) put("stumps", x, z, 1.35f, site.angle(), isSmall = true) }
        track(0f, -0.02f)
        if (isBusy) walk(0.30f * side, -0.04f, -0.10f * side, -0.06f)
    }

    /** Wattle around a place, open towards the viewer and where a way leads out */
    private fun enclosure(middleX: Float, middleZ: Float, radius: Float, from: Float, to: Float) {
        val count = ((to - from) * radius / 0.19f).toInt().coerceAtLeast(3)
        for (i in 0 until count) {
            val a = from + (to - from) * i / count
            val b = from + (to - from) * (i + 1) / count
            piece("hurdle", middleX + cos(a) * radius, middleZ + sin(a) * radius * 0.86f, middleX + cos(b) * radius, middleZ + sin(b) * radius * 0.86f, 1.5f)
        }
    }

    private fun camp() {
        val isEarly = model("lodge").name.let { it == "works/lodge" || it.endsWith("@0") }
        yard(0f, -0.16f, if (isEarly) 0.50f else 0.32f, "dirt", DUST.shade(0.90f))
        val name = model("lodge").name
        // All in one, but for the tents of some cultures and the huts and lodges of later times
        val isWhole = era >= 6 || isEarly
        if (isEarly) {
            put("lodge", 0f, -0.22f, 2.1f, 0f)
            enclosure(0f, -0.16f, 0.66f, 0.82f * PI.toFloat(), 2.18f * PI.toFloat())
            put("racks", 0.36f, 0.12f, 1.7f, -0.5f)
            house(if (this.isEarly) "cottage" else "house", -0.42f, 0.08f, 0.6f, 1.35f)
        } else if (isWhole) put("lodge", 0f, -0.24f, 1.7f, 0f)
        else if (name.contains('@')) put("lodge", -0.12f, -0.32f, 1.7f, 0.2f)
        else {
            put("lodge", -0.32f, -0.28f, 1.4f, 0.5f)
            put("lodge", 0.00f, -0.42f, 1.5f, 0f)
            put("lodge", 0.30f, -0.30f, 1.3f, -0.5f)
        }
        if (!isWhole) put("racks", 0.04f, -0.10f, 1.6f)
        val fire = aside
        put("logs", 0.40f, -0.10f, 0.9f, 0.8f, isSmall = true)
        track(0f, -0.06f)
        if (isBusy) walk(0.20f, -0.02f, -0.20f, -0.04f)
        // Over the fire
        if (isBusy && era < 4) at(0.16f + fire[0], -0.16f + fire[1], 0.02f) { x, y, z -> fumes.add(Fume(site.tile, x, y, z, 0.055f, Fume.Kind.Wood)) }
    }

    private inline fun at(localX: Float, localZ: Float, above: Float, action: (Float, Float, Float) -> Unit) = action(site.x + localX, ground(localX, localZ) + above, site.z + localZ)

    /** What the enemy has left: [isFresh] while it still burns */
    fun smolder(isFresh: Boolean) {
        for (i in 0..1) at(-0.25f + i * 0.52f, -0.34f + i * 0.12f, 0.05f) { x, y, z ->
            fumes.add(Fume(site.tile, x, y, z, if (isFresh) 0.17f else 0.11f, if (isFresh) Fume.Kind.Blaze else Fume.Kind.Embers))
        }
    }

    /** Along the line where a road will be */
    fun roadworks() {
        val end = wayOut ?: floatArrayOf(0.5f, 0.3f)
        for (i in 0..2) put("material", end[0] * (0.1f + 0.35f * i), end[1] * (0.1f + 0.35f * i), 1.1f, site.angle())
        put("stakes", end[0] * 0.4f, end[1] * 0.4f, 1.0f, atan2(-end[1], end[0]))
        walk(0f, 0f, end[0] * 0.8f, end[1] * 0.8f)
    }

    private fun tradingPost() {
        val side = if (site.chance(0.5f)) 1f else -1f
        yard(0f, -0.14f, if (isEarly) 0.56f else 0.44f, "dirt", DUST.shade(0.92f))
        // Later there are so many of them side by side that they may not all be the same
        if (era >= 6) put(when (kind) { 0 -> "market"; 1 -> "retail"; else -> "post" }, 0.06f * side, -0.18f, 1.6f, site.between(-0.5f, 0.5f))
        else put("post", if (isEarly) 0f else 0.06f * side, -0.22f, if (isEarly) 2.1f else 1.6f, site.between(-0.12f, 0.12f))
        if (era == 0) {
            house("cottage", -0.56f * side, -0.06f, 0.5f * side, 1.4f)
            house("cottage", 0.54f * side, 0.04f, -0.5f * side, 1.3f)
            // A pen for the beasts that have carried it all here
            enclosure(-0.30f * side, 0.30f, 0.17f, -0.1f, 1.7f * PI.toFloat())
            put("racks", 0.26f * side, 0.24f, 1.4f, 0.3f)
        }
        if (era in 1..5) {
            house(if (isEarly) "cottage" else if (era < 3) "house" else "row", (if (isEarly) -0.54f else -0.44f) * side, -0.26f, 0.35f * side, 1.35f)
            house(if (isEarly) "cottage" else "house", (if (isEarly) 0.56f else 0.48f) * side, -0.20f, -0.4f * side, 1.3f)
            Fields(site, this, ground, country).gardens(0.3f)
        }
        if (era < 5) {
            put("wagon", 0.36f * side, 0.06f, 1.6f, 0.6f * side, isSmall = true)
            put("well", -0.40f * side, 0.04f, 1.4f, isSmall = true)
        }
        track(0f, 0.02f)
        if (isBusy) {
            walk(0.22f * side, -0.02f, -0.24f * side, 0.00f)
            walk(-0.10f * side, 0.12f, 0.30f * side, 0.04f)
        }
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
            // Huts have more to them than later houses
            if (built == (if (era == 0 || era < 4 && culture in HUTS) min(houses, 3) else houses)) break
            val angle = start + i * 2.39996f
            val x = cos(angle) * site.between(0.56f, 0.70f)
            val z = sin(angle) * site.between(0.50f, 0.62f)
            // Low in front of the units, and with a view of the thing
            if (z > 0.45f || !isFree(x, z) || isOnRoad(x, z, 0.20f) || taken.any { it.touches(x, z, 0.15f) }) continue
            built++
            if (era >= 6) {
                put("home", x, z, 1.45f, atan2(-x, -(z + 0.2f)) * 0.6f)
                continue
            }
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
            for ((x, z) in if (era == 0) arrayOf(0.60f * side to 0.16f) else arrayOf(0.62f * side to 0.06f, 0.58f * side to 0.30f)) if (isFree(x, z) && !isOnRoad(x, z, 0.18f)) {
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
        else if (era < 2 && culture in CHURCHGOERS) put("grove", 0f, -0.22f, 1.75f)
        // The churches of the east keep their domes until the Atomic era
        else if (culture in CHURCHGOERS && era >= (if (culture == "EastEurope") 6 else 3)) put("chapel", 0f, -0.22f, if (era >= 6) 1.75f else 1.9f)
        else place(CulturalModels(culture, era)["temple"]!!, 0f, -0.26f, 1.9f, 0f, tints)
        track(0f, 0f)
        for (i in 0..8) {
            val angle = PI.toFloat() * (0.92f + 1.16f * i / 8)
            tree(cos(angle) * 0.56f, sin(angle) * 0.50f - 0.06f, site.between(0.17f, 0.24f))
        }
    }

    private fun terraces() {
        // Walls and strips of crops that follow the slope, open somewhere towards the viewer. No two hills are alike.
        val open = site.between(-0.75f, 0.75f)
        val bulge = site.angle()
        val dent = site.angle()
        fun reach(a: Float) = 1f + 0.10f * sin(2 * a + bulge) + 0.06f * sin(3 * a + dent)
        val crops = if (era >= 5) TERRACE_CROPS else TERRACE_CROPS.reversed()
        var radius = site.between(0.78f, 0.84f)
        for (ring in 0..3) {
            val count = 13 - ring * 2
            // Some go farther round than others
            val start = PI.toFloat() * (1.5f - site.between(0.44f, 0.60f)) - open
            val end = PI.toFloat() * (1.5f + site.between(0.44f, 0.60f)) - open
            val first = random.nextInt(crops.size)
            // How many beds a family has
            val share = 2 + random.nextInt(3)
            for (i in 0 until count) {
                val from = mix(start, end, i / count.toFloat())
                val to = mix(start, end, (i + 1f) / count)
                fun x(a: Float, r: Float) = cos(a) * r * reach(a)
                fun z(a: Float, r: Float) = sin(a) * r * reach(a) * 0.88f
                piece("drystone", x(from, radius), z(from, radius), x(to, radius), z(to, radius), 1.9f)
                if (random.nextInt(12) == 0) continue
                val middle = (from + to) / 2
                val inside = radius - 0.075f
                val (material, paint) = crops[(first + i / share) % crops.size]
                field(x(middle, inside), z(middle, inside), atan2(-(z(to, inside) - z(from, inside)), x(to, inside) - x(from, inside)), hypot(x(to, inside) - x(from, inside), z(to, inside) - z(from, inside)) * 1.04f, 0.115f, material, paint)
            }
            radius -= site.between(0.155f, 0.185f)
        }
        house("cottage", 0.12f, -0.08f, 0.2f, 1.3f)
        put("barn", -0.18f, -0.04f, 1.1f, -0.2f)
        track(0f, 0f)
    }

    /** Streets between burnt shells, the great hall in the middle, the wall breached and the gate down */
    private fun cityRuins(isDesert: Boolean) {
        val turn = site.between(-0.3f, 0.3f)
        val c = cos(turn)
        val s = sin(turn)
        fun x(u: Float, v: Float) = u * c + v * s
        fun z(u: Float, v: Float) = -u * s + v * c
        yard(0f, -0.04f, 0.74f, "spoil", if (isDesert) Paint(1.06f, 0.92f, 0.74f) else Paint(0.62f, 0.58f, 0.54f))
        for (line in listOf((0..8).map { floatArrayOf(x(0.03f, 0.80f - it * 0.075f), z(0.03f, 0.80f - it * 0.075f)) }, (0..8).map { floatArrayOf(x(-0.72f + it * 0.18f, 0.20f), z(-0.72f + it * 0.18f, 0.20f)) }))
            ground.lane(site.tile, line, Prefabs.strip("cobbles"), 0.055f, Paint(0.70f, 0.67f, 0.62f), 0f, 0f)
        put("hallstump", x(0f, -0.16f), z(0f, -0.16f), 1.6f, turn)
        put("gatestump", x(0.03f, 0.64f), z(0.03f, 0.64f), 1.5f, turn)
        val shells = if (isDesert) arrayOf("razed-desert") else arrayOf("razed", "razed", "razed-b")
        for ((u, v) in SHELLS) {
            if (site.chance(0.15f)) continue
            val atU = u + site.between(-0.03f, 0.03f)
            val atV = v + site.between(-0.03f, 0.03f)
            put(shells[random.nextInt(shells.size)], x(atU, atV), z(atU, atV), site.between(1.25f, 1.5f), turn + site.between(-0.12f, 0.12f) + if (site.chance(0.3f)) PI.toFloat() / 2 else 0f)
        }
        val count = 18
        for (i in 0 until count) {
            val from = i * 2 * PI.toFloat() / count
            val to = (i + 1) * 2 * PI.toFloat() / count
            if (abs((from + to) / 2 - PI.toFloat() / 2 + turn) < 0.30f || site.chance(0.38f)) continue
            piece("wallstump", cos(from) * 0.80f, sin(from) * 0.72f, cos(to) * 0.80f, sin(to) * 0.72f, 1.5f)
        }
        // Nature is quick
        site.scatter(6, 0.30f, 0.84f) { atX, atZ -> tree(atX, atZ, site.between(0.12f, 0.20f)) }
    }

    /** A row of ancestors on their platform with the sea or the hill behind them, looking over the village */
    private fun moai() {
        val turn = site.between(-0.18f, 0.18f)
        val c = cos(turn)
        val s = sin(turn)
        fun x(u: Float, v: Float) = u * c + v * s
        fun z(u: Float, v: Float) = -0.26f - u * s + v * c
        put("moai", x(0f, 0f), z(0f, 0f), 1.9f, turn)
        // Whoever stands on it goes with it
        val (moveX, moveZ, share) = aside
        val count = 4 + random.nextInt(4)
        val step = 0.70f / count
        val base = max(ground(x(0f, 0f) + moveX, z(0f, 0f) + moveZ), 0f) + 0.045f * share
        for (i in 0 until count) {
            val u = (i - (count - 1) / 2f) * step
            if (i > 0 && site.chance(0.14f)) {
                put("moai-c", x(u, 0.27f), z(u, 0.27f), 1.7f, turn - PI.toFloat() / 2 + site.between(-0.25f, 0.25f))
                continue
            }
            val prefab = model(if (site.chance(0.45f)) "moai-b" else "moai-a")
            buildings.add(prefab, site.x + moveX + x(0f, 0f) + (x(u, -0.02f) - x(0f, 0f)) * share, base, site.z + moveZ + z(0f, 0f) + (z(u, -0.02f) - z(0f, 0f)) * share, turn + site.between(-0.05f, 0.05f), tints, site.between(1.55f, 2.05f) * share)
        }
        for (side in intArrayOf(-1, 1)) put("harepaenga", side * site.between(0.50f, 0.60f), site.between(0.12f, 0.30f), 1.5f, site.between(-0.4f, 0.4f))
        track(0f, 0.06f)
        site.scatter(4, 0.56f, 0.86f) { atX, atZ -> tree(atX, atZ, 0.17f) }
    }

    /** Where a moving part sits on a model, in the model's own size */
    private class Part(val name: String, val x: Float, val y: Float, val z: Float, val motion: Mover.Motion, val turn: Float = 0f)

    companion object {
        /** Of a row, to be left out where a road is */
        private const val ROW_PIECE = 0.12f
        /** Of trodden earth, not of sand */
        val TRACK = Paint(0.80f, 0.78f, 0.72f)
        private val TERRACE_CROPS = listOf("crops" to Paint(0.94f, 0.98f, 0.88f), "garden" to Paint(0.82f, 0.92f, 0.76f), "wheat" to Paint(0.96f, 0.86f, 0.84f), "crops" to Paint(0.80f, 0.92f, 0.86f), "soil" to Paint(1f, 1f, 1f))
        private const val PIT_SLOPE = 0.17f
        /** Which of the late mines, for what is not dug in an open pit */
        private val UNDERGROUND = mapOf("Coal" to 1, "Gems" to 2, "Salt" to 2, "Uranium" to 2)
        private val IN_PLACE = floatArrayOf(0f, 0f, 1f)
        private val SHARES = floatArrayOf(1f, 0.85f, 0.72f, 0.60f, 0.50f)
        /** By the model that carries them. The numbers are those of tools/buildings3d. */
        private val MOVING = mapOf(
            "works/windmill-body" to listOf(Part("works/part-sails", 0f, 0.119f, 0.036f, Mover.Motion.Sails)),
            "works/sugar@3" to listOf(Part("works/part-canesails", -0.05f, 0.092f, 0.027f, Mover.Motion.Sails)),
            "works/sawmill@2" to listOf(Part("works/part-waterwheel", -0.06f, 0.030f, -0.063f, Mover.Motion.Water)),
            "works/mine@3" to listOf(Part("works/part-waterwheel", -0.128f, 0.036f, 0.028f, Mover.Motion.Water)),
            "works/mine@4" to listOf(Part("works/part-headwheel", 0.006f, 0.104f, -0.010f, Mover.Motion.Wind)),
            "works/mine@5" to listOf(Part("works/part-headwheel", 0.014f, 0.196f, -0.040f, Mover.Motion.Wind)),
            "works/manufactory@2" to listOf(Part("works/part-waterwheel", 0.112f, 0.032f, -0.066f, Mover.Motion.Water, PI.toFloat() / 2), Part("works/part-waterwheel", 0.112f, 0.032f, 0f, Mover.Motion.Water, PI.toFloat() / 2)),
            "works/tower" to listOf(Part("works/part-rotor", 0f, 0.200f, 0.013f, Mover.Motion.Rotor)),
            "works/trough@4" to listOf(Part("works/part-vanes", 0f, 0.122f, 0.010f, Mover.Motion.Vanes)),
            "works/oil@5" to listOf(Part("works/part-beam", 0.052f, 0.046f, 0.040f, Mover.Motion.Nod, 0.2f), Part("works/part-beam", -0.052f, 0.046f, 0.073f, Mover.Motion.Nod, 2.8f)),
            "works/oil@6" to listOf(
Part("works/part-jack-blue", -0.117f, 0.076f, 0.060f, Mover.Motion.Nod), Part("works/part-jack-red", 0.013f, 0.076f, 0.088f, Mover.Motion.Nod), Part("works/part-jack-blue", 0.133f, 0.076f, 0.044f, Mover.Motion.Nod)
            ),
        )
        /** A place on a model from which smoke comes */
        private class Chimney(val x: Float, val y: Float, val z: Float, val kind: Fume.Kind, val size: Float)
        private val CHIMNEYS = mapOf(
            "works/mine@1" to listOf(Chimney(-0.064f, 0.050f, 0.074f, Fume.Kind.Wood, 0.07f)),
            "works/mine@2" to listOf(Chimney(0.081f, 0.040f, 0.0f, Fume.Kind.Wood, 0.07f)),
            "works/mine@4" to listOf(Chimney(-0.106f, 0.160f, -0.044f, Fume.Kind.Coal, 0.10f)),
            "works/mine@5" to listOf(Chimney(0.172f, 0.150f, -0.066f, Fume.Kind.Coal, 0.12f)),
            "works/barn@4" to listOf(Chimney(0.104f, 0.120f, -0.040f, Fume.Kind.Coal, 0.06f)),
            "works/press@4" to listOf(Chimney(0.086f, 0.110f, -0.036f, Fume.Kind.Coal, 0.07f)),
            "works/sugar@3" to listOf(Chimney(0.094f, 0.070f, -0.012f, Fume.Kind.Wood, 0.07f)),
            "works/sawmill@4" to listOf(Chimney(-0.070f, 0.134f, 0.062f, Fume.Kind.Coal, 0.09f)),
            "works/quarry@4" to listOf(Chimney(0.054f, 0.080f, 0.104f, Fume.Kind.Coal, 0.06f)),
            "works/station" to listOf(Chimney(0.064f, 0.130f, -0.012f, Fume.Kind.Coal, 0.08f)),
            "works/manufactory" to listOf(Chimney(-0.060f, 0.060f, -0.050f, Fume.Kind.Wood, 0.07f), Chimney(0.010f, 0.068f, -0.070f, Fume.Kind.Wood, 0.08f)),
            "works/manufactory@2" to listOf(Chimney(0.036f, 0.112f, -0.092f, Fume.Kind.Wood, 0.09f)),
            "works/manufactory@4" to listOf(Chimney(0.140f, 0.262f, -0.090f, Fume.Kind.Coal, 0.14f)),
        )
        /** Below this, a site is only marked out */
        const val BEGUN = 0.34f
        /** Improvements that are built as one, with the model in their middle */
        private val MAIN = mapOf(
            "Mine" to "mine", "Quarry" to "quarry", "Lumber mill" to "sawmill", "Camp" to "lodge", "Trading post" to "post", "Fort" to "fort", "Citadel" to "citadel", "Academy" to "academy", "Landmark" to "landmark",
            "Manufactory" to "manufactory", "Customs house" to "customs", "Holy site" to "holy", "Moai" to "moai", "Oil well" to "oil", "Terrace farm" to "drystone", "Polder" to "windmill-body"
        )
        val MODELS = WorkModels { Prefabs[it] != null }
        /** Length of the models that [piece] stretches */
        private const val PIECE_LENGTH = 0.2f
        /** Size of the rock round a quarry */
        private const val FACE = 1.85f
        private const val FIELD_STRIP = 0.24f
        private const val YARD_STRIP = 0.22f
        private val WHITE = Paint(1f, 1f, 1f)
        private val CHURCHGOERS = setOf("NorthEurope", "EastEurope", "America")
        /** How uneven the ground of a mine may be, or how much lower behind it, for a face of rock to stand there */
        private const val FACE_FAULT = 0.065f
        private val PITS = listOf(-0.50f to -0.10f, 0.48f to -0.14f, -0.24f to 0.10f, 0.26f to 0.06f, -0.52f to 0.28f, 0.52f to 0.24f, 0.04f to 0.40f)
        /** Along the coal under the ground */
        private val SEAM = listOf(-0.62f to 0.02f, -0.40f to 0.16f, -0.16f to 0.24f, 0.12f to 0.22f, 0.36f to 0.12f, 0.60f to -0.02f)
        private val SHELLS = listOf(-0.42f to -0.36f, 0.42f to -0.34f, -0.52f to -0.06f, 0.52f to -0.04f, -0.30f to 0.38f, 0.34f to 0.38f, -0.56f to 0.34f, 0.60f to 0.32f, -0.20f to -0.54f, 0.20f to -0.54f)
        /** Where people live in huts and tents for long */
        private val HUTS = setOf("Steppe", "SubSaharan", "Oceania", "NorthAmerica")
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
