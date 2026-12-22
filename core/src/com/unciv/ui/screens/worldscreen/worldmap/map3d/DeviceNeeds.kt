package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.utils.BufferUtils

/**
 *  What the 3D map needs of a device beyond what GLES 2 promises. It uses no extensions.
 *
 *  Not listed as they are promised: 8 textures per fragment, 8 vertex attributes and varyings, 128 vertex uniforms, sides of textures with a power of two.
 */
class DeviceNeeds(
    /** Value of a GL limit */
    limit: (Int) -> Int,
    /** Bits of a number in fragment shaders, or `null` if the platform does not tell */
    private val fragmentBits: Int?
) {
    class Need(val name: String, val needed: Int, val actual: Int?) {
        /** What cannot be asked counts as met: a shader that fails to compile is noticed anyway */
        val isMet get() = actual == null || actual >= needed
        override fun toString() = "$name: needs $needed, has ${actual ?: "unknown"}, ${if (isMet) "met" else "NOT MET"}"
    }

    val all = listOf(
        // Fog of war flattens unexplored land, and woods make way for units
        Need("vertex textures", 2, limit(GL20.GL_MAX_VERTEX_TEXTURE_IMAGE_UNITS)),
        Need("textures in all", 10, limit(GL20.GL_MAX_COMBINED_TEXTURE_IMAGE_UNITS)),
        Need("texture size", 2048, limit(GL20.GL_MAX_TEXTURE_SIZE)),
        Need("fragment uniforms", 24, limit(GL20.GL_MAX_FRAGMENT_UNIFORM_VECTORS)),
        // World coordinates do not fit into mediump
        Need("exact fragments (bits)", 23, fragmentBits)
    )
    val unmet get() = all.filter { !it.isMet }

    /** Call before anything is made */
    fun check() {
        if (unmet.isNotEmpty()) throw UnsupportedOperationException("This device lacks: " + unmet.joinToString("; "))
    }

    companion object {
        fun ofThisDevice() = DeviceNeeds(::limit, fragmentBits())

        private fun limit(code: Int): Int {
            val out = BufferUtils.newIntBuffer(16) // GLES wants room for all sorts of answers
            Gdx.gl.glGetIntegerv(code, out)
            return out.get(0)
        }

        private fun fragmentBits(): Int? = try {
            val range = BufferUtils.newIntBuffer(16)
            val precision = BufferUtils.newIntBuffer(16)
            Gdx.gl.glGetShaderPrecisionFormat(GL20.GL_FRAGMENT_SHADER, GL20.GL_HIGH_FLOAT, range, precision)
            precision.get(0)
        } catch (ex: Throwable) { // desktop
            null
        }
    }
}
