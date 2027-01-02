package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.math.MathUtils
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min

/**
 *  How somebody gets along, from one frame to the next: which foot is next, how fast, how steep, how weary. The same at 30 frames a second as at 120.
 *  All lengths are those of the model.
 */
class Pace {
    var phase = 0f
    var speed = 0f
        private set
    /** In lengths of the leg per second, per second */
    var acceleration = 0f
        private set
    var grade = 0f
        private set
    var strain = 0f
        private set
    var stride = 1f
        private set
    var travelled = 0f
        private set
    var climbed = 0f
        private set
    /** Counts up with every foot that comes down */
    var steps = 0
        private set

    /**
     *  @param way covered since the last frame, negative backwards
     *  @param rise of the ground on that way, or for what lies along the slope as a whole its [slope]
     *  @param round share of a turn on the spot, in cycles of the legs
     */
    fun advance(delta: Float, way: Float, rise: Float, slope: Float, leg: Float, bearing: Bearing, rough: Float, round: Float) {
        if (delta <= 0f) return
        val far = abs(way)
        if (bearing.isLong) grade = slope
        else if (far > 1e-4f) grade += ((rise / far).coerceIn(-0.8f, 0.8f) - grade) * share(far * 6f)
        else grade -= grade * share(delta * 6f)
        if (rise > 0f) climbed += rise
        climbed += far * rough * 0.10f
        val before = speed
        speed += (way / delta - speed) * share(delta * 14f)
        acceleration += ((speed - before) / delta / leg - acceleration) * share(delta * 10f)
        strain = (max(0f, grade) * 1.5f + rough * 0.5f).coerceIn(0f, 1f)
        // Nobody pulls an oar more than some three times in two seconds, however fast ships go on a map
        stride = if (bearing == Bearing.Ship) max(0.62f, abs(speed) / STROKES_PER_SECOND) else leg * Gaits.strideAt(abs(speed) / leg, bearing, grade, strain)
        val last = phase
        phase += way / stride + round
        steps += abs(MathUtils.floor(phase * 2) - MathUtils.floor(last * 2))
        // Small enough to stay exact
        if (phase >= 64f) phase -= 64f else if (phase <= -64f) phase += 64f
        travelled += way
    }

    val weariness get() = min(1f, climbed / 0.40f)

    companion object {
        private const val STROKES_PER_SECOND = 1.5f
        /** Of the way to a goal that is covered in a time, however many frames that takes. [rate]: time by how quickly */
        fun share(rate: Float) = 1f - exp(-rate)
    }
}
