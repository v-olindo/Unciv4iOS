package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.utils.JsonReader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.view.ForeignCityView
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/**
 *  Cities. How one looks follows from who built it (culture), how old it is (era) and how large it is (population).
 *
 *  From the middle outwards: a landmark of its culture, rings of houses that fill up as people come, walls once built, and world wonders in
 *  the corners. An avenue leads to the gate at the front, where the garrison stands.
 */
internal class CityBuilder(private val site: Site, private val props: PropBuilder, private val details: PropBuilder, private val decals: DecalBuilder) {
    private val random get() = site.random

    private enum class Roof { Gable, Flat, Hipped, Round, Yurt, Vault }

    /** @param walls,roofs Each house takes one at random */
    private class Style(
        val roof: Roof, val walls: List<Paint>, val roofs: List<Paint>, val stone: Paint,
        /** What stands in the middle: (x, y, z, scale, era) */
        val landmark: CityBuilder.(Float, Float, Float, Float, Int) -> Unit
    )

    private class Age(val era: Int) {
        val isAncient get() = era < 2
        val isIndustrial get() = era in 4..5
        val isModern get() = era > 5
    }

    fun build(city: ForeignCityView) {
        val style = STYLES[cultureOf(city)] ?: STYLES.getValue("Mediterranean")
        val age = Age(city.owningCiv().getEraNumber())
        val population = city.getPopulationCount()
        val banner = Paint(city.getNationOuterColor())
        val trim = Paint(city.getCivInnerColor())
        val wonders = Wonders.of(city)

        pave(if (hasWalls(city) && !age.isModern) 20 else population, age)
        val scale = (if (city.isCapital()) 0.98f else 0.78f) + min(population, 20) * 0.010f
        site.at(0f, -0.10f) { x, y, z ->
            style.landmark(this, x, y - 0.02f, z, scale, age.era)
            // On a pole beside it
            flag(x + 0.25f * scale, y, z + 0.16f, 0.50f * scale, banner, trim)
        }
        for ((slot, wonder) in wonders.withIndex()) site.at(WONDER_X[slot], WONDER_Z[slot]) { x, y, z -> Wonders.build(wonder, props, x, y - 0.02f, z, site.random) }
        houses(style, age, population, wonders.size, 0.25f * scale)
        if (hasWalls(city) && !age.isModern) walls(style, age, banner)
        harbour()
    }

    /** Trodden earth, later cobbles, with an avenue to the gate */
    private fun pave(population: Int, age: Age) {
        val r = if (age.isAncient) 0.56f else 0.55f
        val g = if (age.isAncient) 0.47f else 0.52f
        val b = if (age.isAncient) 0.34f else 0.46f
        val radius = min(0.55f + population * 0.022f, 0.88f)
        decals.disc(site.tile, 0f, 0f, radius, MeshWriter.packBytes(r, g, b, 0.85f), MeshWriter.packBytes(r, g, b, 0f))
        decals.strip(site.tile, 0f, 0.14f, 0f, 0.86f, 0.13f, MeshWriter.packBytes(r * 1.18f, g * 1.18f, b * 1.15f, 0.85f), 5)
    }

    private fun houses(style: Style, age: Age, population: Int, wonders: Int, free: Float) {
        var left = min(18 + (population * 3.4f).toInt(), 112)
        for ((ring, ringRadius) in RINGS.withIndex()) {
            val room = (ringRadius * 2 * PI.toFloat() / 0.152f).toInt()
            // The outer rings fill up a side at a time
            val start = site.angle()
            for (i in 0 until min(room, left)) {
                val direction = (if (left < room) start else 0f) + (i + 0.5f) * 2 * PI.toFloat() / room + site.between(-0.05f, 0.05f)
                val radius = ringRadius + site.between(-0.018f, 0.018f)
                val localX = cos(direction) * radius
                val localZ = sin(direction) * radius
                if (localZ > 0f && abs(localX) < 0.085f) continue // the avenue
                if (abs(localX) < free && localZ + 0.10f in -free..free) continue
                if ((0 until wonders).any { abs(localX - WONDER_X[it]) < 0.23f && abs(localZ - WONDER_Z[it]) < 0.20f }) continue
                site.at(localX, localZ) { x, y, z ->
                    // Gardens and courtyards, more of them further out
                    if (site.chance(0.05f + ring * 0.035f)) {
                        tree(style, x, y, z)
                        return@at
                    }
                    // Fronts face the middle
                    val turn = atan2(localX, localZ) + site.between(-0.12f, 0.12f)
                    val storeys = 1f + (if (ring == 0) 0.35f else if (ring == 1) 0.15f else 0f) + min(population, 24) * 0.012f
                    house(style, age, ring, x, y, z, site.between(0.108f, 0.140f), storeys, turn)
                }
            }
            left -= room
            if (left <= 0) return gardens(style, ringRadius + 0.10f, wonders)
        }
    }

    /** Trees around the last houses */
    private fun gardens(style: Style, innerRadius: Float, wonders: Int) {
        if (innerRadius > 0.76f) return
        site.scatter(12, innerRadius, 0.80f) { localX, localZ ->
            if (abs(localX) < 0.10f || (0 until wonders).any { abs(localX - WONDER_X[it]) < 0.23f && abs(localZ - WONDER_Z[it]) < 0.20f }) return@scatter
            site.at(localX, localZ) { x, y, z -> tree(style, x, y, z) }
        }
    }

    private fun tree(style: Style, x: Float, y: Float, z: Float) = when {
        style.roof == Roof.Flat && site.chance(0.6f) -> props.palm(x, y, z, site.between(0.17f, 0.23f), site.angle())
        style === STYLES["Mediterranean"] && site.chance(0.5f) -> props.conifer(x, y, z, site.between(0.15f, 0.20f), Flora.PINE, site.angle())
        else -> props.broadleaf(x, y, z, site.between(0.12f, 0.18f), Flora.OAK.shade(site.between(0.8f, 1.1f)), site.angle(), random)
    }

    private fun house(style: Style, age: Age, ring: Int, x: Float, y: Float, z: Float, size: Float, storeys: Float, turn: Float) {
        val tone = site.between(0.90f, 1.08f)
        val height = size * 0.62f * storeys
        if (age.isModern && ring < 2) {
            // Towers downtown
            val tall = size * site.between(1.6f, 3.6f)
            val glass = GLASS.random(random).shade(tone)
            props.cast(x, z, size * 0.45f, tall)
            props.box(x, y - 0.03f, z, size * 0.86f, tall + 0.03f, size * 0.86f, turn, glass, CONCRETE)
            for (floor in 1..3) details.box(x, y + tall * floor / 4, z, size * 0.90f, 0.008f, size * 0.90f, turn, CONCRETE)
            if (site.chance(0.3f)) details.cone(x, y + tall, z, 0.006f, 0.003f, 0.12f, 3, CONCRETE)
            return
        }
        val isBrick = site.chance(if (age.isModern) 0.55f else if (age.isIndustrial) 0.45f else 0f)
        val walls = (if (isBrick) BRICK.random(random) else style.walls.random(random)).shade(tone)
        val roof = (if (isBrick) SLATE else style.roofs[if (site.chance(0.68f)) 0 else random.nextInt(style.roofs.size)]).shade(site.between(0.90f, 1.08f))
        props.cast(x, z, size * 0.46f, height + size * 0.25f)
        when (if (isBrick) Roof.Gable else style.roof) {
            Roof.Gable -> {
                props.box(x, y - 0.03f, z, size * 1.05f, height + 0.03f, size * 0.74f, turn, walls)
                props.gable(x, y + height, z, size * 1.20f, size * 0.44f, size * 0.96f, turn, roof, walls)
            }
            Roof.Flat -> {
                props.box(x, y - 0.03f, z, size, height * 1.15f + 0.03f, size * 0.88f, turn, walls, walls.shade(1.12f))
                // A room or an awning on the roof
                if (site.chance(0.45f)) props.box(x, y + height * 1.15f, z, size * 0.46f, height * 0.5f, size * 0.42f, turn, walls.shade(1.04f), walls.shade(1.15f))
                else details.box(x, y + height * 1.15f, z, size * 0.5f, 0.012f, size * 0.4f, turn, style.roofs.random(random))
            }
            Roof.Hipped -> {
                props.box(x, y - 0.03f, z, size, height + 0.03f, size * 0.74f, turn, walls)
                // Wide eaves, and a steeper part above
                props.frustum(x, y + height * 0.94f, z, size * 1.42f, size * 1.10f, size * 0.74f, size * 0.40f, size * 0.20f, turn, roof)
                props.gable(x, y + height * 0.94f + size * 0.20f, z, size * 0.78f, size * 0.20f, size * 0.42f, turn, roof.shade(1.08f), walls)
            }
            Roof.Round -> {
                props.cone(x, y - 0.03f, z, size * 0.46f, size * 0.46f, height * 0.85f + 0.03f, 7, walls, 0f)
                props.cone(x, y + height * 0.78f, z, size * 0.64f, 0f, size * 0.62f, 7, roof, 0.8f)
            }
            Roof.Yurt -> {
                props.cone(x, y - 0.03f, z, size * 0.52f, size * 0.52f, size * 0.36f + 0.03f, 8, walls, 0f)
                props.cone(x, y + size * 0.33f, z, size * 0.57f, size * 0.10f, size * 0.26f, 8, roof, 1f)
            }
            Roof.Vault -> {
                props.box(x, y - 0.03f, z, size * 1.55f, height * 0.7f + 0.03f, size * 0.70f, turn, walls)
                props.vault(x, y + height * 0.66f, z, size * 1.62f, size * 0.42f, size * 0.76f, turn, roof, walls)
            }
        }
        if (isBrick && site.chance(0.35f)) props.cone(x + size * 0.3f, y + height * 0.6f, z, 0.014f, 0.011f, size * 1.25f, 5, BRICK[0].shade(0.8f), 0f)
    }

    private fun walls(style: Style, age: Age, banner: Paint) {
        val stone = style.stone
        val height = if (age.isAncient) 0.14f else 0.18f
        val turnPerPost = 2 * PI.toFloat() / WALL_POSTS
        for (i in 0 until WALL_POSTS) {
            val direction = PI.toFloat() / 2 + (i + 0.5f) * turnPerPost
            val next = direction + turnPerPost
            val isGate = i == WALL_POSTS - 1
            site.at(cos(direction) * WALL_RADIUS, sin(direction) * WALL_RADIUS) { x, y, z ->
                val isGateTower = i == 0 || isGate
                val tower = height * (if (isGateTower) 1.75f else 1.4f)
                props.cast(x, z, 0.06f, tower)
                props.box(x, y - 0.05f, z, 0.105f, tower + 0.05f, 0.105f, -direction, stone, stone.shade(0.8f))
                props.box(x, y + tower, z, 0.125f, 0.03f, 0.125f, -direction, stone.shade(1.08f), stone.shade(0.75f))
                if (isGateTower) flag(x, y + tower, z, 0.17f, banner, banner.shade(1.2f))
            }
            if (isGate) continue
            val middle = direction + turnPerPost / 2
            val radius = WALL_RADIUS * cos(turnPerPost / 2)
            site.at(cos(middle) * radius, sin(middle) * radius) { x, y, z ->
                // Follows sloping ground by reaching deep into it
                val low = min(site.ground(cos(direction) * WALL_RADIUS, sin(direction) * WALL_RADIUS), site.ground(cos(next) * WALL_RADIUS, sin(next) * WALL_RADIUS))
                val length = 2 * WALL_RADIUS * sin(turnPerPost / 2)
                val along = PI.toFloat() / 2 - middle
                props.cast(x - sin(middle) * length * 0.25f, z + cos(middle) * length * 0.25f, 0.07f, height)
                props.cast(x + sin(middle) * length * 0.25f, z - cos(middle) * length * 0.25f, 0.07f, height)
                props.box(x, min(low, y) - 0.05f, z, length, y - min(low, y) + height + 0.05f, 0.045f, along, stone.shade(0.96f), stone.shade(0.82f))
                for (notch in -2..2)
                    details.box(x - sin(middle) * notch * length * 0.2f, y + height, z + cos(middle) * notch * length * 0.2f, length * 0.10f, 0.022f, 0.045f, along, stone.shade(1.05f))
            }
        }
    }

    /** A jetty and boats where the sea is next door */
    private fun harbour() {
        for (k in HARBOUR_SIDES) {
            val neighbor = site.grid.neighbors[site.tile * 6 + k]
            if (neighbor < 0 || !site.field.isWater(neighbor)) continue
            val dx = HexGrid3D.NEIGHBOR_X[k] / 1.7320508f
            val dz = HexGrid3D.NEIGHBOR_Z[k] / 1.7320508f
            val turn = atan2(-dz, dx)
            props.box(site.x + dx * 1.02f, 0.015f, site.z + dz * 1.02f, 0.42f, 0.025f, 0.075f, turn, TIMBER, TIMBER.shade(1.35f))
            for (post in 0..2) details.box(site.x + dx * (0.88f + post * 0.16f), -0.05f, site.z + dz * (0.88f + post * 0.16f), 0.018f, 0.12f, 0.10f, turn, TIMBER.shade(0.8f))
            props.boat(site.x + dx * 1.10f - dz * 0.17f, 0f, site.z + dz * 1.10f + dx * 0.17f, 0.21f, turn)
            return
        }
    }

    private fun flag(x: Float, y: Float, z: Float, height: Float, cloth: Paint, trim: Paint) {
        props.cone(x, y - 0.02f, z, 0.008f, 0.006f, height + 0.02f, 3, TIMBER)
        props.pennant(x, y + height, z, height * 0.42f + 0.05f, height * 0.18f + 0.03f, cloth, trim)
    }

    //region Landmarks

    private fun stepped(x: Float, y: Float, z: Float, width: Float, depth: Float, steps: Int, stepHeight: Float, shrink: Float, paint: Paint): Float {
        for (i in 0 until steps)
            props.box(x, y + i * stepHeight - (if (i == 0) 0.04f else 0f), z, width - i * shrink, stepHeight + (if (i == 0) 0.04f else 0f), depth - i * shrink, 0f, paint.shade(1f - 0.05f * (i % 2)), paint.shade(1.12f))
        props.cast(x, z, width * 0.42f, steps * stepHeight)
        return y + steps * stepHeight
    }

    private fun columns(x: Float, y: Float, z: Float, width: Float, count: Int, height: Float, paint: Paint) {
        for (i in 0 until count) props.cone(x + (i / (count - 1f) - 0.5f) * width, y, z, 0.017f, 0.014f, height, 5, paint, 0f)
    }

    /** Columns all round under a pediment */
    private fun temple(x: Float, y: Float, z: Float, s: Float) {
        val top = stepped(x, y, z, 0.50f * s, 0.40f * s, 3, 0.025f, 0.03f * s, MARBLE)
        props.box(x, top, z, 0.28f * s, 0.18f * s, 0.20f * s, 0f, MARBLE.shade(0.88f))
        columns(x, top, z + 0.14f * s, 0.36f * s, 6, 0.19f * s, MARBLE)
        columns(x, top, z - 0.14f * s, 0.36f * s, 6, 0.19f * s, MARBLE)
        props.box(x, top + 0.19f * s, z, 0.42f * s, 0.025f * s, 0.33f * s, 0f, MARBLE.shade(1.05f))
        // The gable faces the player
        props.gable(x, top + 0.215f * s, z, 0.35f * s, 0.10f * s, 0.44f * s, PI.toFloat() / 2, TERRACOTTA, MARBLE)
    }

    private fun domed(x: Float, y: Float, z: Float, s: Float, walls: Paint, dome: Paint, towers: Int) {
        props.cast(x, z, 0.20f * s, 0.40f * s)
        props.box(x, y - 0.04f, z, 0.40f * s, 0.20f * s + 0.04f, 0.34f * s, 0f, walls, walls.shade(1.1f))
        props.cone(x, y + 0.20f * s, z, 0.13f * s, 0.13f * s, 0.05f * s, 9, walls.shade(0.94f), 0f)
        props.dome(x, y + 0.24f * s, z, 0.145f * s, 0.16f * s, 9, dome)
        props.cone(x, y + 0.39f * s, z, 0.008f, 0f, 0.08f * s, 4, GOLD)
        for (i in 0 until towers) {
            val towerX = x + (if (i % 2 == 0) -0.25f else 0.25f) * s
            val towerZ = z + (if (i < 2) 0.12f else -0.14f) * s
            props.cast(towerX, towerZ, 0.03f, 0.5f * s)
            props.cone(towerX, y - 0.03f, towerZ, 0.030f * s, 0.022f * s, 0.46f * s, 6, walls.shade(1.05f), 0f)
            props.cone(towerX, y + 0.43f * s, towerZ, 0.032f * s, 0f, 0.10f * s, 6, dome)
        }
    }

    /** Tiers of ever smaller roofs with wide eaves */
    private fun pagoda(x: Float, y: Float, z: Float, s: Float, tiers: Int, walls: Paint, roof: Paint) {
        var at = stepped(x, y, z, 0.48f * s, 0.40f * s, 1, 0.045f, 0f, GRANITE)
        for (i in 0 until tiers) {
            val w = (0.36f - i * 0.085f) * s
            val d = (0.27f - i * 0.055f) * s
            props.box(x, at, z, w, 0.095f * s, d, 0f, walls)
            columns(x, at, z + d / 2 + 0.012f, w * 0.9f, 4, 0.095f * s, VERMILION)
            at += 0.085f * s
            props.frustum(x, at, z, w * 1.55f, d * 1.65f, w * 0.80f, d * 0.72f, 0.075f * s, 0f, roof)
            at += 0.070f * s
        }
        props.gable(x, at, z, (0.36f - (tiers - 1) * 0.085f) * s * 0.86f, 0.06f * s, (0.27f - (tiers - 1) * 0.055f) * s * 0.76f, 0f, roof.shade(1.1f), walls)
    }

    /** Hall with a steep roof and a tower with a spire */
    private fun church(x: Float, y: Float, z: Float, s: Float, walls: Paint, roof: Paint) {
        props.cast(x, z, 0.17f * s, 0.32f * s)
        props.cast(x - 0.17f * s, z, 0.06f * s, 0.60f * s)
        props.box(x + 0.05f * s, y - 0.04f, z, 0.36f * s, 0.20f * s + 0.04f, 0.19f * s, 0f, walls)
        props.gable(x + 0.05f * s, y + 0.20f * s, z, 0.38f * s, 0.15f * s, 0.23f * s, 0f, roof, walls)
        props.box(x + 0.10f * s, y - 0.04f, z, 0.13f * s, 0.18f * s + 0.04f, 0.32f * s, 0f, walls)
        props.gable(x + 0.10f * s, y + 0.18f * s, z, 0.35f * s, 0.13f * s, 0.16f * s, PI.toFloat() / 2, roof, walls)
        props.box(x - 0.17f * s, y - 0.04f, z, 0.11f * s, 0.40f * s + 0.04f, 0.11f * s, 0f, walls.shade(1.04f))
        props.frustum(x - 0.17f * s, y + 0.40f * s, z, 0.125f * s, 0.125f * s, 0.004f, 0.004f, 0.26f * s, 0f, roof.shade(0.9f))
    }

    private fun longhall(x: Float, y: Float, z: Float, s: Float, walls: Paint, roof: Paint) {
        props.cast(x, z, 0.18f * s, 0.30f * s)
        props.box(x, y - 0.04f, z, 0.50f * s, 0.10f * s + 0.04f, 0.22f * s, 0f, walls)
        props.gable(x, y + 0.08f * s, z, 0.58f * s, 0.24f * s, 0.34f * s, 0f, roof, walls)
        // Crossed boards at the gables
        for (side in intArrayOf(-1, 1)) props.box(x + 0.29f * s * side, y + 0.30f * s, z, 0.014f, 0.09f * s, 0.03f, 0f, TIMBER)
    }

    private fun onionTowers(x: Float, y: Float, z: Float, s: Float) {
        props.cast(x, z, 0.18f * s, 0.42f * s)
        props.box(x, y - 0.04f, z, 0.34f * s, 0.21f * s + 0.04f, 0.28f * s, 0f, LIMEWASH, LIMEWASH.shade(0.9f))
        val domes = listOf(GOLD, Paint(0.24f, 0.46f, 0.36f), Paint(0.26f, 0.38f, 0.60f), Paint(0.62f, 0.24f, 0.18f), GOLD.shade(0.9f))
        val at = floatArrayOf(0f, 0f, -0.12f, 0.10f, 0.12f, 0.10f, -0.12f, -0.10f, 0.12f, -0.10f)
        for (i in 0..4) {
            val h = (if (i == 0) 0.16f else 0.07f) * s
            val r = (if (i == 0) 0.055f else 0.038f) * s
            props.cone(x + at[i * 2] * s, y + 0.20f * s, z + at[i * 2 + 1] * s, r, r, h, 7, LIMEWASH, 0f)
            props.onion(x + at[i * 2] * s, y + 0.20f * s + h, z + at[i * 2 + 1] * s, r * 1.55f, r * 3.6f, 7, domes[i])
        }
    }

    private fun towers(x: Float, y: Float, z: Float, s: Float) {
        for (i in 0 until 5) {
            val height = (0.85f - abs(i - 2) * 0.17f) * s + site.between(0f, 0.1f)
            val atX = x + (i - 2) * 0.115f * s
            val atZ = z + (i % 2) * 0.12f - 0.05f
            val glass = GLASS[i % GLASS.size]
            props.cast(atX, atZ, 0.05f, height)
            props.box(atX, y - 0.05f, atZ, 0.10f * s, height, 0.10f * s, 0f, glass, CONCRETE)
            props.box(atX, y + height - 0.05f, atZ, 0.06f * s, 0.05f, 0.06f * s, 0f, glass.shade(1.1f), CONCRETE)
            for (floor in 1..4) details.box(atX, y - 0.05f + height * floor / 5, atZ, 0.104f * s, 0.008f, 0.104f * s, 0f, CONCRETE)
        }
    }

    //endregion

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
            for (wonder in Wonders.of(city)) hash = hash * 31 + wonder.hashCode()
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

        private val RINGS = floatArrayOf(0.33f, 0.44f, 0.55f, 0.66f, 0.76f)
        private const val WALL_POSTS = 12
        private const val WALL_RADIUS = 0.89f
        private val HARBOUR_SIDES = intArrayOf(5, 3, 4, 0, 2, 1)
        /** The corners at the front come first: a banner covers those at the back */
        val WONDER_X = floatArrayOf(0.62f, -0.62f, -0.58f, 0.58f)
        val WONDER_Z = floatArrayOf(0.22f, 0.22f, -0.34f, -0.34f)

        private fun shades(vararg paints: Paint) = paints.toList()
        val MARBLE = Paint(0.90f, 0.88f, 0.83f)
        val TERRACOTTA = Paint(0.66f, 0.33f, 0.21f)
        val GOLD = Paint(0.86f, 0.66f, 0.24f)
        val GRANITE = Paint(0.55f, 0.55f, 0.54f)
        val SANDSTONE = Paint(0.80f, 0.69f, 0.50f)
        val MUDBRICK = Paint(0.70f, 0.54f, 0.37f)
        val LIMEWASH = Paint(0.91f, 0.89f, 0.84f)
        val VERMILION = Paint(0.66f, 0.19f, 0.13f)
        val TIMBER = Paint(0.42f, 0.29f, 0.17f)
        val THATCH = Paint(0.62f, 0.50f, 0.29f)
        private val SLATE = Paint(0.40f, 0.43f, 0.48f)
        private val CONCRETE = Paint(0.76f, 0.76f, 0.74f)
        private val BRICK = shades(Paint(0.58f, 0.31f, 0.24f), Paint(0.66f, 0.48f, 0.36f), Paint(0.72f, 0.66f, 0.57f))
        private val GLASS = shades(Paint(0.44f, 0.58f, 0.68f), Paint(0.34f, 0.46f, 0.55f), Paint(0.62f, 0.68f, 0.70f))
        private val JADE = Paint(0.22f, 0.38f, 0.33f)

        private fun modernOr(old: CityBuilder.(Float, Float, Float, Float, Int) -> Unit): CityBuilder.(Float, Float, Float, Float, Int) -> Unit =
            { x, y, z, s, era -> if (era > 6) towers(x, y, z, s) else old(x, y, z, s, era) }

        private val STYLES = hashMapOf(
            "Mediterranean" to Style(Roof.Gable, shades(LIMEWASH, Paint(0.86f, 0.76f, 0.60f), Paint(0.84f, 0.68f, 0.52f)),
                shades(TERRACOTTA, Paint(0.72f, 0.40f, 0.26f), Paint(0.60f, 0.29f, 0.19f)), SANDSTONE, modernOr { x, y, z, s, era ->
                    if (era < 3) temple(x, y, z, s) else domed(x, y, z, s, LIMEWASH, TERRACOTTA, 1)
                }),
            "NearEast" to Style(Roof.Flat, shades(SANDSTONE, Paint(0.84f, 0.74f, 0.57f), Paint(0.74f, 0.60f, 0.43f)),
                shades(Paint(0.60f, 0.24f, 0.18f), Paint(0.22f, 0.42f, 0.52f), Paint(0.70f, 0.58f, 0.36f)), SANDSTONE, modernOr { x, y, z, s, era ->
                    if (era < 2) {
                        val top = stepped(x, y, z, 0.54f * s, 0.46f * s, 4, 0.085f * s, 0.105f * s, MUDBRICK.shade(1.12f))
                        props.box(x, top, z, 0.12f * s, 0.10f * s, 0.10f * s, 0f, Paint(0.20f, 0.36f, 0.56f), GOLD)
                        props.ramp(x, y, z + 0.23f * s, 0.09f * s, 0.26f * s, 0.18f * s, MUDBRICK.shade(1.3f))
                    } else domed(x, y, z, s, SANDSTONE.shade(1.08f), Paint(0.18f, 0.48f, 0.55f), 4)
                }),
            "Egypt" to Style(Roof.Flat, shades(MUDBRICK.shade(1.15f), SANDSTONE, Paint(0.88f, 0.80f, 0.64f)),
                shades(Paint(0.76f, 0.62f, 0.40f), Paint(0.58f, 0.30f, 0.20f)), SANDSTONE.shade(0.95f), modernOr { x, y, z, s, era ->
                    if (era > 3) domed(x, y, z, s, SANDSTONE.shade(1.1f), LIMEWASH, 2) else {
                        // Pylons with a court behind them, and obelisks before
                        props.cast(x, z, 0.20f * s, 0.26f * s)
                        for (side in intArrayOf(-1, 1)) {
                            props.frustum(x + 0.13f * s * side, y - 0.04f, z + 0.13f * s, 0.20f * s, 0.10f * s, 0.16f * s, 0.07f * s, 0.32f * s, 0f, SANDSTONE.shade(1.08f))
                            props.cone(x + 0.10f * s * side, y - 0.02f, z + 0.25f * s, 0.018f * s, 0.012f * s, 0.30f * s, 4, SANDSTONE.shade(1.18f), 0f)
                            props.cone(x + 0.10f * s * side, y + 0.28f * s, z + 0.25f * s, 0.013f * s, 0f, 0.035f * s, 4, GOLD)
                        }
                        props.box(x, y - 0.04f, z + 0.13f * s, 0.10f * s, 0.21f * s, 0.07f * s, 0f, SANDSTONE.shade(0.70f), SANDSTONE)
                        props.box(x, y - 0.04f, z - 0.08f * s, 0.38f * s, 0.20f * s, 0.32f * s, 0f, SANDSTONE, SANDSTONE.shade(1.12f))
                        props.box(x, y + 0.15f * s, z - 0.12f * s, 0.24f * s, 0.05f * s, 0.18f * s, 0f, SANDSTONE.shade(1.05f), SANDSTONE.shade(1.15f))
                    }
                }),
            "NorthEurope" to Style(Roof.Gable, shades(Paint(0.84f, 0.78f, 0.66f), Paint(0.62f, 0.50f, 0.38f), Paint(0.74f, 0.70f, 0.64f)),
                shades(THATCH.shade(0.9f), Paint(0.46f, 0.30f, 0.21f), Paint(0.38f, 0.38f, 0.40f)), GRANITE, modernOr { x, y, z, s, era ->
                    if (era < 2) longhall(x, y, z, s, TIMBER, THATCH.shade(0.85f)) else church(x, y, z, s, Paint(0.72f, 0.69f, 0.63f), SLATE)
                }),
            "EastEurope" to Style(Roof.Gable, shades(Paint(0.50f, 0.36f, 0.23f), Paint(0.60f, 0.45f, 0.30f), LIMEWASH),
                shades(Paint(0.36f, 0.26f, 0.18f), Paint(0.30f, 0.42f, 0.36f), Paint(0.52f, 0.26f, 0.19f)), Paint(0.74f, 0.70f, 0.66f), modernOr { x, y, z, s, era ->
                    if (era < 2) longhall(x, y, z, s, TIMBER, TIMBER.shade(0.75f)) else onionTowers(x, y, z, s)
                }),
            "EastAsia" to Style(Roof.Hipped, shades(LIMEWASH, Paint(0.78f, 0.70f, 0.58f), Paint(0.56f, 0.40f, 0.27f)),
                shades(Paint(0.30f, 0.34f, 0.38f), Paint(0.38f, 0.40f, 0.42f), JADE), GRANITE.shade(1.05f), modernOr { x, y, z, s, era ->
                    pagoda(x, y, z, s, if (era < 2) 2 else 3, Paint(0.80f, 0.70f, 0.56f), if (era < 2) SLATE else JADE)
                }),
            "SouthAsia" to Style(Roof.Hipped, shades(Paint(0.86f, 0.70f, 0.48f), Paint(0.76f, 0.52f, 0.36f), LIMEWASH),
                shades(Paint(0.62f, 0.32f, 0.19f), Paint(0.70f, 0.46f, 0.26f)), Paint(0.70f, 0.48f, 0.36f), modernOr { x, y, z, s, _ ->
                    val top = stepped(x, y, z, 0.50f * s, 0.42f * s, 2, 0.05f * s, 0.07f * s, Paint(0.72f, 0.50f, 0.36f))
                    props.beehive(x, top, z, 0.13f * s, 0.42f * s, 8, Paint(0.80f, 0.58f, 0.40f))
                    props.cone(x, top + 0.40f * s, z, 0.022f * s, 0f, 0.09f * s, 5, GOLD)
                    for (side in intArrayOf(-1, 1)) props.beehive(x + 0.17f * s * side, top, z + 0.09f * s, 0.055f * s, 0.19f * s, 6, Paint(0.80f, 0.58f, 0.40f).shade(0.94f))
                }),
            "Oceania" to Style(Roof.Vault, shades(Paint(0.56f, 0.40f, 0.24f), Paint(0.64f, 0.48f, 0.30f)), shades(THATCH, THATCH.shade(0.82f)), TIMBER.shade(1.15f), modernOr { x, y, z, s, _ ->
                    props.cast(x, z, 0.18f * s, 0.38f * s)
                    props.box(x, y - 0.04f, z, 0.44f * s, 0.09f * s + 0.04f, 0.26f * s, 0f, GRANITE.shade(0.8f))
                    for (side in intArrayOf(-1, 1)) columns(x, y + 0.08f * s, z + 0.10f * s * side, 0.36f * s, 4, 0.09f * s, TIMBER)
                    props.vault(x, y + 0.15f * s, z, 0.56f * s, 0.30f * s, 0.36f * s, 0f, THATCH, VERMILION)
                }),
            "Steppe" to Style(Roof.Yurt, shades(Paint(0.88f, 0.85f, 0.77f), Paint(0.76f, 0.70f, 0.60f)), shades(Paint(0.80f, 0.76f, 0.67f), Paint(0.60f, 0.44f, 0.30f)), TIMBER.shade(1.1f), modernOr { x, y, z, s, _ ->
                    props.cast(x, z, 0.20f * s, 0.26f * s)
                    props.cone(x, y - 0.03f, z, 0.24f * s, 0.24f * s, 0.05f * s + 0.03f, 10, TIMBER, 0f)
                    props.cone(x, y + 0.05f * s, z, 0.20f * s, 0.20f * s, 0.12f * s, 10, LIMEWASH, 0f)
                    props.cone(x, y + 0.16f * s, z, 0.215f * s, 0.05f * s, 0.12f * s, 10, Paint(0.24f, 0.42f, 0.62f), 1f)
                    props.cone(x, y + 0.27f * s, z, 0.055f * s, 0f, 0.07f * s, 8, GOLD, 1f)
                }),
            "SubSaharan" to Style(Roof.Round, shades(Paint(0.68f, 0.46f, 0.30f), Paint(0.76f, 0.56f, 0.38f)), shades(THATCH, THATCH.shade(0.85f), Paint(0.54f, 0.40f, 0.22f)), MUDBRICK, modernOr { x, y, z, s, _ ->
                    // Clay walls with beams sticking out of tapering towers
                    val clay = Paint(0.74f, 0.53f, 0.35f)
                    props.cast(x, z, 0.20f * s, 0.26f * s)
                    props.box(x, y - 0.04f, z, 0.46f * s, 0.20f * s + 0.04f, 0.26f * s, 0f, clay, clay.shade(1.12f))
                    for (i in -1..1) {
                        val h = (if (i == 0) 0.40f else 0.32f) * s
                        props.frustum(x + i * 0.17f * s, y - 0.04f, z + 0.13f * s, 0.11f * s, 0.09f * s, 0.045f * s, 0.04f * s, h + 0.04f, 0f, clay.shade(1.06f))
                        for (beam in 1..3) details.box(x + i * 0.17f * s, y + h * beam * 0.23f, z + 0.13f * s, (0.15f - beam * 0.02f) * s, 0.010f, 0.012f, 0f, TIMBER)
                    }
                }),
            "America" to Style(Roof.Gable, shades(LIMEWASH, Paint(0.62f, 0.34f, 0.26f), Paint(0.78f, 0.72f, 0.60f)), shades(Paint(0.40f, 0.30f, 0.24f), SLATE), GRANITE, modernOr { x, y, z, s, era ->
                    if (era < 2) longhall(x, y, z, s, TIMBER.shade(1.2f), TIMBER.shade(0.8f)) else {
                        domed(x, y, z, s, LIMEWASH, LIMEWASH.shade(1.05f), 0)
                        for (side in intArrayOf(-1, 1)) props.box(x + 0.27f * s * side, y - 0.04f, z, 0.17f * s, 0.16f * s + 0.04f, 0.22f * s, 0f, LIMEWASH.shade(0.95f), LIMEWASH)
                        columns(x, y, z + 0.19f * s, 0.28f * s, 6, 0.19f * s, LIMEWASH)
                    }
                }),
            "NorthAmerica" to Style(Roof.Vault, shades(Paint(0.52f, 0.38f, 0.24f), Paint(0.60f, 0.46f, 0.30f)), shades(Paint(0.50f, 0.38f, 0.25f), Paint(0.58f, 0.46f, 0.31f)), TIMBER, modernOr { x, y, z, s, _ ->
                    props.cast(x, z, 0.18f * s, 0.28f * s)
                    props.box(x, y - 0.04f, z, 0.62f * s, 0.11f * s + 0.04f, 0.23f * s, 0f, Paint(0.50f, 0.37f, 0.24f))
                    props.vault(x, y + 0.10f * s, z, 0.64f * s, 0.16f * s, 0.25f * s, 0f, Paint(0.56f, 0.43f, 0.28f), TIMBER)
                    for (i in -1..1) details.box(x + i * 0.18f * s, y + 0.255f * s, z, 0.04f * s, 0.02f, 0.05f * s, 0f, TIMBER.shade(0.6f))
                }),
            "Mesoamerica" to Style(Roof.Gable, shades(LIMEWASH, Paint(0.84f, 0.72f, 0.56f), Paint(0.76f, 0.44f, 0.30f)), shades(THATCH, THATCH.shade(0.85f)), Paint(0.76f, 0.72f, 0.62f), modernOr { x, y, z, s, _ ->
                    val stone = Paint(0.67f, 0.65f, 0.58f)
                    val top = stepped(x, y, z, 0.54f * s, 0.48f * s, 8, 0.047f * s, 0.052f * s, stone)
                    props.box(x, top, z, 0.15f * s, 0.10f * s, 0.11f * s, 0f, VERMILION, stone)
                    props.box(x, top + 0.10f * s, z, 0.12f * s, 0.06f * s, 0.05f * s, 0f, stone.shade(1.08f))
                    props.ramp(x, y, z + 0.24f * s, 0.12f * s, 0.375f * s, 0.18f * s, stone.shade(1.2f))
                }),
            "Andes" to Style(Roof.Gable, shades(Paint(0.62f, 0.58f, 0.52f), Paint(0.70f, 0.64f, 0.54f)), shades(THATCH.shade(0.95f), THATCH.shade(0.78f)), Paint(0.60f, 0.57f, 0.53f), modernOr { x, y, z, s, _ ->
                    val stone = Paint(0.64f, 0.60f, 0.54f)
                    val top = stepped(x, y, z, 0.56f * s, 0.46f * s, 3, 0.055f * s, 0.10f * s, stone)
                    props.frustum(x, top, z, 0.30f * s, 0.20f * s, 0.27f * s, 0.17f * s, 0.15f * s, 0f, stone.shade(1.1f))
                    props.box(x, top + 0.13f * s, z, 0.285f * s, 0.022f * s, 0.185f * s, 0f, GOLD)
                    props.gable(x, top + 0.15f * s, z, 0.33f * s, 0.15f * s, 0.24f * s, 0f, THATCH, stone)
                }),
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
