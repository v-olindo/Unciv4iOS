package com.unciv.ui.theme

import java.util.Random
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** What a leader's face shows. Each but [Calm] has a field and a piece of its name in lower case. */
enum class LeaderMood {
    Calm, Pleased, Angry, Defeated;

    val key = name.lowercase()
}

/**
 *  Decides how a living portrait moves as time passes: the "Behaviour" table of docs/ios-port/Leader-animation.md.
 *  Knows nothing of pictures: it gives a [weight] for each name of a field or piece, and [LeaderAnimPose] makes the rest of it.
 *
 *  @param seed Portraits with the same seed move alike
 */
class LeaderAnimator(seed: Long) {
    private val random = Random(seed)
    private var time = 0.0
    private var hasStarted = false

    private val headPeriod = FloatArray(3) { between(HEAD_SECONDS_MIN, HEAD_SECONDS_MAX) }
    private val headPhase = FloatArray(3) { between(0f, 2 * PI.toFloat()) }

    private val moods = LeaderMood.entries.filter { it != LeaderMood.Calm }
    private val moodNow = FloatArray(moods.size)
    private val moodFrom = FloatArray(moods.size)
    private var moodProgress = 1f

    /** Seconds into the blink, negative between blinks */
    private var blinkTime = -1f
    private var untilBlink = between(1f, BLINK_EVERY_MIN)
    private var blinksTwice = false
    private var isSecondBlink = false

    private var glanceTime = -1f
    private var untilGlance = between(GLANCE_EVERY_MIN, GLANCE_EVERY_MAX)
    private var glanceHold = 0f
    private var glanceSide = 0

    /** What the face should show. The first one is there at once, later ones take [MOOD_SECONDS]. */
    var mood = LeaderMood.Calm
        set(value) {
            if (value == field) return
            field = value
            if (hasStarted) {
                moodNow.copyInto(moodFrom)
                moodProgress = 0f
            } else for ((index, each) in moods.withIndex()) moodNow[index] = if (each == value) 1f else 0f
        }

    /** For screenshots and tests: exactly these weights, and time stands still, until this is `null` again */
    var frozen: Map<String, Float>? = null

    /** Something moves quickly, and wants twice as many frames */
    val isBlinking get() = blinkTime >= 0f
    val isGlancing get() = glanceTime >= 0f

    val isBusy get() = frozen == null && (blinkTime >= 0f || moodProgress < 1f
        || glanceTime >= 0f && (glanceTime < GLANCE_FADE || glanceTime > GLANCE_FADE + glanceHold))

    /** Until something starts to move quickly. It should not have to wait for the next frame of slow motion. */
    val secondsToNextEvent: Float get() {
        if (frozen != null) return Float.MAX_VALUE
        var least = Float.MAX_VALUE
        if (blinkTime < 0f) least = minOf(least, untilBlink)
        if (glanceTime < 0f) least = minOf(least, untilGlance)
        else if (glanceTime <= GLANCE_FADE + glanceHold) least = minOf(least, GLANCE_FADE + glanceHold - glanceTime)
        return least.coerceAtLeast(0f)
    }

    private fun between(least: Float, most: Float) = least + (most - least) * random.nextFloat()
    private fun ease(x: Float) = x.coerceIn(0f, 1f).let { it * it * (3 - 2 * it) }

    fun advance(seconds: Float) {
        hasStarted = true
        if (frozen != null || seconds <= 0f) return
        time += seconds
        advanceMood(seconds)
        advanceBlink(seconds)
        advanceGlance(seconds)
    }

    private fun advanceMood(seconds: Float) {
        if (moodProgress >= 1f) return
        moodProgress = (moodProgress + seconds / MOOD_SECONDS).coerceAtMost(1f)
        val part = ease(moodProgress)
        for ((index, each) in moods.withIndex()) {
            val target = if (each == mood) 1f else 0f
            moodNow[index] = moodFrom[index] + (target - moodFrom[index]) * part
        }
    }

    private fun advanceBlink(seconds: Float) {
        if (blinkTime >= 0f) {
            blinkTime += seconds
            if (blinkTime < BLINK_DOWN + BLINK_SHUT + BLINK_UP) return
            blinkTime = -1f
            isSecondBlink = blinksTwice
            untilBlink = if (blinksTwice) BLINK_AGAIN_AFTER else between(BLINK_EVERY_MIN, BLINK_EVERY_MAX)
            blinksTwice = false
            return
        }
        untilBlink -= seconds
        if (untilBlink > 0f) return
        // From its start, however late we are
        blinkTime = 0f
        blinksTwice = !isSecondBlink && random.nextFloat() < BLINK_TWICE_CHANCE
        isSecondBlink = false
    }

    private fun isCalm() = mood == LeaderMood.Calm && moodProgress >= 1f

    private fun advanceGlance(seconds: Float) {
        val whole = 2 * GLANCE_FADE + glanceHold
        if (glanceTime >= 0f) {
            // The eyes come back at once when there is something to show
            if (!isCalm() && glanceTime < whole - GLANCE_FADE) glanceTime = whole - GLANCE_FADE * glance()
            glanceTime += seconds
            if (glanceTime < whole) return
            glanceTime = -1f
            untilGlance = between(GLANCE_EVERY_MIN, GLANCE_EVERY_MAX)
            return
        }
        untilGlance -= seconds
        if (untilGlance > 0f) return
        val hold = between(GLANCE_HOLD_MIN, GLANCE_HOLD_MAX)
        // Not across a blink: the eyes of both are painted open or shut, looking ahead or aside, but not both
        if (!isCalm() || blinkTime >= 0f || untilBlink < 2 * GLANCE_FADE + hold + 0.15f) {
            untilGlance = between(1f, 3f)
            return
        }
        glanceTime = 0f
        glanceHold = hold
        glanceSide = random.nextInt(2)
    }

    private fun blink(): Float = when {
        blinkTime < 0f -> 0f
        blinkTime < BLINK_DOWN -> ease(blinkTime / BLINK_DOWN)
        blinkTime < BLINK_DOWN + BLINK_SHUT -> 1f
        else -> 1f - ease((blinkTime - BLINK_DOWN - BLINK_SHUT) / BLINK_UP)
    }

    private fun glance(): Float = when {
        glanceTime < 0f -> 0f
        else -> minOf(glanceTime / GLANCE_FADE, 1f, (2 * GLANCE_FADE + glanceHold - glanceTime) / GLANCE_FADE).coerceAtLeast(0f)
    }

    private fun head(axis: Int) = HEAD_UNITS * sin(time * 2 * PI / headPeriod[axis] + headPhase[axis]).toFloat()
    private fun moodWeight(mood: LeaderMood) = moodNow[moods.indexOf(mood)]

    /** @param name Of a field, or of a piece that is not part of a blink */
    fun weight(name: String): Float {
        frozen?.let { return it[name] ?: 0f }
        return when (name) {
            "yaw" -> head(0)
            "pitch" -> head(1) + DEFEATED_PITCH * moodWeight(LeaderMood.Defeated)
            "roll" -> head(2)
            "breath" -> (0.5 - 0.5 * cos(time * 2 * PI / BREATH_SECONDS)).toFloat()
            LeaderAnimPose.BLINK -> blink()
            "glance-a" -> if (glanceSide == 0) glance() else 0f
            "glance-b" -> if (glanceSide == 1) glance() else 0f
            else -> moods.indexOfFirst { it.key == name }.let { if (it < 0) 0f else moodNow[it] }
        }
    }

    companion object {
        const val MOOD_SECONDS = 0.6f
        const val BLINK_DOWN = 0.09f
        const val BLINK_SHUT = 0.05f
        const val BLINK_UP = 0.17f
        const val BLINK_EVERY_MIN = 2.5f
        const val BLINK_EVERY_MAX = 6.5f
        const val BLINK_TWICE_CHANCE = 0.18f
        const val BLINK_AGAIN_AFTER = 0.12f
        const val BREATH_SECONDS = 4.4f
        const val HEAD_SECONDS_MIN = 7f
        const val HEAD_SECONDS_MAX = 13f
        /** The fields of the head are for 2 degrees, and it wanders within 1.5 */
        const val HEAD_UNITS = 0.75f
        /** The head hangs by 1.8 degrees */
        const val DEFEATED_PITCH = 0.9f
        const val GLANCE_EVERY_MIN = 6f
        const val GLANCE_EVERY_MAX = 14f
        const val GLANCE_FADE = 0.1f
        const val GLANCE_HOLD_MIN = 0.7f
        const val GLANCE_HOLD_MAX = 1.1f

        /** What a face in this [mood] looks like when nothing else moves */
        fun still(mood: LeaderMood): Map<String, Float> = when (mood) {
            LeaderMood.Calm -> emptyMap()
            LeaderMood.Defeated -> mapOf(mood.key to 1f, "pitch" to DEFEATED_PITCH)
            else -> mapOf(mood.key to 1f)
        }

        /**
         *  Weights as text, for [frozen]: `name=value` separated by commas or line ends, where `mood=angry` stands for all of [still].
         *  What it does not understand it leaves out.
         */
        fun parsePose(text: String): Map<String, Float> {
            val result = HashMap<String, Float>()
            for (entry in text.split(',', '\n', '\r', ';')) {
                val name = entry.substringBefore('=').trim()
                val value = entry.substringAfter('=', "").trim()
                if (name.isEmpty() || name.startsWith("#")) continue
                if (name == "mood") {
                    val mood = LeaderMood.entries.firstOrNull { it.key == value.lowercase() } ?: continue
                    for ((key, weight) in still(mood)) result[key] = (result[key] ?: 0f) + weight
                } else result[name] = (result[name] ?: 0f) + (value.toFloatOrNull() ?: continue)
            }
            return result
        }
    }
}
