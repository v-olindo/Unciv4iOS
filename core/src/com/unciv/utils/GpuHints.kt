package com.unciv.utils

/**
 *  What a phone's OpenGL ES can do beyond the functions libGDX hands out. Without an implementation nothing happens, and the picture is the same.
 *  Launchers put theirs in [current] once there is a GL context.
 */
interface GpuHints {
    /**
     *  Nobody will read the depth buffer of the framebuffer that is bound now. To be called after the last thing was drawn into it: a GPU that works tile by tile
     *  keeps depth in the tile, and only writes it to memory, some 6 to 12 MB for each picture on an iPhone 16 Pro, if it is not told that it need not.
     */
    fun dropDepth() {}

    /** Whether the functions below work */
    val hasVertexArrays: Boolean get() = false
    fun createVertexArray(): Int = 0
    /** @param array 0 for the one that everybody uses who knows nothing of these */
    fun bindVertexArray(array: Int) {}
    fun deleteVertexArray(array: Int) {}

    /** Whether the GPU can tell how long it has worked on what is drawn between [beginTimer] and [endTimer], EXT_disjoint_timer_query. Only for measuring. */
    val hasTimer: Boolean get() = false
    fun createTimer(): Int = 0
    fun beginTimer(timer: Int) {}
    fun endTimer() {}
    /** Below 0 while it is not known yet */
    fun timerNanos(timer: Int): Long = -1
    /** Waits until all are known */
    fun finishTimers() { com.badlogic.gdx.Gdx.gl.glFinish() }
    fun deleteTimer(timer: Int) {}

    companion object {
        var current: GpuHints = object : GpuHints {}
    }
}
