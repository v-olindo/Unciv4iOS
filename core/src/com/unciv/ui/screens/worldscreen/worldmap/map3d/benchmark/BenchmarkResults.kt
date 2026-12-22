package com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark

import com.unciv.models.metadata.GameSettings.Map3DQuality
import kotlin.math.roundToInt

/** What the camera does in one part of the benchmark */
enum class BenchmarkView(val label: String) {
    Close("Close up"),
    Default("Default view"),
    Far("Zoomed out"),
    Pan("Panning"),
    Fight("Fight"),
    Wonder("Wonder close-up"),
}

/** How long the frames of one part took. Times are in milliseconds. */
class BenchmarkMeasurement(val quality: Map3DQuality, val view: BenchmarkView) {
    private var works = FloatArray(256)
    private var count = 0
    private var totalInterval = 0f
    var drawCalls = 0
        private set
    var triangles = 0
        private set
    /** What they are spent on */
    var parts = ""

    val frames get() = count
    val seconds get() = totalInterval / 1000

    /**
     *  @param work From the start of the frame until the GPU was done with it
     *  @param interval Since the frame before
     */
    fun add(work: Float, interval: Float, drawCalls: Int, triangles: Int) {
        if (count == works.size) works = works.copyOf(count * 2)
        works[count++] = work
        totalInterval += interval
        this.drawCalls = maxOf(this.drawCalls, drawCalls)
        this.triangles = maxOf(this.triangles, triangles)
    }

    private fun percentile(share: Float): Float {
        if (count == 0) return 0f
        val sorted = works.copyOf(count).apply { sort() }
        return sorted[((count - 1) * share).roundToInt()]
    }
    val median by lazy { percentile(0.5f) }
    val slow by lazy { percentile(0.95f) }
    val framesPerSecond get() = if (totalInterval == 0f) 0f else count * 1000f / totalInterval

    /** Leaves room for a warm phone, which runs slower */
    val holdsFrameRate get() = count > 0 && median <= FRAME_MILLIS * 0.75f && slow <= FRAME_MILLIS

    companion object {
        /** The game shows at most 30 frames per second on a phone */
        const val FRAME_MILLIS = 1000f / 30
    }
}

class BenchmarkResults(val measurements: List<BenchmarkMeasurement>, private val memoryBytes: Map<Map3DQuality, Long>, val device: List<String>, private val idle: List<String> = emptyList()) {
    /** From the cheapest to the best looking */
    val qualities = ORDER.filter { quality -> measurements.any { it.quality == quality } }

    fun of(quality: Map3DQuality) = measurements.filter { it.quality == quality }
    fun megabytes(quality: Map3DQuality) = ((memoryBytes[quality] ?: 0L) / 1048576f).roundToInt()

    /** The best looking one that keeps up everywhere, or `null` if none does */
    val fastEnough: Map3DQuality? = qualities.lastOrNull { quality -> of(quality).all { it.holdsFrameRate } }
    val recommended get() = fastEnough ?: Map3DQuality.Economy

    /** To be sent to somebody, so always in English */
    fun report() = buildString {
        appendLine("3D map benchmark")
        for (line in device) appendLine(line)
        for (line in idle) appendLine(line)
        appendLine("Recommended: $recommended" + if (fastEnough == null) " (no quality holds 30 fps)" else "")
        appendLine("Milliseconds of work per frame, median / 95th percentile, and frames shown per second. 33.3 ms is the limit for 30 fps.")
        for (quality in qualities) {
            appendLine()
            appendLine("$quality, about ${megabytes(quality)} MB for 3D textures, buffers and meshes")
            for (it in of(quality))
                appendLine("${it.view.label}: ${tenths(it.median)} / ${tenths(it.slow)} ms, ${it.framesPerSecond.roundToInt()} fps, " +
                    "${it.drawCalls} draw calls, ${it.triangles} triangles, ${it.frames} frames")
            for (it in of(quality)) if (it.parts.isNotEmpty()) appendLine("Triangles, ${it.view.label}: ${it.parts}")
        }
    }

    companion object {
        val ORDER = listOf(Map3DQuality.Economy, Map3DQuality.Balanced, Map3DQuality.Full)
        fun tenths(value: Float) = ((value * 10).roundToInt() / 10f).toString()
    }
}
