package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Graphics

/** The real [Graphics], but the time between frames can be laid down, so that every device shows the same pictures */
internal class FixedStepGraphics(val real: Graphics) : Graphics by real {
    /** In seconds; `null` for the real time */
    var step: Float? = null

    override fun getDeltaTime(): Float = step ?: real.deltaTime
}
