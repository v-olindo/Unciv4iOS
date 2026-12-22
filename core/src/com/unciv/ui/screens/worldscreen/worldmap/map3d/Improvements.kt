package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Improvements built by great people, those of single nations, and the industrial ones. The everyday ones are in [TileDecorator]. */
internal class Improvements(private val site: Site, private val props: PropBuilder, private val details: PropBuilder, private val decals: DecalBuilder) {
    private val random get() = site.random

    /** @return false if there is no low-poly version */
    fun build(name: String): Boolean {
        when (name) {
            "Academy" -> academy()
            "Landmark" -> landmark()
            "Manufactory" -> manufactory()
            "Customs house" -> customsHouse()
            "Holy site" -> holySite()
            "Moai" -> moai()
            "Terrace farm" -> terraceFarm()
            "Polder" -> polder()
            "Oil well" -> site.at(0f, -0.38f) { x, y, z ->
                derrick(x, y, z, 0.50f)
                for (side in intArrayOf(-1, 1)) tank(x + side * 0.34f, y, z + 0.12f, 0.085f, 0.13f)
                props.house(x + 0.22f, y, z - 0.22f, 0.15f, 0.2f, STEEL.shade(0.9f), RUST)
            }
            "Offshore Platform" -> platform()
            "City ruins" -> cityRuins()
            else -> return false
        }
        return true
    }

    private fun yard(radius: Float, paint: Paint) = decals.disc(
        site.tile, 0f, -0.12f, radius, MeshWriter.packBytes(paint.r, paint.g, paint.b, 0.85f), MeshWriter.packBytes(paint.r, paint.g, paint.b, 0f)
    )

    private fun academy() {
        yard(0.72f, PAVING)
        site.at(0f, -0.36f) { x, y, z ->
            val marble = CityBuilder.MARBLE
            props.cast(x, z, 0.18f, 0.28f)
            props.box(x, y - 0.05f, z, 0.60f, 0.09f, 0.36f, 0f, marble.shade(0.9f), marble)
            props.box(x, y + 0.04f, z - 0.03f, 0.50f, 0.17f, 0.22f, 0f, marble.shade(0.92f), CityBuilder.TERRACOTTA)
            props.cone(x, y + 0.21f, z - 0.03f, 0.10f, 0.10f, 0.05f, 10, marble, 0f)
            props.dome(x, y + 0.26f, z - 0.03f, 0.11f, 0.10f, 10, Paint(0.30f, 0.46f, 0.56f))
            for (i in 0..7) props.cone(x + (i / 7f - 0.5f) * 0.50f, y + 0.04f, z + 0.13f, 0.014f, 0.012f, 0.16f, 5, marble, 0f)
            props.box(x, y + 0.20f, z + 0.11f, 0.56f, 0.022f, 0.09f, 0f, marble.shade(1.05f))
        }
        // A brass globe in the court
        site.at(-0.42f, 0.06f) { x, y, z ->
            props.cone(x, y - 0.02f, z, 0.035f, 0.025f, 0.10f, 6, CityBuilder.MARBLE, 0f)
            props.blob(x, y + 0.08f, z, 0.050f, 0.10f, 8, CityBuilder.GOLD, 0f, 0.8f)
        }
        for (side in intArrayOf(-1, 1)) for (i in 0..1) site.at(side * 0.50f, -0.42f + i * 0.24f) { x, y, z -> props.conifer(x, y, z, 0.20f, Flora.PINE, i.toFloat()) }
    }

    private fun landmark() {
        yard(0.60f, PAVING)
        site.at(0f, -0.26f) { x, y, z ->
            val stone = CityBuilder.MARBLE
            props.cast(x, z, 0.05f, 0.60f)
            for (i in 0..2) props.box(x, y - 0.04f + i * 0.035f, z, 0.36f - i * 0.08f, 0.055f, 0.36f - i * 0.08f, 0f, stone.shade(0.9f), stone)
            props.frustum(x, y + 0.08f, z, 0.10f, 0.10f, 0.06f, 0.06f, 0.44f, 0f, stone)
            props.frustum(x, y + 0.52f, z, 0.06f, 0.06f, 0.002f, 0.002f, 0.06f, 0f, CityBuilder.GOLD)
        }
        for (i in 0..5) {
            val angle = i * PI.toFloat() / 3
            site.at(cos(angle) * 0.46f, -0.24f + sin(angle) * 0.36f) { x, y, z ->
                props.cone(x, y - 0.02f, z, 0.018f, 0.015f, 0.20f, 6, CityBuilder.MARBLE, 0f)
                props.box(x, y + 0.18f, z, 0.05f, 0.018f, 0.05f, 0f, CityBuilder.MARBLE.shade(1.06f))
            }
        }
    }

    private fun manufactory() {
        yard(0.70f, Paint(0.48f, 0.43f, 0.38f))
        site.at(0f, -0.34f) { x, y, z ->
            props.cast(x, z, 0.22f, 0.22f)
            props.box(x, y - 0.05f, z, 0.58f, 0.23f, 0.32f, 0f, BRICK, BRICK.shade(0.7f))
            // Saw-tooth roof
            for (i in 0..3) props.gable(x - 0.215f + i * 0.143f, y + 0.18f, z, 0.32f, 0.08f, 0.145f, PI.toFloat() / 2, SLATE, Paint(0.70f, 0.78f, 0.82f))
            for (i in 0..5) details.box(x - 0.24f + i * 0.096f, y + 0.05f, z + 0.161f, 0.045f, 0.07f, 0.008f, 0f, Paint(0.72f, 0.80f, 0.84f))
            for (i in 0..1) {
                val at = x + 0.34f + i * 0.10f
                props.cast(at, z - 0.08f, 0.035f, 0.55f)
                props.cone(at, y - 0.03f, z - 0.08f, 0.036f, 0.024f, 0.55f - i * 0.10f, 8, BRICK.shade(1.1f), 0f)
                smoke(at, y + 0.54f - i * 0.10f, z - 0.08f, 4)
            }
        }
        crates(-0.42f, 0.02f)
    }

    private fun customsHouse() {
        yard(0.66f, PAVING)
        site.at(-0.04f, -0.38f) { x, y, z ->
            val plaster = Paint(0.88f, 0.80f, 0.66f)
            props.cast(x, z, 0.20f, 0.26f)
            props.box(x, y - 0.05f, z, 0.56f, 0.27f, 0.24f, 0f, plaster)
            props.gable(x, y + 0.22f, z, 0.60f, 0.10f, 0.30f, 0f, CityBuilder.TERRACOTTA, plaster)
            for (i in 0..5) details.box(x - 0.23f + i * 0.092f, y, z + 0.121f, 0.050f, 0.095f, 0.006f, 0f, Paint(0.26f, 0.20f, 0.17f))
            for (i in 0..5) details.box(x - 0.23f + i * 0.092f, y + 0.135f, z + 0.121f, 0.030f, 0.045f, 0.006f, 0f, Paint(0.34f, 0.40f, 0.46f))
            props.box(x, y + 0.24f, z, 0.10f, 0.18f, 0.10f, 0f, plaster.shade(1.05f))
            props.frustum(x, y + 0.42f, z, 0.13f, 0.13f, 0.01f, 0.01f, 0.09f, 0f, CityBuilder.TERRACOTTA)
        }
        crates(0.40f, -0.10f)
        crates(-0.44f, -0.04f)
    }

    private fun crates(localX: Float, localZ: Float) = site.at(localX, localZ) { x, y, z ->
        for (i in 0..4) props.box(
            x + (i % 3) * 0.075f - 0.07f, y - 0.01f + (if (i > 2) 0.06f else 0f), z + (i % 2) * 0.03f, 0.065f, 0.062f, 0.060f, i * 0.5f,
            CityBuilder.TIMBER.shade(1.25f + (i % 2) * 0.25f)
        )
        props.cast(x, z, 0.09f, 0.08f)
        for (i in 0..1) props.cone(x + 0.13f, y - 0.01f, z + 0.05f - i * 0.07f, 0.030f, 0.030f, 0.075f, 7, CityBuilder.TIMBER.shade(1.05f), 0f)
    }

    private fun holySite() {
        yard(0.58f, Paint(0.70f, 0.66f, 0.58f))
        site.at(0f, -0.30f) { x, y, z ->
            val stone = Paint(0.90f, 0.87f, 0.80f)
            props.cast(x, z, 0.16f, 0.34f)
            for (i in 0..2) props.cone(x, y - 0.04f + i * 0.04f, z, 0.28f - i * 0.05f, 0.27f - i * 0.05f, 0.05f, 14, stone.shade(0.92f + i * 0.03f), 0f)
            props.dome(x, y + 0.09f, z, 0.155f, 0.17f, 12, stone)
            props.box(x, y + 0.25f, z, 0.065f, 0.035f, 0.065f, 0f, CityBuilder.GOLD)
            for (i in 0..3) props.cone(x, y + 0.285f + i * 0.026f, z, 0.034f - i * 0.007f, 0.027f - i * 0.007f, 0.026f, 7, CityBuilder.GOLD, 0f)
        }
        for (i in 0..5) {
            val angle = i * PI.toFloat() / 3 + 0.5f
            site.at(cos(angle) * 0.44f, -0.28f + sin(angle) * 0.36f) { x, y, z ->
                details.cone(x, y - 0.01f, z, 0.012f, 0.010f, 0.09f, 5, Paint(0.62f, 0.58f, 0.52f), 0f)
                details.cone(x, y + 0.08f, z, 0.018f, 0f, 0.045f, 5, FLAME, 1f)
            }
        }
    }

    private fun moai() {
        for (i in 0..3) site.at(-0.42f + i * 0.28f, -0.38f + (i % 2) * 0.05f) { x, y, z ->
            val stone = Paint(0.46f, 0.45f, 0.42f).shade(0.92f + (i % 3) * 0.08f)
            val s = 0.86f + (i * 7 % 4) * 0.09f
            props.cast(x, z, 0.06f, 0.36f * s)
            props.box(x, y - 0.04f, z, 0.20f, 0.07f, 0.17f, 0f, stone.shade(0.85f))
            props.frustum(x, y + 0.03f, z, 0.14f * s, 0.10f * s, 0.10f * s, 0.085f * s, 0.14f * s, 0f, stone)
            props.frustum(x, y + 0.15f * s, z + 0.005f, 0.085f * s, 0.085f * s, 0.095f * s, 0.08f * s, 0.19f * s, 0f, stone.shade(1.06f))
            props.box(x, y + 0.27f * s, z + 0.045f * s, 0.095f * s, 0.022f * s, 0.022f * s, 0f, stone.shade(0.9f)) // brow
            props.frustum(x, y + 0.19f * s, z + 0.052f * s, 0.032f * s, 0.030f * s, 0.018f * s, 0.012f * s, 0.085f * s, 0f, stone.shade(1.12f)) // nose
            if (i % 2 == 1) props.cone(x, y + 0.335f * s, z, 0.045f * s, 0.040f * s, 0.05f * s, 8, Paint(0.52f, 0.26f, 0.18f), 0f)
        }
    }

    private fun terraceFarm() {
        // Rings of walls and crops around the slope, open towards the viewer
        for (ring in 0..3) {
            val radius = 0.80f - ring * 0.17f
            val count = 20 - ring * 4
            for (i in 0 until count) {
                val angle = PI.toFloat() * (0.97f + 1.06f * i / (count - 1))
                site.at(cos(angle) * radius, sin(angle) * radius * 0.86f) { x, y, z ->
                    val length = radius * PI.toFloat() / count * 1.16f
                    val turn = PI.toFloat() / 2 - angle
                    props.box(x, y - 0.05f, z, length, 0.085f, 0.030f, turn, Paint(0.60f, 0.54f, 0.45f).shade(0.9f + (i % 3) * 0.07f))
                    details.bush(x - cos(angle) * 0.07f, y + 0.02f, z - sin(angle) * 0.07f, 0.045f, if ((ring + i / 4) % 2 == 0) Flora.LIME else CROP, random)
                }
            }
        }
        site.at(0.05f, -0.10f) { x, y, z -> props.house(x, y, z, 0.16f, 0.2f, Paint(0.66f, 0.60f, 0.52f), CityBuilder.THATCH) }
    }

    private fun polder() {
        // Long strips between straight ditches
        for (row in -3..3) {
            val localX = row * 0.21f
            val reach = 0.80f - kotlin.math.abs(localX) * 0.45f
            val paint = if (row % 2 == 0) Flora.LIME else if (row == 1) Paint(0.80f, 0.42f, 0.50f) else CROP
            decals.strip(site.tile, localX, -reach, localX, reach, 0.150f, MeshWriter.packBytes(paint.r * 1.05f, paint.g * 1.05f, paint.b, 0.95f), 6)
            decals.strip(site.tile, localX + 0.105f, -reach, localX + 0.105f, reach, 0.045f, MeshWriter.packBytes(0.30f, 0.55f, 0.64f, 1f), 6)
        }
        site.at(0.32f, -0.40f) { x, y, z ->
            props.cast(x, z, 0.08f, 0.40f)
            props.cone(x, y - 0.03f, z, 0.095f, 0.062f, 0.33f, 8, Paint(0.62f, 0.42f, 0.32f), 0f)
            props.cone(x, y + 0.30f, z, 0.075f, 0.01f, 0.09f, 8, Paint(0.34f, 0.26f, 0.20f), 0.7f)
            // Sails
            for (i in 0..3) {
                val angle = i * PI.toFloat() / 2 + 0.5f
                val dx = cos(angle)
                val dy = sin(angle)
                props.tube(x, y + 0.30f, z + 0.095f, 0.008f, x + dx * 0.25f, y + 0.30f + dy * 0.25f, z + 0.095f, 0.005f, 3, CityBuilder.TIMBER)
                props.sheet(
                    x + dx * 0.05f, y + 0.30f + dy * 0.05f, x + dx * 0.24f, y + 0.30f + dy * 0.24f, -dy * 0.055f, dx * 0.055f, z + 0.098f, Paint(0.94f, 0.92f, 0.85f)
                )
            }
        }
        site.at(-0.34f, -0.46f) { x, y, z -> props.house(x, y, z, 0.20f, 0.1f, BRICK, CityBuilder.TERRACOTTA) }
    }

    private fun derrick(x: Float, y: Float, z: Float, height: Float) {
        props.cast(x, z, 0.05f, height)
        for (i in 0..3) {
            val sx = if (i % 2 == 0) -1 else 1
            val sz = if (i < 2) -1 else 1
            props.tube(x + sx * 0.085f, y - 0.02f, z + sz * 0.085f, 0.010f, x + sx * 0.022f, y + height, z + sz * 0.022f, 0.007f, 3, STEEL.shade(0.8f))
        }
        for (level in 1..4) {
            val width = mix(0.17f, 0.044f, level / 5f)
            for (side in intArrayOf(-1, 1)) {
                details.box(x, y + height * level / 5, z + side * width / 2, width, 0.009f, 0.009f, 0f, STEEL.shade(0.7f))
                details.box(x + side * width / 2, y + height * level / 5, z, 0.009f, 0.009f, width, 0f, STEEL.shade(0.7f))
            }
        }
        props.box(x, y + height, z, 0.065f, 0.025f, 0.065f, 0f, RUST)
        props.cone(x, y - 0.02f, z, 0.018f, 0.014f, height * 0.9f, 4, Paint(0.16f, 0.15f, 0.15f), 0f)
    }

    private fun tank(x: Float, y: Float, z: Float, radius: Float, height: Float) {
        props.cast(x, z, radius, height)
        props.cone(x, y - 0.02f, z, radius, radius, height + 0.02f, 10, Paint(0.84f, 0.84f, 0.80f), 0f)
        props.cone(x, y + height * 0.5f, z, radius * 1.02f, radius * 1.02f, 0.012f, 10, RUST, 0f)
    }

    private fun platform() {
        val x = site.x
        val z = site.z - 0.25f
        props.box(x, 0.20f, z, 0.56f, 0.05f, 0.40f, 0f, STEEL, STEEL.shade(1.15f))
        for (i in 0..3) props.cone(x + (if (i % 2 == 0) -0.22f else 0.22f), -0.10f, z + (if (i < 2) -0.14f else 0.14f), 0.034f, 0.034f, 0.32f, 7, Paint(0.86f, 0.62f, 0.20f), 0f)
        derrick(x - 0.10f, 0.25f, z, 0.40f)
        props.box(x + 0.16f, 0.25f, z - 0.05f, 0.18f, 0.12f, 0.20f, 0f, Paint(0.88f, 0.88f, 0.86f), STEEL)
        tank(x + 0.03f, 0.25f, z + 0.13f, 0.045f, 0.07f)
        // Flare on a boom
        props.tube(x + 0.27f, 0.25f, z + 0.10f, 0.008f, x + 0.46f, 0.46f, z + 0.12f, 0.006f, 3, STEEL)
        props.cone(x + 0.46f, 0.46f, z + 0.12f, 0.022f, 0f, 0.09f, 5, FLAME, 1f)
    }

    private fun cityRuins() {
        yard(0.78f, Paint(0.34f, 0.30f, 0.27f))
        val soot = Paint(0.40f, 0.36f, 0.33f)
        site.scatter(20, 0.18f, 0.80f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z ->
                val size = site.between(0.13f, 0.20f)
                val turn = site.angle()
                val height = size * site.between(0.25f, 0.75f)
                props.cast(x, z, size * 0.4f, height)
                // Walls without roofs, and what fell off them
                val paint = soot.shade(site.between(0.8f, 1.5f))
                props.box(x, y - 0.03f, z, size, height + 0.03f, 0.022f, turn, paint)
                props.box(x + cos(turn) * size * 0.45f, y - 0.03f, z - sin(turn) * size * 0.45f, 0.022f, height * 0.6f + 0.03f, size * 0.7f, turn, paint.shade(0.9f))
                if (site.chance(0.6f)) details.boulder(x + 0.05f, y, z + 0.06f, 0.05f, paint.shade(0.85f), random)
                if (site.chance(0.3f)) details.box(x, y, z + 0.05f, size, 0.018f, 0.018f, turn + 0.8f, Paint(0.13f, 0.10f, 0.08f))
            }
        }
    }

    /** Smoke over what burns or works */
    fun smoke(x: Float, y: Float, z: Float, puffs: Int, paint: Paint = Paint(0.52f, 0.50f, 0.49f)) {
        for (i in 0 until puffs) {
            val t = i / puffs.toFloat()
            val size = 0.030f + 0.055f * t
            details.blob(x + t * t * 0.18f, y + t * 0.34f, z + 0.02f * sin(i * 2f), size, size * 1.6f, 6, Paint(paint.r, paint.g, paint.b, 0.4f + 2f * t).shade(1f + t * 0.4f), i.toFloat(), 0.8f)
        }
    }

    companion object {
        private val PAVING = Paint(0.72f, 0.68f, 0.60f)
        private val STEEL = Paint(0.58f, 0.61f, 0.64f)
        private val RUST = Paint(0.55f, 0.30f, 0.20f)
        private val BRICK = Paint(0.60f, 0.34f, 0.27f)
        private val SLATE = Paint(0.40f, 0.43f, 0.48f)
        private val CROP = Paint(0.76f, 0.66f, 0.28f, 0.5f)
        private val FLAME = Paint(1f, 0.60f, 0.16f, 1f)
    }
}
