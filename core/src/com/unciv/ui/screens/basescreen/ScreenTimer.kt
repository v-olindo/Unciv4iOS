package com.unciv.ui.screens.basescreen

import com.badlogic.gdx.utils.Timer

/**
 *  A wait that a screen repeats until it is done, without outliving the screen.
 *
 *  Gdx's [Timer] holds a scheduled task, and with it everything the task captured: a task that asks to be run
 *  again "until the text was seen" keeps a replaced world screen and its whole game in memory for good.
 *
 *  @param isCurrent Whether the screen is still the one shown. If not, nothing is scheduled again:
 *      a screen that comes back calls [schedule] from its `act`, a replaced one never does.
 *  @param step Runs when due, returns in how many seconds to run again, or `null` when done
 */
class ScreenTimer(isCurrent: () -> Boolean, step: () -> Float?) {
    private var isCurrent: (() -> Boolean)? = isCurrent
    private var step: (() -> Float?)? = step

    private val task = object : Timer.Task() {
        override fun run() = tick()
    }

    val isScheduled get() = task.isScheduled

    fun schedule(seconds: Float) {
        if (step == null || task.isScheduled) return
        Timer.schedule(task, seconds)
    }

    /** What happens when the time is up */
    fun tick() {
        val next = step?.invoke() ?: return
        if (isCurrent?.invoke() == true) schedule(next)
    }

    fun cancel() = task.cancel()

    /** The screen is gone: lets go of it, and never runs again */
    fun dispose() {
        task.cancel()
        step = null
        isCurrent = null
    }
}
