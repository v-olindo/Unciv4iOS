package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.unciv.utils.GpuHints

/**
 *  A mesh that is filled once and drawn many times. Where the GPU can remember how its vertices are laid out ([GpuHints.hasVertexArrays]), drawing it takes
 *  3 calls to OpenGL. libGDX's own way on OpenGL ES 2 takes 4 and another 3 for each attribute, which was 70% of all calls of a frame.
 */
internal class MapMesh(maxVertices: Int, maxIndices: Int, vararg attributes: VertexAttribute) : Mesh(true, maxVertices, maxIndices, *attributes) {
    /** Attributes have other places in each shader, so there is an array for each. Few meshes are drawn with more than two. */
    private var programs = IntArray(2)
    private var arrays = IntArray(2)
    private var count = 0
    private var knownShaders = shaderGeneration

    override fun render(shader: ShaderProgram, primitiveType: Int, offset: Int, count: Int, autoBind: Boolean) {
        val hints = GpuHints.current
        if (count == 0 || numIndices == 0) return
        if (!autoBind || !hints.hasVertexArrays) return super.render(shader, primitiveType, offset, count, autoBind)
        hints.bindVertexArray(arrayFor(shader, hints))
        Gdx.gl.glDrawElements(primitiveType, count, GL20.GL_UNSIGNED_SHORT, offset * 2)
        // Whatever comes next may know nothing of arrays and would write into this one
        hints.bindVertexArray(0)
    }

    private fun arrayFor(shader: ShaderProgram, hints: GpuHints): Int {
        // A new shader may have the number of one that is gone
        if (knownShaders != shaderGeneration) forget()
        for (i in 0 until count) if (programs[i] == shader.handle) return arrays[i]
        val array = hints.createVertexArray()
        hints.bindVertexArray(array)
        bind(shader) // also hands over what is not on the GPU yet
        hints.bindVertexArray(0)
        unbind(shader)
        if (count == programs.size) {
            programs = programs.copyOf(count * 2)
            arrays = arrays.copyOf(count * 2)
        }
        programs[count] = shader.handle
        arrays[count++] = array
        return array
    }

    private fun forget() {
        for (i in 0 until count) GpuHints.current.deleteVertexArray(arrays[i])
        count = 0
        knownShaders = shaderGeneration
    }

    // After these the buffers have to be bound once more to be filled
    override fun setVertices(vertices: FloatArray): Mesh { forget(); return super.setVertices(vertices) }
    override fun setVertices(vertices: FloatArray, offset: Int, count: Int): Mesh { forget(); return super.setVertices(vertices, offset, count) }
    override fun updateVertices(targetOffset: Int, source: FloatArray, sourceOffset: Int, count: Int): Mesh { forget(); return super.updateVertices(targetOffset, source, sourceOffset, count) }
    override fun setIndices(indices: ShortArray): Mesh { forget(); return super.setIndices(indices) }
    override fun setIndices(indices: ShortArray, offset: Int, count: Int): Mesh { forget(); return super.setIndices(indices, offset, count) }

    override fun dispose() {
        forget()
        super.dispose()
    }

    companion object {
        private var shaderGeneration = 0
        /** To be called when shaders have been freed */
        fun shadersChanged() { shaderGeneration++ }
    }
}
