package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  When rockets may start over cities that celebrate. The clock of the map stops when nobody looks for a while, and nothing may be left hanging in the air then:
 *  from the moment it would like to stop no rocket starts any more, and it goes on until the last one is out ([isEnding]).
 */
class Festivity {
    private var isOpen = false
    /** On the clock of the map */
    private var openedAt = Float.NEGATIVE_INFINITY
    private var closedAt = Float.NEGATIVE_INFINITY

    /** To be called for each frame. @param isOn Whether the clock has any other reason to run */
    fun update(time: Float, isOn: Boolean) {
        if (isOn == isOpen) return
        isOpen = isOn
        if (isOn) openedAt = time else closedAt = time
    }

    /** Whether the clock has to go on, only for what is in the air */
    fun isEnding(time: Float) = !isOpen && time - closedAt < Fireworks.DURATION

    /** Whether there is a rocket that would have started then. None appears in mid-air after a pause. */
    fun hasStarted(start: Float) = if (isOpen) start >= openedAt || start < closedAt else start in openedAt..closedAt

    /** How much confetti is there, 0 to 1 */
    fun confetti(time: Float) = if (isOpen) smoothStep(0f, FADE, time - openedAt) else smoothStep(FADE, 0f, time - closedAt)

    private companion object {
        const val FADE = 1.2f
    }
}
