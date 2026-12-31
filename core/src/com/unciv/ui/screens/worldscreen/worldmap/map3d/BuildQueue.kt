package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** How long building may take in one frame, in nanoseconds */
object BuildBudget {
    /** Of the 8.3 ms between two frames at 120 a second. Longer, and each frame in which something is built comes too late. */
    const val USUAL = 2_000_000L
    const val USUAL_FLYING = 4_000_000L
    const val MOST = 10_000_000L
    /** While the map is being filled for the first time, that matters more than smooth movement */
    const val SETTLING = 40_000_000L
    const val MOST_SETTLING = 600_000_000L
    /** While something in view is missing and the map rests, which it does often enough in the middle of a gesture. Waves and units go on moving meanwhile. */
    const val FILLING = 12_000_000L

    /**
     *  As much time as drawing takes while the map fills, or a slow device would take ages. Later on a little more where drawing is slow, but never much:
     *  the time since the last frame may have been a long rest, or the turn of the others.
     *  Nobody minds a few long frames while the map fills and nothing moves ([isStill]), and it is over sooner: the less often it is drawn meanwhile, the better.
     *  @param isFilling Something in view is missing. A quick device takes some two thirds of its time for it, a slow one as much as for settling.
     *  @param isFlying The view is on its way to somewhere else by itself. No finger is on it, so it need not be quite as smooth.
     *  @param sinceLastFrame What building took of it is [lastBuild]
     */
    fun of(sinceLastFrame: Long, lastBuild: Long, isSettling: Boolean, isStill: Boolean = false, isFlying: Boolean = false, isFilling: Boolean = false): Long {
        val drawing = sinceLastFrame - lastBuild
        if (isFlying) return (drawing / 2).coerceIn(USUAL_FLYING, SETTLING)
        if (isFilling && !isSettling) return (drawing.coerceAtMost(MOST_SETTLING) * 2).coerceIn(FILLING, MOST_SETTLING)
        return if (isSettling) (drawing.coerceIn(SETTLING, MOST_SETTLING) * (if (isStill) 2 else 1)).coerceAtMost(MOST_SETTLING) else (drawing / 4).coerceIn(USUAL, MOST)
    }
}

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

    private var job: Job? = null
    val isBusy get() = job != null

    /**
     *  Goes on with what was begun, then with whatever is [next], as long as there is time left.
     *  @param budget In nanoseconds. A step that was begun in time is finished, so it takes a little longer.
     *  @param next Asked whenever something is finished, as what matters most may have changed
     */
    fun work(budget: Long, next: () -> Job?) {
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
