package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** A number that goes smoothly to where it is told, from wherever it is at that moment */
class Glide {
    private var from = 0f
    var target = 0f
        private set
    private var seconds = 1f
    private var time = 1f
    val isMoving get() = time < 1f
    val value get() = mix(from, target, smoothStep(0f, 1f, time))

    fun goTo(target: Float, seconds: Float) {
        from = value
        this.target = target
        this.seconds = seconds
        time = if (from == target) 1f else 0f
    }

    /** @return whether it has moved */
    fun advance(delta: Float): Boolean {
        if (!isMoving) return false
        time = (time + delta / seconds).coerceAtMost(1f)
        return true
    }

    /** At nothing, at once */
    fun stop() {
        from = 0f
        target = 0f
        time = 1f
    }
}
