package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import kotlin.math.hypot
import kotlin.math.max

/**
 *  Lines and dots that mark something on the map: the chosen tile, the chosen unit, targets, the way about to be taken.
 *
 *  They are not pictures, so they have no resolution of their own. The mesh holds only where each line goes; the vertex shader gives it its
 *  width on the screen and the fragment shader cuts its edge out of the distance to its middle, both in pixels. So a line is as sharp and as
 *  wide on any screen and at any zoom. Widths are in points. Refilled like a sprite batch, and drawn in one go.
 */
internal class Outlines : Disposable {
    /** How one kind of mark looks. Make them once, not for every frame.
     *  @property width Of the bright line, in points
     *  @property glow How far the soft light around it reaches from the middle of the line, in points
     *  @property shimmer Strength of a glint that travels along the line
     *  @property pulse How much the glow breathes */
    class Style(
        val width: Float, val glow: Float,
        val color: Color = Color(Color.WHITE), val glowColor: Color = Color(Color.WHITE),
        val shimmer: Float = 0f, val pulse: Float = 0f
    )

    /** Not a function type of Kotlin, which would make an object of each number */
    fun interface Counter { fun count(triangles: Int, vertices: Int) }

    private val writer = MeshWriter(FLOATS_PER_VERTEX)
    private var mesh: Mesh? = null
    private var isChanged = false
    private var arcs = FloatArray(0)
    /** Where in the given points those are that the line being added goes through */
    private var kept = IntArray(0)

    fun begin() {
        writer.clear()
        isChanged = true
    }

    /**
     *  A line through [count] of [points] (x, y, z each), from the one at [from] on
     *  @param isClosed And back to the first one. Then it gets corners there too, and a glint can run around it.
     *  @param straight How far from the true way it may run where that makes it simpler, in world units. Little for what is round.
     */
    fun line(points: FloatArray, count: Int, isClosed: Boolean, style: Style, alpha: Float = 1f, from: Int = 0, straight: Float = STRAIGHT) {
        if (count < 2) return
        val size = keepBends(points, count, isClosed, from, straight)
        if (size < 2 || !writer.hasRoomFor(size * 2 + 2)) return
        val total = if (isClosed) size + 1 else size
        if (arcs.size < total) arcs = FloatArray(total * 2)
        arcs[0] = 0f
        for (i in 1 until total) {
            val a = kept[i - 1]
            val b = kept[i % size]
            arcs[i] = arcs[i - 1] + hypot(points[b] - points[a], points[b + 2] - points[a + 2])
        }
        val length = max(arcs[total - 1], 0.001f)
        val color = MeshWriter.packBytes(style.color.r, style.color.g, style.color.b, style.color.a * alpha)
        val glow = MeshWriter.packBytes(style.glowColor.r, style.glowColor.g, style.glowColor.b, style.glowColor.a * alpha)
        val first = writer.vertexCount
        for (i in 0 until total) {
            fun place(j: Int) = kept[if (isClosed) (j + size) % size else j.coerceIn(0, size - 1)]
            val at = place(i)
            val before = place(i - 1)
            val after = place(i + 1)
            for (side in -1..1 step 2) {
                for (k in 0..2) writer.put(points[at + k])
                for (k in 0..2) writer.put(points[before + k])
                for (k in 0..2) writer.put(points[after + k])
                writer.put(color)
                writer.put(glow)
                writer.put(style.width / 2)
                writer.put(style.glow)
                writer.put(arcs[i] / length)
                writer.put(side.toFloat())
                writer.put(style.shimmer)
                writer.put(style.pulse)
            }
            if (i == 0) continue
            val a = first + i * 2
            writer.triangle(a - 2, a - 1, a)
            writer.triangle(a, a - 1, a + 1)
        }
    }

    /**
     *  Leaves out the places a straight line passes anyway. Flat ground then has one stretch per side of a tile: a wide glow folds over itself
     *  where the stretches beside a corner are shorter than it is wide, as they are on a small tile.
     *  @return how many are [kept]
     */
    private fun keepBends(points: FloatArray, count: Int, isClosed: Boolean, from: Int, straight: Float): Int {
        fun at(i: Int) = (from + i) % (points.size / 3) * 3
        fun nth(i: Int) = at(if (isClosed) i % count else i)
        val all = if (isClosed) count + 1 else count
        if (kept.size < all) kept = IntArray(all * 2)
        kept[0] = nth(0)
        var size = 1
        var last = 0
        for (i in 1 until all - 1) {
            // Whether all that would be left out since the last one kept lies on the way to the next
            var passed = last + 1
            while (passed <= i && isNear(points, nth(passed), nth(last), nth(i + 1), straight)) passed++
            if (passed > i) continue
            kept[size++] = nth(i)
            last = i
        }
        // A ring ends where it began
        if (!isClosed) kept[size++] = nth(all - 1)
        return size
    }

    private fun isNear(points: FloatArray, point: Int, start: Int, end: Int, straight: Float): Boolean {
        val x = points[end] - points[start]
        val y = points[end + 1] - points[start + 1]
        val z = points[end + 2] - points[start + 2]
        val px = points[point] - points[start]
        val py = points[point + 1] - points[start + 1]
        val pz = points[point + 2] - points[start + 2]
        val along = ((px * x + py * y + pz * z) / max(x * x + y * y + z * z, 1e-6f)).coerceIn(0f, 1f)
        val dx = px - x * along
        val dy = py - y * along
        val dz = pz - z * along
        return dx * dx + dy * dy + dz * dz < straight * straight
    }

    /** A round dot that faces the viewer. Its width is its diameter. */
    fun dot(x: Float, y: Float, z: Float, style: Style, alpha: Float = 1f) {
        if (!writer.hasRoomFor(4)) return
        val color = MeshWriter.packBytes(style.color.r, style.color.g, style.color.b, style.color.a * alpha)
        val glow = MeshWriter.packBytes(style.glowColor.r, style.glowColor.g, style.glowColor.b, style.glowColor.a * alpha)
        val first = writer.vertexCount
        for (up in -1..1 step 2) for (right in -1..1 step 2) {
            repeat(3) {
                writer.put(x)
                writer.put(y)
                writer.put(z)
            }
            writer.put(color)
            writer.put(glow)
            // A negative width tells the shader that this is a dot, with its corners in the last two numbers
            writer.put(-style.width / 2)
            writer.put(style.glow)
            writer.put(up.toFloat())
            writer.put(right.toFloat())
            writer.put(0f)
            writer.put(style.pulse)
        }
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first + 2, first + 1, first + 3)
    }

    val isEmpty get() = writer.indexCount == 0

    /**
     *  Draws all, then once more and faintly what houses, trees and hills hide, so that a mark is never lost.
     *  Expects blending, depth testing and no depth writes, and leaves it that way.
     *  @param shader Already bound, with the camera's uniforms
     *  @return the number of draw calls
     */
    fun draw(shader: ShaderProgram, counter: Counter): Int {
        if (isEmpty) return 0
        // Not a [MapMesh]: that is for what is filled once. Every filling throws away its vertex arrays, and this is filled with the sprites,
        // in every frame while something moves, where making them anew would cost more calls than they save.
        if (isChanged) mesh = writer.refill(mesh) { attributes() }
        isChanged = false
        val shown = mesh!!
        // Bound once for both, which saves some twenty calls
        shown.bind(shader)
        shader.set("u_alpha", 1f)
        shown.render(shader, GL20.GL_TRIANGLES, 0, writer.indexCount, false)
        counter.count(writer.indexCount / 3, writer.vertexCount)
        com.badlogic.gdx.Gdx.gl.glDepthFunc(GL20.GL_GREATER)
        shader.set("u_alpha", HIDDEN)
        shown.render(shader, GL20.GL_TRIANGLES, 0, writer.indexCount, false)
        counter.count(writer.indexCount / 3, writer.vertexCount)
        com.badlogic.gdx.Gdx.gl.glDepthFunc(GL20.GL_LEQUAL)
        shown.unbind(shader)
        return 2
    }

    override fun dispose() {
        mesh?.dispose()
        mesh = null
        writer.release()
    }

    companion object {
        fun attributes() = arrayOf(
            MeshWriter.position(), MeshWriter.floats(3, "a_before"), MeshWriter.floats(3, "a_after"),
            MeshWriter.bytes("a_core"), MeshWriter.bytes("a_glow"), MeshWriter.floats(4, "a_shape"), MeshWriter.floats(2, "a_fx")
        )
        /** For lines that follow the ground */
        private const val STRAIGHT = 0.02f
        private const val FLOATS_PER_VERTEX = 17
        /** How much of a mark shows through what stands in front of it */
        private const val HIDDEN = 0.34f
    }
}
