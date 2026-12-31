package com.unciv.utils

/**
 *  Keeps frames coming without a gap while somebody touches the screen, and a little longer.
 *
 *  Frames are only drawn when asked for. On iOS the first frame that nobody has asked for stops the display's clock and throws it away, and the next
 *  request makes a new one (MGLKViewController.pause and resume), which begins one frame late and at whatever rate the system likes to start with. Touches come
 *  at about the rate of the display but not in step with it, so that happened again and again in the middle of a gesture.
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

    companion object {
        /** Time for the next finger of a series of flicks to come down, and for whatever the touch has started to ask for frames itself */
        const val AFTER_TOUCH_NANOS = 500_000_000L
    }
}
