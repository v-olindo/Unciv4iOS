package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.badlogic.gdx.utils.NumberUtils
import com.unciv.utils.Log
import kotlin.math.max

/** Growable vertex and index arrays that turn into a [Mesh]: once, or again and again */
internal class MeshWriter(private val floatsPerVertex: Int) {
    private var vertices = NO_FLOATS
    private var indices = NO_SHORTS
    private var floatCount = 0
    var indexCount = 0
        private set
    val vertexCount get() = floatCount / floatsPerVertex

    /** Indices are 16 bit, so a mesh has room for only so much */
    fun hasRoomFor(extraVertices: Int) = vertexCount + extraVertices <= MAX_VERTICES

    fun put(value: Float) {
        if (floatCount == vertices.size) growVertices(floatCount + 1)
        vertices[floatCount++] = value
    }

    /** Room for so many floats at once, to be filled in by the caller. @return the array to write into, from [reservedAt] on */
    fun reserve(floats: Int): FloatArray {
        if (floatCount + floats > vertices.size) growVertices(floatCount + floats)
        reservedAt = floatCount
        floatCount += floats
        return vertices
    }
    var reservedAt = 0
        private set

    /** The triangles of a model whose first vertex is number [first] here */
    fun indicesOf(model: ShortArray, first: Int) {
        if (indexCount + model.size > indices.size) growIndices(indexCount + model.size)
        val target = indices
        val at = indexCount
        for (i in model.indices) target[at + i] = (first + (model[i].toInt() and 0xFFFF)).toShort()
        indexCount += model.size
    }

    private fun growVertices(needed: Int) {
        val larger = ArrayPool.floats(max(needed, max(1024 * floatsPerVertex, vertices.size * 2)))
        System.arraycopy(vertices, 0, larger, 0, floatCount)
        ArrayPool.give(vertices)
        vertices = larger
    }

    private fun growIndices(needed: Int) {
        val larger = ArrayPool.shorts(max(needed, max(4096, indices.size * 2)))
        System.arraycopy(indices, 0, larger, 0, indexCount)
        ArrayPool.give(indices)
        indices = larger
    }

    /** Gives its memory to others. To be called once all is said and done, or it will all be garbage. It can begin anew after that. */
    fun release() {
        ArrayPool.give(vertices)
        ArrayPool.give(indices)
        ArrayPool.give(farIndices)
        vertices = NO_FLOATS
        indices = NO_SHORTS
        farIndices = NO_SHORTS
        clear()
    }

    fun index(vertex: Int) {
        if (indexCount == indices.size) growIndices(indexCount + 1)
        indices[indexCount++] = vertex.toShort()
    }

    fun triangle(a: Int, b: Int, c: Int) {
        nearTriangle(a, b, c)
        if (hasFarView) farTriangle(a, b, c)
    }

    /** Only to be seen from nearby */
    fun nearTriangle(a: Int, b: Int, c: Int) {
        if (indexCount + 3 > indices.size) growIndices(indexCount + 3)
        val target = indices
        target[indexCount] = a.toShort()
        target[indexCount + 1] = b.toShort()
        target[indexCount + 2] = c.toShort()
        indexCount += 3
    }

    /** Which vertices to use from afar, if that is another selection */
    private var farIndices = NO_SHORTS
    var farIndexCount = 0
        private set
    /** Set to have [toMesh] add a second list of triangles after the first */
    var hasFarView = false

    /** Only to be seen from afar */
    fun farTriangle(a: Int, b: Int, c: Int) {
        if (!hasFarView) return
        if (farIndexCount + 3 > farIndices.size) {
            val larger = ArrayPool.shorts(max(1024, farIndices.size * 2))
            System.arraycopy(farIndices, 0, larger, 0, farIndexCount)
            ArrayPool.give(farIndices)
            farIndices = larger
        }
        farIndices[farIndexCount++] = a.toShort()
        farIndices[farIndexCount++] = b.toShort()
        farIndices[farIndexCount++] = c.toShort()
    }

    /** Changes the colour of vertices that begin with a position, by a factor for each */
    fun recolor(colorAt: Int, fromVertex: Int = 0, toVertex: Int = vertexCount, change: Recoloring) {
        for (first in fromVertex * floatsPerVertex until toVertex * floatsPerVertex step floatsPerVertex) {
            val shade = change.shadeAt(vertices[first], vertices[first + 1], vertices[first + 2], first, vertices)
            if (shade <= 0.01f) continue
            val color = NumberUtils.floatToIntColor(vertices[first + colorAt])
            fun channel(shift: Int, dark: Float) = (color ushr shift and 0xFF) / 255f * (1 - shade * (1 - dark))
            vertices[first + colorAt] = packBytes(channel(0, SHADE_R), channel(8, SHADE_G), channel(16, SHADE_B), (color ushr 24) / 255f)
        }
    }

    /** @return how much darker, 0 to 1 */
    fun interface Recoloring { fun shadeAt(x: Float, y: Float, z: Float, firstFloat: Int, vertices: FloatArray): Float }

    fun toMesh(vararg attributes: VertexAttribute): Mesh? {
        if (indexCount == 0) return null
        val mesh = MapMesh(vertexCount, indexCount + farIndexCount, *attributes)
        mesh.setVertices(vertices, 0, floatCount)
        if (farIndexCount > 0) {
            if (indexCount + farIndexCount > indices.size) growIndices(indexCount + farIndexCount)
            farIndices.copyInto(indices, indexCount, 0, farIndexCount)
        }
        mesh.setIndices(indices, 0, indexCount + farIndexCount)
        return mesh
    }

    /** Only what is seen from afar, with the vertices that takes. After that no more than [clear] may be done with it. */
    fun keepFarOnly() {
        if (farIndexCount == 0) return
        val places = IntArray(vertexCount) { -1 }
        for (i in 0 until farIndexCount) places[farIndices[i].toInt() and 0xFFFF] = 0
        var count = 0
        // They only move towards the beginning
        for (vertex in places.indices) if (places[vertex] == 0) {
            System.arraycopy(vertices, vertex * floatsPerVertex, vertices, count * floatsPerVertex, floatsPerVertex)
            places[vertex] = count++
        }
        for (i in 0 until farIndexCount) farIndices[i] = places[farIndices[i].toInt() and 0xFFFF].toShort()
        floatCount = count * floatsPerVertex
        ArrayPool.give(indices)
        indices = farIndices
        indexCount = farIndexCount
        farIndices = NO_SHORTS
        farIndexCount = 0
    }

    /** A number that changes with every detail */
    fun fingerprint(): Int {
        var hash = indexCount
        for (i in 0 until floatCount) hash = hash * 31 + vertices[i].toRawBits()
        return hash
    }

    /** Starts anew, keeping the arrays */
    fun clear() {
        floatCount = 0
        indexCount = 0
        farIndexCount = 0
    }

    /**
     *  For what changes in nearly every frame: puts the content into [old] if there is room, so that nothing has to be made anew.
     *  @return the mesh to use from now on. If it is another one, [old] has been disposed.
     */
    fun refill(old: Mesh?, attributes: () -> Array<VertexAttribute>): Mesh {
        val mesh = if (old != null && old.maxVertices >= vertexCount && old.maxIndices >= indexCount) old
            else {
                old?.dispose()
                MapMesh(max(64, vertexCount * 3 / 2).coerceAtMost(MAX_VERTICES), max(128, indexCount * 3 / 2), *attributes(), isStatic = false)
            }
        mesh.setVertices(vertices, 0, floatCount)
        mesh.setIndices(indices, 0, indexCount)
        return mesh
    }

    companion object {
        private val NO_FLOATS = FloatArray(0)
        private val NO_SHORTS = ShortArray(0)
        /** What remains of the colour of a surface that faced the sun: the light of the sky */
        private const val SHADE_R = 0.40f
        private const val SHADE_G = 0.44f
        private const val SHADE_B = 0.54f
        private const val MAX_VERTICES = 65000

        private val dropped = HashSet<String>()
        /** To be called by whoever leaves something out because there is no room, so that it does not go unnoticed. Told once for each [what]. */
        fun noteDropped(what: String) {
            if (dropped.add(what)) Log.error("The 3D map had no room left for all of: %s", what)
        }

        fun packBytes(r: Float, g: Float, b: Float, a: Float): Float =
            NumberUtils.intToFloatColor((byte(a) shl 24) or (byte(b) shl 16) or (byte(g) shl 8) or byte(r))

        private fun byte(value: Float): Int {
            // Eight times for each vertex of what is made anew in every frame, so no coerceIn, which is a call and checks its limits
            val byte = (value * 255 + 0.5f).toInt()
            return if (byte < 0) 0 else if (byte > 255) 255 else byte
        }

        fun position() = VertexAttribute(Usage.Position, 3, "a_position")
        fun bytes(name: String) = VertexAttribute(Usage.Generic, 4, GL20.GL_UNSIGNED_BYTE, true, name)
        fun floats(count: Int, name: String) = VertexAttribute(Usage.Generic, count, name)
    }
}
