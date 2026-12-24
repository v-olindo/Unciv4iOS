package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** A model whose corners can be moved one by one. Its colours are fixed. */
internal abstract class ShapePart(prefab: Prefab, tints: Tints, scale: Float) : Moving(prefab.near, scale, tints, 1f) {
    protected fun localX(i: Int) = corners[i * 6]
    protected fun localY(i: Int) = corners[i * 6 + 1]
    protected fun localZ(i: Int) = corners[i * 6 + 2]

    /** @param lean Turns the normals about the upright axis, in radians, for cloth */
    protected inline fun writeAll(writer: MeshWriter, c: Float, s: Float, lean: (Int) -> Float, place: (Int) -> Unit) {
        val first = writer.vertexCount
        for (i in colors.indices) {
            place(i)
            val nx = corners[i * 6 + 3]
            val nz = corners[i * 6 + 5]
            val bend = lean(i)
            val x = nx + nz * bend
            val z = nz - nx * bend
            writer.put(MeshWriter.packBytes(x * c + z * s + 0.5f, corners[i * 6 + 4] + 0.5f, -x * s + z * c + 0.5f, 0f))
            writer.put(Float.fromBits(uv[i]))
            writer.put(colors[i])
        }
        for (index in indices) writer.index(first + index)
    }
}

/** Does not move at all, but can go away */
internal class FestivePole(prefab: Prefab, private val x: Float, private val y: Float, private val z: Float, tints: Tints, scale: Float) : Moving(prefab.near, scale, tints, 1f) {
    override val isFestive get() = true
    override fun write(writer: MeshWriter, time: Float, offsetX: Float) = put(writer, x + offsetX, y, z, 0f, 0f, 0f)
}

/** Cloth on a pole, streaming with the wind */
internal class Banner(prefab: Prefab, private val x: Float, private val y: Float, private val z: Float, tints: Tints, scale: Float, private val phase: Float, override val isFestive: Boolean = false) : ShapePart(prefab, tints, scale) {
    private val length = colors.indices.maxOf { localX(it) }

    override fun write(writer: MeshWriter, time: Float, offsetX: Float) {
        // The wind blows from the left and towards the viewer, and is never quite the same
        val direction = -0.35f + 0.16f * sin(time * 0.41f + phase)
        val c = cos(direction)
        val s = sin(direction)
        val gust = 0.75f + 0.25f * sin(time * 0.67f + phase * 2)
        fun wave(along: Float) = along * 7.5f - time * 4.4f + phase
        writeAll(writer, c, s, { cos(wave(localX(it) / length)) * 0.55f * gust }) { i ->
            val along = localX(i) / length
            val aside = sin(wave(along)) * along * length * 0.13f * gust
            writer.put(x + offsetX + localX(i) * c + aside * s)
            writer.put(y + localY(i) - along * along * length * (0.42f - 0.30f * gust))
            writer.put(z - localX(i) * s + aside * c)
        }
    }
}

/** The arm of a crane, swinging slowly to and fro */
internal class Jib(prefab: Prefab, private val x: Float, private val y: Float, private val z: Float, private val turn: Float, scale: Float, private val phase: Float) : ShapePart(prefab, Tints.PLAIN, scale) {
    override fun write(writer: MeshWriter, time: Float, offsetX: Float) {
        // Waits at both ends
        val swing = sin(time * 0.30f + phase)
        val angle = turn + 0.85f * swing * (1.5f - 0.5f * swing * swing)
        val c = cos(angle)
        val s = sin(angle)
        writeAll(writer, c, s, { 0f }) { i ->
            writer.put(x + offsetX + localX(i) * c + localZ(i) * s)
            writer.put(y + localY(i))
            writer.put(z - localX(i) * s + localZ(i) * c)
        }
    }
}

/**
 *  People, carts and boats: along a way to its end and back again, keeping to the side.
 *  @param way x, y, z of points in the world
 *  @param speed World units per second
 *  @param aside How far from the middle of the way
 *  @param bob How much it goes up and down: people walk, boats rock
 */
internal class Traveller(prefab: Prefab, private val way: List<FloatArray>, tints: Tints, scale: Float, private val speed: Float, private val aside: Float, private val phase: Float, private val bob: Float, private val bobSpeed: Float) : ShapePart(prefab, tints, scale) {
    override val isSmall get() = true
    private val reached = FloatArray(way.size)

    init {
        for (i in 1 until way.size) reached[i] = reached[i - 1] + hypot(way[i][0] - way[i - 1][0], way[i][2] - way[i - 1][2])
    }

    private val length = reached.last()

    override fun write(writer: MeshWriter, time: Float, offsetX: Float) {
        val at = (time * speed + phase * 2 * length) % (2 * length)
        val isBack = at > length
        val along = if (isBack) 2 * length - at else at
        var i = 1
        while (i < way.size - 1 && reached[i] < along) i++
        val a = way[i - 1]
        val b = way[i]
        val step = max(0.0001f, reached[i] - reached[i - 1])
        val share = ((along - reached[i - 1]) / step).coerceIn(0f, 1f)
        val forth = if (isBack) -1f else 1f
        val s = (b[0] - a[0]) / step * forth
        val c = (b[2] - a[2]) / step * forth
        // Crosses over where it turns back
        val side = aside * min(1f, min(along, length - along) / 0.04f)
        val middleX = a[0] + (b[0] - a[0]) * share + c * side + offsetX
        val middleY = a[1] + (b[1] - a[1]) * share + bob * kotlin.math.abs(sin(time * bobSpeed + phase * 20f))
        val middleZ = a[2] + (b[2] - a[2]) * share - s * side
        writeAll(writer, c, s, { 0f }) { k ->
            writer.put(middleX + localX(k) * c + localZ(k) * s)
            writer.put(middleY + localY(k))
            writer.put(middleZ - localX(k) * s + localZ(k) * c)
        }
    }
}
