package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.utils.Disposable
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.sin

/**
 *  What units leave standing around them: stakes, baskets of earth or sandbags where they dig in, tents and a fire where they rest, arrows stuck in
 *  the ground and the rims of craters. All of it is one small mesh and one draw call. It is only made anew when something of it changes, see [begin].
 */
internal class FieldWorks(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    private val sample = TerrainField.Sample()
    private val builder = PropBuilder()
    private var reused: Mesh? = null
    private var isEmpty = true
    val mesh get() = if (isEmpty) null else reused
    private var shown = 0

    /** @param signature Of everything that is to be shown. @return whether it differs from what is there, and [finish] has to be called after adding all of it */
    fun begin(signature: Int): Boolean {
        if (signature == shown) return false
        shown = signature
        builder.clear()
        return true
    }

    fun finish() {
        isEmpty = builder.nextVertex == 0
        if (!isEmpty) reused = builder.refill(reused)
    }

    private fun ground(tile: Int, x: Float, z: Float): Float {
        val y = field.surfaceHeight(tile, grid.wrapNear(x, grid.x[tile]), z, sample)
        return if (sample.height < 0.015f || sample.river < 0.5f) Float.NaN else y
    }

    /**
     *  Dug in, facing [heading] degrees
     *  @param radius Of the group within
     *  @param era Of the unit
     */
    fun addDefences(tile: Int, x: Float, z: Float, heading: Float, radius: Float, scale: Float, era: Int) {
        if (era <= LAST_ERA_OF_STAKES) {
            // Two rows of sharpened stakes that lean towards the enemy
            for (i in 0 until STAKES) {
                val angle = (heading + mix(-78f, 78f, i / (STAKES - 1f))) * MathUtils.degreesToRadians
                val out = radius * if (i % 2 == 0) 1f else 1.13f
                val footX = x + sin(angle) * out
                val footZ = z + cos(angle) * out
                val y = ground(tile, footX, footZ)
                if (y.isNaN()) continue
                val length = scale * (0.33f + 0.07f * hash(tile, i))
                val lean = 0.42f + 0.2f * hash(tile, i + 40)
                val side = (hash(tile, i + 80) - 0.5f) * 0.3f
                fun at(t: Float, axis: Int) = when (axis) {
                    0 -> footX + (sin(angle) * lean + cos(angle) * side) * length * t
                    1 -> y - 0.02f + length * t
                    else -> footZ + (cos(angle) * lean - sin(angle) * side) * length * t
                }
                val wood = WOOD[i % WOOD.size]
                builder.tube(at(0f, 0), at(0f, 1), at(0f, 2), 0.024f * scale, at(0.78f, 0), at(0.78f, 1), at(0.78f, 2), 0.021f * scale, 5, wood)
                builder.tube(at(0.78f, 0), at(0.78f, 1), at(0.78f, 2), 0.021f * scale, at(1f, 0), at(1f, 1), at(1f, 2), 0.002f, 5, FRESH_WOOD)
            }
            return
        }
        val isModern = era > LAST_ERA_OF_BASKETS
        val pieces = if (isModern) SANDBAGS else BASKETS
        for (i in 0 until pieces) {
            val angle = (heading + mix(-72f, 72f, i / (pieces - 1f))) * MathUtils.degreesToRadians
            val atX = x + sin(angle) * radius
            val atZ = z + cos(angle) * radius
            val y = ground(tile, atX, atZ)
            if (y.isNaN()) continue
            if (isModern) for (row in 0..1) {
                // Laid like bricks
                val shift = angle + (if (row == 1) 72f / pieces else 0f) * MathUtils.degreesToRadians
                if (row == 1 && i == pieces - 1) continue
                val bagX = x + sin(shift) * radius
                val bagZ = z + cos(shift) * radius
                val half = 0.082f * scale
                val high = y + (0.042f + 0.075f * row) * scale
                val cloth = CLOTH[(i + row * 2) % CLOTH.size]
                builder.tube(bagX - cos(shift) * half, high, bagZ + sin(shift) * half, 0.030f * scale, bagX, high + 0.004f, bagZ, 0.050f * scale, 6, cloth)
                builder.tube(bagX, high + 0.004f, bagZ, 0.050f * scale, bagX + cos(shift) * half, high, bagZ - sin(shift) * half, 0.030f * scale, 6, cloth)
            } else {
                // Wicker baskets filled with earth
                val wide = 0.082f * scale
                builder.cone(atX, y - 0.02f, atZ, wide, wide * 1.1f, 0.20f * scale, 8, WICKER[i % WICKER.size], 0f, angle, isCapped = false)
                builder.dome(atX, y - 0.025f + 0.19f * scale, atZ, wide * 1.05f, 0.045f * scale, 7, EARTH)
            }
        }
    }

    /** Where a camp's fire burns: before the group and to one side */
    fun fireX(tile: Int, x: Float, radius: Float) = x + radius * if (tile % 2 == 0) 0.80f else -0.80f
    fun fireZ(z: Float, radius: Float) = z + radius * 0.62f

    fun addCamp(tile: Int, x: Float, z: Float, radius: Float, scale: Float, era: Int) {
        // Behind and beside them, where they hide nobody
        for (i in 0..1) {
            val angle = if (i == 0) 2.45f else -2.30f
            val atX = x + sin(angle) * radius * 1.45f
            val atZ = z + cos(angle) * radius * 1.10f
            val y = ground(tile, atX, atZ)
            if (y.isNaN()) continue
            val turn = angle * 0.4f
            if (era <= LAST_ERA_OF_HIDES) {
                builder.cone(atX, y - 0.01f, atZ, 0.25f * scale, 0.028f * scale, 0.42f * scale, 7, HIDES[(tile + i) % HIDES.size], 0.3f, turn, isCapped = false)
                for (k in 0..2) builder.tube(
                    atX, y + 0.38f * scale, atZ, 0.010f * scale,
                    atX + cos(k * 2.1f) * 0.05f * scale, y + 0.50f * scale, atZ + sin(k * 2.1f) * 0.05f * scale, 0.007f * scale, 4, WOOD[k % WOOD.size]
                )
            } else {
                val canvas = if (era <= LAST_ERA_OF_CANVAS) CANVAS else OLIVE
                builder.gable(atX, y - 0.01f, atZ, 0.46f * scale, 0.30f * scale, 0.40f * scale, turn + PI.toFloat() / 2, canvas, canvas.shade(0.82f))
            }
        }
        val fireX = fireX(tile, x, radius)
        val fireZ = fireZ(z, radius)
        val y = ground(tile, fireX, fireZ)
        if (y.isNaN()) return
        for (i in 0 until 7) builder.dome(fireX + cos(i * 0.898f) * 0.085f * scale, y - 0.01f, fireZ + sin(i * 0.898f) * 0.085f * scale, 0.026f * scale, 0.030f * scale, 5, STONE)
        for (i in 0 until 3) builder.tube(
            fireX + cos(i * 2.1f) * 0.070f * scale, y + 0.008f, fireZ + sin(i * 2.1f) * 0.070f * scale, 0.014f * scale, fireX, y + 0.060f * scale, fireZ, 0.012f * scale, 5, CHARRED
        )
    }

    /** Shot from the direction ([fromX], [fromZ]), they stick in the ground around a place */
    fun addArrows(tile: Int, x: Float, z: Float, fromX: Float, fromZ: Float, scale: Float) {
        for (i in 0 until ARROWS) {
            val angle = i * 2.4f + tile
            val out = 0.16f + 0.46f * hash(tile, i + 120)
            val atX = x + cos(angle) * out
            val atZ = z + sin(angle) * out
            val y = ground(tile, atX, atZ)
            if (y.isNaN()) continue
            val length = 0.21f * scale
            val lean = 0.6f + 0.4f * hash(tile, i + 160)
            val endX = atX + (fromX * lean + 0.2f * (hash(tile, i + 200) - 0.5f)) * length
            val endY = y + length
            val endZ = atZ + fromZ * lean * length
            builder.tube(atX, y - 0.01f, atZ, 0.0065f * scale, endX, endY, endZ, 0.0065f * scale, 4, SHAFT)
            builder.tube(mix(atX, endX, 0.74f), mix(y, endY, 0.74f), mix(atZ, endZ, 0.74f), 0.018f * scale, endX, endY, endZ, 0.014f * scale, 3, FEATHER)
        }
    }

    /** Clods of earth thrown up around a crater */
    fun addRim(tile: Int, x: Float, z: Float, size: Float) {
        for (i in 0 until CLODS) {
            val angle = i * 2 * PI.toFloat() / CLODS + hash(tile, i + 240) * 0.5f
            val out = (0.23f + 0.09f * hash(tile, i + 280)) * size
            val atX = x + cos(angle) * out
            val atZ = z + sin(angle) * out * 0.86f
            val y = ground(tile, atX, atZ)
            if (!y.isNaN()) builder.dome(atX, y - 0.012f, atZ, (0.040f + 0.035f * hash(tile, i + 320)) * size, (0.030f + 0.030f * hash(tile, i + 360)) * size, 5, if (i % 3 == 0) DRY_EARTH else EARTH)
        }
    }

    private fun hash(tile: Int, salt: Int) = Noise3D.hash(tile, salt, 900)

    override fun dispose() {
        reused?.dispose()
        reused = null
    }

    companion object {
        private const val LAST_ERA_OF_STAKES = 2
        private const val LAST_ERA_OF_BASKETS = 4
        private const val LAST_ERA_OF_HIDES = 1
        private const val LAST_ERA_OF_CANVAS = 4
        private const val STAKES = 11
        private const val BASKETS = 6
        private const val SANDBAGS = 7
        private const val ARROWS = 8
        private const val CLODS = 13
        private val WOOD = arrayOf(Paint(0.42f, 0.30f, 0.19f), Paint(0.36f, 0.26f, 0.17f), Paint(0.47f, 0.35f, 0.23f))
        private val FRESH_WOOD = Paint(0.80f, 0.66f, 0.44f)
        private val WICKER = arrayOf(Paint(0.58f, 0.44f, 0.26f), Paint(0.52f, 0.39f, 0.23f), Paint(0.63f, 0.49f, 0.30f))
        private val EARTH = Paint(0.36f, 0.27f, 0.18f)
        private val DRY_EARTH = Paint(0.48f, 0.37f, 0.26f)
        private val CLOTH = arrayOf(Paint(0.66f, 0.58f, 0.42f), Paint(0.60f, 0.53f, 0.38f), Paint(0.71f, 0.63f, 0.47f))
        private val HIDES = arrayOf(Paint(0.66f, 0.52f, 0.36f), Paint(0.58f, 0.44f, 0.30f), Paint(0.72f, 0.60f, 0.43f))
        private val CANVAS = Paint(0.86f, 0.81f, 0.68f)
        private val OLIVE = Paint(0.40f, 0.42f, 0.27f)
        private val STONE = Paint(0.52f, 0.50f, 0.47f)
        private val CHARRED = Paint(0.17f, 0.12f, 0.09f)
        private val SHAFT = Paint(0.52f, 0.38f, 0.22f)
        private val FEATHER = Paint(0.90f, 0.87f, 0.80f)
    }
}
