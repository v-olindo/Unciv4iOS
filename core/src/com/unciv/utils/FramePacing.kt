package com.unciv.utils

/**
 *  Keeps frames coming without a gap while somebody touches the screen, and a little longer.
 *
 *  Frames are only drawn when asked for. On iOS the first frame that nobody has asked for stops the display's clock and throws it away, and the next
 *  request makes a new one (MGLKViewController.pause and resume), which begins one frame late and at whatever rate the system likes to start with. Touches come
 *  at about the rate of the display but not in step with it, so that happened again and again in the middle of a gesture.
 *
 *  Also decides how many frames a second there are, see [rate].
 */
class FramePacing(private val now: () -> Long = System::nanoTime) {
    private var lastTouch = 0L
    private var isRunning = false

    /** @return whether the next frame should follow at once. To be asked after each. */
    fun wantsNext(isTouched: Boolean): Boolean {
        val time = now()
        if (isTouched) {
            lastTouch = time
            isRunning = true
        } else if (isRunning && time - lastTouch > AFTER_TOUCH_NANOS) isRunning = false
        return isRunning
    }

    private var lastLively = 0L

    /**
     *  All that the display can do for whatever the player moves, sees happen, or has touched a moment ago. When then only waves, smoke and grass go on, every
     *  second picture is enough: things that move so slowly look the same, and half the pictures take half the power and make half the heat. Exactly half of 120,
     *  so that each picture is shown for the same time, and as all motion goes by the clock nothing changes its speed. Not less, as slower than that a map that
     *  has just been gliding would be seen to stutter.
     *
     *  Changing it makes a new clock for the display, so it does not happen between two taps.
     *  @param isAtRest Nothing but such things have moved in the last frame
     *  @return for [com.badlogic.gdx.Graphics.setForegroundFPS]
     */
    fun rate(isTouched: Boolean, isAtRest: Boolean, full: Int): Int {
        val time = now()
        if (isTouched || !isAtRest || isMeasuring || lastLively == 0L) lastLively = time
        return if (time - lastLively > LIVELY_NANOS) full.coerceAtMost(RESTING) else full
    }

    companion object {
        /** Frames a second when only the scenery moves */
        const val RESTING = 60
        /** Longer than most take from one tap to the next */
        const val LIVELY_NANOS = 3_000_000_000L

        /** Set for each frame by whoever draws nothing new but waves and smoke in it, and taken back by the launcher that has read it */
        @JvmField var isAtRest = false

        /** While something is measured, which must not be slowed down on purpose */
        @JvmField var isMeasuring = false

        /** Time for the next finger of a series of flicks to come down, and for whatever the touch has started to ask for frames itself */
        const val AFTER_TOUCH_NANOS = 500_000_000L
    }
}
