package com.unciv.ui.screens.benchmark

import kotlin.math.ceil

/** How long frames took, in milliseconds */
class FrameTimes {
    private var work = FloatArray(256)
    private var intervals = FloatArray(256)
    private var processor = FloatArray(256)
    private var garbage = FloatArray(256)
    var count = 0
        private set

    /**
     *  @param work From the start of a frame until the GPU was done with it
     *  @param interval Since the end of the frame before, with all waiting for the screen
     *  @param processor The part of [work] until the last command had been handed to the GPU. The rest is waiting for the GPU, which was busy with the frame
     *      while it was still being handed over, so that rest is the least it needs.
     *  @param garbage Java objects made, in KB; below 0 if nobody knows
     */
    fun add(work: Float, interval: Float, processor: Float = work, garbage: Float = -1f) {
        if (count == this.work.size) {
            this.work = this.work.copyOf(count * 2)
            intervals = intervals.copyOf(count * 2)
            this.processor = this.processor.copyOf(count * 2)
            this.garbage = this.garbage.copyOf(count * 2)
        }
        this.work[count] = work
        this.processor[count] = processor
        this.garbage[count] = garbage
        intervals[count++] = interval
    }

    val mean get() = if (count == 0) 0f else (0 until count).sumOf { work[it].toDouble() }.toFloat() / count
    fun workAt(share: Float) = percentile(work, share)
    fun processorAt(share: Float) = percentile(processor, share)
    /** `null` if nobody knows */
    fun garbageAt(share: Float) = percentile(garbage, share).takeIf { it >= 0f }
    fun intervalAt(share: Float) = percentile(intervals, share)
    val max get() = workAt(1f)
    val totalSeconds get() = (0 until count).sumOf { intervals[it].toDouble() }.toFloat() / 1000
    fun over(millis: Float) = (0 until count).count { work[it] > millis }
    fun intervalsOver(millis: Float) = (0 until count).count { intervals[it] > millis }

    /** What the GPU says it has worked on a frame. The answers come later, so they are not those of the same frames as the rest. */
    private var gpu = FloatArray(64)
    var gpuCount = 0
        private set
    fun addGpu(millis: Float) {
        if (gpuCount == gpu.size) gpu = gpu.copyOf(gpuCount * 2)
        gpu[gpuCount++] = millis
    }
    /** `null` if it does not tell */
    fun gpuAt(share: Float) = if (gpuCount == 0) null else gpu.copyOf(gpuCount).apply { sort() }[((gpuCount - 1) * share).toInt()]

    /** The smallest value that at least this [share] of all are not above */
    private fun percentile(values: FloatArray, share: Float): Float {
        if (count == 0) return 0f
        val sorted = values.copyOf(count).apply { sort() }
        return sorted[(ceil(count * share.toDouble()).toInt() - 1).coerceIn(0, count - 1)]
    }
}
