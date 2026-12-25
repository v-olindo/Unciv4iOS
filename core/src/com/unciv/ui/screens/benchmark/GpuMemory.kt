package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import java.nio.Buffer
import java.nio.IntBuffer

/**
 *  Adds up what the game asks OpenGL to keep: textures, buffers of meshes, buffers to draw into. Not what the driver makes of it, which may keep copies.
 *  Has to be there before the first texture, so it is only used when the game was launched with a benchmark, see [installIfRequested].
 */
internal class GpuMemory private constructor(private val gl: GL20) : GL20 by gl {
    private val textures = HashMap<Int, IntArray>()
    private val buffers = HashMap<Int, Int>()
    private val renderbuffers = HashMap<Int, Int>()
    private val boundTextures = HashMap<Int, Int>()
    private val boundBuffers = HashMap<Int, Int>()
    private var unit = GL20.GL_TEXTURE0
    private var boundRenderbuffer = 0

    val textureBytes get() = textures.values.sumOf { levels -> levels.sumOf { it.toLong() } }
    val meshBytes get() = buffers.values.sumOf { it.toLong() }
    val renderbufferBytes get() = renderbuffers.values.sumOf { it.toLong() }
    val textureCount get() = textures.size

    override fun glActiveTexture(texture: Int) { unit = texture; gl.glActiveTexture(texture) }
    override fun glBindTexture(target: Int, texture: Int) {
        if (target == GL20.GL_TEXTURE_2D) boundTextures[unit] = texture
        gl.glBindTexture(target, texture)
    }

    private fun setLevel(target: Int, level: Int, bytes: Int) {
        val texture = boundTextures[unit] ?: return
        if (target == GL20.GL_TEXTURE_2D && texture != 0 && level < LEVELS) textures.getOrPut(texture) { IntArray(LEVELS) }[level] = bytes
    }

    override fun glTexImage2D(target: Int, level: Int, internalformat: Int, width: Int, height: Int, border: Int, format: Int, type: Int, pixels: Buffer?) {
        setLevel(target, level, width * height * bytesPerPixel(format, type))
        gl.glTexImage2D(target, level, internalformat, width, height, border, format, type, pixels)
    }

    override fun glCompressedTexImage2D(target: Int, level: Int, internalformat: Int, width: Int, height: Int, border: Int, imageSize: Int, data: Buffer?) {
        setLevel(target, level, imageSize)
        gl.glCompressedTexImage2D(target, level, internalformat, width, height, border, imageSize, data)
    }

    override fun glGenerateMipmap(target: Int) {
        val levels = boundTextures[unit]?.let { textures[it] }
        if (target == GL20.GL_TEXTURE_2D && levels != null) for (i in 1 until LEVELS) levels[i] = levels[i - 1] / 4
        gl.glGenerateMipmap(target)
    }

    override fun glDeleteTexture(texture: Int) { textures.remove(texture); gl.glDeleteTexture(texture) }
    override fun glDeleteTextures(n: Int, textures: IntBuffer) {
        for (i in 0 until n) this.textures.remove(textures.get(textures.position() + i))
        gl.glDeleteTextures(n, textures)
    }

    override fun glBindBuffer(target: Int, buffer: Int) { boundBuffers[target] = buffer; gl.glBindBuffer(target, buffer) }
    override fun glBufferData(target: Int, size: Int, data: Buffer?, usage: Int) {
        boundBuffers[target]?.let { if (it != 0) buffers[it] = size }
        gl.glBufferData(target, size, data, usage)
    }
    override fun glDeleteBuffer(buffer: Int) { buffers.remove(buffer); gl.glDeleteBuffer(buffer) }
    override fun glDeleteBuffers(n: Int, buffers: IntBuffer) {
        for (i in 0 until n) this.buffers.remove(buffers.get(buffers.position() + i))
        gl.glDeleteBuffers(n, buffers)
    }

    override fun glBindRenderbuffer(target: Int, renderbuffer: Int) { boundRenderbuffer = renderbuffer; gl.glBindRenderbuffer(target, renderbuffer) }
    override fun glRenderbufferStorage(target: Int, internalformat: Int, width: Int, height: Int) {
        renderbuffers[boundRenderbuffer] = width * height * (if (internalformat == GL20.GL_DEPTH_COMPONENT16) 2 else 4)
        gl.glRenderbufferStorage(target, internalformat, width, height)
    }
    override fun glDeleteRenderbuffer(renderbuffer: Int) { renderbuffers.remove(renderbuffer); gl.glDeleteRenderbuffer(renderbuffer) }
    override fun glDeleteRenderbuffers(n: Int, renderbuffers: IntBuffer) {
        for (i in 0 until n) this.renderbuffers.remove(renderbuffers.get(renderbuffers.position() + i))
        gl.glDeleteRenderbuffers(n, renderbuffers)
    }

    companion object {
        private const val LEVELS = 14
        var current: GpuMemory? = null
            private set

        private fun bytesPerPixel(format: Int, type: Int) = when {
            type != GL20.GL_UNSIGNED_BYTE && type != GL20.GL_FLOAT -> 2 // the packed ones and 16 bit depth
            else -> when (format) {
                GL20.GL_ALPHA, GL20.GL_LUMINANCE -> 1
                GL20.GL_LUMINANCE_ALPHA -> 2
                GL20.GL_RGB -> 3
                else -> 4
            } * (if (type == GL20.GL_FLOAT) 4 else 1)
        }

        /** To be called before anything is drawn or loaded */
        fun installIfRequested() {
            if (current != null || BenchmarkProbe.ask { launchRequest() } == null) return
            val memory = GpuMemory(Gdx.gl20)
            // The first is where the profiler takes it from, the others are what everybody uses
            Gdx.graphics.gL20 = memory
            Gdx.gl20 = memory
            Gdx.gl = memory
            current = memory
        }
    }
}
