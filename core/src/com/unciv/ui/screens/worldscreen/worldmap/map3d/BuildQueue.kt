package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Builds what the map is made of a little at a time, so that no frame has to wait for it: whatever is drawn stays until its successor is ready.
 *  All of it happens on the render thread, between frames. There is one of these for a scene, for ground and scenery alike.
 */
internal class BuildQueue(private val now: () -> Long = System::nanoTime) {
    interface Job {
        /** Does a little, about a millisecond's worth. @return whether there is more to do */
        fun step(): Boolean
        /** It will not be finished. What it was to build is still wanted. */
        fun abandon()
    }

    /** Nothing is built meanwhile. For when the processor has more important things to do. */
    var isPaused = false
    private var job: Job? = null
    val isBusy get() = job != null

    /**
     *  Goes on with what was begun, then with whatever is [next], as long as there is time left.
     *  @param budget In nanoseconds. A step that was begun in time is finished, so it takes a little longer.
     *  @param next Asked whenever something is finished, as what matters most may have changed
     */
    fun work(budget: Long, next: () -> Job?) {
        if (isPaused) return
        val deadline = now() + budget
        do {
            val current = job ?: next() ?: break
            job = current
            val isUnfinished = try {
                current.step()
            } catch (ex: Throwable) {
                job = null
                current.abandon()
                throw ex
            }
            if (!isUnfinished) job = null
        } while (now() < deadline)
    }

    /** To be called before anything changes that a job may be looking at */
    fun abandon() {
        val current = job ?: return
        job = null
        current.abandon()
    }
}
