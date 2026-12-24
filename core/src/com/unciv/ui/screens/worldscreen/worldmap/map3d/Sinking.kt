package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sqrt

/**
 *  How a ship goes down: she leans over where she was hit, one end fills and drags her under, and the other is the last to be seen.
 *  A submarine tips forward and glides into the deep instead. The same for every ship, whatever clips her model has.
 *
 *  Everything follows from the share of the time that has passed, 0 to 1.
 */
class Sinking {
    enum class Way { Stern, Bow, Dive }

    /** Degrees she leans to one side */
    var list = 0f
        private set
    /** Degrees the bow is up, negative if it goes first */
    var pitch = 0f
        private set
    /** How far the water has come from the end that goes first to the other: 0 half way, 1 all the way */
    private var flooded = 0f
    /** Of her height, how much of it has gone down whatever her angle */
    private var settled = 0f
    /** How far she has gone on, in lengths of her own */
    var ahead = 0f
        private set

    fun at(share: Float, way: Way, seed: Int): Sinking {
        val t = share.coerceIn(0f, 1f)
        val side = if (seed % 2 == 0) 1f else -1f
        val tipping = smoothStep(0.10f, 0.75f, t)
        if (way == Way.Dive) {
            list = 5f * side * smoothStep(0f, 0.4f, t)
            pitch = -20f * tipping
            ahead = 0.42f * t * t
            settled = 0.10f * smoothStep(0f, 0.25f, t) + 0.96f * smoothStep(0.30f, 1f, t)
        } else {
            list = side * (13f * smoothStep(0f, 0.30f, t) + 12f * smoothStep(0.30f, 1f, t))
            pitch = (if (way == Way.Stern) 1f else -1f) * (3f * smoothStep(0f, 0.2f, t) + 33f * tipping)
            ahead = 0f
            settled = 0.12f * smoothStep(0f, 0.25f, t) + 0.94f * smoothStep(0.45f, 1f, t)
        }
        // Slowly at first, then she slides
        flooded = 1.04f * ((t - 0.15f) / 0.85f).coerceAtLeast(0f).pow(1.8f)
        return this
    }

    /** How far below her usual place the middle of a ship of this [length] and [height] is. At the end nothing of her is left above the water. */
    fun depth(length: Float, height: Float) = length * 0.5f * abs(MathUtils.sinDeg(pitch)) * flooded + height * settled

    companion object {
        /** From the blow until she is gone. The first quarter goes under in fire and smoke, so the slide itself takes well over a second. */
        private const val SECONDS = 2.4f
        /** If the victor wants to go there */
        private const val QUICK_SECONDS = 1.8f
        /** Of a fight's own time. A fight that is played faster does not rush this as much. */
        fun seconds(isQuick: Boolean, speed: Float) = (if (isQuick) QUICK_SECONDS else SECONDS) * sqrt(max(1f, speed))

        fun wayOf(isSubmarine: Boolean, seed: Int) = if (isSubmarine) Way.Dive else if (abs(seed / 2) % 3 == 0) Way.Bow else Way.Stern
    }
}

/**
 *  What the sea shows of it: white water around the hull that boils over where she went down, bubbles, and things that float up and drift apart.
 *  @param alongX,alongZ To where her bow points
 *  @param speed Of the fight
 */
internal class Foundering(
    private val x: Float, private val y: Float, private val z: Float, private val alongX: Float, private val alongZ: Float,
    private val length: Float, private val beam: Float, private val way: Sinking.Way, private val sinkSeconds: Float, private val seed: Int,
    /** Of planks, or of iron: that leaves oil and boats rather than planks */
    private val isWooden: Boolean, private val speed: Float
) : Effect {
    private var time = 0f

    override fun advance(delta: Float): Boolean {
        time += delta * speed
        return time < sinkSeconds + AFTERWARDS
    }

    private fun chance(i: Int, of: Int) = MathUtils.sin(seed * 12.9f + i * 78.2f + of * 37.7f).let { (it * 437.5f).mod(1f) }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time / sinkSeconds
        val after = (time - sinkSeconds) / AFTERWARDS
        val fade = 1f - smoothStep(0.35f, 1f, after)
        val isDive = way == Sinking.Way.Dive
        // The end that goes first, and how far along the hull the water has come
        val first = if (way == Sinking.Way.Stern) -1f else 1f
        val moved = if (isDive) 0.42f * length * min1(t).let { it * it } else 0f
        val churned = smoothStep(0.10f, 0.55f, t)

        // Her shape under water, getting fainter
        val shape = smoothStep(0.30f, 0.65f, t) * (1f - smoothStep(0.85f, 1.35f, t))
        if (shape > 0f) ground.addFlat(dot, x + alongX * moved, y + 0.012f, z + alongZ * moved, length * 1.05f, beam * 2f, color.set(0.02f, 0.07f, 0.12f, 0.55f * shape), alongX, alongZ)
        if (!isWooden && !isDive) {
            val oil = smoothStep(0.6f, 1.3f, t) * fade
            if (oil > 0f) ground.addFlat(dot, x, y + 0.013f, z, length * (0.7f + 0.35f * t), length * (0.4f + 0.25f * t), color.set(0.05f, 0.05f, 0.08f, 0.38f * oil), alongX, alongZ)
        }

        // White water: a line along the hull at first, a round pool in the end
        val patches = if (isEconomical) 5 else 11
        for (i in 0 until patches) {
            val along = (i / (patches - 1f) - 0.5f) * 2f
            // It begins at the end that is going down
            val begins = 0.08f + 0.40f * (1f - along * first) / 2f
            val strength = smoothStep(begins, begins + 0.22f, t) * fade
            if (strength <= 0f) continue
            val gather = 1f - 0.45f * smoothStep(0.6f, 1.2f, t)
            val at = along * length * 0.5f * gather + moved * (if (isDive) 0.5f + 0.5f * along else 1f)
            val swell = 1f + 0.18f * MathUtils.sin(time * 7f + i * 2.3f)
            val aside = (beam * 0.6f + length * 0.30f * churned) * (chance(i, 0) - 0.5f)
            val wide = (min(beam, length * 0.25f) * 0.6f + length * 0.13f * min1(t)) * (0.55f + 0.9f * chance(i, 1)) * swell
            ground.addFlat(
                if (i % 3 != 1) dot else puff, x + alongX * at + alongZ * aside, y + 0.018f, z + alongZ * at - alongX * aside, wide * 1.5f, wide * 1.15f,
                color.set(0.92f, 0.98f, 1f, (if (i % 3 != 1) 0.42f else 0.50f) * strength), alongX, alongZ
            )
        }
        // Thrown up where the sea rushes in, and once more as it closes over her
        val rush = smoothStep(0.15f, 0.40f, t) * (1f - smoothStep(0.85f, 1.10f, t))
        val closing = smoothStep(0.82f, 0.95f, t) * (1f - smoothStep(1.0f, 1.45f, t)) * (if (isDive) 0.5f else 1f)
        val puffs = if (isEconomical) 3 else 7
        for (i in 0 until puffs) {
            val age = (time * 1.6f + chance(i, 2)) % 1f
            val strength = max(rush, closing) * (1f - age) * smoothStep(0f, 0.15f, age)
            if (strength <= 0.01f) continue
            val centre = if (closing > rush) -first * 0.12f else first * (0.42f - 0.35f * min1(t))
            val at = (centre + 0.25f * (chance(i, 3) - 0.5f)) * length + moved
            val aside = beam * 1.3f * (chance(i, 4) - 0.5f)
            val wide = length * (0.10f + 0.12f * age) * (0.8f + 0.5f * chance(i, 5))
            sprites.add(puff, x + alongX * at + alongZ * aside, y + length * 0.16f * age, z + alongZ * at - alongX * aside, wide, wide * 0.9f, 0f, 0f, 0.6f, color.set(1f, 1f, 1f, 0.80f * strength))
        }
        // Air from the hull. From a submarine along the way she has gone.
        val bubbles = if (isEconomical) 6 else if (isDive) 26 else 18
        val boiling = smoothStep(0.45f, 0.8f, t) * fade
        if (boiling > 0f) for (i in 0 until bubbles) {
            val turn = time * (1.3f + chance(i, 6)) + chance(i, 7)
            val age = turn % 1f
            val number = i * 31 + turn.toInt()
            val at = if (isDive) moved * 1.15f + length * (chance(number, 8) - 0.35f) * (0.35f + 0.65f * min1(t)) else length * 0.62f * (chance(number, 8) - 0.5f)
            val aside = (if (isDive) beam * 1.2f else beam * 2.2f) * (chance(number, 9) - 0.5f)
            val wide = length * (0.022f + 0.030f * age) * (0.7f + 0.8f * chance(number, 10))
            // They swell and burst
            sprites.add(dot, x + alongX * at + alongZ * aside, y + 0.02f, z + alongZ * at - alongX * aside, wide, wide * 0.8f, 0f, 0f, 0.4f, color.set(1f, 1f, 1f, 0.85f * boiling * smoothStep(1f, 0.75f, age)))
        }
        // What floats. A submarine leaves nothing but oil.
        val pieces = if (isEconomical) 3 else if (isDive) 0 else 8
        for (i in 0 until pieces) {
            val shows = smoothStep(0.30f + 0.5f * chance(i, 11), 0.45f + 0.5f * chance(i, 11), t) * fade
            if (shows <= 0f) continue
            val angle = 360f * chance(i, 12)
            val out = length * (0.12f + 0.26f * chance(i, 13)) * (0.5f + 0.9f * (1f - exp(-1.1f * t)))
            val atX = x + MathUtils.cosDeg(angle) * out
            val atZ = z + MathUtils.sinDeg(angle) * out * 0.85f
            val turned = 360f * chance(i, 14) + 14f * MathUtils.sin(time * 1.6f + i)
            val long = length * (if (isWooden) 0.10f + 0.10f * chance(i, 15) else 0.095f)
            val wide = length * (if (isWooden) 0.026f else 0.030f)
            // Its shadow in the water makes it float rather than lie there
            ground.addFlat(dot, atX, y + 0.021f, atZ, long * 1.9f, wide * 3.2f, color.set(0.02f, 0.06f, 0.10f, 0.45f * shows), MathUtils.cosDeg(turned), MathUtils.sinDeg(turned))
            for (k in 0..1) ground.addFlat( // the image is soft at its edge, twice makes it firm
                dot, atX, y + 0.024f, atZ, long * 1.5f, wide * 1.8f,
                if (isWooden) color.set(0.50f, 0.33f, 0.18f, shows) else if (i % 3 == 0) color.set(0.95f, 0.42f, 0.10f, shows) else color.set(0.24f, 0.25f, 0.27f, shows),
                MathUtils.cosDeg(turned), MathUtils.sinDeg(turned)
            )
        }
    }

    private fun min1(t: Float) = t.coerceAtMost(1f)

    private companion object {
        /** How long the sea remembers */
        const val AFTERWARDS = 2.2f
        val color = Color()
    }
}

/** A shell that hits nothing but the sea: a white column that falls back */
internal class Splash(private val x: Float, private val y: Float, private val z: Float, private val size: Float, private val delay: Float) : Effect {
    private var time = 0f

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < delay + SECONDS
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = (time - delay) / SECONDS
        if (t < 0f) return
        val size = size * far
        val fade = 1f - smoothStep(0.45f, 1f, t)
        val ring = size * (0.35f + 0.9f * (1f - exp(-3f * t)))
        ground.addFlat(dot, x, y + 0.016f, z, ring * 1.3f, ring * 1.3f, color.set(0.95f, 1f, 1f, 0.65f * fade))
        val height = size * 1.25f * 4f * t * (1f - t)
        val steps = if (isEconomical) 3 else 6
        for (i in 0 until steps) {
            val share = i / (steps - 1f)
            val wide = size * (0.34f - 0.14f * share + 0.25f * t)
            sprites.add(if (i % 2 == 0) puff else dot, x + 0.03f * size * MathUtils.sin(i * 2.4f), y + height * share, z, wide, wide * 1.2f, 0f, 0f, 0.8f, color.set(0.96f, 0.99f, 1f, 0.80f * fade))
        }
    }

    private companion object {
        const val SECONDS = 1.1f
        val color = Color()
    }
}
