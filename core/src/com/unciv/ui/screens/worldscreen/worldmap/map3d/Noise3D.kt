package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.floor

/** Small deterministic value noise. Everything here is periodic on request, so world-wrap maps and tiling textures have no seam. */
internal object Noise3D {
    fun hash(x: Int, y: Int, seed: Int): Float {
        var h = x * 374761393 + y * 668265263 + seed * 1274126177
        h = (h xor (h ushr 13)) * 1274126177
        h = h xor (h ushr 16)
        return (h and 0xFFFFFF) / 16777216f
    }

    /** Smooth noise in 0..1 with one feature per unit. Repeats every [periodX] / [periodY] units, 0 meaning never. */
    fun value(x: Float, y: Float, seed: Int, periodX: Int = 0, periodY: Int = 0): Float {
        val fx = floor(x)
        val fy = floor(y)
        val tx = x - fx
        val ty = y - fy
        val sx = tx * tx * (3 - 2 * tx)
        val sy = ty * ty * (3 - 2 * ty)
        var x0 = fx.toInt()
        var y0 = fy.toInt()
        var x1 = x0 + 1
        var y1 = y0 + 1
        if (periodX > 0) {
            x0 = x0.mod(periodX)
            x1 = x1.mod(periodX)
        }
        if (periodY > 0) {
            y0 = y0.mod(periodY)
            y1 = y1.mod(periodY)
        }
        val top = hash(x0, y0, seed) * (1 - sx) + hash(x1, y0, seed) * sx
        val bottom = hash(x0, y1, seed) * (1 - sx) + hash(x1, y1, seed) * sx
        return top * (1 - sy) + bottom * sy
    }

    /** Several octaves of [value], still in 0..1 */
    fun fractal(x: Float, y: Float, seed: Int, octaves: Int, periodX: Int = 0, periodY: Int = 0): Float {
        var sum = 0f
        var amplitude = 0.5f
        var total = 0f
        var scale = 1
        for (octave in 0 until octaves) {
            sum += amplitude * value(x * scale, y * scale, seed + octave, periodX * scale, periodY * scale)
            total += amplitude
            amplitude *= 0.5f
            scale *= 2
        }
        return sum / total
    }
}

internal fun smoothStep(from: Float, to: Float, value: Float): Float {
    val t = ((value - from) / (to - from)).coerceIn(0f, 1f)
    return t * t * (3 - 2 * t)
}

internal fun mix(a: Float, b: Float, t: Float) = a + (b - a) * t

/** Length of a way. The exact one of the standard library takes many times as long, and towns are planned with thousands of them. */
internal fun lengthOf(x: Float, z: Float) = kotlin.math.sqrt(x * x + z * z)
