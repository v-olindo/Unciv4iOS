package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.PI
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
internal class Works(private val site: Site, private val buildings: BuildingBatch, private val ground: GroundBatch) {
    private val random get() = site.random
    /** Where something else will stand. Fields and fences stay away. */
    var isKeptOut: (Float, Float) -> Boolean = { _, _ -> false }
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
        when (name) {
            "Farm" -> farm(resource, isDesert, isPillaged, plantTree)
            "Pasture" -> pasture(plantTree)
            "Plantation" -> plantation(resource)
            "Mine" -> {
                yard(0.05f, 0.05f, 0.34f, "dirt", DUST)
                put("mine", 0f, -0.18f, 1.55f, own = Tints(WHITE, ORE[resource] ?: Paint(0.62f, 0.54f, 0.48f), tints.paints[3], tints.paints[4]))
            }
            "Quarry" -> {
                yard(0f, 0.02f, 0.46f, "dirt", Paint(1.15f, 1.12f, 1.02f))
                val stone = if (resource == "Marble") Paint(1.12f, 1.10f, 1.06f) else Paint(1f, 0.94f, 0.82f)
                put("quarry", 0f, -0.16f, 1.55f, own = Tints(stone, WHITE, WHITE, WHITE))
            }
            "Lumber mill" -> {
                yard(0f, -0.10f, 0.40f, "dirt", DUST)
                put("sawmill", -0.12f, -0.34f, 1.7f, 0.1f)
                put("logs", 0.34f, -0.16f, 1.5f, 0.3f)
                put("logs", -0.46f, -0.02f, 1.3f, -0.5f)
                put("planks", 0.16f, -0.06f, 1.6f, 0.2f)
                put("stumps", 0.42f, 0.18f, 1.5f)
                put("stumps", -0.30f, 0.26f, 1.4f, 1f)
            }
            "Camp" -> {
                val tent = if (culture == "NorthAmerica" || culture == "Steppe") "tipi" else "tent"
                yard(0f, -0.16f, 0.30f, "dirt", DUST)
                put(tent, -0.32f, -0.30f, 1.7f, 0.5f)
                put(tent, 0.28f, -0.40f, 1.55f, -0.5f)
                put("racks", 0.02f, -0.12f, 1.6f)
                put("logs", 0.44f, -0.10f, 0.8f, 0.8f)
            }
            "Trading post" -> {
                yard(0f, -0.14f, 0.52f, if (era < 2) "dirt" else "cobbles", if (era < 2) DUST else Paint(1f, 0.96f, 0.88f))
                house("courtyard", -0.34f, -0.36f, 0.3f)
                house("house", 0.10f, -0.50f, -0.1f)
                house("row", 0.44f, -0.30f, -0.6f)
                put("stalls", 0.02f, -0.12f, 1.35f, 0.05f)
                put("wagon", 0.42f, 0.04f, 1.7f, 0.6f)
                put("well", -0.44f, 0.02f, 1.6f)
            }
            "Fort" -> put("fort", 0f, -0.06f, 1.75f)
            "Citadel" -> put("citadel", 0f, -0.06f, 1.75f)
            "Fishing Boats" -> {
                float("fisher", -0.34f, -0.18f, 1.6f, 2.2f)
                float("fisher", 0.36f, 0.10f, 1.45f, -0.7f)
                float("buoys", 0.02f, -0.36f, 1.5f, 0f)
            }
            "Academy" -> put("academy", 0f, -0.22f, 1.75f)
            "Landmark" -> put("landmark", 0f, -0.20f, 1.75f)
            "Manufactory" -> put("manufactory", 0f, -0.22f, 1.75f)
            "Customs house" -> put("customs", 0f, -0.22f, 1.75f)
            "Holy site" -> put("holy", 0f, -0.20f, 1.75f)
            "Moai" -> put("moai", 0f, -0.30f, 1.9f)
            "Oil well" -> {
                yard(0f, -0.14f, 0.46f, "dirt", Paint(0.74f, 0.70f, 0.64f))
                put("oil", 0f, -0.16f, 1.9f)
            }
            "Offshore Platform" -> float("rig", 0f, -0.16f, 1.75f, 0f)
            "Terrace farm" -> terraces()
            "Polder" -> polder(plantTree)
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

    private var culture = ""
    private var era = 0
    private var tints = Tints.PLAIN

    private fun model(name: String): Prefab {
        for (from in era downTo 1) Prefabs["works/$name@$from"]?.let { return it }
        return Prefabs["works/$name"]!!
    }

    private fun put(name: String, localX: Float, localZ: Float, scale: Float, turn: Float = 0f, own: Tints = tints, isSmall: Boolean = false) = place(model(name), localX, localZ, scale, turn, own, isSmall)

    private fun place(prefab: Prefab, localX: Float, localZ: Float, scale: Float, turn: Float, own: Tints, isSmall: Boolean = false) {
        val reach = max(prefab.width, prefab.depth) * scale * 0.35f
        var low = Float.MAX_VALUE
        var high = -Float.MAX_VALUE
        for (a in intArrayOf(-1, 1)) for (b in intArrayOf(-1, 1)) {
            val height = site.ground(localX + a * reach, localZ + b * reach)
            low = min(low, height)
            high = max(high, height)
        }
        if (low < 0.005f && high < 0.03f) return
        taken.add(CityPlan.Box(localX, localZ, turn, prefab.width * scale / 2, prefab.depth * scale / 2))
        buildings.add(prefab, site.x + localX, max(max((low + high) / 2, high - 0.07f), site.ground(localX, localZ) - 0.01f), site.z + localZ, turn, own, scale, isSmall = isSmall)
    }

    private fun float(name: String, localX: Float, localZ: Float, scale: Float, turn: Float) =
        buildings.add(model(name), site.x + localX, 0f, site.z + localZ, turn, tints, scale, isCasting = false)

    /** A house like those in the city */
    private fun house(plan: String, localX: Float, localZ: Float, turn: Float, scale: Float = 1.55f) = place(CulturalModels(culture, era)[plan]!!, localX, localZ, scale, turn, tints)

    /** A length of fence, hedge or wall between two places, following the ground */
    private fun piece(name: String, x0: Float, z0: Float, x1: Float, z1: Float, height: Float, isSmall: Boolean = false) {
        val middleX = (x0 + x1) / 2
        val middleZ = (z0 + z1) / 2
        val y = (site.ground(x0, z0) + site.ground(x1, z1)) / 2
        if (y < 0.02f || site.sample.river < 0.5f || isKeptOut(middleX, middleZ)) return
        buildings.add(model(name), site.x + middleX, y, site.z + middleZ, atan2(-(z1 - z0), x1 - x0), tints, hypot(x1 - x0, z1 - z0) / PIECE_LENGTH, height, height, isSmall)
    }

    /** Bare ground that fades into the grass */
    private fun yard(localX: Float, localZ: Float, radius: Float, material: String, paint: Paint) {
        val strip = Prefabs.strip(material)
        val repeats = GroundBatch.repeatsPerUnit(YARD_STRIP)
        // Rows of half a strip counted from the middle, so that the turning points of the mirroring lie on corners
        val step = YARD_STRIP / 2
        val half = (radius * 1.16f / step).toInt() + 1
        val columns = 2 * half
        if (!ground.hasRoomFor((columns + 1) * (columns + 1))) return
        var first = -1
        val wobble = site.angle()
        for (row in 0..columns) for (column in 0..columns) {
            val dx = (column - half) * step
            val dz = (row - half) * step
            val direction = atan2(dz, dx)
            val edge = radius * (1f + 0.10f * sin(direction * 3 + wobble) + 0.06f * sin(direction * 5))
            val alpha = ((edge - hypot(dx, dz)) / (radius * 0.35f) + 0.4f).coerceIn(0f, 1f) * 0.95f
            // Mirrored every other time across the strip, so that there is no seam
            val across = (dz / YARD_STRIP + 8f).mod(2f)
            val id = ground.vertex(site.tile, localX + dx, localZ + dz, strip, (dx + 1f) * repeats, if (across > 1f) 2f - across else across, paint, alpha)
            if (first < 0) first = id
        }
        for (row in 0 until columns) for (column in 0 until columns) {
            val a = first + row * (columns + 1) + column
            ground.triangle(a, a + columns + 1, a + 1)
            ground.triangle(a + 1, a + columns + 1, a + columns + 2)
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

    private fun farm(resource: String?, isDesert: Boolean, isPillaged: Boolean, plantTree: (Float, Float, Float, Float) -> Unit) {
        // A patchwork around the farmyard, lying as the land does
        val turn = site.between(-0.45f, 0.45f)
        val c = cos(turn)
        val s = sin(turn)
        fun mapX(u: Float, v: Float) = u * c + v * s
        fun mapZ(u: Float, v: Float) = -u * s + v * c
        val burnt = if (isPillaged) 0.38f else 1f
        val crops = when {
            resource == "Wheat" -> listOf("wheat", "wheat", "wheat", "soil")
            isDesert -> listOf("crops", "crops", "soil")
            else -> listOf("crops", "wheat", "soil", "crops", "garden")
        }
        val lines = floatArrayOf(-0.66f, -0.22f, 0.21f, 0.64f)
        for (row in 0..2) {
            val cuts = floatArrayOf(-0.69f, site.between(-0.33f, -0.19f), site.between(0.17f, 0.31f), 0.69f)
            for (column in 0..2) {
                val isYard = row == 0 && column == 1
                val u = (cuts[column] + cuts[column + 1]) / 2
                val v = (lines[row] + lines[row + 1]) / 2
                val width = cuts[column + 1] - cuts[column] - 0.05f
                val depth = lines[row + 1] - lines[row] - 0.05f
                if (!isYard) {
                    val isAcross = site.chance(0.4f)
                    val shade = site.between(0.90f, 1.08f) * burnt
                    field(mapX(u, v), mapZ(u, v), if (isAcross) turn + PI.toFloat() / 2 else turn, if (isAcross) depth else width, if (isAcross) width else depth, crops.random(random), Paint(shade, shade * site.between(0.97f, 1.04f), shade))
                }
                // Hedges or walls between them, with gaps
                val border = if (culture == "NorthEurope" || culture == "America" || culture == "EastEurope") "hedge" else "drystone"
                if (!isPillaged) for (side in 0..1) {
                    if (site.chance(0.25f)) continue
                    val fromU = if (side == 0) cuts[column] + 0.03f else cuts[column + 1]
                    val toU = cuts[column + 1] - (if (side == 0) 0.05f else 0f)
                    val fromV = if (side == 0) lines[row + 1] else lines[row] + 0.03f
                    val toV = lines[row + 1] - (if (side == 0) 0f else 0.05f)
                    val pieces = max(1, (hypot(toU - fromU, toV - fromV) / 0.26f + 0.5f).toInt())
                    for (i in 0 until pieces) {
                        fun along(from: Float, to: Float, at: Int) = mix(from, to, at / pieces.toFloat())
                        piece(
                            border, mapX(along(fromU, toU, i), along(fromV, toV, i)), mapZ(along(fromU, toU, i), along(fromV, toV, i)),
                            mapX(along(fromU, toU, i + 1), along(fromV, toV, i + 1)), mapZ(along(fromU, toU, i + 1), along(fromV, toV, i + 1)), 1.2f, isSmall = true
                        )
                    }
                }
            }
        }
        yard(mapX(0f, -0.46f), mapZ(0f, -0.46f), 0.25f, "dirt", DUST)
        house("house", mapX(-0.12f, -0.52f), mapZ(-0.12f, -0.52f), turn, 1.35f)
        put("barn", mapX(0.12f, -0.50f), mapZ(0.12f, -0.50f), 1.05f, turn - 0.1f)
        put("ricks", mapX(0.02f, -0.34f), mapZ(0.02f, -0.34f), 1.1f, turn, isSmall = true)
        if (site.chance(0.5f)) put("scarecrow", mapX(-0.40f, 0.02f), mapZ(-0.40f, 0.02f), 1.5f, isSmall = true)
        if (era in 2..4 && resource == "Wheat") put("windmill", mapX(0.50f, -0.46f), mapZ(0.50f, -0.46f), 1.5f, 0.2f)
        for (at in arrayOf(floatArrayOf(-0.30f, -0.58f), floatArrayOf(0.74f, 0.20f), floatArrayOf(-0.66f, 0.24f)))
            if (site.chance(0.7f)) site.at(mapX(at[0], at[1]), mapZ(at[0], at[1])) { x, y, z -> plantTree(x, y, z, site.between(0.17f, 0.23f)) }
    }

    private fun pasture(plantTree: (Float, Float, Float, Float) -> Unit) {
        val radius = 0.80f
        for (side in 0 until 6) for (i in 0..2) {
            if (side == 4 && i == 1) continue // gate towards the viewer
            val next = (side + 1) % 6
            fun x(at: Int) = mix(CORNER_X[side], CORNER_X[next], at / 3f) * radius
            fun z(at: Int) = mix(CORNER_Z[side], CORNER_Z[next], at / 3f) * radius
            piece("fence", x(i), z(i), x(i + 1), z(i + 1), 1.7f, isSmall = true)
        }
        yard(-0.28f, -0.34f, 0.24f, "dirt", DUST)
        put("barn", -0.34f, -0.44f, 1.35f, 0.5f)
        house("cottage", 0.06f, -0.58f, 0.05f, 1.4f)
        put("ricks", -0.10f, -0.36f, 1.4f, 0.4f, isSmall = true)
        put("well", 0.24f, -0.46f, 1.4f, 0.3f, isSmall = true)
        for (i in 0..1) site.at(0.46f + i * 0.12f, -0.40f + i * 0.20f) { x, y, z -> plantTree(x, y, z, site.between(0.20f, 0.26f)) }
    }

    private fun plantation(resource: String?) {
        val turn = site.between(-0.25f, 0.25f)
        val c = cos(turn)
        val s = sin(turn)
        val (row, colour) = PLANTS[resource] ?: ("bushes" to Paint(0.96f, 0.80f, 0.46f))
        val own = Tints(WHITE, colour, WHITE, WHITE)
        // Two blocks of rows with a cart track between them
        val spacing = if (row == "orchard") 0.24f else 0.135f
        val count = (1.02f / spacing).toInt()
        for (i in 0 until count) for (block in intArrayOf(-1, 1)) {
            val v = -0.36f + i * spacing
            val reach = if (kotlin.math.abs(v) > 0.45f) 0.80f else 1f
            val u = block * (0.36f * reach + 0.03f)
            if (block == 1 && v < -0.18f) continue // the house
            val x = u * c + v * s
            val z = -u * s + v * c
            if (row != "orchard") field(x, z, turn, 0.62f * reach, spacing, "dirt", Paint(0.80f, 0.70f, 0.56f))
            put(row, x, z, 1.2f * reach, turn, own)
        }
        house("villa", 0.40f, -0.44f, -0.25f, 1.5f)
        put("wagon", 0.10f, -0.40f, 1.5f, 0.4f, isSmall = true)
        put("well", 0.62f, -0.24f, 1.4f, isSmall = true)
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
        house("cottage", 0.10f, -0.08f, 0.2f, 1.4f)
        house("cottage", -0.16f, -0.02f, -0.3f, 1.2f)
    }

    private fun polder(plantTree: (Float, Float, Float, Float) -> Unit) {
        // Long strips between straight ditches
        for (i in -3..3) {
            val x = i * 0.215f
            val reach = 0.82f - kotlin.math.abs(x) * 0.45f
            val (material, paint) = when (i.mod(4)) {
                0 -> "garden" to WHITE
                1 -> "crops" to Paint(1.35f, 0.74f, 0.92f) // tulips
                2 -> "wheat" to WHITE
                else -> "crops" to WHITE
            }
            field(x, 0f, PI.toFloat() / 2, reach * 2, 0.165f, material, paint)
            field(x + 0.107f, 0f, PI.toFloat() / 2, reach * 2, 0.045f, "pool", Paint(0.90f, 0.95f, 1f))
        }
        put("windmill", 0.34f, -0.44f, 2.2f, -0.2f)
        put("windmill", -0.52f, -0.28f, 1.8f, 0.2f)
        house("cottage", -0.20f, -0.54f, 0.1f, 1.4f)
        for (i in 0..2) site.at(-0.02f + i * 0.09f, -0.66f) { x, y, z -> plantTree(x, y, z, 0.17f) }
    }

    private fun cityRuins() {
        yard(0f, -0.06f, 0.78f, "dirt", Paint(0.52f, 0.48f, 0.44f))
        site.scatter(9, 0.16f, 0.66f) { x, z -> put("razed", x, z, site.between(1.1f, 1.5f), site.angle()) }
    }

    companion object {
        /** Length of the models that [piece] stretches */
        private const val PIECE_LENGTH = 0.2f
        private const val FIELD_STRIP = 0.24f
        private const val YARD_STRIP = 0.22f
        private val WHITE = Paint(1f, 1f, 1f)
        private val DUST = Paint(0.98f, 0.92f, 0.80f)

        /** Rows of what, and the colour of flower or fruit */
        private val PLANTS = mapOf(
            "Wine" to ("vines" to Paint(0.44f, 0.26f, 0.56f)), "Cotton" to ("bushes" to Paint(1.10f, 1.10f, 1.08f)), "Dyes" to ("bushes" to Paint(0.62f, 0.36f, 0.86f)),
            "Spices" to ("bushes" to Paint(1.0f, 0.44f, 0.22f)), "Silk" to ("orchard" to Paint(1.0f, 0.98f, 0.88f)), "Incense" to ("bushes" to Paint(1.0f, 0.90f, 0.56f)),
            "Sugar" to ("canes" to WHITE), "Citrus" to ("orchard" to Paint(1.10f, 0.64f, 0.18f)), "Bananas" to ("orchard" to Paint(1.10f, 0.92f, 0.28f)), "Cocoa" to ("orchard" to Paint(0.76f, 0.38f, 0.22f)),
        )
        private val ORE = mapOf(
            "Iron" to Paint(0.80f, 0.46f, 0.36f), "Coal" to Paint(0.26f, 0.26f, 0.28f), "Copper" to Paint(0.62f, 0.86f, 0.70f), "Gold Ore" to Paint(1.15f, 0.90f, 0.36f), "Silver" to Paint(1.06f, 1.08f, 1.14f),
            "Gems" to Paint(0.76f, 0.44f, 1.0f), "Salt" to Paint(1.15f, 1.12f, 1.10f), "Aluminum" to Paint(0.94f, 0.98f, 1.04f), "Uranium" to Paint(0.70f, 1.05f, 0.48f),
        )
        /** Resources whose plants an improvement draws itself */
        fun drawsResource(improvement: String?, resource: String?) = improvement == "Plantation" && resource in PLANTS || improvement == "Farm" && resource == "Wheat" || improvement == "Mine" && resource in ORE ||
            improvement == "Quarry" && (resource == "Marble" || resource == "Stone") || (improvement == "Oil well" || improvement == "Offshore Platform") && resource == "Oil"
    }
}
