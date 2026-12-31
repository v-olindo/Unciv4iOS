package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Gdx
import com.unciv.UncivGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DrawStages
import com.unciv.utils.Log
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.roundToInt

/**
 *  Watches the frames of a normal game, for the small display that Options > Display > "Show frame rate" puts on the screen, and writes down what it has seen
 *  into the folder of the [benchmark][BenchmarkProbe.folder] whenever the game goes to the background or the display is switched off.
 *
 *  Frames are only drawn when something moves. Time in which none was wanted is no slow frame: [REST_MILLIS].
 *  Costs two looks at the clock per frame and makes no garbage, but for the text twice a second. Where the GPU has a clock ([GpuClock]) it is asked for each frame,
 *  elsewhere everything waits for it every 240 frames.
 */
class FrameMeter {
    private val recent = FloatArray(240)
    private var recentCount = 0
    private val sorted = FloatArray(recent.size)
    /** Half milliseconds, the last one for all that is longer */
    private val intervals = IntArray(BUCKETS)
    private val processor = IntArray(BUCKETS)

    private var lastStart = 0L
    private var lastEnd = 0L
    private var begun = 0L
    private var lastProcessor = 0f
    var count = 0
        private set
    private var movingNanos = 0L
    private var worst = 0f
    private var gpuMillis = 0f
    private var gpuWorst = 0f
    private var gpuLooks = 0
    private val gpu = IntArray(BUCKETS)
    private val waits = IntArray(BUCKETS)
    private var windowWait = 0f
    /** Only made once there is something to be watched, on the render thread */
    private var clock: GpuClock? = null
    private var isClockTold = false

    private class Hitch(val at: Float, val millis: Float, val processor: Float, val collections: Int, val doing: String)
    private val hitches = ArrayList<Hitch>()
    private var hitchCount = 0

    /** What the game is doing in this frame besides drawing. The last to tell is what is written down if it takes long. */
    var doing = ""

    /** Every second frame is left out on purpose, see [FramePacing.rate][com.unciv.utils.FramePacing.rate]. These are counted, but say nothing about how fast it could be. */
    var isResting = false
    private var restCount = 0

    /** @param now In nanoseconds, when a frame begins
     *  @param collections How often Java has collected garbage so far
     *  @return how long the last one was on the screen in milliseconds, 0 if nobody wanted another right after it */
    fun begin(now: Long, collections: Int = 0): Float {
        if (begun == 0L) begun = now
        var interval = 0f
        if (isResting) restCount++
        else if (lastEnd != 0L && now - lastEnd < REST_MILLIS * 1_000_000L) {
            interval = (now - lastStart) / 1e6f
            recent[recentCount++ % recent.size] = interval
            intervals[bucketOf(interval)]++
            processor[bucketOf(lastProcessor)]++
            waits[bucketOf(windowWait)]++
            count++
            movingNanos += now - lastStart
            if (interval > worst) worst = interval
            if (interval > HITCH_MILLIS) {
                hitchCount++
                if (hitches.size < MOST_HITCHES) hitches.add(Hitch((lastStart - begun) / 1e9f, interval, lastProcessor, collections - lastCollections, lastDoing))
            }
        }
        lastCollections = collections
        lastStart = now
        doing = ""
        return interval
    }
    private var lastCollections = 0
    private var lastDoing = ""

    /** @param now When all of it has been handed to the GPU */
    fun end(now: Long) {
        lastEnd = now
        lastProcessor = (now - lastStart) / 1e6f
        lastDoing = doing
    }

    /** What the GPU itself says it has worked on a frame */
    fun noteGpuClock(millis: Float) {
        if (!isClockTold) {
            isClockTold = true
            gpuMillis = 0f
            gpuLooks = 0
            gpuWorst = 0f
        }
        gpuMillis += millis
        gpuLooks++
        gpu[bucketOf(millis)]++
        if (millis > gpuWorst) gpuWorst = millis
    }

    /** @param waited In milliseconds from [end] until the GPU was done */
    fun noteGpu(now: Long, waited: Float) {
        lastEnd = now
        gpuMillis += waited
        gpuLooks++
        if (waited > gpuWorst) gpuWorst = waited
    }

    private fun bucketOf(millis: Float) = (millis * 2).toInt().coerceIn(0, BUCKETS - 1)

    /** The value that at least this [share] of all are not above */
    private fun percentile(buckets: IntArray, share: Float): Float {
        val wanted = buckets.sum() * share
        var seen = 0
        for (i in buckets.indices) {
            seen += buckets[i]
            if (seen >= wanted) return (i + 1) / 2f
        }
        return BUCKETS / 2f
    }

    /** Of the last few seconds: frames a second, the same for the slowest hundredth, the longest frame, the share of the processor */
    fun describeRecent(): String {
        val shown = minOf(recentCount, recent.size)
        if (shown == 0) return "-"
        System.arraycopy(recent, 0, sorted, 0, shown)
        sorted.sort(0, shown)
        var sum = 0f
        for (i in 0 until shown) sum += sorted[i]
        val slow = sorted[((shown * 0.99f).toInt()).coerceAtMost(shown - 1)]
        if (isResting) return "at rest: ${com.unciv.utils.FramePacing.RESTING} fps\nCPU ${tenths(lastProcessor)} ms"
        val gpu = if (gpuLooks == 0) "" else "  GPU ${if (isClockTold) "" else "+"}${tenths(gpuMillis / gpuLooks)}"
        return "${(1000 * shown / sum).roundToInt()} fps  1% low ${(1000 / slow).roundToInt()}  worst ${tenths(sorted[shown - 1])} ms\nCPU ${tenths(lastProcessor)} ms$gpu"
    }

    /** All since it was switched on, for a file */
    fun report(facts: Map<String, String>): String = buildString {
        appendLine("Frames of a normal game, in milliseconds. Only while something moved.")
        for ((name, value) in facts) appendLine("$name: $value")
        appendLine("frames: $count in ${tenths(movingNanos / 1e9f)} s, ${if (movingNanos == 0L) 0 else (count * 1e9 / movingNanos).roundToInt()} a second on average")
        appendLine("not counted: $restCount at half the rate, while only waves and the like moved")
        for ((name, buckets) in listOf("from frame to frame" to intervals, "processor" to processor, "of it waiting for the screen" to waits) + (if (isClockTold) listOf("GPU, by its own clock" to gpu) else emptyList()))
            appendLine("$name: " + listOf(0.5f, 0.9f, 0.95f, 0.99f, 0.999f).joinToString { "p${tenths(it * 100)} ${percentile(buckets, it)}" })
        appendLine("worst: ${tenths(worst)}")
        if (isClockTold) appendLine("GPU: ${tenths(gpuMillis / gpuLooks)} on average, at most ${tenths(gpuWorst)}, $gpuLooks frames")
        else appendLine("waiting for the GPU after the processor was done: ${if (gpuLooks == 0) "not measured" else "${tenths(gpuMillis / gpuLooks)} on average, at most ${tenths(gpuWorst)}, asked $gpuLooks times"}")
        appendLine("longer than $HITCH_MILLIS: $hitchCount" + if (hitchCount > hitches.size) ", the first ${hitches.size}:" else "")
        for (hitch in hitches) appendLine("  at ${tenths(hitch.at)} s: ${tenths(hitch.millis)}, processor ${tenths(hitch.processor)}" +
            (if (hitch.collections > 0) ", collected garbage" else "") + (if (hitch.doing.isEmpty()) "" else ", ${hitch.doing}"))
        appendLine("histogram, from frame to frame: " + intervals.indices.filter { intervals[it] > 0 }.joinToString(" ") { "${it / 2f}:${intervals[it]}" })
    }

    private fun tenths(value: Float) = BenchmarkReport.tenths(value)

    companion object {
        /** The next frame begins right after the last one if it is wanted. Nothing was if it did not come for so long. */
        const val REST_MILLIS = 100
        /** Two frames missed at 60 a second, five at 120 */
        const val HITCH_MILLIS = 34f
        private const val BUCKETS = 500
        private const val MOST_HITCHES = 400
        private const val GPU_EVERY = 240

        /** `null` while nobody wants to know */
        var current: FrameMeter? = null
            private set

        fun switch(isOn: Boolean) {
            if (isOn == (current != null)) return
            if (!isOn) save()
            if (!isOn) current?.clock?.dispose()
            current = if (isOn) FrameMeter() else null
        }

        /** Draws a frame, and watches if somebody wants to know */
        inline fun watch(render: () -> Unit) {
            val meter = current ?: return render()
            meter.start()
            render()
            meter.finish()
        }

        fun note(what: String) { current?.doing = what }

        /** To be called when the game may be ended soon */
        fun save() {
            val meter = current ?: return
            if (meter.count == 0) return
            try {
                val folder = BenchmarkProbe.ask { folder() } ?: UncivGame.Current.files.getLocalFile("Benchmarks")
                val facts = linkedMapOf(
                    "date" to SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(Date()),
                    "commit" to (BenchmarkProbe.current.commit ?: "unknown"),
                    "quality" to UncivGame.Current.settings.map3dQuality.name,
                    "pixels" to "${Gdx.graphics.backBufferWidth}x${Gdx.graphics.backBufferHeight}"
                )
                BenchmarkProbe.ask { device() }?.let(facts::putAll)
                BenchmarkProbe.ask { thermalState() }?.let { facts["thermal state"] = it }
                BenchmarkProbe.ask { collector() }?.forEach { facts[it.key] = it.value.toString() }
                facts["low power mode"] = com.unciv.utils.Display.isLowPowerMode().toString()
                folder.mkdirs()
                folder.child(meter.file).writeString(meter.report(facts), false, Charsets.UTF_8.name())
            } catch (ex: Exception) {
                Log.error("Could not write what the frames were like", ex)
            }
        }
    }

    private val file = "frames-${SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())}.txt"

    @PublishedApi internal fun start() {
        begin(System.nanoTime(), UncivGame.Current.getGcCount())
        DrawStages.windowWaitNanos = 0L
        val clock = clock ?: GpuClock(::noteGpuClock).also { clock = it }
        clock.begin()
    }

    @PublishedApi internal fun finish() {
        clock?.end()
        windowWait = DrawStages.windowWaitNanos / 1e6f
        end(System.nanoTime())
        if (isClockTold || count == 0 || count % GPU_EVERY != 0) return
        val start = System.nanoTime()
        Gdx.gl.glFinish()
        val now = System.nanoTime()
        noteGpu(now, (now - start) / 1e6f)
    }
}
