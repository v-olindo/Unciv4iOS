package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.badlogic.gdx.utils.NumberUtils

/** Growable vertex and index arrays that turn into a static [Mesh] */
internal class MeshWriter(private val floatsPerVertex: Int) {
    private var vertices = FloatArray(1024 * floatsPerVertex)
    private var indices = ShortArray(4096)
    private var floatCount = 0
    private var indexCount = 0
    val vertexCount get() = floatCount / floatsPerVertex

    /** Indices are 16 bit, so a mesh has room for only so much */
    fun hasRoomFor(extraVertices: Int) = vertexCount + extraVertices <= MAX_VERTICES

    fun put(value: Float) {
        if (floatCount == vertices.size) vertices = vertices.copyOf(vertices.size * 2)
        vertices[floatCount++] = value
    }

    fun index(vertex: Int) {
        if (indexCount == indices.size) indices = indices.copyOf(indices.size * 2)
        indices[indexCount++] = vertex.toShort()
    }

    fun triangle(a: Int, b: Int, c: Int) {
        index(a)
        index(b)
        index(c)
    }

    fun toMesh(vararg attributes: VertexAttribute): Mesh? {
        if (indexCount == 0) return null
        val mesh = Mesh(true, vertexCount, indexCount, *attributes)
        mesh.setVertices(vertices, 0, floatCount)
        mesh.setIndices(indices, 0, indexCount)
        return mesh
    }

    companion object {
        private const val MAX_VERTICES = 65000

        fun packBytes(r: Float, g: Float, b: Float, a: Float): Float =
            NumberUtils.intToFloatColor((byte(a) shl 24) or (byte(b) shl 16) or (byte(g) shl 8) or byte(r))

        private fun byte(value: Float) = (value * 255 + 0.5f).toInt().coerceIn(0, 255)

        fun position() = VertexAttribute(Usage.Position, 3, "a_position")
        fun bytes(name: String) = VertexAttribute(Usage.Generic, 4, GL20.GL_UNSIGNED_BYTE, true, name)
        fun floats(count: Int, name: String) = VertexAttribute(Usage.Generic, count, name)
    }
}
