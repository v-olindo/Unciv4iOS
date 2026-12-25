package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.glutils.GLFrameBuffer
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.BufferUtils
import com.unciv.ui.components.fonts.Fonts

/**
 *  How much there is of what Java's collector does not free: whoever makes one of these has to dispose of it. And of Java's own memory.
 *  Known on every platform and however the benchmark was started, except what is marked.
 */
class MemoryState private constructor() {
    init {
        // On iOS what a WeakReference has pointed to is only freed by the third, see MemoryCare
        repeat(3) { System.gc() }
        // The game does so with the next frame
        Fonts.freeUnused()
    }

    val meshes = Mesh.getManagedStatus().sumOfNumbers()
    val shaders = ShaderProgram.getNumManagedShaderPrograms()
    val framebuffers = GLFrameBuffer.getManagedStatus(StringBuilder()).toString().sumOfNumbers()
    /** Those that come from files or are kept in memory as well, as the pages of fonts are */
    val managedTextures = Texture.getNumManagedTextures()
    /** Only when launched with a benchmark, see [GpuMemory] */
    val textures = GpuMemory.current?.textureCount
    val gpuBytes = GpuMemory.current?.run { textureBytes + meshBytes + renderbufferBytes }
    /** libGDX's own copies of the meshes above all. Not the pixels of a Pixmap, which libGDX does not count. */
    val nativeBytes = BufferUtils.getAllocatedBytesUnsafe().toLong()
    /** In use, after collecting */
    val heapBytes: Long
    /** What Java has taken from the system, whether it is in use or not. To the system all of it is the app's. */
    val heapTakenBytes: Long
    /** All that the system counts against the app, where it says so */
    val footprintBytes: Long?

    init {
        val runtime = Runtime.getRuntime()
        heapBytes = runtime.totalMemory() - runtime.freeMemory()
        heapTakenBytes = runtime.totalMemory()
        footprintBytes = BenchmarkProbe.ask { footprintBytes() }
    }

    /** By name. The counts first, then megabytes. */
    fun values(): Map<String, Double> {
        val values = linkedMapOf("liveMeshes" to meshes.toDouble(), "liveShaders" to shaders.toDouble(), "liveFramebuffers" to framebuffers.toDouble(),
            "liveManagedTextures" to managedTextures.toDouble())
        textures?.let { values["liveTextures"] = it.toDouble() }
        values["nativeBuffersMB"] = nativeBytes / MEGABYTE
        gpuBytes?.let { values["gpuMB"] = it / MEGABYTE }
        values["heapMB"] = heapBytes / MEGABYTE
        values["heapTakenMB"] = heapTakenBytes / MEGABYTE
        footprintBytes?.let {
            values["footprintMB"] = it / MEGABYTE
            // To tell the collector's growth from everybody else's
            values["outsideJavaMB"] = (it - heapTakenBytes) / MEGABYTE
        }
        return values
    }

    companion object {
        private const val MEGABYTE = 1048576.0

        fun now() = MemoryState()

        /** libGDX tells some of these only as "Managed meshes/app: { 12 }" */
        private fun String.sumOfNumbers() = Regex("\\d+").findAll(substringAfter('{', "")).sumOf { it.value.toInt() }

        /** By how much it has to grow with each round to be a leak. Objects by one; the others have to be more than what varies. */
        private val LEAST = mapOf("liveMeshes" to 1.0, "liveShaders" to 1.0, "liveFramebuffers" to 1.0, "liveManagedTextures" to 1.0, "liveTextures" to 1.0, "nativeBuffersMB" to 0.5, "gpuMB" to 1.0, "heapTakenMB" to 15.0, "outsideJavaMB" to 10.0)
        /** Before this round things are still being loaded that stay for good */
        const val FIRST_ROUND = 2
        /** So many are needed to tell something that grows each time from something that has changed once */
        const val ROUNDS = 4

        /**
         *  @param rounds [values] at rest after each round, from the first on
         *  @return what has grown after every single round from [FIRST_ROUND] on, for people. What Java has in use is left out: it varies, and what it
         *  holds on to shows in the others.
         *  @param judgesFootprint Only where the system counts it as on a phone. On desktop it grows for minutes, as Java and the C library keep what they had.
         */
        fun findLeaks(rounds: List<Map<String, Double>>, judgesFootprint: Boolean): List<String> {
            if (rounds.size < ROUNDS) return emptyList()
            val settled = rounds.drop(FIRST_ROUND - 1)
            return LEAST.filterKeys { judgesFootprint || it != "heapTakenMB" && it != "outsideJavaMB" }.mapNotNull { (name, least) ->
                val values = settled.mapNotNull { it[name] }
                if (values.size < settled.size || values.zipWithNext().any { (before, after) -> after - before < least }) null
                else "$name ${values.joinToString(", ") { BenchmarkReport.number(it).toString() }}"
            }
        }
    }
}
