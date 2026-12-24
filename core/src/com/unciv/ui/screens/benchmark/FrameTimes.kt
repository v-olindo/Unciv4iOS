package com.unciv.ui.screens.benchmark

import kotlin.math.ceil

/** How long frames took, in milliseconds */
class FrameTimes {
    private var work = FloatArray(256)
    private var intervals = FloatArray(256)
    var count = 0
        private set

    /**
     *  @param work From the start of a frame until the GPU was done with it
     *  @param interval Since the end of the frame before, with all waiting for the screen
     */
    fun add(work: Float, interval: Float) {
        if (count == this.work.size) {
            this.work = this.work.copyOf(count * 2)
            intervals = intervals.copyOf(count * 2)
        }
        this.work[count] = work
        intervals[count++] = interval
    }

    val mean get() = if (count == 0) 0f else (0 until count).sumOf { work[it].toDouble() }.toFloat() / count
    fun workAt(share: Float) = percentile(work, share)
    fun intervalAt(share: Float) = percentile(intervals, share)
    val max get() = workAt(1f)
    val totalSeconds get() = (0 until count).sumOf { intervals[it].toDouble() }.toFloat() / 1000
    fun over(millis: Float) = (0 until count).count { work[it] > millis }
    fun intervalsOver(millis: Float) = (0 until count).count { intervals[it] > millis }

    /** The smallest value that at least this [share] of all are not above */
    private fun percentile(values: FloatArray, share: Float): Float {
        if (count == 0) return 0f
        val sorted = values.copyOf(count).apply { sort() }
        return sorted[(ceil(count * share.toDouble()).toInt() - 1).coerceIn(0, count - 1)]
    }
}
