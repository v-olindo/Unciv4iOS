package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/**
 *  The natural wonders of the base rulesets, modelled after the real places. [TerrainField] provides the ground they stand on.
 *  Wonders of mods are not known here and keep their sprite.
 */
internal class NaturalWonders(private val site: Site, private val props: PropBuilder, private val details: PropBuilder, private val decals: DecalBuilder) {
    private val random get() = site.random
    /** Ground level below the middle of the tile */
    private var base = 0f
    private var ground = Paint(0f, 0f, 0f)

    /** @return false if there is no model */
    fun build(name: String): Boolean {
        base = site.ground(0f, 0f)
        site.field.sample(site.tile, site.x, site.z, site.sample)
        ground = site.sample.run { Paint(r, g, b) }
        // Those made by tools/landmarks3d are drawn by [Landmarks]. Only what grows on them is put here.
        Landmark.of(name)?.let {
            Landmarks.furnish(it, site, props, details)
            return true
        }
        when (name) {
            "Mount Fuji" -> fuji()
            "Mount Kilimanjaro" -> kilimanjaro()
            "Mount Kailash" -> kailash()
            "Mount Sinai" -> sinai()
            "Sri Pada" -> sriPada()
            "Cerro de Potosi" -> potosi()
            "Krakatoa" -> krakatoa()
            "Rock of Gibraltar" -> gibraltar()
            "Grand Mesa" -> grandMesa()
            "Uluru" -> uluru()
            "Barringer Crater" -> site.scatter(18, 0.60f, 0.86f) { localX, localZ ->
                site.at(localX, localZ) { x, y, z -> details.boulder(x, y, z, site.between(0.05f, 0.12f), Paint(0.60f, 0.48f, 0.36f), random) }
            }
            "Old Faithful" -> oldFaithful()
            "King Solomon's Mines" -> solomonsMines()
            "El Dorado" -> elDorado()
            "Fountain of Youth" -> fountainOfYouth()
            "Great Barrier Reef" -> barrierReef()
            "Lake Victoria" -> lakeVictoria()
            else -> return false
        }
        return true
    }

    //region Mountains

    /**
     *  A mountain as a grid of rings around the middle
     *  @param outline Reach in each direction (angle)
     *  @param heightAt Height above the ground at a point relative to the middle, where t is 0 at the outline and 1 in the middle
     *  @param stretch How much higher it is than [heightAt] says, so that it stands out among ordinary mountains
     *  @param paintAt Colour by place, height, steepness (normal's y: 1 is flat) and a little noise around 0
     */
    private inline fun mountain(
        sides: Int, rings: Int, stretch: Float, outline: (Float) -> Float, crossinline heightAt: (x: Float, z: Float, t: Float) -> Float,
        crossinline paintAt: (x: Float, z: Float, height: Float, flatness: Float, noise: Float) -> Paint
    ) {
        val reach = FloatArray(sides) { outline(2 * PI.toFloat() * it / sides) }
        var tallest = 0f
        props.surface(sides, rings + 1, { side, ring, out ->
            val angle = 2 * PI.toFloat() * side / sides
            val t = ring / rings.toFloat()
            val radius = reach[side] * (1 - t)
            val localX = cos(angle) * radius
            val localZ = sin(angle) * radius
            val height = heightAt(localX, localZ, t) * stretch
            tallest = max(tallest, height)
            // Sunk a little, so that gentle feet are the land's own and the slope rises out of it
            out.set(site.x + localX, base + height - 0.045f * (1 - t), site.z + localZ)
        }, { x, y, z, flatness ->
            // Fades into the land around it
            paintAt(x - site.x, z - site.z, (y - base) / stretch, flatness, Noise3D.fractal(x * 5f, z * 5f + y * 3f, 95, 2) - 0.5f).towards(ground, smoothStep(0.15f, 0.02f, y - base))
        })
        val average = reach.average().toFloat()
        // Its shadow, as posts of decreasing height
        for (i in 0..3) props.cast(site.x, site.z, average * (0.80f - i * 0.2f), tallest * (0.15f + i * 0.25f))
    }

    /** Ridges and gullies running down the slopes, from -1 to 1 */
    private fun ridges(x: Float, z: Float, count: Float, seed: Int): Float {
        val angle = kotlin.math.atan2(z, x) / (2 * PI.toFloat()) + 0.5f
        return 2 * Noise3D.value(angle * count, sqrt(x * x + z * z) * 1.5f, seed, count.toInt()) - 1
    }

    private fun fuji() {
        fun gully(x: Float, z: Float) = ridges(x, z, 26f, 1)
        mountain(44, 16, 1.85f, { 0.98f }, { x, z, t ->
            // A long sweep from the plain, ever steeper, to a blunt top with a crater
            val slope = 0.16f * t + 0.80f * min(t, 0.93f).pow(2.0f)
            (slope - 0.05f * smoothStep(0.95f, 1f, t)) * (1 + 0.055f * gully(x, z) * smoothStep(1f, 0.6f, t))
        }, { x, z, height, _, noise ->
            // Snow reaches further down in the gullies
            val snow = smoothStep(0.47f, 0.56f, height - gully(x, z) * -0.10f + noise * 0.12f)
            val rock = Paint(0.31f, 0.31f, 0.38f).towards(Paint(0.40f, 0.34f, 0.32f), 0.5f + noise)
            Paint(0.25f, 0.33f, 0.20f).towards(rock, smoothStep(0.16f, 0.34f, height + noise * 0.15f)).towards(SNOW, snow)
        })
        site.scatter(20, 0.74f, 1.0f) { localX, localZ ->
            if (localZ > -0.35f) site.at(localX, localZ) { x, y, z ->
                props.broadleaf(x, y, z, site.between(0.16f, 0.24f), if (site.chance(0.6f)) CHERRY else Flora.PINE, site.angle(), random)
            }
        }
        // A gate on the way up
        site.at(0.05f, 0.80f) { x, y, z ->
            for (side in intArrayOf(-1, 1)) props.cone(x + side * 0.055f, y - 0.02f, z, 0.010f, 0.009f, 0.14f, 5, CityBuilder.VERMILION, 0f)
            props.box(x, y + 0.115f, z, 0.17f, 0.016f, 0.022f, 0f, CityBuilder.VERMILION)
            props.box(x, y + 0.085f, z, 0.12f, 0.010f, 0.014f, 0f, CityBuilder.VERMILION)
        }
    }

    private fun kilimanjaro() {
        fun gully(x: Float, z: Float) = ridges(x, z, 22f, 2)
        mountain(44, 16, 1.3f, { angle -> 0.98f + 0.02f * sin(angle * 3) }, { x, z, t ->
            // Broad shoulders carrying a wide, flat dome
            val shoulder = 0.24f * smoothStep(0f, 0.55f, t)
            val dome = 0.40f * smoothStep(0.36f, 0.76f, t) - 0.045f * smoothStep(0.88f, 1f, t)
            (shoulder + dome) * (1 + 0.07f * gully(x, z) * smoothStep(1f, 0.7f, t))
        }, { x, z, height, _, noise ->
            val snow = smoothStep(0.44f, 0.54f, height + gully(x, z) * 0.09f + noise * 0.14f)
            Paint(0.36f, 0.40f, 0.22f).towards(Paint(0.42f, 0.37f, 0.33f), smoothStep(0.16f, 0.30f, height + noise * 0.15f)).towards(SNOW, snow)
        })
        site.scatter(9, 0.80f, 1.0f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.umbrellaPine(x, y, z, site.between(0.24f, 0.32f), Flora.OLIVE, site.angle(), random) }
        }
    }

    private fun kailash() {
        mountain(44, 20, 1.8f, { angle ->
            // Four faces with rounded edges
            0.72f / max(abs(cos(angle + 0.5f)), abs(sin(angle + 0.5f))).pow(0.55f) * (1 + 0.05f * sin(angle * 7))
        }, { x, z, t ->
            // Steep walls that curve over into a snow dome
            val wall = 0.35f * t + 0.65f * sin(t * PI.toFloat() / 2)
            val steps = 0.012f * sin(t * 60f)
            wall * (1 + 0.20f * ridges(x, z, 13f, 3) * (1 - t)) + steps * (1 - t)
        }, { x, z, height, flatness, noise ->
            // Snow lies along the ledges between beds of dark rock, and in the gullies
            val ledge = smoothStep(0.05f, 0.75f, sin((height + noise * 0.035f) * 58f))
            val gully = smoothStep(0.25f, 0.7f, -ridges(x, z, 20f, 3))
            val cap = smoothStep(0.66f, 0.84f, height + noise * 0.22f + flatness * 0.08f)
            val rock = Paint(0.29f, 0.28f, 0.32f).shade(1f + noise * 0.5f)
            Paint(0.42f, 0.38f, 0.32f).shade(1f + noise * 0.6f).towards(rock, smoothStep(0.14f, 0.28f, height))
                .towards(SNOW, max(cap, max(ledge * 0.85f, gully * 0.8f) * smoothStep(0.18f, 0.40f, height)))
        })
        // Prayer flags at its foot
        val colors = listOf(Paint(0.25f, 0.42f, 0.70f), LIME_WHITE, Paint(0.75f, 0.22f, 0.18f), Paint(0.26f, 0.55f, 0.32f), Paint(0.88f, 0.72f, 0.24f))
        site.at(0f, 0.82f) { x, y, z ->
            props.cone(x - 0.22f, y - 0.02f, z, 0.008f, 0.006f, 0.20f, 3, CityBuilder.TIMBER)
            props.cone(x + 0.22f, y - 0.02f, z, 0.008f, 0.006f, 0.20f, 3, CityBuilder.TIMBER)
            for (i in 0..9) {
                val t = (i + 0.5f) / 10
                details.box(x - 0.22f + 0.44f * t, y + 0.13f - 0.14f * t * (1 - t), z, 0.030f, 0.030f, 0.003f, 0f, colors[i % 5])
            }
        }
    }

    private fun sinai() {
        // Bare granite, split into towers
        fun crag(x: Float, z: Float) = 1 - abs(2 * Noise3D.fractal(x * 4.6f + 9, z * 4.6f, 96, 2) - 1)
        mountain(48, 18, 1.55f, { angle -> 0.90f + 0.08f * sin(angle * 5 + 1) + 0.03f * sin(angle * 13) }, { x, z, t ->
            0.74f * t.pow(0.80f) * (0.34f + 0.86f * crag(x, z).pow(1.5f)) + 0.10f * smoothStep(0.80f, 1f, t)
        }, { x, z, _, flatness, noise ->
            Paint(0.50f, 0.34f, 0.27f).towards(Paint(0.66f, 0.51f, 0.40f), flatness * 0.7f).shade(0.62f + 0.55f * crag(x, z) + noise * 0.5f)
        })
        // The monastery at its foot
        site.at(0.16f, 0.72f) { x, y, z ->
            val stone = Paint(0.80f, 0.66f, 0.48f)
            props.cast(x, z, 0.12f, 0.12f)
            for (side in intArrayOf(-1, 1)) {
                props.box(x, y - 0.04f, z + side * 0.085f, 0.24f, 0.12f, 0.018f, 0f, stone)
                props.box(x + side * 0.115f, y - 0.04f, z, 0.018f, 0.12f, 0.18f, 0f, stone.shade(0.94f))
            }
            props.house(x - 0.02f, y, z, 0.11f, 0f, stone.shade(1.1f), CityBuilder.TERRACOTTA)
            props.box(x + 0.07f, y, z - 0.03f, 0.035f, 0.16f, 0.035f, 0f, stone.shade(1.12f))
            for (i in 0..2) props.conifer(x - 0.19f - i * 0.06f, y - 0.01f, z + 0.03f * i, 0.15f, Flora.PINE, i.toFloat())
        }
    }

    private fun sriPada() {
        fun height(t: Float) = 0.26f * t + 0.68f * smoothStep(0.30f, 1.0f, t).pow(1.15f)
        mountain(44, 17, 1f, { angle -> 0.94f + 0.04f * sin(angle * 4) }, { x, z, t ->
            height(t) * (1 + 0.15f * ridges(x, z, 17f, 5) * smoothStep(1f, 0.75f, t))
        }, { x, z, height, flatness, noise ->
            // Walls of bare rock rising from the forest, with green on every ledge
            val rock = smoothStep(0.80f, 0.55f, flatness + noise * 0.5f) * smoothStep(0.24f, 0.36f, height)
            Paint(0.15f, 0.27f, 0.13f).shade(1f + noise * 0.9f + height * 0.3f).towards(Paint(0.44f, 0.42f, 0.38f).shade(1f + noise * 0.5f + ridges(x, z, 17f, 5) * 0.12f), rock)
        })
        // Forest up to where the rock begins
        for (i in 0 until 46) {
            val angle = i * 2.39996f
            val t = 0.04f + 0.36f * ((i * 7) % 46) / 46f
            val radius = 0.94f * (1 - t)
            if (sin(angle) > 0.93f) continue // the way up
            props.broadleaf(site.x + cos(angle) * radius, base + height(t) * 0.93f, site.z + sin(angle) * radius, site.between(0.13f, 0.19f), (if (i % 3 == 0) Flora.JUNGLE_LIGHT else Flora.JUNGLE).shade(0.85f), angle, random)
        }
        // Pilgrims' steps with lamps, up to the temple
        for (i in 0..13) {
            val t = i / 14f
            val radius = 0.94f * (1 - t)
            val angle = PI.toFloat() / 2 - 0.5f * sin(t * 5f)
            val stepHeight = height(t) * 1.04f + 0.02f
            props.box(site.x + cos(angle) * radius, base + stepHeight, site.z + sin(angle) * radius, 0.045f, 0.022f, 0.030f, 0f, Paint(0.86f, 0.82f, 0.70f))
        }
        props.box(site.x, base + 0.93f, site.z, 0.11f, 0.05f, 0.09f, 0f, LIME_WHITE)
        props.frustum(site.x, base + 0.98f, site.z, 0.13f, 0.11f, 0.03f, 0.02f, 0.045f, 0f, Paint(0.68f, 0.30f, 0.18f))
        site.scatter(12, 0.76f, 1.0f) { localX, localZ ->
            if (abs(localX) > 0.12f || localZ < 0f) site.at(localX, localZ) { x, y, z -> props.broadleaf(x, y, z, site.between(0.20f, 0.30f), Flora.JUNGLE, site.angle(), random) }
        }
    }

    private fun potosi() {
        mountain(40, 16, 1.75f, { angle -> 0.90f + 0.04f * sin(angle * 3 + 2) }, { x, z, t -> 0.80f * t.pow(1.22f) * (1 + 0.26f * ridges(x, z, 17f, 6) * smoothStep(1f, 0.55f, t)) }, { x, z, height, _, noise ->
            // Streaked with ores of every colour
            val streak = (height * 4.5f + noise * 0.5f).mod(1f)
            when {
                streak < 0.30f -> Paint(0.50f, 0.29f, 0.20f)
                streak < 0.52f -> Paint(0.42f, 0.24f, 0.18f)
                streak < 0.66f -> Paint(0.58f, 0.42f, 0.27f)
                else -> Paint(0.47f, 0.27f, 0.20f)
            }.shade(1f + noise * 0.4f + 0.25f * ridges(x, z, 17f, 6))
        })
        for ((localX, localZ) in listOf(-0.30f to 0.58f, 0.28f to 0.60f)) site.at(localX, localZ) { x, y, z ->
            props.box(x, y + 0.02f, z + 0.05f, 0.13f, 0.12f, 0.06f, 0f, CityBuilder.TIMBER)
            props.box(x, y + 0.02f, z + 0.065f, 0.08f, 0.085f, 0.04f, 0f, DARK)
            for (i in 0..3) details.boulder(x + 0.10f + i * 0.035f, y, z + 0.13f + (i % 2) * 0.03f, 0.05f, Paint(0.80f, 0.82f, 0.86f), random)
        }
        for (i in 0..3) site.at(-0.36f + i * 0.21f, 0.80f + (i % 2) * 0.05f) { x, y, z -> props.house(x, y, z, 0.12f, i * 0.7f, CityBuilder.MUDBRICK, CityBuilder.THATCH) }
    }

    private fun krakatoa() {
        mountain(40, 16, 1f, { angle -> 0.62f + 0.05f * sin(angle * 3) }, { x, z, t ->
            val rim = 0.80f
            val slope = if (t < rim) (t / rim).pow(1.35f) * 0.70f else 0.70f - 0.16f * smoothStep(rim, rim + 0.10f, t)
            slope * (1 + 0.10f * ridges(x, z, 12f, 7) * (1 - t))
        }, { _, _, height, flatness, noise ->
            when {
                height < 0.16f + noise * 0.12f -> Paint(0.20f, 0.36f, 0.16f)
                flatness > 0.92f && height > 0.45f -> LAVA
                noise > 0.16f && height > 0.25f -> LAVA.shade(0.75f)
                else -> Paint(0.27f, 0.24f, 0.24f).shade(1f + noise * 0.5f)
            }
        })
        props.cone(site.x, base + 0.56f, site.z, 0.10f, 0.10f, 0.012f, 9, LAVA, 1f)
        site.scatter(10, 0.50f, 0.68f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.palm(x, y, z, site.between(0.20f, 0.28f), site.angle()) }
        }
    }

    private fun gibraltar() {
        // A long wall of limestone: sheer towards the right, a green slope on the left
        mountain(44, 16, 1f, { angle -> 0.86f * (1 - 0.22f * abs(cos(angle))) }, { x, z, t ->
            val across = x + 0.10f * sin(z * 5f)
            val profile = if (across > 0.10f) smoothStep(0.34f, 0.12f, across) else smoothStep(-0.72f, 0.12f, across).pow(1.25f)
            val along = smoothStep(0.86f, 0.30f, z) * smoothStep(-0.86f, -0.55f, z)
            0.86f * profile * along * smoothStep(0f, 0.22f, t) * (0.90f + 0.18f * Noise3D.value(x * 6, z * 6, 97))
        }, { _, _, height, flatness, noise ->
            if (height < 0.05f) Paint(0.45f, 0.48f, 0.27f)
            else if (flatness > 0.52f + noise * 0.4f && height < 0.74f) Paint(0.34f, 0.44f, 0.21f).shade(1f + noise * 0.5f)
            else Paint(0.80f, 0.78f, 0.72f).shade(0.96f + noise * 0.5f)
        })
        site.scatter(9, 0.72f, 1f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.broadleaf(x, y, z, site.between(0.16f, 0.22f), Flora.OLIVE, site.angle(), random) }
        }
    }

    private fun grandMesa() {
        mountain(48, 24, 1f, { angle -> 0.90f + 0.08f * sin(angle * 3 + 1) + 0.04f * sin(angle * 7) }, { x, z, t ->
            // Talus, a cliff, a ledge and another cliff
            0.16f * smoothStep(0f, 0.24f, t) + 0.17f * smoothStep(0.22f, 0.29f, t) + 0.03f * smoothStep(0.30f, 0.42f, t) + 0.17f * smoothStep(0.42f, 0.49f, t) + 0.02f * Noise3D.value(x * 5, z * 5, 98)
        }, { _, _, height, flatness, noise ->
            val stratum = ((height + noise * 0.012f) * 26f).toInt()
            if (flatness > 0.90f && height > 0.46f) Paint(0.36f, 0.45f, 0.22f).shade(1f + noise * 0.4f)
            else if (height < 0.13f) Paint(0.66f, 0.50f, 0.34f).shade(1f + noise * 0.4f)
            else when (stratum % 4) {
                0 -> Paint(0.72f, 0.42f, 0.28f)
                1 -> Paint(0.82f, 0.62f, 0.44f)
                2 -> Paint(0.62f, 0.34f, 0.24f)
                else -> Paint(0.76f, 0.52f, 0.36f)
            }
        })
        for (i in 0 until 16) {
            val angle = i * 2.4f
            val radius = 0.38f * sqrt((i + 0.5f) / 16)
            props.conifer(site.x + cos(angle) * radius, base + 0.545f, site.z + sin(angle) * radius, site.between(0.13f, 0.19f), Flora.PINE, angle)
        }
    }

    private fun uluru() {
        // A long slab with steep flanks, carved by water from top to bottom
        fun groove(angle: Float) = abs(sin(angle * 9.5f + 1.4f * sin(angle * 3f))).pow(0.55f)
        mountain(76, 13, 1f, { angle ->
            val a = abs(cos(angle)) / 0.97f
            val b = abs(sin(angle)) / 0.58f
            1 / (a.pow(2.6f) + b.pow(2.6f)).pow(1 / 2.6f) * (0.955f + 0.045f * groove(angle))
        }, { x, z, t ->
            val angle = kotlin.math.atan2(z, x)
            val flank = smoothStep(0f, 0.34f, t).pow(0.8f)
            val top = 0.40f + 0.05f * smoothStep(0.2f, 1f, t) - 0.07f * x + 0.012f * sin(z * 40f)
            top * flank * (1 - 0.13f * (1 - groove(angle)) * smoothStep(0.85f, 0.25f, t))
        }, { x, z, _, flatness, noise ->
            val shade = mix(groove(kotlin.math.atan2(z, x)), 0.85f, smoothStep(0.55f, 0.85f, flatness))
            Paint(0.68f, 0.33f, 0.19f).shade(0.72f + 0.30f * shade + noise * 0.35f + flatness * 0.06f)
        })
        site.scatter(60, 0.70f, 1.05f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> details.cone(x, y - 0.01f, z, 0.030f, 0.012f, site.between(0.04f, 0.075f), 4, Paint(0.70f, 0.58f, 0.30f, 0.8f).shade(site.between(0.85f, 1.15f)), 1f) }
        }
        site.scatter(12, 0.78f, 1f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> details.bush(x, y, z, 0.05f, Flora.OLIVE, random) } }
        site.scatter(4, 0.80f, 0.98f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> props.umbrellaPine(x, y, z, 0.20f, Flora.OLIVE, site.angle(), random) } }
    }

    //endregion
    //region Others

    private fun pool(x: Float, y: Float, z: Float, radius: Float, paint: Paint, rim: Paint) {
        props.cone(x, y - 0.03f, z, radius * 1.16f, radius * 1.12f, 0.036f, 14, rim, 0.5f)
        props.cone(x, y, z, radius, radius, 0.012f, 14, paint, 1f)
    }

    private fun oldFaithful() {
        val sinter = Paint(0.74f, 0.71f, 0.66f)
        // A low, crusted mound, stained where hot water runs off
        mountain(34, 9, 1f, { angle -> 0.60f + 0.06f * sin(angle * 3 + 1) + 0.03f * sin(angle * 7) }, { x, z, t ->
            0.13f * smoothStep(0f, 0.85f, t) + 0.012f * Noise3D.value(x * 16, z * 16, 88)
        }, { x, z, height, _, noise ->
            val stain = smoothStep(0.15f, 0.75f, ridges(x, z, 9f, 8)) * smoothStep(0.12f, 0.06f, height)
            sinter.shade(1f + noise * 0.4f).towards(Paint(0.62f, 0.44f, 0.26f), stain * 0.75f)
        })
        // The water itself and its steam are in [Atmosphere]. Here is only what they leave: a wet cone with a pool in it.
        props.cone(site.x, base + 0.10f, site.z, 0.10f, 0.055f, 0.050f, 12, sinter.shade(1.12f), 0.6f)
        props.cone(site.x, base + 0.147f, site.z, 0.045f, 0.045f, 0.006f, 12, Paint(0.24f, 0.46f, 0.52f), 1f)
        site.scatter(3, 0.55f, 0.72f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> pool(x, y + 0.004f, z, 0.055f, Paint(0.22f, 0.50f, 0.58f), Paint(0.66f, 0.50f, 0.32f)) } }
        site.scatter(14, 0.80f, 1.02f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> props.conifer(x, y, z, site.between(0.24f, 0.34f), Flora.PINE, site.angle()) } }
    }

    private fun solomonsMines() {
        mountain(36, 13, 1f, { angle -> 0.82f - 0.12f * max(0f, sin(angle)) }, { x, z, t ->
            0.60f * t.pow(0.62f) * (0.80f + 0.28f * Noise3D.value(x * 5 + 3, z * 5, 99)) * smoothStep(0.62f, 0.34f, z)
        }, { _, _, height, flatness, noise ->
            if (flatness > 0.80f + noise * 0.3f && height > 0.05f) Paint(0.42f, 0.46f, 0.24f).shade(1f + noise * 0.4f) else Paint(0.66f, 0.50f, 0.34f).shade(0.92f + height * 0.3f + noise * 0.4f)
        })
        // A front carved from the rock, with gold spilling out
        val stone = Paint(0.82f, 0.68f, 0.46f)
        val x = site.x
        val z = site.z + 0.44f
        props.box(x, base - 0.05f, z, 0.52f, 0.45f, 0.10f, 0f, stone.shade(0.92f), stone)
        props.box(x, base - 0.02f, z + 0.045f, 0.13f, 0.26f, 0.02f, 0f, DARK)
        for (i in intArrayOf(-2, -1, 1, 2)) {
            props.box(x + i * 0.105f, base - 0.03f, z + 0.065f, 0.045f, 0.32f, 0.045f, 0f, stone.shade(1.08f))
            props.box(x + i * 0.105f, base + 0.29f, z + 0.065f, 0.065f, 0.025f, 0.06f, 0f, CityBuilder.GOLD)
        }
        props.box(x, base + 0.315f, z + 0.05f, 0.54f, 0.035f, 0.10f, 0f, stone.shade(1.1f))
        props.frustum(x, base + 0.35f, z + 0.03f, 0.40f, 0.08f, 0.02f, 0.05f, 0.12f, 0f, stone)
        props.blob(x, base + 0.375f, z + 0.075f, 0.032f, 0.05f, 6, CityBuilder.GOLD)
        for (i in 0..8) details.boulder(x + site.between(-0.24f, 0.24f), base, z + site.between(0.12f, 0.26f), site.between(0.045f, 0.08f), CityBuilder.GOLD.shade(site.between(0.95f, 1.15f)), random)
        for (side in intArrayOf(-1, 1)) {
            props.cone(x + side * 0.30f, base - 0.01f, z + 0.12f, 0.014f, 0.022f, 0.10f, 5, CityBuilder.TIMBER, 0f)
            props.cone(x + side * 0.30f, base + 0.09f, z + 0.12f, 0.022f, 0f, 0.06f, 5, Paint(1f, 0.58f, 0.14f, 1f), 1f)
        }
        site.scatter(8, 0.80f, 1f) { localX, localZ -> if (localZ < 0.4f) site.at(localX, localZ) { atX, y, atZ -> props.umbrellaPine(atX, y, atZ, site.between(0.20f, 0.28f), Flora.OLIVE, site.angle(), random) } }
    }

    private fun elDorado() {
        val gold = Paint(0.74f, 0.58f, 0.27f)
        props.cast(site.x, site.z - 0.12f, 0.24f, 0.36f)
        for (i in 0..5) {
            val width = 0.62f - i * 0.095f
            props.box(site.x, base - 0.05f + i * 0.085f, site.z - 0.12f, width, 0.085f + (if (i == 0) 0.05f else 0f), width * 0.88f, 0f, gold.shade(0.86f + 0.05f * i), gold.shade(1.12f))
        }
        props.box(site.x, base + 0.46f, site.z - 0.12f, 0.13f, 0.09f, 0.10f, 0f, gold.shade(1.1f), gold)
        props.box(site.x, base + 0.46f, site.z - 0.065f, 0.05f, 0.065f, 0.01f, 0f, DARK)
        props.frustum(site.x, base + 0.55f, site.z - 0.12f, 0.16f, 0.13f, 0.05f, 0.04f, 0.06f, 0f, gold.shade(1.2f))
        props.ramp(site.x, base, site.z + 0.17f, 0.12f, 0.46f, 0.23f, gold.shade(1.25f))
        for ((i, at) in listOf(-0.50f to 0.12f, 0.50f to 0.10f, -0.40f to 0.42f, 0.42f to 0.42f, -0.52f to -0.26f, 0.53f to -0.28f).withIndex())
            site.at(at.first, at.second) { x, y, z ->
                props.house(x, y, z, 0.17f, i * 0.5f, gold.shade(0.95f), gold.shade(if (i % 2 == 0) 0.78f else 1.05f))
            }
        // An idol on either side of the stairs
        for (side in intArrayOf(-1, 1)) {
            props.box(site.x + side * 0.15f, base - 0.02f, site.z + 0.34f, 0.07f, 0.08f, 0.07f, 0f, Paint(0.62f, 0.58f, 0.50f))
            props.blob(site.x + side * 0.15f, base + 0.05f, site.z + 0.34f, 0.034f, 0.10f, 6, gold.shade(1.15f))
        }
        site.scatter(20, 0.74f, 1.02f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z ->
                if (site.chance(0.4f)) props.palm(x, y, z, site.between(0.32f, 0.44f), site.angle())
                else props.broadleaf(x, y, z, site.between(0.24f, 0.36f), Flora.JUNGLE, site.angle(), random)
            }
        }
    }

    private fun fountainOfYouth() {
        val rock = Paint(0.52f, 0.50f, 0.47f)
        val moss = Paint(0.34f, 0.42f, 0.22f)
        // A hollow in the rocks, highest at the back where the spring comes out
        for (row in 0..2) for (i in 0..(8 + row * 2)) {
            val share = i / (8f + row * 2)
            val angle = PI.toFloat() * (0.94f + 1.12f * share)
            val height = (0.10f + 0.30f * sin(share * PI.toFloat()).pow(0.7f)) * (0.72f + 0.26f * row) * site.between(0.85f, 1.15f)
            site.at(cos(angle) * (0.36f + row * 0.12f), sin(angle) * (0.30f + row * 0.11f) + 0.02f) { x, y, z ->
                props.rock(x, y, z, site.between(0.17f, 0.24f), height, (if (site.chance(0.35f)) moss else rock).shade(site.between(0.85f, 1.12f)), random)
                if (site.chance(0.4f)) details.bush(x + site.between(-0.05f, 0.05f), y + height * 0.86f, z + 0.03f, 0.045f, Flora.LIME, random)
            }
        }
        // Three threads of water over dark, wet stone
        props.ramp(site.x, base + 0.02f, site.z - 0.13f, 0.34f, 0.40f, 0.11f, rock.shade(0.55f))
        for ((i, at) in floatArrayOf(-0.09f, 0.01f, 0.10f).withIndex())
            props.ramp(site.x + at, base + 0.02f, site.z - 0.118f, if (i == 1) 0.085f else 0.040f, if (i == 1) 0.405f else 0.34f, 0.11f, Paint(0.80f, 0.93f, 0.96f))
        // The pool, clear at its edge and deep in its middle
        for ((i, radius) in floatArrayOf(0.40f, 0.33f, 0.25f, 0.15f).withIndex()) {
            val color = POOL[i]
            decals.disc(site.tile, 0.01f * i, 0.12f - 0.02f * i, radius, MeshWriter.packBytes(color.r, color.g, color.b, if (i == 0) 0.7f else 0.85f), MeshWriter.packBytes(color.r, color.g, color.b, 0f))
        }
        for (i in 0..15) {
            val angle = PI.toFloat() * (-0.06f + 1.12f * i / 15f)
            site.at(cos(angle) * 0.36f, 0.12f + sin(angle) * 0.29f) { x, y, z -> details.rock(x, y - 0.01f, z, site.between(0.05f, 0.10f), site.between(0.025f, 0.055f), rock.shade(site.between(0.95f, 1.25f)), random) }
        }
        val flowers = listOf(Paint(0.88f, 0.44f, 0.62f, 0.5f), Paint(0.95f, 0.86f, 0.40f, 0.5f), Paint(0.72f, 0.52f, 0.88f, 0.5f), LIME_WHITE)
        site.scatter(26, 0.52f, 0.92f) { localX, localZ ->
            if (localZ > -0.1f) site.at(localX, localZ) { x, y, z ->
                details.bush(x, y, z, 0.040f, Flora.LIME, random)
                details.blob(x, y + 0.03f, z, 0.020f, 0.026f, 5, flowers[random.nextInt(4)])
            }
        }
        site.scatter(14, 0.76f, 1.0f) { localX, localZ ->
            if (localZ < 0.45f) site.at(localX, localZ) { x, y, z ->
                if (site.chance(0.3f)) props.palm(x, y, z, 0.40f, site.angle()) else props.broadleaf(x, y, z, site.between(0.24f, 0.36f), if (site.chance(0.3f)) CHERRY else Flora.LIME, site.angle(), random)
            }
        }
    }

    /** The reef itself is part of the sea's bed, see [TerrainField]. On it grow corals, seen through the water. */
    private fun barrierReef() {
        // The lagoon is brighter than the open sea, as its sand is white
        for (i in 0 until 26) {
            val localX = site.between(-0.72f, 0.72f)
            val localZ = site.between(-0.40f, 0.34f)
            site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
            if (-site.sample.height in 0.03f..0.14f)
                decals.blot(site.tile, localX, localZ, site.between(0.20f, 0.32f), MeshWriter.packBytes(0.42f, 0.95f, 0.88f, 0.17f), MeshWriter.packBytes(0.42f, 0.95f, 0.88f, 0f), random)
        }
        site.scatter(700, 0f, 1.0f) { localX, localZ ->
            site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
            val depth = -site.sample.height
            if (depth in 0.010f..0.080f) {
                // Those of a kind grow together
                val kind = Noise3D.value((site.x + localX) * 5f, (site.z + localZ) * 5f, 98) + site.between(-0.16f, 0.16f)
                val paint = CORALS[(kind * CORALS.size).toInt().coerceIn(0, CORALS.size - 1)].shade(site.between(0.75f, 1.15f))
                val alpha = 0.90f - 5f * depth
                val radius = site.between(0.024f, 0.075f)
                decals.blot(site.tile, localX, localZ, radius, MeshWriter.packBytes(paint.r, paint.g, paint.b, alpha), MeshWriter.packBytes(paint.r * 0.8f, paint.g * 0.8f, paint.b * 0.8f, 0f), random)
            }
        }
        for (i in 0..4) site.at(0.46f + cos(i * 1.7f) * 0.06f, -0.09f + sin(i * 1.7f) * 0.04f) { x, y, z -> props.palm(x, y, z, site.between(0.17f, 0.23f), i * 1.3f) }
    }

    private fun lakeVictoria() {
        for ((i, at) in listOf(-0.28f to -0.18f, 0.24f to -0.05f, -0.02f to 0.28f).withIndex()) {
            val x = site.x + at.first
            val z = site.z + at.second
            props.cone(x, -0.03f, z, 0.13f - i * 0.02f, 0.09f - i * 0.02f, 0.06f, 9, Paint(0.42f, 0.50f, 0.24f), 1f)
            for (tree in 0..2) props.umbrellaPine(x + cos(tree * 2.1f + i) * 0.05f, 0.03f, z + sin(tree * 2.1f + i) * 0.04f, 0.18f, Flora.LIME.shade(0.9f), tree.toFloat(), random)
        }
        site.scatter(34, 0.62f, 0.86f) { localX, localZ ->
            // Papyrus along the shore
            val x = site.x + localX
            val z = site.z + localZ
            details.cone(x, -0.02f, z, 0.008f, 0.005f, 0.13f, 3, Flora.REED.shade(0.9f), 0.5f)
            details.cone(x, 0.10f, z, 0.008f, 0.035f, 0.035f, 5, Flora.REED.shade(1.2f), 0.6f)
        }
        props.boat(site.x + 0.36f, 0f, site.z + 0.26f, 0.20f, 0.5f)
        site.scatter(8, 0.92f, 1.05f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> props.umbrellaPine(x, y, z, site.between(0.24f, 0.32f), Flora.OLIVE, site.angle(), random) } }
    }

    //endregion

    companion object {
        private val SNOW = Paint(0.90f, 0.93f, 0.97f)
        private val LIME_WHITE = Paint(0.95f, 0.94f, 0.90f)
        private val DARK = Paint(0.09f, 0.07f, 0.06f)
        private val LAVA = Paint(1.0f, 0.42f, 0.10f)
        private val POOL = arrayOf(Paint(0.42f, 0.44f, 0.34f), Paint(0.40f, 0.70f, 0.68f), Paint(0.18f, 0.56f, 0.62f), Paint(0.06f, 0.34f, 0.46f))
        private val CORALS = arrayOf(
            Paint(0.98f, 0.42f, 0.34f), Paint(0.98f, 0.66f, 0.22f), Paint(0.42f, 0.36f, 0.16f), Paint(0.94f, 0.40f, 0.62f), Paint(0.98f, 0.84f, 0.36f), Paint(0.30f, 0.46f, 0.26f), Paint(0.62f, 0.38f, 0.82f), Paint(0.96f, 0.54f, 0.26f)
        )
        private val CHERRY = Paint(0.92f, 0.62f, 0.70f, 0.8f)
    }
}
