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
internal class NaturalWonders(private val site: Site, private val props: PropBuilder, private val details: PropBuilder) {
    private val random get() = site.random
    /** Ground level below the middle of the tile */
    private var base = 0f
    private var ground = Paint(0f, 0f, 0f)

    /** @return false if there is no model */
    fun build(name: String): Boolean {
        base = site.ground(0f, 0f)
        site.field.sample(site.tile, site.x, site.z, site.sample)
        ground = site.sample.run { Paint(r, g, b) }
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
            "Barringer Crater" -> site.scatter(16, 0.46f, 0.66f) { localX, localZ ->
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
     *  @param paintAt Colour by height, steepness (normal's y: 1 is flat) and a little noise around 0
     */
    private inline fun mountain(
        sides: Int, rings: Int, outline: (Float) -> Float, crossinline heightAt: (x: Float, z: Float, t: Float) -> Float,
        crossinline paintAt: (height: Float, flatness: Float, noise: Float) -> Paint
    ) {
        val reach = FloatArray(sides) { outline(2 * PI.toFloat() * it / sides) }
        var tallest = 0f
        props.surface(sides, rings + 1, { side, ring, out ->
            val angle = 2 * PI.toFloat() * side / sides
            val t = ring / rings.toFloat()
            val radius = reach[side] * (1 - t)
            val localX = cos(angle) * radius
            val localZ = sin(angle) * radius
            val height = heightAt(localX, localZ, t)
            tallest = max(tallest, height)
            // The rim reaches into the ground
            out.set(site.x + localX, base + height - (if (ring == 0) 0.10f else 0f), site.z + localZ)
        }, { x, y, z, flatness ->
            // Fades into the land around it
            paintAt(y - base, flatness, Noise3D.fractal(x * 5f, z * 5f + y * 3f, 95, 2) - 0.5f).towards(ground, smoothStep(0.10f, 0.01f, y - base))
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
        mountain(24, 11, { 0.94f }, { x, z, t ->
            val slope = t.pow(1.5f) * 0.98f
            // A shallow crater at the top
            (slope - 0.06f * smoothStep(0.93f, 1f, t)) * (1 + 0.05f * ridges(x, z, 14f, 1) * (1 - t))
        }, { height, _, noise ->
            when {
                height > 0.52f + noise * 0.22f -> SNOW
                height > 0.22f + noise * 0.1f -> Paint(0.38f, 0.36f, 0.42f).shade(1f + noise * 0.4f)
                else -> Paint(0.27f, 0.38f, 0.20f).shade(1f + noise * 0.4f)
            }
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
        mountain(24, 10, { angle -> 0.96f + 0.03f * sin(angle * 3) }, { x, z, t ->
            // Broad shoulders and a flat top, with a dip in it
            0.72f * min(1f, 1.62f * t.pow(1.25f)) * (1 + 0.09f * ridges(x, z, 12f, 2) * (1 - t)) - 0.10f * smoothStep(0.80f, 0.98f, t)
        }, { height, _, noise ->
            when {
                height > 0.58f + noise * 0.34f -> SNOW
                height > 0.32f + noise * 0.15f -> Paint(0.50f, 0.43f, 0.36f).shade(1f + noise * 0.5f)
                else -> Paint(0.42f, 0.46f, 0.24f).shade(1f + noise * 0.4f)
            }
        })
        site.scatter(9, 0.80f, 1.0f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.umbrellaPine(x, y, z, site.between(0.24f, 0.32f), Flora.OLIVE, site.angle(), random) }
        }
    }

    private fun kailash() {
        mountain(24, 12, { angle ->
            // Four faces
            0.80f / max(abs(cos(angle + 0.5f)), abs(sin(angle + 0.5f))).pow(0.75f)
        }, { x, z, t ->
            1.08f * t.pow(1.05f) * (1 + 0.05f * ridges(x, z, 16f, 3) * (1 - t))
        }, { height, _, noise ->
            // Snow lies on the ledges between bands of dark rock
            val band = sin((height + noise * 0.05f) * 62f)
            when {
                height > 0.80f + noise * 0.2f -> SNOW
                height > 0.34f && band > 0.15f -> SNOW.shade(0.92f)
                height > 0.30f -> Paint(0.30f, 0.29f, 0.32f)
                else -> Paint(0.48f, 0.43f, 0.37f).shade(1f + noise * 0.5f)
            }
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
        mountain(26, 11, { angle -> 0.90f + 0.07f * sin(angle * 5 + 1) }, { x, z, t ->
            val crag = 1 - abs(2 * Noise3D.value(x * 4.2f + 9, z * 4.2f, 96) - 1)
            0.78f * t.pow(0.85f) * (0.42f + 0.72f * crag)
        }, { height, flatness, noise ->
            Paint(0.58f, 0.37f, 0.27f).towards(Paint(0.74f, 0.55f, 0.40f), flatness * 0.6f).shade(0.88f + height * 0.35f + noise * 0.5f)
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
        mountain(22, 11, { angle -> 0.90f + 0.05f * sin(angle * 4) }, { x, z, t ->
            (0.22f * t + 0.80f * t.pow(3.2f)) * (1 + 0.16f * ridges(x, z, 11f, 5) * (1 - t))
        }, { height, flatness, noise ->
            if (flatness < 0.42f + noise * 0.3f && height > 0.35f) Paint(0.42f, 0.40f, 0.36f)
            else Paint(0.18f, 0.36f, 0.16f).shade(0.95f + height * 0.35f + noise * 0.5f)
        })
        // Pilgrims' steps with lamps, up to the temple
        for (i in 0..13) {
            val t = i / 14f
            val radius = 0.80f * (1 - t)
            val angle = PI.toFloat() / 2 - 0.5f * sin(t * 5f)
            val height = 0.22f * (t * 0.95f + 0.04f) + 0.80f * (t * 0.95f + 0.04f).pow(3.2f)
            props.box(site.x + cos(angle) * radius, base + height, site.z + sin(angle) * radius, 0.045f, 0.022f, 0.030f, 0f, Paint(0.86f, 0.82f, 0.70f))
        }
        props.box(site.x, base + 0.97f, site.z, 0.11f, 0.05f, 0.09f, 0f, LIME_WHITE)
        props.frustum(site.x, base + 1.02f, site.z, 0.13f, 0.11f, 0.03f, 0.02f, 0.045f, 0f, Paint(0.68f, 0.30f, 0.18f))
        site.scatter(12, 0.76f, 1.0f) { localX, localZ ->
            if (abs(localX) > 0.12f || localZ < 0f) site.at(localX, localZ) { x, y, z -> props.broadleaf(x, y, z, site.between(0.20f, 0.30f), Flora.JUNGLE, site.angle(), random) }
        }
    }

    private fun potosi() {
        mountain(22, 10, { angle -> 0.90f + 0.04f * sin(angle * 3 + 2) }, { x, z, t -> 0.86f * t.pow(1.12f) * (1 + 0.09f * ridges(x, z, 13f, 6) * (1 - t)) }, { height, _, noise ->
            // Streaked with ores of every colour
            val streak = (height * 5.5f + noise * 2.2f).mod(1f)
            when {
                streak < 0.22f -> Paint(0.62f, 0.42f, 0.32f)
                streak < 0.45f -> Paint(0.54f, 0.34f, 0.27f)
                streak < 0.62f -> Paint(0.66f, 0.53f, 0.39f)
                streak < 0.68f -> Paint(0.68f, 0.68f, 0.70f)
                else -> Paint(0.56f, 0.36f, 0.30f)
            }.shade(1f + noise * 0.3f)
        })
        for ((localX, localZ) in listOf(-0.30f to 0.58f, 0.28f to 0.60f)) site.at(localX, localZ) { x, y, z ->
            props.box(x, y + 0.02f, z + 0.05f, 0.13f, 0.12f, 0.06f, 0f, CityBuilder.TIMBER)
            props.box(x, y + 0.02f, z + 0.065f, 0.08f, 0.085f, 0.04f, 0f, DARK)
            for (i in 0..3) details.boulder(x + 0.10f + i * 0.035f, y, z + 0.13f + (i % 2) * 0.03f, 0.05f, Paint(0.80f, 0.82f, 0.86f), random)
        }
        for (i in 0..3) site.at(-0.36f + i * 0.21f, 0.80f + (i % 2) * 0.05f) { x, y, z -> props.house(x, y, z, 0.12f, i * 0.7f, CityBuilder.MUDBRICK, CityBuilder.THATCH) }
    }

    private fun krakatoa() {
        mountain(22, 11, { angle -> 0.62f + 0.05f * sin(angle * 3) }, { x, z, t ->
            val rim = 0.80f
            val slope = if (t < rim) (t / rim).pow(1.35f) * 0.70f else 0.70f - 0.16f * smoothStep(rim, rim + 0.10f, t)
            slope * (1 + 0.10f * ridges(x, z, 12f, 7) * (1 - t))
        }, { height, flatness, noise ->
            when {
                height < 0.16f + noise * 0.12f -> Paint(0.20f, 0.36f, 0.16f)
                flatness > 0.92f && height > 0.45f -> LAVA
                noise > 0.16f && height > 0.25f -> LAVA.shade(0.75f)
                else -> Paint(0.27f, 0.24f, 0.24f).shade(1f + noise * 0.5f)
            }
        })
        props.cone(site.x, base + 0.56f, site.z, 0.10f, 0.10f, 0.012f, 9, LAVA, 1f)
        plume(site.x, base + 0.66f, site.z, 7, 0.10f, Paint(0.36f, 0.34f, 0.34f))
        site.scatter(10, 0.50f, 0.68f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.palm(x, y, z, site.between(0.20f, 0.28f), site.angle()) }
        }
    }

    /** Smoke or steam drifting off with the wind */
    private fun plume(x: Float, y: Float, z: Float, puffs: Int, size: Float, paint: Paint) {
        for (i in 0 until puffs) {
            val t = i / puffs.toFloat()
            val radius = size * (0.7f + 1.5f * t)
            val puff = Paint(paint.r, paint.g, paint.b, 0.4f + 3f * t).towards(LIME_WHITE, t * 0.5f)
            props.blob(
                x + t * t * 0.45f + site.between(-0.02f, 0.02f), y + t * size * 7f, z + site.between(-0.03f, 0.03f), radius, radius * 1.5f, 7, puff, i.toFloat(), 0.78f
            )
        }
    }

    private fun gibraltar() {
        // A long wall of limestone: sheer towards the right, a green slope on the left
        mountain(26, 10, { angle -> 0.86f * (1 - 0.22f * abs(cos(angle))) }, { x, z, t ->
            val across = x + 0.10f * sin(z * 5f)
            val profile = if (across > 0.10f) smoothStep(0.34f, 0.12f, across) else smoothStep(-0.72f, 0.12f, across).pow(1.25f)
            val along = smoothStep(0.86f, 0.30f, z) * smoothStep(-0.86f, -0.55f, z)
            0.86f * profile * along * smoothStep(0f, 0.22f, t) * (0.90f + 0.18f * Noise3D.value(x * 6, z * 6, 97))
        }, { height, flatness, noise ->
            if (height < 0.05f) Paint(0.45f, 0.48f, 0.27f)
            else if (flatness > 0.52f + noise * 0.4f && height < 0.74f) Paint(0.34f, 0.44f, 0.21f).shade(1f + noise * 0.5f)
            else Paint(0.80f, 0.78f, 0.72f).shade(0.96f + noise * 0.5f)
        })
        site.scatter(9, 0.72f, 1f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.broadleaf(x, y, z, site.between(0.16f, 0.22f), Flora.OLIVE, site.angle(), random) }
        }
    }

    private fun grandMesa() {
        mountain(26, 10, { angle -> 0.90f + 0.08f * sin(angle * 3 + 1) + 0.04f * sin(angle * 7) }, { x, z, t ->
            // Talus, a cliff, a ledge and another cliff
            0.16f * smoothStep(0f, 0.24f, t) + 0.17f * smoothStep(0.22f, 0.29f, t) + 0.03f * smoothStep(0.30f, 0.42f, t) + 0.17f * smoothStep(0.42f, 0.49f, t) + 0.02f * Noise3D.value(x * 5, z * 5, 98)
        }, { height, flatness, noise ->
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
        mountain(30, 9, { angle ->
            val a = cos(angle) / 0.95f
            val b = sin(angle) / 0.62f
            1 / sqrt(a * a + b * b) * (1 - 0.05f * abs(sin(angle * 7f)))
        }, { x, z, t ->
            0.42f * (1 - (1 - t).pow(3.2f)).pow(0.6f) * (0.93f + 0.07f * sin(x * 21f + sin(z * 9f))) * (1 - 0.14f * x)
        }, { height, _, noise -> Paint(0.70f, 0.37f, 0.23f).towards(Paint(0.52f, 0.26f, 0.18f), 0.5f - height + noise).shade(1f + noise * 0.25f) })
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
        val sinter = Paint(0.86f, 0.82f, 0.74f)
        // Terraces coloured by what lives in the hot water
        val rings = listOf(0.62f to Paint(0.80f, 0.74f, 0.62f), 0.50f to Paint(0.76f, 0.50f, 0.26f), 0.40f to Paint(0.84f, 0.68f, 0.32f), 0.31f to sinter)
        for ((i, ring) in rings.withIndex()) props.cone(site.x, base - 0.03f + i * 0.022f, site.z, ring.first, ring.first * 0.93f, 0.030f, 18, ring.second, 0.8f)
        pool(site.x, base + 0.085f, site.z, 0.14f, Paint(0.32f, 0.68f, 0.76f), sinter.shade(1.08f))
        // The jet, broadening into steam at the top
        val water = Paint(0.93f, 0.97f, 1.0f, 0.3f)
        props.cone(site.x, base + 0.09f, site.z, 0.050f, 0.030f, 0.34f, 7, water, 0.3f)
        props.cone(site.x + 0.01f, base + 0.40f, site.z, 0.030f, 0.060f, 0.26f, 7, water, 0.2f)
        for (i in 0..5) props.cone(site.x + cos(i * 1.05f) * 0.045f, base + 0.10f, site.z + sin(i * 1.05f) * 0.045f, 0.020f, 0.006f, site.between(0.16f, 0.30f), 4, water, 0.3f)
        plume(site.x + 0.02f, base + 0.60f, site.z, 6, 0.085f, Paint(0.80f, 0.84f, 0.88f))
        site.scatter(3, 0.55f, 0.72f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> pool(x, y + 0.004f, z, 0.055f, Paint(0.26f, 0.62f, 0.70f), Paint(0.80f, 0.56f, 0.30f)) } }
        site.scatter(14, 0.80f, 1.02f) { localX, localZ -> site.at(localX, localZ) { x, y, z -> props.conifer(x, y, z, site.between(0.24f, 0.34f), Flora.PINE, site.angle()) } }
    }

    private fun solomonsMines() {
        mountain(24, 9, { angle -> 0.82f - 0.12f * max(0f, sin(angle)) }, { x, z, t ->
            0.60f * t.pow(0.62f) * (0.80f + 0.28f * Noise3D.value(x * 5 + 3, z * 5, 99)) * smoothStep(0.62f, 0.34f, z)
        }, { height, flatness, noise ->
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
        val gold = CityBuilder.GOLD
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
        val rock = Paint(0.60f, 0.60f, 0.62f)
        val glow = Paint(0.42f, 0.76f, 0.80f)
        // Rocks in a half circle, highest at the back where the spring comes out
        for (i in 0..10) {
            val angle = PI.toFloat() + i * PI.toFloat() / 10
            val height = 0.14f + 0.36f * sin(i * PI.toFloat() / 10)
            for (row in 0..1) site.at(cos(angle) * (0.44f + row * 0.11f), sin(angle) * (0.38f + row * 0.10f)) { x, y, z ->
                props.cast(x, z, 0.08f, height)
                props.blob(x, y - 0.05f, z, 0.115f, height * (1f + row * 0.22f) + 0.05f, 6, rock.shade(site.between(0.82f, 1.1f)), i.toFloat(), 0.7f)
            }
        }
        // Falls, a pool in tiers
        props.ramp(site.x, base + 0.05f, site.z - 0.12f, 0.13f, 0.42f, 0.17f, glow.shade(1.1f))
        props.ramp(site.x - 0.13f, base + 0.05f, site.z - 0.14f, 0.05f, 0.30f, 0.14f, glow)
        props.ramp(site.x + 0.13f, base + 0.05f, site.z - 0.14f, 0.05f, 0.33f, 0.14f, glow)
        pool(site.x, base + 0.055f, site.z - 0.02f, 0.21f, glow, rock)
        pool(site.x + 0.03f, base + 0.012f, site.z + 0.26f, 0.25f, glow.shade(0.92f), rock.shade(1.1f))
        for (i in 0..3) props.blob(site.x + site.between(-0.07f, 0.07f), base + 0.055f, site.z - 0.09f + i * 0.012f, 0.04f, 0.05f, 6, LIME_WHITE)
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

    private fun barrierReef() {
        val corals = listOf(
            Paint(0.90f, 0.46f, 0.44f), Paint(0.94f, 0.66f, 0.36f), Paint(0.66f, 0.42f, 0.70f), Paint(0.92f, 0.80f, 0.52f), Paint(0.42f, 0.66f, 0.50f), Paint(0.88f, 0.56f, 0.68f)
        )
        // Banks of coral breaking the surface in a broken line
        for (i in 0 until 54) {
            val t = i / 53f * 2 - 1
            val bank = if (i % 3 == 0) 0.24f else if (i % 3 == 1) -0.10f else -0.42f
            val x = site.x + t * 0.88f + site.between(-0.05f, 0.05f)
            val z = site.z + bank + 0.12f * sin(t * 5f + bank * 7) + site.between(-0.05f, 0.05f)
            val paint = corals[random.nextInt(corals.size)].shade(site.between(0.9f, 1.1f))
            when (random.nextInt(3)) {
                0 -> props.blob(x, -0.03f, z, site.between(0.045f, 0.085f), site.between(0.05f, 0.08f), 7, paint, i.toFloat(), 0.8f)
                1 -> for (k in 0..3) details.cone(x + cos(k * 1.6f) * 0.025f, -0.02f, z + sin(k * 1.6f) * 0.025f, 0.012f, 0.006f, site.between(0.05f, 0.085f), 4, paint)
                else -> props.cone(x, -0.02f, z, 0.03f, site.between(0.055f, 0.08f), 0.045f, 8, paint, 0.6f)
            }
        }
        for (i in 0..3) props.palm(site.x + 0.52f + cos(i * 1.7f) * 0.06f, 0.02f, site.z - 0.30f + sin(i * 1.7f) * 0.05f, 0.24f, i * 1.3f)
        props.cone(site.x + 0.52f, -0.03f, site.z - 0.30f, 0.17f, 0.12f, 0.055f, 11, Paint(0.92f, 0.86f, 0.68f), 1f)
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
        private val CHERRY = Paint(0.92f, 0.62f, 0.70f, 0.8f)
    }
}
