package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.WondersOld.colonnade
import com.unciv.ui.screens.worldscreen.worldmap.map3d.WondersOld.turned
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

/** World wonders from the Industrial era on. See [Wonders]. */
internal object WondersNew {
    private val LIMESTONE = Paint(0.84f, 0.78f, 0.66f)
    private val SLATE = Paint(0.36f, 0.40f, 0.46f)
    private val GLASS = Paint(0.52f, 0.68f, 0.76f)
    private val COPPER = Paint(0.46f, 0.68f, 0.58f)
    private val CONCRETE = Paint(0.76f, 0.75f, 0.72f)
    private val DARK = Paint(0.16f, 0.16f, 0.19f)
    private val LAWN = Paint(0.34f, 0.48f, 0.20f)
    private const val QUARTER = PI.toFloat() / 2

    fun PropBuilder.louvre(x: Float, y: Float, z: Float) {
        cast(x, z - 0.14f, 0.16f, 0.20f)
        box(x, y - 0.03f, z, 0.44f, 0.035f, 0.40f, 0f, LIMESTONE.shade(0.82f), LIMESTONE.shade(0.92f))
        fun wing(atX: Float, atZ: Float, width: Float, depth: Float) {
            box(atX, y, atZ, width, 0.10f, depth, 0f, LIMESTONE)
            frustum(atX, y + 0.10f, atZ, width + 0.01f, depth + 0.01f, width - 0.035f, depth - 0.035f, 0.04f, 0f, SLATE)
        }
        wing(x, z - 0.15f, 0.42f, 0.08f)
        for (side in intArrayOf(-1, 1)) {
            wing(x + side * 0.175f, z + 0.01f, 0.07f, 0.26f)
            wing(x + side * 0.175f, z + 0.14f, 0.09f, 0.07f)
        }
        for (i in 0..6) box(x + (i - 3) * 0.040f, y + 0.025f, z - 0.1095f, 0.016f, 0.05f, 0.004f, 0f, DARK)
        box(x, y, z - 0.15f, 0.10f, 0.14f, 0.10f, 0f, LIMESTONE.shade(1.05f))
        dome(x, y + 0.14f, z - 0.15f, 0.055f, 0.05f, 8, SLATE)
        // The glass pyramid in the court
        frustum(x, y + 0.004f, z + 0.04f, 0.13f, 0.13f, 0.002f, 0.002f, 0.085f, 0f, GLASS)
        for (side in intArrayOf(-1, 1)) frustum(x + side * 0.09f, y + 0.004f, z + 0.05f, 0.035f, 0.035f, 0.002f, 0.002f, 0.024f, 0f, GLASS)
    }

    fun PropBuilder.bigBen(x: Float, y: Float, z: Float) {
        val stone = Paint(0.78f, 0.66f, 0.46f)
        cast(x + 0.13f, z + 0.05f, 0.04f, 0.56f)
        cast(x - 0.05f, z - 0.03f, 0.13f, 0.18f)
        // Parliament along the river
        box(x - 0.05f, y - 0.03f, z - 0.03f, 0.32f, 0.17f, 0.15f, 0f, stone, SLATE)
        gable(x - 0.05f, y + 0.14f, z - 0.03f, 0.31f, 0.045f, 0.13f, 0f, SLATE, stone)
        for (i in 0..8) {
            box(x - 0.19f + i * 0.036f, y - 0.03f, z + 0.048f, 0.010f, 0.19f, 0.012f, 0f, stone.shade(1.08f))
            cone(x - 0.19f + i * 0.036f, y + 0.16f, z + 0.048f, 0.006f, 0f, 0.028f, 4, stone, 0f)
            if (i < 8) box(x - 0.172f + i * 0.036f, y + 0.02f, z + 0.0455f, 0.014f, 0.085f, 0.003f, 0f, DARK)
        }
        box(x - 0.18f, y - 0.03f, z - 0.06f, 0.08f, 0.33f, 0.08f, 0f, stone.shade(0.96f), SLATE)
        for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1)) cone(x - 0.18f + sideX * 0.036f, y + 0.29f, z - 0.06f + sideZ * 0.036f, 0.009f, 0f, 0.05f, 4, stone, 0f)
        // The clock tower
        val atX = x + 0.14f
        val atZ = z + 0.06f
        box(atX, y - 0.03f, atZ, 0.062f, 0.36f, 0.062f, 0f, stone.shade(1.03f))
        for (i in -1..1) box(atX + i * 0.016f, y + 0.01f, atZ + 0.0315f, 0.005f, 0.29f, 0.003f, 0f, stone.shade(0.72f))
        box(atX, y + 0.33f, atZ, 0.074f, 0.075f, 0.074f, 0f, stone.shade(1.08f))
        for (face in 0..3) {
            val angle = face * QUARTER
            cylinderFace(atX + sin(angle) * 0.0385f, y + 0.3675f, atZ + cos(angle) * 0.0385f, 0.027f, angle)
        }
        frustum(atX, y + 0.405f, atZ, 0.074f, 0.074f, 0.044f, 0.044f, 0.045f, 0f, SLATE)
        box(atX, y + 0.45f, atZ, 0.040f, 0.022f, 0.040f, 0f, CityBuilder.GOLD)
        frustum(atX, y + 0.472f, atZ, 0.046f, 0.046f, 0.002f, 0.002f, 0.085f, 0f, SLATE)
        cone(atX, y + 0.55f, atZ, 0.004f, 0f, 0.03f, 4, CityBuilder.GOLD, 0f)
    }

    /** Clock face, upright, looking in the direction [angle] */
    private fun PropBuilder.cylinderFace(x: Float, y: Float, z: Float, radius: Float, angle: Float) {
        val c = cos(angle)
        val s = sin(angle)
        reserve(11)
        val white = Paint(0.97f, 0.95f, 0.86f)
        val centre = vertex(x, y, z, s, 0f, c, white)
        for (i in 0 until 10) {
            val at = i * PI.toFloat() / 5
            vertex(x + cos(at) * radius * c, y + sin(at) * radius, z - cos(at) * radius * s, s, 0f, c, if (i % 5 == 0) white.shade(0.6f) else white)
        }
        for (i in 0 until 10) triangle(centre, centre + 1 + i, centre + 1 + (i + 1) % 10)
    }

    fun PropBuilder.brandenburgGate(x: Float, y: Float, z: Float) {
        val stone = Paint(0.82f, 0.74f, 0.60f)
        cast(x, z, 0.15f, 0.26f)
        box(x, y - 0.03f, z, 0.44f, 0.035f, 0.26f, 0f, CONCRETE.shade(0.85f), CONCRETE)
        for (i in 0..5) {
            val atX = x + (i - 2.5f) * 0.060f
            box(atX, y, z, 0.012f, 0.17f, 0.085f, 0f, stone.shade(0.86f))
            for (side in intArrayOf(-1, 1)) cone(atX, y, z + side * 0.052f, 0.014f, 0.012f, 0.17f, 7, stone, 0f, isCapped = false)
        }
        box(x, y + 0.17f, z, 0.345f, 0.035f, 0.135f, 0f, stone.shade(1.02f))
        box(x, y + 0.205f, z, 0.27f, 0.035f, 0.11f, 0f, stone.shade(1.06f), stone)
        for (side in intArrayOf(-1, 1)) {
            box(x + side * 0.200f, y, z, 0.045f, 0.095f, 0.12f, 0f, stone.shade(0.95f))
            gable(x + side * 0.200f, y + 0.095f, z, 0.13f, 0.028f, 0.052f, QUARTER, stone.shade(1.05f), stone)
        }
        // The quadriga
        box(x, y + 0.24f, z, 0.09f, 0.015f, 0.05f, 0f, stone)
        for (i in 0..3) {
            blob(x + (i - 1.5f) * 0.022f, y + 0.262f, z + 0.018f, 0.009f, 0.020f, 5, COPPER, 0f)
            cone(x + (i - 1.5f) * 0.022f, y + 0.275f, z + 0.024f, 0.006f, 0.004f, 0.022f, 4, COPPER, 0f)
        }
        cone(x, y + 0.255f, z - 0.010f, 0.015f, 0.008f, 0.05f, 5, COPPER, 0f)
        blob(x, y + 0.300f, z - 0.010f, 0.007f, 0.015f, 5, COPPER)
        cone(x + 0.012f, y + 0.27f, z - 0.010f, 0.003f, 0.003f, 0.065f, 3, COPPER, 0f)
    }

    fun PropBuilder.eiffelTower(x: Float, y: Float, z: Float) {
        val iron = Paint(0.48f, 0.38f, 0.29f)
        for (i in 0..2) cast(x, z, 0.10f - i * 0.035f, 0.16f + i * 0.22f)
        box(x, y - 0.03f, z, 0.36f, 0.034f, 0.36f, 0f, LAWN, LAWN.shade(1.1f))
        // Half width of the tower by height
        val heights = floatArrayOf(0f, 0.09f, 0.155f, 0.25f, 0.36f, 0.50f, 0.64f)
        val widths = floatArrayOf(0.125f, 0.090f, 0.068f, 0.044f, 0.026f, 0.013f, 0.006f)
        for (i in 0 until heights.size - 1) {
            val y0 = y + heights[i]
            val y1 = y + heights[i + 1]
            val w0 = widths[i]
            val w1 = widths[i + 1]
            val thick = 0.018f - i * 0.0022f
            for (sideX in intArrayOf(-1, 1)) for (sideZ in intArrayOf(-1, 1))
                tube(x + sideX * w0, y0, z + sideZ * w0, thick, x + sideX * w1, y1, z + sideZ * w1, thick - 0.002f, 4, iron.shade(1f + i * 0.04f))
            // Lattice
            if (i > 0) for (side in intArrayOf(-1, 1)) for (slant in intArrayOf(-1, 1)) {
                tube(x - slant * w0, y0, z + side * w0, 0.0035f, x + slant * w1, y1, z + side * w1, 0.0035f, 3, iron.shade(0.9f))
                tube(x + side * w0, y0, z - slant * w0, 0.0035f, x + side * w1, y1, z + slant * w1, 0.0035f, 3, iron.shade(0.9f))
            }
        }
        // Arches between the feet
        for (face in 0..3) for (part in 0..5) {
            val from = part * PI.toFloat() / 6
            val to = (part + 1) * PI.toFloat() / 6
            fun px(angle: Float) = cos(angle) * 0.098f
            fun py(angle: Float) = y + 0.012f + sin(angle) * 0.085f
            val out = 0.098f
            if (face < 2) tube(x + px(from), py(from), z + (face * 2 - 1) * out, 0.005f, x + px(to), py(to), z + (face * 2 - 1) * out, 0.005f, 3, iron)
            else tube(x + (face * 2 - 5) * out, py(from), z + px(from), 0.005f, x + (face * 2 - 5) * out, py(to), z + px(to), 0.005f, 3, iron)
        }
        box(x, y + 0.098f, z, 0.205f, 0.016f, 0.205f, 0f, iron.shade(1.15f))
        box(x, y + 0.235f, z, 0.115f, 0.014f, 0.115f, 0f, iron.shade(1.15f))
        box(x, y + 0.60f, z, 0.030f, 0.020f, 0.030f, 0f, iron.shade(1.2f))
        cone(x, y + 0.62f, z, 0.007f, 0f, 0.075f, 4, iron, 0f)
    }

    fun PropBuilder.statueOfLiberty(x: Float, y: Float, z: Float) {
        cast(x, z, 0.05f, 0.56f)
        // Star-shaped fort, pedestal
        for (turn in 0..2) box(x, y - 0.03f, z, 0.25f, 0.065f, 0.25f, turn * PI.toFloat() / 6, CONCRETE.shade(0.86f), LAWN)
        frustum(x, y + 0.035f, z, 0.14f, 0.14f, 0.085f, 0.085f, 0.15f, 0f, LIMESTONE)
        box(x, y + 0.185f, z, 0.10f, 0.016f, 0.10f, 0f, LIMESTONE.shade(1.08f))
        // Robe, with folds
        lathe(x, y + 0.20f, z, floatArrayOf(0.042f, 0f, 0.034f, 0.08f, 0.031f, 0.15f, 0.036f, 0.185f, 0.012f, 0.205f), 10, 0f, { _, side -> COPPER.shade(if (side % 2 == 0) 0.86f else 1.05f) }) { _, side -> if (side % 2 == 0) 0.90f else 1.05f }
        blob(x, y + 0.40f, z + 0.003f, 0.015f, 0.036f, 7, COPPER.shade(1.08f))
        for (ray in 0..6) {
            val angle = PI.toFloat() * ray / 6
            tube(x + cos(angle) * 0.012f, y + 0.424f + sin(angle) * 0.006f, z, 0.003f, x + cos(angle) * 0.034f, y + 0.426f + sin(angle) * 0.026f, z, 0.001f, 3, COPPER.shade(1.15f))
        }
        // Torch raised in the right hand, tablet in the left
        tube(x - 0.030f, y + 0.375f, z, 0.012f, x - 0.046f, y + 0.47f, z, 0.008f, 5, COPPER)
        cone(x - 0.047f, y + 0.47f, z, 0.007f, 0.014f, 0.020f, 6, COPPER.shade(0.9f), 0f)
        cone(x - 0.047f, y + 0.49f, z, 0.012f, 0f, 0.034f, 6, CityBuilder.GOLD.shade(1.15f), 0.8f)
        tube(x + 0.032f, y + 0.375f, z, 0.011f, x + 0.040f, y + 0.32f, z + 0.022f, 0.009f, 5, COPPER)
        box(x + 0.034f, y + 0.315f, z + 0.030f, 0.030f, 0.044f, 0.010f, 0.4f, COPPER.shade(0.92f))
    }

    fun PropBuilder.neuschwanstein(x: Float, y: Float, z: Float, random: Random) {
        val wall = Paint(0.93f, 0.91f, 0.86f)
        val roof = Paint(0.32f, 0.40f, 0.52f)
        cast(x, z, 0.12f, 0.46f)
        for (i in 0..4) boulder(x + (i - 2) * 0.085f, y - 0.01f, z + (if (i % 2 == 0) 0.05f else -0.05f), 0.24f, CityBuilder.MARBLE.shade(0.62f + random.nextFloat() * 0.1f), random)
        box(x - 0.02f, y + 0.02f, z - 0.02f, 0.26f, 0.09f, 0.15f, 0f, wall.shade(0.9f))
        // Palas, gatehouse and towers
        box(x - 0.05f, y + 0.11f, z - 0.03f, 0.15f, 0.13f, 0.09f, 0f, wall)
        gable(x - 0.05f, y + 0.24f, z - 0.03f, 0.155f, 0.075f, 0.10f, 0f, roof, wall)
        for (row in 0..1) for (i in 0..4) box(x - 0.11f + i * 0.030f, y + 0.135f + row * 0.05f, z + 0.0155f, 0.011f, 0.026f, 0.003f, 0f, DARK)
        fun tower(atX: Float, atZ: Float, radius: Float, height: Float) {
            cast(atX, atZ, radius, height)
            cone(atX, y + 0.02f, atZ, radius, radius * 0.94f, height, 8, wall, 0f, isCapped = false)
            cone(atX, y + 0.02f + height, atZ, radius * 1.25f, radius * 1.25f, 0.014f, 8, wall.shade(1.05f), 0f)
            cone(atX, y + 0.034f + height, atZ, radius * 1.25f, 0f, radius * 3.6f, 8, roof, 0.3f)
        }
        tower(x + 0.045f, z - 0.075f, 0.024f, 0.36f)
        tower(x - 0.135f, z + 0.015f, 0.019f, 0.27f)
        tower(x + 0.105f, z + 0.045f, 0.018f, 0.17f)
        tower(x - 0.125f, z - 0.080f, 0.016f, 0.25f)
        box(x + 0.13f, y - 0.01f, z, 0.07f, 0.13f, 0.09f, 0f, Paint(0.72f, 0.42f, 0.32f))
        gable(x + 0.13f, y + 0.12f, z, 0.075f, 0.035f, 0.095f, 0f, roof, wall)
        for (i in 0..5) conifer(x - 0.20f + i * 0.08f, y - 0.01f, z + 0.13f + (i % 2) * 0.04f, 0.13f + random.nextFloat() * 0.05f, Flora.PINE, i * 1f)
    }

    fun PropBuilder.cristoRedentor(x: Float, y: Float, z: Float, random: Random) {
        val stone = Paint(0.88f, 0.87f, 0.82f)
        cast(x, z, 0.09f, 0.52f)
        // Corcovado
        turned(x, y - 0.05f, z, 9, Paint(0.22f, 0.36f, 0.17f, 0f, isLeafy = true), 0.21f, 0f, 0.17f, 0.10f, 0.11f, 0.20f, 0.075f, 0.26f, 0.05f, 0.27f, 0f, 0.27f)
        for (i in 0..2) boulder(x - 0.05f + i * 0.05f, y + 0.08f + (i % 2) * 0.04f, z + 0.09f, 0.10f, Paint(0.46f, 0.43f, 0.39f), random)
        box(x, y + 0.21f, z, 0.075f, 0.045f, 0.075f, 0f, stone.shade(0.75f))
        turned(x, y + 0.25f, z, 8, stone, 0.030f, 0f, 0.022f, 0.09f, 0.024f, 0.165f, 0.027f, 0.185f, 0.010f, 0.20f)
        blob(x, y + 0.445f, z + 0.004f, 0.012f, 0.032f, 7, stone.shade(1.05f))
        for (side in intArrayOf(-1, 1)) {
            frustum(x + side * 0.062f, y + 0.395f, z, 0.092f, 0.024f, 0.092f, 0.018f, 0.030f, 0f, stone)
            box(x + side * 0.114f, y + 0.403f, z, 0.018f, 0.014f, 0.012f, 0f, stone.shade(1.08f))
        }
    }

    fun PropBuilder.pentagon(x: Float, y: Float, z: Float) {
        cast(x, z, 0.17f, 0.08f)
        box(x, y - 0.03f, z, 0.44f, 0.034f, 0.40f, 0f, LAWN.shade(0.9f), LAWN)
        // Rings of offices, one inside the other
        for (ring in 0..2) {
            val outer = 0.20f - ring * 0.047f
            val inner = outer - 0.030f
            lathe(
                x, y, z, floatArrayOf(outer, 0f, outer, 0.062f, inner, 0.062f, inner, 0f), 5, -QUARTER,
                { row, _ -> if (row == 0) CONCRETE.shade(0.80f) else CONCRETE.shade(1.02f) }
            ) { _, _ -> 1f }
        }
        for (spoke in 0..4) {
            val angle = -QUARTER + (spoke + 0.5f) * 2 * PI.toFloat() / 5
            box(x + cos(angle) * 0.105f, y, z + sin(angle) * 0.105f, 0.11f, 0.058f, 0.020f, -angle, CONCRETE.shade(0.92f))
        }
        cone(x, y + 0.003f, z, 0.055f, 0.055f, 0.004f, 5, LAWN.shade(1.15f), 1f, -QUARTER)
    }

    fun PropBuilder.sydneyOperaHouse(x: Float, y: Float, z: Float) {
        val sail = Paint(0.95f, 0.94f, 0.90f)
        cast(x, z, 0.14f, 0.20f)
        box(x, y - 0.03f, z, 0.42f, 0.030f, 0.38f, 0f, Paint(0.20f, 0.42f, 0.54f)) // the harbour
        box(x, y - 0.03f, z, 0.36f, 0.075f, 0.30f, 0f, Paint(0.70f, 0.55f, 0.45f), Paint(0.78f, 0.64f, 0.54f))
        // Two halls side by side. In each, shells open towards the water, one behind the other, and a small one looks back.
        fun hall(atZ: Float, scale: Float) {
            shell(x - 0.060f * scale, y + 0.045f, atZ, 0.062f * scale, 0.215f * scale, 0.105f * scale, sail)
            shell(x + 0.015f * scale, y + 0.045f, atZ, 0.052f * scale, 0.160f * scale, 0.090f * scale, sail)
            shell(x + 0.080f * scale, y + 0.045f, atZ, 0.040f * scale, 0.110f * scale, 0.070f * scale, sail)
            shell(x - 0.095f * scale, y + 0.045f, atZ, 0.048f * scale, 0.105f * scale, -0.060f * scale, sail)
        }
        hall(z - 0.075f, 1f)
        hall(z + 0.070f, 0.85f)
    }

    /** Pointed vault, open to the right (or the left if [reach] is negative), its ridge leaning that way by [reach] */
    private fun PropBuilder.shell(x: Float, y: Float, z: Float, halfWidth: Float, height: Float, reach: Float, paint: Paint) {
        val steps = 5
        val ahead = if (reach > 0f) 1f else -1f
        for (side in intArrayOf(-1, 1)) {
            reserve((steps + 1) * 2)
            val first = nextVertex
            for (i in 0..steps) {
                val t = i / steps.toFloat()
                // Along the rib from the foot to the peak
                val up = sin(t * QUARTER)
                val out = cos(t * QUARTER)
                val nz = side * (0.9f - 0.5f * t)
                vertex(x + reach * up, y + height * up, z + side * halfWidth * out, -ahead * 0.25f, 0.35f + 0.4f * t, nz, paint)
                vertex(x - reach * 0.60f * (1 - 0.5f * up), y + height * 0.40f * up, z + side * halfWidth * 0.55f * out, -ahead * 0.55f, 0.45f + 0.3f * t, nz * 0.8f, paint.shade(0.88f))
            }
            for (i in 0 until steps) {
                val a = first + i * 2
                triangle(a, a + 1, a + 2)
                triangle(a + 1, a + 3, a + 2)
            }
        }
    }

    fun PropBuilder.cnTower(x: Float, y: Float, z: Float) {
        cast(x, z, 0.035f, 0.70f)
        cone(x, y - 0.03f, z, 0.17f, 0.17f, 0.035f, 14, CONCRETE.shade(0.85f), 0f)
        // Three fins that taper into the shaft
        for (fin in 0..2) {
            val angle = fin * 2 * PI.toFloat() / 3 + QUARTER
            for (part in 0..3) {
                val reach = 0.052f - part * 0.012f
                frustum(x + cos(angle) * reach * 0.5f, y + part * 0.10f, z + sin(angle) * reach * 0.5f, reach, 0.022f, reach * 0.78f, 0.018f, 0.10f, -angle, CONCRETE)
            }
        }
        cone(x, y, z, 0.020f, 0.013f, 0.44f, 6, CONCRETE.shade(1.05f), 0f)
        turned(x, y + 0.425f, z, 12, CONCRETE.shade(1.06f), 0.014f, 0f, 0.040f, 0.016f, 0.046f, 0.028f, 0.040f, 0.042f, 0.018f, 0.056f, 0.011f, 0.060f)
        cone(x, y + 0.446f, z, 0.0475f, 0.0475f, 0.008f, 12, DARK, 0f)
        cone(x, y + 0.48f, z, 0.011f, 0.009f, 0.10f, 6, CONCRETE, 0f)
        cone(x, y + 0.565f, z, 0.015f, 0.015f, 0.012f, 8, CONCRETE.shade(1.1f), 0f)
        cone(x, y + 0.58f, z, 0.007f, 0.001f, 0.15f, 5, Paint(0.90f, 0.90f, 0.90f), 0f)
        // Dome of the stadium next to it
        cone(x + 0.13f, y - 0.01f, z + 0.10f, 0.085f, 0.085f, 0.035f, 14, CONCRETE.shade(0.9f), 0f)
        dome(x + 0.13f, y + 0.025f, z + 0.10f, 0.085f, 0.045f, 14, Paint(0.92f, 0.92f, 0.92f))
    }

    fun PropBuilder.unitedNations(x: Float, y: Float, z: Float) {
        cast(x - 0.05f, z - 0.06f, 0.09f, 0.50f)
        box(x, y - 0.03f, z, 0.42f, 0.034f, 0.38f, 0f, LAWN, CONCRETE.shade(0.95f))
        // Secretariat: a slab of green glass between marble ends
        box(x - 0.05f, y, z - 0.08f, 0.20f, 0.50f, 0.050f, 0f, GLASS.towards(Paint(0.30f, 0.52f, 0.48f), 0.5f), CONCRETE)
        for (side in intArrayOf(-1, 1)) box(x - 0.05f + side * 0.103f, y, z - 0.08f, 0.008f, 0.507f, 0.054f, 0f, CityBuilder.MARBLE)
        for (floor in 1..13) box(x - 0.05f, y + floor * 0.036f, z - 0.0545f, 0.198f, 0.006f, 0.003f, 0f, CONCRETE)
        // General Assembly with its sweeping roof and small dome
        for (part in 0..5) {
            val t = (part - 2.5f) / 2.5f
            box(x + 0.055f + part * 0.026f - 0.02f, y, z + 0.05f, 0.027f, 0.062f + 0.030f * t * t, 0.15f, 0f, CityBuilder.MARBLE.shade(0.95f), CONCRETE.shade(1.1f))
        }
        dome(x + 0.10f, y + 0.060f, z + 0.03f, 0.026f, 0.022f, 10, SLATE)
        // Flags of the members
        val colors = listOf(Paint(0.80f, 0.20f, 0.18f), Paint(0.22f, 0.40f, 0.72f), Paint(0.92f, 0.78f, 0.24f), Paint(0.24f, 0.56f, 0.32f))
        for (i in 0..8) {
            val atX = x - 0.18f + i * 0.045f
            cone(atX, y, z + 0.165f, 0.003f, 0.002f, 0.085f, 3, CONCRETE.shade(1.15f), 0f)
            sheet(atX, y + 0.062f, atX, y + 0.083f, 0.027f, 0f, z + 0.165f, colors[i % 4])
        }
    }
}
