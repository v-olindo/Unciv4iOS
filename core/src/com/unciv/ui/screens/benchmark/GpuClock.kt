package com.unciv.ui.screens.benchmark

import com.unciv.utils.GpuHints

/**
 *  How long the GPU really works on a frame, as told by the GPU ([GpuHints.hasTimer]). Processor and GPU go on working side by side, unlike with `glFinish`,
 *  which makes one wait for the other and so shows neither how fast the game is nor what holds it up.
 *
 *  Answers come some frames later. If all questions are still open, a frame is left out.
 */
class GpuClock(private val onAnswer: (millis: Float) -> Unit) {
    private val hints = GpuHints.current
    private val queries = if (hints.hasTimer) IntArray(OPEN) { hints.createTimer() } else IntArray(0)
    private var first = 0
    private var open = 0
    private var isRunning = false

    fun begin() {
        if (queries.isEmpty()) return
        while (open > 0) {
            val nanos = hints.timerNanos(queries[first])
            if (nanos < 0) break
            first = (first + 1) % OPEN
            open--
            if (nanos > 0) onAnswer(nanos / 1e6f)
        }
        if (open == OPEN) return
        hints.beginTimer(queries[(first + open) % OPEN])
        isRunning = true
    }

    fun end() {
        if (!isRunning) return
        isRunning = false
        hints.endTimer()
        open++
    }

    /** What is still open belongs to something else than what comes now */
    fun drop() { if (open > 0) { hints.finishTimers(); while (open > 0 && hints.timerNanos(queries[first]) >= 0) { first = (first + 1) % OPEN; open-- } } }

    fun dispose() { for (query in queries) hints.deleteTimer(query) }

    private companion object { const val OPEN = 8 }
}
