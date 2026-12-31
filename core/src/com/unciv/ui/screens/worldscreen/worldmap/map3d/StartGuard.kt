package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Remembers across starts of the game whether the 3D map took it down. What Kotlin can catch ends in [Map3DView.createOrNull] or its `fail`; this is for the
 *  rest: a crash inside the graphics driver, or the system ending the game for lack of memory. Then nobody is left to write anything down, so it is noted
 *  *before*, and taken back when all went well.
 *
 *  - Ended while 3D was starting: the flat map from then on, until the player wants to try again.
 *  - Ended while playing in 3D, twice in a row: Economy quality, which needs less memory. Twice more: the flat map.
 *
 *  Going to the background counts as a proper end, as that is where the system ends games as a matter of course.
 *
 *  @param read,write The note: a short text that survives the end of the game, "" if there is none
 */
class StartGuard(private val read: () -> String, private val write: (String) -> Unit) {
    enum class Phase { Idle, Starting, Running }

    /** What to do about how the last session ended */
    enum class Advice { None, Economy, Flat }

    private var phase = Phase.Idle
    /** What it goes on with after the background */
    private var paused = Phase.Idle
    private var kills = 0
    /** Whether 3D stays off until [tryAgain] */
    var isBlocked = false
        private set
    private var isRead = false
    /** While something else takes risks on purpose, like the benchmark */
    var isSuspended = false
        set(value) {
            field = value
            if (value && isRead) enter(Phase.Idle)
        }

    /** Looks at the note of the session before. Only the first call can have an answer.
     *  @param isEconomy Whether there is no simpler quality left to go to
     *  @param isExplained Something else is known to have ended the game, and will not do it again: nothing is held against 3D */
    fun judge(isEconomy: Boolean, isExplained: Boolean = false): Advice {
        if (isRead) return Advice.None
        isRead = true
        val note = read().trim().split(' ')
        val last = Phase.entries.firstOrNull { it.name == note[0] } ?: Phase.Idle
        kills = note.getOrNull(1)?.toIntOrNull() ?: 0
        isBlocked = note.getOrNull(2) == BLOCKED
        val advice = if (isExplained) Advice.None else when (last) {
            Phase.Idle -> Advice.None
            Phase.Starting -> Advice.Flat
            Phase.Running -> if (++kills < KILLS_TOLERATED) Advice.None else if (isEconomy) Advice.Flat else Advice.Economy
        }
        if (advice != Advice.None) kills = 0
        if (advice == Advice.Flat) isBlocked = true
        if (last != Phase.Idle) save()
        return advice
    }

    /** To be called before anything is asked of the graphics hardware */
    fun starting() = enter(Phase.Starting)
    /** The first complete picture has been on the screen */
    fun running() { if (phase == Phase.Starting) enter(Phase.Running) }

    /** 3D is over without harm: switched off, or it failed in a way that could be dealt with */
    fun stopped() {
        paused = Phase.Idle
        enter(Phase.Idle)
    }

    fun toBackground() {
        if (phase == Phase.Idle) return
        paused = phase
        // Played and left in good order
        if (phase == Phase.Running) kills = 0
        enter(Phase.Idle)
    }

    fun toForeground() {
        val before = paused
        paused = Phase.Idle
        if (before != Phase.Idle) enter(before)
    }

    fun tryAgain() {
        isBlocked = false
        kills = 0
        paused = Phase.Idle
        phase = Phase.Idle
        save()
    }

    private fun enter(next: Phase) {
        if (isSuspended && next != Phase.Idle || phase == next) return
        phase = next
        save()
    }

    private fun save() = write(if (phase == Phase.Idle && kills == 0 && !isBlocked) "" else "${phase.name} $kills" + (if (isBlocked) " $BLOCKED" else ""))

    private companion object {
        private const val KILLS_TOLERATED = 2
        private const val BLOCKED = "flat"
    }
}
