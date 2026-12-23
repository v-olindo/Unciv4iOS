package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** For tests: a [BuildQueue] whose clock counts steps */
class BuildQueueProbe {
    private var time = 0L
    private val queue = BuildQueue { time }
    /** Name and number of steps of what is to be built, the most important first. A negative number fails. */
    val wanted = ArrayList<Pair<String, Int>>()
    /** Steps made in the last frame */
    val log = ArrayList<String>()
    val abandoned = ArrayList<String>()
    val isBusy get() = queue.isBusy
    var isPaused by queue::isPaused

    fun abandon() = queue.abandon()

    fun frame(budget: Long) {
        log.clear()
        queue.work(budget) { if (wanted.isEmpty()) null else wanted.removeAt(0).let { (name, steps) -> Counted(name, steps) } }
    }

    private inner class Counted(private val name: String, private val steps: Int) : BuildQueue.Job {
        private var done = 0
        override fun step(): Boolean {
            check(steps >= 0)
            time++
            log.add(name)
            return ++done < steps
        }

        override fun abandon() {
            abandoned.add(name)
            wanted.add(0, name to steps)
        }
    }
}
