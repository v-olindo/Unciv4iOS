package com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark

import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DrawStages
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

/** Values of many frames, in milliseconds */
class Samples {
    private var values = FloatArray(256)
    var count = 0
        private set
    private var sum = 0f

    fun add(value: Float) {
        if (count == values.size) values = values.copyOf(count * 2)
        values[count++] = value
        sum += value
    }
    val mean get() = if (count == 0) 0f else sum / count
    fun at(share: Float): Float {
        if (count == 0) return 0f
        val sorted = values.copyOf(count).apply { sort() }
        return sorted[((count - 1) * share).roundToInt()]
    }
}

/**
 *  Frames as in a game: processor and GPU work side by side, nobody waits for anybody without need. This is how fast it is.
 */
class FreeFrames {
    /** From one to the next, no less than the screen allows */
    val intervals = Samples()
    /** In the game's code and OpenGL, without [waits] */
    val processor = Samples()
    /** Until the screen had room for another picture */
    val waits = Samples()
    /** What the GPU says it has worked. Empty if it does not tell. */
    val gpu = Samples()

    val framesPerSecond get() = if (intervals.count == 0) 0f else 1000f / intervals.mean

    fun describe() = "${framesPerSecond.roundToInt()} fps (from frame to frame ${pair(intervals)}), processor ${pair(processor)}, " +
        "GPU ${if (gpu.count == 0) "not told" else pair(gpu)}, waiting for the screen ${pair(waits)}"

    private fun pair(samples: Samples) = "${BenchmarkResults.tenths(samples.at(0.5f))} / ${BenchmarkResults.tenths(samples.at(0.95f))}"
}

/** One look at the default view with some of it left out, see [com.unciv.ui.screens.worldscreen.worldmap.map3d.DrawStages] */
class StageMeasurement(val quality: Map3DQuality, val label: String, val stages: List<DrawStages.Stage>, val repeats: Int) {
    val frames = FreeFrames()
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
    /** The same part again as in a game. What [add] gets is one after the other. */
    val free = FreeFrames()
    private val processor = Samples()

    val frames get() = count
    val seconds get() = totalInterval / 1000

    /**
     *  @param work From the start of the frame until the GPU was done with it
     *  @param interval Since the frame before
     *  @param processor The part of [work] until all was handed to the GPU
     */
    fun add(work: Float, interval: Float, drawCalls: Int, triangles: Int, processor: Float = work) {
        this.processor.add(processor)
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
    val processorMedian get() = processor.at(0.5f)
    /** With all that one waits for the other */
    val framesPerSecond get() = if (totalInterval == 0f) 0f else count * 1000f / totalInterval

    /** Leaves room for a warm phone, which runs slower */
    val holdsFrameRate get() = if (free.intervals.count > 0) free.intervals.at(0.5f) <= SMOOTH_MILLIS && free.intervals.at(0.95f) <= FRAME_MILLIS
        else count > 0 && median <= FRAME_MILLIS * 0.75f && slow <= FRAME_MILLIS

    companion object {
        const val FRAME_MILLIS = 1000f / 30
        /** 60 frames a second, and a little for the inaccuracy of the clock */
        const val SMOOTH_MILLIS = 1000f / 57
    }
}

class BenchmarkResults(val measurements: List<BenchmarkMeasurement>, private val memoryBytes: Map<Map3DQuality, Long>, val device: List<String>, private val idle: List<String> = emptyList(),
                       private val stages: List<StageMeasurement> = emptyList()) {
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
        appendLine("Recommended: $recommended" + if (fastEnough == null) " (no quality holds 60 fps)" else "")
        appendLine("Milliseconds, median / 95th percentile. As in a game: how fast it is, with processor and GPU working side by side; the slower of the two sets the pace.")
        appendLine("One after the other: each frame waits until the GPU is done, twice. The sum of both and of the way between them, never the speed of the game.")
        for (quality in qualities) {
            appendLine()
            appendLine("$quality, about ${megabytes(quality)} MB for 3D textures, buffers and meshes")
            for (it in of(quality))
            {
                appendLine("${it.view.label}: ${it.drawCalls} draw calls, ${it.triangles} triangles")
                if (it.free.intervals.count > 0) appendLine("  as in a game: ${it.free.describe()}, ${it.free.intervals.count} frames")
                appendLine("  one after the other: ${tenths(it.median)} / ${tenths(it.slow)} ms, of it processor ${tenths(it.processorMedian)}, ${it.frames} frames")
            }
            for (it in of(quality)) if (it.parts.isNotEmpty()) appendLine("Triangles, ${it.view.label}: ${it.parts}")
        }
        if (stages.isEmpty()) return@buildString
        appendLine()
        appendLine("What it costs: the default view as in a game, the 3D picture drawn ${stages.maxOf { it.repeats }} times for each frame (one time where it says so), so that nothing rests, with one thing left out at a time")
        for (it in stages) appendLine("${it.quality}, ${it.label}: ${it.frames.describe()}")
    }

    companion object {
        val ORDER = listOf(Map3DQuality.Economy, Map3DQuality.Balanced, Map3DQuality.Full)
        fun tenths(value: Float) = ((value * 10).roundToInt() / 10f).toString()
    }
}
