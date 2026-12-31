package com.unciv.utils

/**
 *  Remembers across starts of the game which of the [novelties][Novelty] took it down, and leaves that one out from then on.
 *
 *  They only run on a phone, and only its graphics driver knows whether they work there. If it ends the game, nobody is left to write anything down, so it is noted
 *  *before* they are tried, and taken back when a few frames have been on the screen. Each start of the game tries them again, as a new system may bring a new driver.
 *
 *  Leaving the game during a try is no failure, as the system ends games in the background as a matter of course.
 *  See [StartGuard][com.unciv.ui.screens.worldscreen.worldmap.map3d.StartGuard], which does the same for the whole 3D map.
 *
 *  @param read,write The note: a short text that survives the end of the game, "" if there is none. Used before there is any [com.badlogic.gdx.Gdx].
 */
class NoveltyGuard(private val read: () -> String, private val write: (String) -> Unit) {
    enum class Novelty {
        /** A screen without a depth buffer that asks for 120 frames a second */
        Screen,
        /** The functions behind [GpuHints] */
        GpuHints,
        /** The GPU's own clock, only used to measure: see [GpuHints.hasTimer][com.unciv.utils.GpuHints.hasTimer] */
        Timer
    }

    private val off = LinkedHashSet<Novelty>()
    /** What the last session ended in the middle of, if it did */
    var lastFailure: Novelty? = null
        get() {
            look()
            return field
        }
        private set
    private var trying: Novelty? = null
    private var framesLeft = 0
    private var isAway = false
    private var isRead = false

    /** To be asked before anything else, and at any time */
    fun isOff(novelty: Novelty): Boolean {
        look()
        return novelty in off
    }

    fun allOff(): List<Novelty> {
        look()
        return off.toList()
    }

    private fun look() {
        if (isRead) return
        isRead = true
        for (word in read().trim().split(' ')) {
            val novelty = Novelty.entries.firstOrNull { word.endsWith(it.name) } ?: continue
            off.add(novelty)
            if (word.startsWith(TRYING)) lastFailure = novelty
        }
        // So that this is the last time it is said, and the next start knows it as something old
        if (lastFailure != null) save()
    }

    /** What comes now has never been seen to work on this device. A try that has not ended yet is over with this. */
    fun beginTry(novelty: Novelty) {
        look()
        if (novelty in off) return
        trying = novelty
        framesLeft = FRAMES
        save()
    }

    /** To be called after each frame. @return whether there have to be more of them, though nobody else may want any */
    fun endFrame(): Boolean {
        if (trying == null || isAway) return false
        if (--framesLeft > 0) return true
        trying = null
        save()
        return false
    }

    /** Over without a frame having been drawn */
    fun endTry() {
        if (trying == null) return
        trying = null
        save()
    }

    fun toBackground() {
        if (isAway) return
        isAway = true
        if (trying != null) save()
    }

    fun toForeground() {
        if (!isAway) return
        isAway = false
        if (trying != null) save()
    }

    /** The player wants to see whether it works now: from the next start of the game on */
    fun tryAgain() {
        look()
        off.clear()
        save()
    }

    private fun save() = write((off.map { it.name } + listOfNotNull(trying?.takeIf { !isAway }?.let { TRYING + it.name })).joinToString(" "))

    companion object {
        private const val TRYING = "trying-"
        /** The GPU works a frame or two behind */
        const val FRAMES = 4

        /** Put there by launchers that have something new to try */
        var current: NoveltyGuard? = null
    }
}
