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

    /** Vertices and triangles put aside, to be put in again as they are */
    class Piece {
        var vertices = NO_FLOATS
        var floatCount = 0
        var indices = NO_SHORTS
        var indexCount = 0
    }

    /** Copies all that was added since there were [firstVertex] vertices and [firstIndex] indices. Not what is only there in one of the views. */
    fun keep(firstVertex: Int, firstIndex: Int, into: Piece) {
        val from = firstVertex * floatsPerVertex
        into.floatCount = floatCount - from
        into.indexCount = indexCount - firstIndex
        if (into.vertices.size < into.floatCount) into.vertices = FloatArray(into.floatCount)
        if (into.indices.size < into.indexCount) into.indices = ShortArray(into.indexCount)
        System.arraycopy(vertices, from, into.vertices, 0, into.floatCount)
        for (i in 0 until into.indexCount) into.indices[i] = ((indices[firstIndex + i].toInt() and 0xFFFF) - firstVertex).toShort()
    }

    fun append(piece: Piece) {
        val first = vertexCount
        val target = reserve(piece.floatCount)
        System.arraycopy(piece.vertices, 0, target, reservedAt, piece.floatCount)
        if (indexCount + piece.indexCount > indices.size) growIndices(indexCount + piece.indexCount)
        for (i in 0 until piece.indexCount) indices[indexCount + i] = (first + piece.indices[i]).toShort()
        indexCount += piece.indexCount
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
        ArrayPool.give(rearIndices)
        ArrayPool.give(sheetIndices)
        sheetIndices = NO_SHORTS
        vertices = NO_FLOATS
        rearIndices = NO_SHORTS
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
        farIndices = add(farIndices, farIndexCount, a, b, c)
        farIndexCount += 3
    }

    /** Triangles that face away from the player, wherever on the screen they are. Only needed when the camera goes around something. */
    private var rearIndices = NO_SHORTS
    var rearIndexCount = 0
        private set

    /** Set to have [outerTriangle] sort. Not for what moves, as [refill] knows of only one kind. */
    var sortsHidden = false

    /**
     *  A triangle of something closed, whose inside is at ([x], [y], [z]). If the player can never see it, it is kept apart, and is not there from afar.
     *  @param isNear,isFar In which of the views it is
     */
    fun outerTriangle(a: Int, b: Int, c: Int, x: Float, y: Float, z: Float, isNear: Boolean = true, isFar: Boolean = true) {
        if (!sortsHidden) {
            if (isNear) nearTriangle(a, b, c)
            if (isFar) farTriangle(a, b, c)
            return
        }
        val v = vertices
        val p = a * floatsPerVertex
        val q = b * floatsPerVertex
        val r = c * floatsPerVertex
        val ux = v[q] - v[p]; val uy = v[q + 1] - v[p + 1]; val uz = v[q + 2] - v[p + 2]
        val wx = v[r] - v[p]; val wy = v[r + 1] - v[p + 1]; val wz = v[r + 2] - v[p + 2]
        var nx = uy * wz - uz * wy
        var ny = uz * wx - ux * wz
        var nz = ux * wy - uy * wx
        if (nx * (v[p] - x) + ny * (v[p + 1] - y) + nz * (v[p + 2] - z) < 0f) {
            nx = -nx
            ny = -ny
            nz = -nz
        }
        triangleFacing(a, b, c, nx, ny, nz, isNear, isFar)
    }

    /** The same for one of which it is known which way it looks */
    fun triangleFacing(a: Int, b: Int, c: Int, nx: Float, ny: Float, nz: Float, isNear: Boolean = true, isFar: Boolean = true) {
        if (!sortsHidden || Map3DCamera.canSee(nx, ny, nz)) {
            if (isNear) nearTriangle(a, b, c)
            if (isFar) farTriangle(a, b, c)
            return
        }
        if (isNear) hiddenTriangle(a, b, c)
    }

    private fun hiddenTriangle(a: Int, b: Int, c: Int) {
        rearIndices = add(rearIndices, rearIndexCount, a, b, c)
        rearIndexCount += 3
    }

    private fun add(list: ShortArray, count: Int, a: Int, b: Int, c: Int): ShortArray {
        var target = list
        if (count + 3 > target.size) {
            target = ArrayPool.shorts(max(1024, target.size * 2))
            System.arraycopy(list, 0, target, 0, count)
            ArrayPool.give(list)
        }
        target[count] = a.toShort()
        target[count + 1] = b.toShort()
        target[count + 2] = c.toShort()
        return target
    }

    // Sheets with pictures of trees: where each begins in [sheetIndices], and how far south it stands
    private var sheetIndices = NO_SHORTS
    private var sheetIndexCount = 0
    private var sheetStarts = NO_INTS
    private var sheetPlaces = NO_FLOATS
    private var sheetCount = 0

    /** Three corners each, counted from vertex number [first]. They are kept until [toMesh], which puts those nearest to the player first. */
    fun sheetTriangles(corners: IntArray, first: Int, z: Float) {
        if (sheetIndexCount + corners.size > sheetIndices.size) {
            val larger = ArrayPool.shorts(max(4096, sheetIndices.size * 2))
            System.arraycopy(sheetIndices, 0, larger, 0, sheetIndexCount)
            ArrayPool.give(sheetIndices)
            sheetIndices = larger
        }
        if (sheetCount + 1 >= sheetStarts.size) sheetStarts = sheetStarts.copyOf(max(256, sheetStarts.size * 2))
        if (sheetCount == sheetPlaces.size) sheetPlaces = sheetPlaces.copyOf(max(256, sheetPlaces.size * 2))
        sheetPlaces[sheetCount] = z
        for (corner in corners) sheetIndices[sheetIndexCount++] = (first + corner).toShort()
        sheetStarts[++sheetCount] = sheetIndexCount
    }

    /** What stands in front comes first, so that a GPU need not work out leaves that are covered by others. After all else, which covers them without any holes. */
    private fun appendSheets() {
        if (sheetCount == 0) return
        // By rows a twentieth of a tile deep, which is as good as any order among so many
        val order = LongArray(sheetCount) { i -> ((1_000_000L - (sheetPlaces[i] * 20f).toLong()) shl 32) or i.toLong() }
        order.sort()
        if (indexCount + sheetIndexCount > indices.size) growIndices(indexCount + sheetIndexCount)
        for (key in order) {
            val sheet = key.toInt()
            val from = sheetStarts[sheet]
            val length = sheetStarts[sheet + 1] - from
            System.arraycopy(sheetIndices, from, indices, indexCount, length)
            indexCount += length
            if (!hasFarView) continue
            if (farIndexCount + length > farIndices.size) {
                val larger = ArrayPool.shorts(max(farIndexCount + length, max(1024, farIndices.size * 2)))
                System.arraycopy(farIndices, 0, larger, 0, farIndexCount)
                ArrayPool.give(farIndices)
                farIndices = larger
            }
            System.arraycopy(sheetIndices, from, farIndices, farIndexCount, length)
            farIndexCount += length
        }
        sheetIndexCount = 0
        sheetCount = 0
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
        appendSheets()
        if (indexCount == 0) return null
        val total = indexCount + rearIndexCount + farIndexCount
        val mesh = MapMesh(vertexCount, total, *attributes)
        mesh.setVertices(vertices, 0, floatCount)
        if (total > indices.size) growIndices(total)
        rearIndices.copyInto(indices, indexCount, 0, rearIndexCount)
        farIndices.copyInto(indices, total - farIndexCount, 0, farIndexCount)
        mesh.setIndices(indices, 0, total)
        return mesh
    }

    /** Only what is seen from afar, with the vertices that takes. After that no more than [clear] may be done with it. */
    fun keepFarOnly() {
        appendSheets()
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
        rearIndexCount = 0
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
        rearIndexCount = 0
        sheetIndexCount = 0
        sheetCount = 0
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
        private val NO_INTS = IntArray(0)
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
