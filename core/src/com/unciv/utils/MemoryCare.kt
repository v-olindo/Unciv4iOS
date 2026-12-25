package com.unciv.utils

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.Timer
import com.unciv.UncivGame
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DView

/**
 *  Asks for old games to be collected at moments when that frees much and nobody minds a pause: once another game or the main menu is there.
 *
 *  Only for iOS, whose collector never moves anything. What it finds dead late lies between what has been made since, in pieces too small to go back
 *  to the system, see "What Java's collector does on iOS" in docs/ios-port/Benchmark.md. Elsewhere nothing happens.
 */
object MemoryCare {
    /** Collects everything that is dead and takes as long as it needs. Set by the platform. */
    var collector: (() -> Unit)? = null

    var collections = 0
        private set
    var longestMillis = 0f
        private set

    fun collect() {
        val collector = collector ?: return
        val start = System.nanoTime()
        collector()
        collections++
        longestMillis = maxOf(longestMillis, (System.nanoTime() - start) / 1e6f)
    }

    /** The system wants memory back. From any thread. */
    fun memoryIsShort() {
        Gdx.app?.postRunnable {
            // The land that is being looked at would only have to be built again
            if (UncivGame.isCurrentInitialized() && UncivGame.Current.screen !is WorldScreen) Map3DView.trimMemory()
            collect()
            collectSoon()
        }
    }

    private var asked = 0

    /**
     *  Not at once: whatever has opened the new screen is still at work and holds on to the old one. And again once the threads that worked for it have ended
     *  ([Dispatcher.setIdleSeconds]). That takes three: RoboVM keeps whatever a WeakReference points to, and all it refers to, for two collections after its
     *  death. The first clears the reference, the second finds that there is no other, and the third frees the memory (`finalizeObject` in its memory.c).
     *  The listeners of the EventBus are such, and refer to the screen, and that to the game.
     */
    fun collectSoon() {
        if (collector == null) return
        val number = ++asked
        inFrames(FIRST_AFTER) {
            if (number != asked) return@inFrames
            collect()
            for (seconds in AFTER_THREADS_ENDED) Timer.schedule(object : Timer.Task() {
                override fun run() { if (number == asked) collect() }
            }, seconds)
        }
    }

    private fun inFrames(frames: Int, action: () -> Unit) {
        Gdx.app.postRunnable { if (frames <= 1) action() else inFrames(frames - 1, action) }
    }

    private const val FIRST_AFTER = 4
    const val IDLE_SECONDS = 1L
    private val AFTER_THREADS_ENDED = floatArrayOf(2.5f, 3f, 3.5f)
}
