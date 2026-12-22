package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

/** World wonders up to the Renaissance, after what is known of the real buildings. See [Wonders]. */
internal object WondersOld {
    private val SANDSTONE = Paint(0.80f, 0.64f, 0.44f)
    private val GREY_STONE = Paint(0.58f, 0.57f, 0.54f)
    private val LEAD = Paint(0.44f, 0.50f, 0.54f)
    private val DARK = Paint(0.17f, 0.14f, 0.13f)
    private val VERMILION = Paint(0.62f, 0.17f, 0.12f)
    private val YELLOW_TILE = Paint(0.82f, 0.58f, 0.18f)
    private const val QUARTER = PI.toFloat() / 2

    /** Row of columns along x, or along z when [isDeep] */
    fun PropBuilder.colonnade(x: Float, y: Float, z: Float, length: Float, count: Int, height: Float, paint: Paint, isDeep: Boolean = false, radius: Float = 0.011f) {
        for (i in 0 until count) {
            val at = (i / (count - 1f) - 0.5f) * length
            cone(if (isDeep) x else x + at, y, if (isDeep) z + at else z, radius, radius * 0.85f, height, 5, paint, 0f, isCapped = false)
        }
    }

    /** Body of revolution in one colour. [profile] is radius and height of each ring. */
    fun PropBuilder.turned(x: Float, y: Float, z: Float, sides: Int, paint: Paint, vararg profile: Float) =
        lathe(x, y, z, profile, sides, PI.toFloat() / sides, { _, _ -> paint }, { _, _ -> 1f })

    fun PropBuilder.onion(x: Float, y: Float, z: Float, radius: Float, height: Float, paint: Paint) = turned(
        x, y, z, 8, paint, radius * 0.72f, 0f, radius, height * 0.22f, radius * 0.92f, height * 0.42f, radius * 0.42f, height * 0.66f, radius * 0.10f, height * 0.84f, 0f, height
    )

    fun PropBuilder.mausoleum(x: Float, y: Float, z: Float) {
        val marble = CityBuilder.MARBLE
        cast(x, z, 0.15f, 0.42f)
        box(x, y - 0.03f, z, 0.36f, 0.07f, 0.32f, 0f, marble.shade(0.86f), marble)
        box(x, y + 0.04f, z, 0.29f, 0.15f, 0.25f, 0f, marble.shade(0.94f), marble)
        box(x, y + 0.13f, z, 0.295f, 0.022f, 0.255f, 0f, Paint(0.34f, 0.44f, 0.58f)) // frieze
        box(x, y + 0.19f, z, 0.18f, 0.12f, 0.14f, 0f, marble.shade(0.80f))
        for (side in intArrayOf(-1, 1)) {
            colonnade(x, y + 0.19f, z + side * 0.105f, 0.25f, 7, 0.12f, marble)
            colonnade(x + side * 0.125f, y + 0.19f, z, 0.13f, 3, 0.12f, marble, isDeep = true)
        }
        box(x, y + 0.31f, z, 0.29f, 0.02f, 0.25f, 0f, marble.shade(1.05f))
        for (step in 0..4) box(x, y + 0.33f + step * 0.022f, z, 0.25f - step * 0.042f, 0.022f, 0.21f - step * 0.036f, 0f, marble.shade(if (step % 2 == 0) 0.95f else 1.03f))
        // The chariot on top
        box(x, y + 0.44f, z - 0.01f, 0.035f, 0.035f, 0.03f, 0f, CityBuilder.GOLD)
        for (i in 0..1) blob(x - 0.012f + i * 0.024f, y + 0.44f, z + 0.03f, 0.013f, 0.035f, 5, CityBuilder.GOLD)
    }

    fun PropBuilder.statueOfZeus(x: Float, y: Float, z: Float) {
        val marble = CityBuilder.MARBLE
        val ivory = Paint(0.90f, 0.80f, 0.66f)
        cast(x, z, 0.15f, 0.34f)
        // The temple is cut away in front, to show who sits in it
        for (step in 0..1) box(x, y - 0.03f + step * 0.022f, z, 0.40f - step * 0.03f, 0.05f, 0.36f - step * 0.03f, 0f, marble.shade(0.92f), marble)
        box(x, y + 0.04f, z - 0.13f, 0.32f, 0.26f, 0.03f, 0f, Paint(0.66f, 0.30f, 0.22f))
        for (side in intArrayOf(-1, 1)) colonnade(x + side * 0.155f, y + 0.04f, z, 0.28f, 5, 0.26f, marble, isDeep = true, radius = 0.014f)
        for (side in intArrayOf(-1, 1)) box(x + side * 0.155f, y + 0.30f, z, 0.045f, 0.025f, 0.32f, 0f, marble.shade(1.05f))
        gable(x, y + 0.30f, z - 0.10f, 0.12f, 0.08f, 0.36f, QUARTER, CityBuilder.TERRACOTTA, marble)
        // Throne, robe, chest, head, sceptre
        box(x, y + 0.04f, z - 0.05f, 0.13f, 0.17f, 0.05f, 0f, CityBuilder.GOLD.shade(0.8f))
        box(x, y + 0.04f, z, 0.12f, 0.08f, 0.10f, 0f, CityBuilder.GOLD.shade(0.9f))
        frustum(x, y + 0.04f, z + 0.045f, 0.09f, 0.05f, 0.075f, 0.04f, 0.09f, 0f, CityBuilder.GOLD)
        cone(x, y + 0.12f, z, 0.036f, 0.046f, 0.09f, 7, ivory, 0f)
        blob(x, y + 0.21f, z + 0.005f, 0.026f, 0.055f, 7, ivory.shade(1.05f))
        tube(x + 0.05f, y + 0.18f, z, 0.012f, x + 0.085f, y + 0.17f, z + 0.05f, 0.010f, 4, ivory)
        cone(x + 0.085f, y + 0.05f, z + 0.055f, 0.006f, 0.006f, 0.22f, 4, CityBuilder.GOLD, 0f)
    }

    fun PropBuilder.terracottaArmy(x: Float, y: Float, z: Float) {
        val clay = Paint(0.62f, 0.46f, 0.36f)
        val earth = Paint(0.56f, 0.42f, 0.28f)
        // Four pits with ramparts of earth between them
        for (i in -2..2) box(x + i * 0.095f, y - 0.02f, z, 0.026f, 0.055f, 0.38f, 0f, earth.shade(0.9f), earth.shade(1.15f))
        box(x, y - 0.02f, z - 0.20f, 0.42f, 0.055f, 0.03f, 0f, earth.shade(0.9f), earth.shade(1.15f))
        for (column in 0..3) for (row in 0..5) {
            val atX = x + (column - 1.5f) * 0.095f
            val atZ = z + 0.16f - row * 0.062f
            val tone = clay.shade(0.88f + (column * 5 + row * 3) % 4 * 0.07f)
            frustum(atX, y - 0.01f, atZ, 0.034f, 0.026f, 0.040f, 0.024f, 0.070f, 0f, tone)
            frustum(atX, y + 0.060f, atZ, 0.018f, 0.018f, 0.012f, 0.012f, 0.026f, 0f, tone.shade(1.12f))
        }
        cast(x, z, 0.18f, 0.07f)
    }

    fun PropBuilder.oracle(x: Float, y: Float, z: Float, random: Random) {
        val marble = CityBuilder.MARBLE
        cast(x, z, 0.12f, 0.24f)
        boulder(x - 0.10f, y + 0.02f, z - 0.15f, 0.30f, GREY_STONE, random)
        boulder(x + 0.09f, y + 0.01f, z - 0.16f, 0.26f, GREY_STONE.shade(0.92f), random)
        // The round temple at Delphi, of which three columns stand again
        for (step in 0..2) cone(x, y - 0.03f + step * 0.02f, z, 0.17f - step * 0.014f, 0.168f - step * 0.014f, 0.035f, 14, marble.shade(0.9f + step * 0.05f), 0f)
        cone(x, y + 0.03f, z, 0.075f, 0.075f, 0.14f, 10, marble.shade(0.85f), 0f)
        for (i in 0 until 10) cone(x + cos(i * 0.628f) * 0.118f, y + 0.03f, z + sin(i * 0.628f) * 0.118f, 0.011f, 0.009f, 0.14f, 5, marble, 0f, isCapped = false)
        cone(x, y + 0.17f, z, 0.135f, 0.135f, 0.022f, 14, marble.shade(1.04f), 0f)
        cone(x, y + 0.192f, z, 0.130f, 0f, 0.075f, 14, CityBuilder.TERRACOTTA, 0.8f)
        // The tripod and its vapours
        cone(x + 0.03f, y, z + 0.175f, 0.012f, 0.022f, 0.045f, 5, CityBuilder.GOLD, 0f)
        for (side in intArrayOf(-1, 1)) broadleaf(x + side * 0.19f, y, z + 0.09f, 0.14f, Flora.OLIVE, side * 2f, random)
    }

    fun PropBuilder.petra(x: Float, y: Float, z: Float, random: Random) {
        val rock = Paint(0.70f, 0.42f, 0.30f)
        val face = Paint(0.86f, 0.58f, 0.42f)
        cast(x, z - 0.08f, 0.17f, 0.42f)
        for (i in 0..4) blob(x + (i - 2) * 0.095f, y - 0.05f, z - 0.12f - (i % 2) * 0.03f, 0.115f, 0.50f - (i % 3) * 0.05f, 6, rock.shade(0.85f + random.nextFloat() * 0.22f), i * 1f, 0.6f)
        // The Treasury, carved out of the cliff
        box(x, y - 0.03f, z - 0.03f, 0.27f, 0.45f, 0.10f, 0f, face.shade(0.82f))
        box(x, y - 0.02f, z + 0.02f, 0.29f, 0.04f, 0.09f, 0f, face)
        box(x, y + 0.02f, z + 0.021f, 0.05f, 0.12f, 0.004f, 0f, DARK)
        colonnade(x, y + 0.02f, z + 0.045f, 0.22f, 6, 0.15f, face.shade(1.05f), radius = 0.013f)
        box(x, y + 0.17f, z + 0.03f, 0.27f, 0.022f, 0.06f, 0f, face.shade(1.08f))
        gable(x, y + 0.192f, z + 0.03f, 0.055f, 0.045f, 0.16f, QUARTER, face, face.shade(1.05f))
        cone(x, y + 0.23f, z + 0.03f, 0.035f, 0.035f, 0.10f, 8, face, 0f)
        cone(x, y + 0.33f, z + 0.03f, 0.042f, 0.006f, 0.055f, 8, face.shade(1.05f), 0.6f)
        blob(x, y + 0.375f, z + 0.03f, 0.014f, 0.032f, 6, face)
        for (side in intArrayOf(-1, 1)) {
            box(x + side * 0.095f, y + 0.20f, z + 0.03f, 0.05f, 0.13f, 0.045f, 0f, face)
            box(x + side * 0.095f, y + 0.33f, z + 0.03f, 0.06f, 0.018f, 0.055f, 0f, face.shade(1.08f))
        }
    }

    fun PropBuilder.greatWall(x: Float, y: Float, z: Float) {
        val brick = Paint(0.62f, 0.57f, 0.48f)
        // Winding over a ridge from tower to tower
        val xs = floatArrayOf(-0.22f, -0.10f, 0.03f, 0.13f, 0.22f)
        val zs = floatArrayOf(0.10f, 0.00f, 0.04f, -0.07f, -0.16f)
        val rise = floatArrayOf(0f, 0.05f, 0.09f, 0.11f, 0.06f)
        for (i in 0..3) {
            blob(x + (xs[i] + xs[i + 1]) / 2, y - 0.06f, z + (zs[i] + zs[i + 1]) / 2, 0.15f, 0.08f + rise[i] + 0.04f, 7, Flora.OAK.shade(0.95f), i * 1f)
            for (part in 0..3) {
                val t = (part + 0.5f) / 4
                val dx = xs[i + 1] - xs[i]
                val dz = zs[i + 1] - zs[i]
                val turn = -kotlin.math.atan2(dz, dx)
                val atX = x + xs[i] + dx * t
                val atZ = z + zs[i] + dz * t
                val atY = y + mix(rise[i], rise[i + 1], t)
                box(atX, atY - 0.05f, atZ, 0.046f, 0.12f, 0.042f, turn, brick.shade(0.92f), brick.shade(1.1f))
                for (side in intArrayOf(-1, 1)) box(atX - side * sin(turn) * -0.018f, atY + 0.07f, atZ + side * cos(turn) * 0.018f, 0.022f, 0.014f, 0.007f, turn, brick)
            }
        }
        for (i in intArrayOf(0, 2, 4)) {
            cast(x + xs[i], z + zs[i], 0.04f, 0.16f + rise[i])
            frustum(x + xs[i], y + rise[i] - 0.05f, z + zs[i], 0.080f, 0.080f, 0.070f, 0.070f, 0.19f, 0.4f, brick, brick.shade(1.1f))
            box(x + xs[i], y + rise[i] + 0.14f, z + zs[i], 0.045f, 0.03f, 0.04f, 0.4f, VERMILION)
            gable(x + xs[i], y + rise[i] + 0.17f, z + zs[i], 0.065f, 0.026f, 0.06f, 0.4f, GREY_STONE.shade(0.7f), VERMILION)
        }
    }

    fun PropBuilder.hagiaSophia(x: Float, y: Float, z: Float) {
        val wall = Paint(0.78f, 0.52f, 0.40f)
        cast(x, z, 0.16f, 0.34f)
        box(x, y - 0.03f, z, 0.34f, 0.15f, 0.30f, 0f, wall, LEAD)
        box(x, y + 0.12f, z, 0.20f, 0.11f, 0.20f, 0f, wall.shade(1.05f), LEAD)
        cone(x, y + 0.23f, z, 0.092f, 0.092f, 0.025f, 14, wall.shade(1.1f), 0f)
        dome(x, y + 0.255f, z, 0.092f, 0.070f, 14, LEAD)
        // Half domes lean against the great one, front and back; buttresses on the sides
        for (side in intArrayOf(-1, 1)) {
            dome(x, y + 0.12f, z + side * 0.085f, 0.085f, 0.085f, 12, LEAD.shade(1.06f))
            for (end in intArrayOf(-1, 1)) box(x + side * 0.125f, y + 0.10f, z + end * 0.055f, 0.05f, 0.12f, 0.03f, 0f, wall.shade(0.95f), LEAD)
            for (i in 0..3) box(x + side * (0.03f + i * 0.036f), y + 0.03f, z + 0.151f, 0.018f, 0.045f, 0.006f, 0f, DARK)
        }
        for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1)) minaret(x + sideX * 0.19f, y, z + sideZ * 0.17f, 0.42f, CityBuilder.MARBLE)
    }

    private fun PropBuilder.minaret(x: Float, y: Float, z: Float, height: Float, paint: Paint) {
        cast(x, z, 0.015f, height)
        cone(x, y - 0.03f, z, 0.015f, 0.012f, height * 0.78f, 6, paint, 0f, isCapped = false)
        cone(x, y - 0.03f + height * 0.60f, z, 0.020f, 0.020f, 0.012f, 6, paint.shade(1.05f), 0f)
        cone(x, y - 0.03f + height * 0.78f, z, 0.015f, 0f, height * 0.24f, 6, LEAD, 0.3f)
    }

    fun PropBuilder.djenne(x: Float, y: Float, z: Float) {
        val mud = Paint(0.76f, 0.58f, 0.38f)
        cast(x, z, 0.17f, 0.24f)
        box(x, y - 0.03f, z, 0.42f, 0.05f, 0.36f, 0f, mud.shade(0.85f), mud.shade(0.95f))
        box(x, y + 0.02f, z - 0.02f, 0.36f, 0.15f, 0.26f, 0f, mud, mud.shade(1.05f))
        // Three towers in the front with ostrich eggs on their tips, and beams sticking out for the plasterers
        for (tower in -1..1) {
            val tall = if (tower == 0) 0.30f else 0.25f
            frustum(x + tower * 0.115f, y + 0.02f, z + 0.115f, 0.075f, 0.055f, 0.050f, 0.040f, tall, 0f, mud.shade(1.04f))
            frustum(x + tower * 0.115f, y + 0.02f + tall, z + 0.115f, 0.040f, 0.032f, 0.006f, 0.006f, 0.05f, 0f, mud)
            blob(x + tower * 0.115f, y + 0.065f + tall, z + 0.115f, 0.008f, 0.016f, 5, Paint(0.95f, 0.93f, 0.88f))
            for (row in 0..3) for (side in intArrayOf(-1, 1))
                box(x + tower * 0.115f + side * 0.016f, y + 0.08f + row * 0.048f, z + 0.142f - row * 0.002f, 0.006f, 0.006f, 0.030f, 0f, CityBuilder.TIMBER)
        }
        for (i in 0..8) frustum(x + (i - 4) * 0.043f, y + 0.14f, z + 0.112f, 0.018f, 0.02f, 0.004f, 0.004f, 0.075f, 0f, mud.shade(0.97f))
        for (side in intArrayOf(-1, 1)) for (i in 0..4) frustum(x + side * 0.178f, y + 0.02f, z - 0.13f + i * 0.055f, 0.020f, 0.020f, 0.006f, 0.006f, 0.20f, 0f, mud.shade(0.95f))
    }

    fun PropBuilder.chichenItza(x: Float, y: Float, z: Float) {
        val stone = Paint(0.72f, 0.70f, 0.64f)
        cast(x, z, 0.15f, 0.32f)
        for (level in 0..8) {
            val width = 0.40f - level * 0.030f
            frustum(x, y - 0.03f + level * 0.030f, z, width, width, width - 0.014f, width - 0.014f, 0.030f, 0f, stone.shade(if (level % 2 == 0) 0.90f else 1.0f), stone.shade(1.05f))
        }
        // A stair on every side
        val pale = stone.shade(1.12f)
        ramp(x, y - 0.02f, z + 0.205f, 0.085f, 0.265f, 0.135f, pale)
        for (side in intArrayOf(-1, 1)) for (step in 0..8) box(x + side * (0.205f - step * 0.0148f), y - 0.03f + step * 0.030f, z, 0.03f, 0.026f, 0.085f, 0f, pale)
        box(x, y + 0.24f, z, 0.115f, 0.075f, 0.105f, 0f, stone.shade(1.05f), stone)
        box(x, y + 0.245f, z + 0.054f, 0.045f, 0.050f, 0.004f, 0f, DARK)
        box(x, y + 0.315f, z, 0.125f, 0.018f, 0.115f, 0f, stone.shade(1.1f))
    }

    fun PropBuilder.machuPicchu(x: Float, y: Float, z: Float, random: Random) {
        val granite = Paint(0.64f, 0.62f, 0.57f)
        val grass = Paint(0.36f, 0.50f, 0.20f)
        cast(x, z - 0.12f, 0.12f, 0.42f)
        // Huayna Picchu behind, terraces in front
        turned(x + 0.05f, y - 0.05f, z - 0.13f, 8, Paint(0.30f, 0.42f, 0.22f), 0.15f, 0f, 0.12f, 0.14f, 0.075f, 0.30f, 0.045f, 0.41f, 0f, 0.48f)
        turned(x - 0.13f, y - 0.05f, z - 0.13f, 7, Paint(0.33f, 0.43f, 0.24f), 0.10f, 0f, 0.07f, 0.12f, 0.03f, 0.22f, 0f, 0.26f)
        for (level in 0..4) box(x, y - 0.03f, z + 0.16f - level * 0.045f, 0.42f - level * 0.03f, 0.045f + level * 0.026f, 0.05f, 0f, granite.shade(0.9f), grass.shade(1f + level * 0.04f))
        box(x, y - 0.03f, z - 0.055f, 0.32f, 0.155f, 0.06f, 0f, granite.shade(0.9f), grass)
        for (i in 0..4) {
            val size = 0.045f + random.nextFloat() * 0.012f
            val atX = x - 0.12f + i * 0.06f
            box(atX, y + 0.12f, z - 0.045f, size, 0.035f, 0.045f, 0f, granite)
            gable(atX, y + 0.155f, z - 0.045f, 0.05f, 0.035f, size, QUARTER, if (i % 2 == 0) CityBuilder.THATCH else granite.shade(0.8f), granite)
        }
    }

    fun PropBuilder.angkorWat(x: Float, y: Float, z: Float) {
        val stone = Paint(0.54f, 0.50f, 0.43f)
        cast(x, z, 0.14f, 0.36f)
        box(x, y - 0.03f, z, 0.44f, 0.045f, 0.40f, 0f, Paint(0.24f, 0.42f, 0.44f)) // moat
        box(x, y - 0.02f, z, 0.38f, 0.06f, 0.34f, 0f, stone.shade(0.85f), stone)
        box(x, y - 0.02f, z + 0.185f, 0.05f, 0.050f, 0.05f, 0f, stone.shade(1.1f))
        for (side in intArrayOf(-1, 1)) {
            box(x + side * 0.155f, y + 0.04f, z, 0.03f, 0.045f, 0.30f, 0f, stone, stone.shade(0.8f))
            box(x, y + 0.04f, z + side * 0.135f, 0.32f, 0.045f, 0.03f, 0f, stone, stone.shade(0.8f))
        }
        box(x, y + 0.04f, z, 0.21f, 0.09f, 0.19f, 0f, stone.shade(0.92f), stone.shade(1.05f))
        fun lotus(atX: Float, atZ: Float, radius: Float, height: Float) = turned(
            atX, y + 0.13f, atZ, 8, stone.shade(1.08f), radius, 0f, radius * 1.02f, height * 0.30f, radius * 0.86f, height * 0.50f, radius * 0.56f, height * 0.74f, radius * 0.22f, height * 0.92f, 0f, height
        )
        lotus(x, z, 0.045f, 0.25f)
        for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1)) lotus(x + sideX * 0.085f, z + sideZ * 0.075f, 0.030f, 0.15f)
    }

    fun PropBuilder.alhambra(x: Float, y: Float, z: Float, random: Random) {
        val wall = Paint(0.80f, 0.50f, 0.34f)
        cast(x, z, 0.16f, 0.24f)
        fun tower(atX: Float, atZ: Float, width: Float, height: Float) {
            box(atX, y - 0.03f, atZ, width, height, width, 0f, wall, wall.shade(1.1f))
            for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1)) box(atX + sideX * width * 0.36f, y - 0.03f + height, atZ + sideZ * width * 0.36f, width * 0.22f, 0.018f, width * 0.22f, 0f, wall)
            for (side in intArrayOf(-1, 1)) box(atX + side * width * 0.18f, y + height * 0.55f, atZ + width / 2, width * 0.14f, 0.032f, 0.004f, 0f, DARK)
        }
        box(x, y - 0.03f, z - 0.02f, 0.36f, 0.15f, 0.24f, 0f, wall.shade(0.95f), Paint(0.72f, 0.60f, 0.46f))
        tower(x - 0.15f, z + 0.06f, 0.10f, 0.30f)
        tower(x + 0.04f, z + 0.08f, 0.09f, 0.24f)
        tower(x + 0.16f, z - 0.08f, 0.085f, 0.27f)
        for (i in 0..1) {
            box(x - 0.02f + i * 0.09f, y + 0.12f, z - 0.06f, 0.10f, 0.05f, 0.09f, 0f, wall.shade(1.08f))
            gable(x - 0.02f + i * 0.09f, y + 0.17f, z - 0.06f, 0.11f, 0.035f, 0.11f, i * QUARTER, CityBuilder.TERRACOTTA, wall)
        }
        for (i in 0..4) conifer(x - 0.19f + i * 0.095f, y - 0.01f, z + 0.17f, 0.12f + random.nextFloat() * 0.04f, Flora.PINE, i * 1f)
    }

    fun PropBuilder.notreDame(x: Float, y: Float, z: Float) {
        val stone = Paint(0.80f, 0.75f, 0.64f)
        cast(x, z, 0.12f, 0.36f)
        // Nave behind, seen over the towers' shoulders
        box(x, y - 0.03f, z - 0.05f, 0.13f, 0.23f, 0.28f, 0f, stone.shade(0.92f))
        gable(x, y + 0.20f, z - 0.05f, 0.28f, 0.085f, 0.14f, QUARTER, LEAD.shade(0.8f), stone)
        box(x, y - 0.03f, z - 0.05f, 0.21f, 0.13f, 0.26f, 0f, stone.shade(0.88f), LEAD.shade(0.85f))
        for (side in intArrayOf(-1, 1)) {
            for (i in 0..4) tube(x + side * 0.115f, y + 0.09f, z - 0.15f + i * 0.048f, 0.007f, x + side * 0.066f, y + 0.17f, z - 0.15f + i * 0.048f, 0.006f, 3, stone)
            box(x + side * 0.068f, y - 0.03f, z + 0.12f, 0.078f, 0.37f, 0.078f, 0f, stone, stone.shade(0.9f))
            for (pane in intArrayOf(-1, 1)) box(x + side * 0.068f + pane * 0.014f, y + 0.225f, z + 0.160f, 0.014f, 0.085f, 0.004f, 0f, DARK)
            box(x + side * 0.068f, y, z + 0.160f, 0.032f, 0.055f, 0.004f, 0f, DARK)
        }
        box(x, y - 0.03f, z + 0.12f, 0.06f, 0.25f, 0.070f, 0f, stone.shade(0.97f))
        box(x, y, z + 0.156f, 0.036f, 0.065f, 0.004f, 0f, DARK)
        box(x, y + 0.20f, z + 0.12f, 0.22f, 0.012f, 0.085f, 0f, stone.shade(1.08f))
        // Rose window
        for (i in 0 until 6) box(x, y + 0.118f, z + 0.156f, 0.040f - i * 0.004f, 0.010f + i * 0.008f, 0.003f + i * 0.0004f, 0f, Paint(0.24f, 0.30f, 0.50f))
        cone(x, y + 0.27f, z - 0.07f, 0.014f, 0f, 0.20f, 6, LEAD.shade(0.8f), 0.1f)
    }

    fun PropBuilder.sistineChapel(x: Float, y: Float, z: Float) {
        val brick = Paint(0.74f, 0.58f, 0.44f)
        cast(x, z, 0.13f, 0.28f)
        box(x, y - 0.03f, z, 0.20f, 0.24f, 0.36f, 0f, brick, brick.shade(1.1f))
        for (side in intArrayOf(-1, 1)) for (i in 0..5) {
            box(x + side * 0.101f, y + 0.11f, z - 0.145f + i * 0.058f, 0.004f, 0.060f, 0.022f, 0f, DARK)
            box(x + side * 0.106f, y - 0.03f, z - 0.175f + i * 0.070f, 0.018f, 0.20f, 0.014f, 0f, brick.shade(0.9f))
        }
        for (i in 0..8) for (side in intArrayOf(-1, 1)) box(x + side * 0.095f, y + 0.21f, z - 0.17f + i * 0.0425f, 0.012f, 0.020f, 0.020f, 0f, brick.shade(1.06f))
        gable(x, y + 0.215f, z, 0.37f, 0.075f, 0.18f, QUARTER, CityBuilder.TERRACOTTA.shade(0.95f), brick)
        box(x, y, z + 0.181f, 0.045f, 0.075f, 0.004f, 0f, DARK)
        for (side in intArrayOf(-1, 1)) box(x + side * 0.055f, y + 0.12f, z + 0.181f, 0.022f, 0.055f, 0.004f, 0f, DARK)
        // The dome of St Peter's looks over its shoulder
        cone(x + 0.16f, y - 0.03f, z - 0.12f, 0.055f, 0.055f, 0.26f, 12, CityBuilder.MARBLE.shade(0.95f), 0f)
        dome(x + 0.16f, y + 0.23f, z - 0.12f, 0.058f, 0.075f, 12, LEAD.shade(1.15f))
        cone(x + 0.16f, y + 0.30f, z - 0.12f, 0.012f, 0.004f, 0.045f, 6, CityBuilder.MARBLE, 0f)
    }

    /** Hip-and-gable roof with its eaves turned up at the corners */
    private fun PropBuilder.easternRoof(x: Float, y: Float, z: Float, width: Float, depth: Float, height: Float, paint: Paint) {
        frustum(x, y, z, width, depth, width * 0.66f, depth * 0.50f, height * 0.42f, 0f, paint)
        gable(x, y + height * 0.40f, z, width * 0.66f, height * 0.60f, depth * 0.52f, 0f, paint.shade(1.06f), paint.shade(0.7f))
        for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1)) cone(x + sideX * width * 0.48f, y, z + sideZ * depth * 0.48f, 0.009f, 0f, 0.022f, 3, paint, 0.5f)
    }

    fun PropBuilder.forbiddenPalace(x: Float, y: Float, z: Float) {
        cast(x, z, 0.17f, 0.27f)
        val marble = CityBuilder.MARBLE
        for (step in 0..2) box(x, y - 0.03f + step * 0.022f, z, 0.44f - step * 0.035f, 0.045f, 0.34f - step * 0.035f, 0f, marble.shade(0.9f), marble)
        ramp(x, y - 0.01f, z + 0.18f, 0.07f, 0.065f, 0.045f, marble.shade(1.06f))
        box(x, y + 0.055f, z - 0.02f, 0.30f, 0.085f, 0.17f, 0f, VERMILION.shade(0.8f))
        colonnade(x, y + 0.055f, z + 0.080f, 0.31f, 9, 0.085f, VERMILION.shade(1.2f), radius = 0.009f)
        box(x, y + 0.135f, z - 0.01f, 0.33f, 0.014f, 0.21f, 0f, Paint(0.16f, 0.36f, 0.42f))
        frustum(x, y + 0.147f, z - 0.01f, 0.39f, 0.27f, 0.29f, 0.16f, 0.040f, 0f, YELLOW_TILE)
        box(x, y + 0.187f, z - 0.01f, 0.27f, 0.026f, 0.14f, 0f, VERMILION)
        easternRoof(x, y + 0.210f, z - 0.01f, 0.36f, 0.23f, 0.095f, YELLOW_TILE.shade(1.05f))
    }

    fun PropBuilder.leaningTower(x: Float, y: Float, z: Float) {
        val marble = CityBuilder.MARBLE
        cast(x + 0.02f, z, 0.055f, 0.50f)
        cone(x, y - 0.03f, z, 0.115f, 0.115f, 0.045f, 14, marble.shade(0.85f), 0f)
        // Each storey a little further over
        fun lean(height: Float) = height * 0.105f
        var at = 0.015f
        for (storey in 0..7) {
            val isBase = storey == 0
            val isBelfry = storey == 7
            val radius = if (isBelfry) 0.046f else 0.056f
            val height = if (isBase) 0.085f else 0.055f
            val centreX = x + lean(at)
            cone(centreX, y + at, z, radius, radius, height, 10, marble.shade(if (isBase) 0.97f else 0.74f), 0f, isCapped = false)
            if (!isBase) for (i in 0 until 10) {
                val angle = i * PI.toFloat() / 5
                cone(centreX + cos(angle) * (radius + 0.010f), y + at, z + sin(angle) * (radius + 0.010f), 0.0065f, 0.0055f, height, 4, marble, 0f, isCapped = false)
            }
            cone(centreX + lean(height), y + at + height - 0.006f, z, radius + 0.018f, radius + 0.018f, 0.009f, 12, marble.shade(1.06f), 0f)
            at += height
        }
    }

    fun PropBuilder.himejiCastle(x: Float, y: Float, z: Float, random: Random) {
        val plaster = Paint(0.94f, 0.94f, 0.92f)
        val tile = Paint(0.50f, 0.54f, 0.58f)
        cast(x, z, 0.12f, 0.46f)
        frustum(x, y - 0.03f, z, 0.36f, 0.32f, 0.28f, 0.24f, 0.13f, 0f, GREY_STONE.shade(0.92f), GREY_STONE)
        var at = y + 0.10f
        for (storey in 0..4) {
            val width = 0.22f - storey * 0.030f
            val depth = width * 0.86f
            box(x, at, z, width, 0.042f, depth, 0f, plaster)
            for (i in 0..2) box(x + (i - 1) * width * 0.28f, at + 0.014f, z + depth / 2, width * 0.12f, 0.016f, 0.004f, 0f, DARK)
            if (storey == 4) easternRoof(x, at + 0.040f, z, width + 0.065f, depth + 0.065f, 0.075f, tile)
            else {
                frustum(x, at + 0.040f, z, width + 0.070f, depth + 0.070f, width - 0.02f, depth - 0.02f, 0.030f, 0f, tile)
                // Gables in the eaves of every other storey
                if (storey % 2 == 1) gable(x, at + 0.045f, z + depth * 0.32f, 0.10f, 0.040f, 0.075f, QUARTER, tile.shade(1.05f), plaster)
            }
            at += 0.062f
        }
        box(x - 0.15f, y + 0.08f, z + 0.09f, 0.08f, 0.06f, 0.07f, 0f, plaster)
        easternRoof(x - 0.15f, y + 0.14f, z + 0.09f, 0.11f, 0.10f, 0.045f, tile)
        for (side in intArrayOf(-1, 1)) broadleaf(x + side * 0.19f, y - 0.01f, z + 0.17f, 0.15f, Paint(0.90f, 0.66f, 0.72f, 0.5f, isLeafy = true), side * 1f, random)
    }

    fun PropBuilder.tajMahal(x: Float, y: Float, z: Float) {
        val marble = Paint(0.95f, 0.93f, 0.90f)
        cast(x, z, 0.12f, 0.36f)
        box(x, y - 0.03f, z - 0.03f, 0.42f, 0.065f, 0.36f, 0f, marble.shade(0.86f), marble.shade(0.95f))
        box(x, y - 0.03f, z + 0.185f, 0.06f, 0.034f, 0.08f, 0f, marble, Paint(0.36f, 0.62f, 0.70f)) // the long pool
        // Main building with cut corners
        box(x, y + 0.035f, z - 0.03f, 0.21f, 0.13f, 0.15f, 0f, marble)
        box(x, y + 0.035f, z - 0.03f, 0.15f, 0.13f, 0.21f, 0f, marble)
        box(x, y + 0.035f, z + 0.075f, 0.075f, 0.155f, 0.012f, 0f, marble.shade(1.04f))
        box(x, y + 0.040f, z + 0.082f, 0.045f, 0.105f, 0.004f, 0f, Paint(0.42f, 0.44f, 0.50f))
        for (side in intArrayOf(-1, 1)) for (level in 0..1) box(x + side * 0.056f, y + 0.045f + level * 0.058f, z + 0.0755f, 0.022f, 0.038f, 0.004f, 0f, Paint(0.46f, 0.48f, 0.54f))
        cone(x, y + 0.165f, z - 0.03f, 0.060f, 0.060f, 0.04f, 12, marble, 0f)
        turned(x, y + 0.205f, z - 0.03f, 12, marble.shade(1.03f), 0.060f, 0f, 0.072f, 0.032f, 0.068f, 0.064f, 0.044f, 0.100f, 0.014f, 0.124f, 0f, 0.14f)
        cone(x, y + 0.335f, z - 0.03f, 0.005f, 0f, 0.05f, 4, CityBuilder.GOLD, 0f)
        for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1)) {
            onion(x + sideX * 0.068f, y + 0.165f, z - 0.03f + sideZ * 0.062f, 0.024f, 0.065f, marble)
            val atX = x + sideX * 0.185f
            val atZ = z - 0.03f + sideZ * 0.155f
            cast(atX, atZ, 0.015f, 0.30f)
            cone(atX, y + 0.03f, atZ, 0.016f, 0.012f, 0.23f, 6, marble, 0f, isCapped = false)
            for (ring in 1..3) cone(atX, y + 0.02f + ring * 0.078f, atZ, 0.020f, 0.020f, 0.008f, 6, marble.shade(1.05f), 0f)
            onion(atX, y + 0.265f, atZ, 0.016f, 0.045f, marble)
        }
    }

    fun PropBuilder.porcelainTower(x: Float, y: Float, z: Float) {
        val porcelain = Paint(0.92f, 0.94f, 0.92f)
        val glaze = Paint(0.22f, 0.52f, 0.36f)
        cast(x, z, 0.07f, 0.56f)
        cone(x, y - 0.03f, z, 0.15f, 0.14f, 0.05f, 8, CityBuilder.MARBLE.shade(0.88f), 0f)
        var at = y + 0.02f
        for (storey in 0..8) {
            val radius = 0.066f - storey * 0.0042f
            cone(x, at, z, radius, radius, 0.046f, 8, if (storey % 2 == 0) porcelain else porcelain.shade(0.93f), 0f, isCapped = false)
            for (i in 0..3) box(x + cos(i * QUARTER + 0.785f) * radius * 0.93f, at + 0.008f, z + sin(i * QUARTER + 0.785f) * radius * 0.93f, 0.014f, 0.022f, 0.008f, QUARTER / 2 - i * QUARTER, DARK)
            cone(x, at + 0.040f, z, radius + 0.015f, radius * 0.95f, 0.012f, 8, glaze, 0.8f, isCapped = false)
            at += 0.050f
        }
        cone(x, at, z, 0.028f, 0.008f, 0.03f, 8, glaze, 0.6f)
        cone(x, at + 0.03f, z, 0.008f, 0f, 0.085f, 5, CityBuilder.GOLD, 0f)
        for (i in 0..1) blob(x, at + 0.035f + i * 0.022f, z, 0.013f - i * 0.003f, 0.016f, 6, CityBuilder.GOLD)
    }

    fun PropBuilder.kremlin(x: Float, y: Float, z: Float) {
        val brick = Paint(0.66f, 0.24f, 0.17f)
        val white = Paint(0.92f, 0.90f, 0.86f)
        cast(x, z, 0.12f, 0.40f)
        box(x, y - 0.03f, z - 0.03f, 0.26f, 0.09f, 0.22f, 0f, white.shade(0.92f), brick)
        // St Basil's: a tent roof among onion domes, no two alike
        cone(x, y + 0.06f, z - 0.03f, 0.048f, 0.042f, 0.12f, 8, brick, 0f)
        cone(x, y + 0.18f, z - 0.03f, 0.050f, 0.008f, 0.13f, 8, brick.shade(1.2f), 0.2f)
        onion(x, y + 0.30f, z - 0.03f, 0.018f, 0.055f, CityBuilder.GOLD)
        val colors = listOf(Paint(0.24f, 0.46f, 0.66f), Paint(0.28f, 0.54f, 0.34f), Paint(0.80f, 0.62f, 0.22f), Paint(0.70f, 0.26f, 0.22f), Paint(0.30f, 0.52f, 0.62f), Paint(0.52f, 0.60f, 0.26f))
        for (i in 0..5) {
            val angle = i * PI.toFloat() / 3 + 0.5f
            val height = if (i % 2 == 0) 0.12f else 0.085f
            val atX = x + cos(angle) * 0.092f
            val atZ = z - 0.03f + sin(angle) * 0.080f
            cone(atX, y + 0.05f, atZ, 0.026f, 0.023f, height, 7, if (i % 2 == 0) brick else white, 0f)
            onion(atX, y + 0.05f + height, atZ, 0.032f, 0.080f, colors[i])
        }
        // A length of the red wall with the Saviour's tower
        box(x, y - 0.03f, z + 0.155f, 0.42f, 0.085f, 0.025f, 0f, brick.shade(0.9f), brick)
        for (i in 0..10) box(x + (i - 5) * 0.039f, y + 0.055f, z + 0.155f, 0.018f, 0.016f, 0.014f, 0f, brick)
        cast(x + 0.17f, z + 0.15f, 0.03f, 0.34f)
        box(x + 0.17f, y - 0.03f, z + 0.15f, 0.062f, 0.19f, 0.062f, 0f, brick)
        box(x + 0.17f, y + 0.105f, z + 0.182f, 0.030f, 0.030f, 0.004f, 0f, Paint(0.14f, 0.15f, 0.20f))
        box(x + 0.17f, y + 0.16f, z + 0.15f, 0.042f, 0.05f, 0.042f, 0f, brick.shade(1.1f))
        frustum(x + 0.17f, y + 0.21f, z + 0.15f, 0.045f, 0.045f, 0.004f, 0.004f, 0.10f, 0f, Paint(0.20f, 0.36f, 0.30f))
        blob(x + 0.17f, y + 0.305f, z + 0.15f, 0.009f, 0.018f, 5, Paint(0.86f, 0.18f, 0.14f))
    }
}
