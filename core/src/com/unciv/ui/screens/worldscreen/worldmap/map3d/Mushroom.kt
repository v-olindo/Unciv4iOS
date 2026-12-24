package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min

/**
 *  The cloud of an atomic bomb: a fireball that rises on a stem and rolls itself up into a cap, a skirt of dust around its foot, and a shock wave running away over
 *  the ground. It cools from white over orange to brown smoke, drifts off with the wind and comes apart. It goes on when [Blast3D] is over, so nothing has to wait for it.
 *
 *  All of it is one kind of billow, `Effects.puff`, sorted from back to front. Nothing is allocated while it is shown.
 */
internal class Mushroom(
    private val x: Float, private val groundY: Float, private val z: Float,
    /** How far the bomb destroys, in world units */
    private val radius: Float,
    /** Of the middle of its cap when it has risen, in world units. All of its shape goes by this, and it has to fit on the screen. */
    private val height: Float,
    /** More than 1 for the stronger weapons: a broader cap on a thicker stem. The height alone does not tell, as it may be all the screen has room for. */
    private val girth: Float = 1f
) {
    /** Seconds since it went off */
    var time = 0f
        private set

    /** Until it has cooled down and comes apart */
    val isWorthLooking get() = time < WORTH_LOOKING

    private val atX = FloatArray(MOST)
    private val atY = FloatArray(MOST)
    private val atZ = FloatArray(MOST)
    private val sizes = FloatArray(MOST)
    private val heats = FloatArray(MOST)
    private val shades = FloatArray(MOST)
    private val alphas = FloatArray(MOST)
    /** From back to front. Hardly changes from one frame to the next. */
    private val order = IntArray(MOST) { it }
    private val depths = FloatArray(MOST)
    private val color = Color()

    /** @return whether there is more to show */
    fun advance(delta: Float): Boolean {
        time += delta * PACE
        return time < LONGEST + LONGEST_MORE
    }

    fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean) {
        drawGround(sprites, ground, dot, puff, isEconomical)
        val count = place(if (isEconomical) 2 else 1)
        for (i in 0 until count) depths[i] = atZ[i] * 0.64f + atY[i] * 0.77f
        sort(count)
        for (k in 0 until MOST) {
            val i = order[k]
            if (i >= count || alphas[i] < 0.06f) continue
            paint(heats[i], shades[i], alphas[i])
            sprites.add(puff, atX[i], atY[i], atZ[i], if (i % 2 == 0) sizes[i] else -sizes[i], sizes[i], 0f, 0f, 3f, color)
        }
        // The flash outshines everything
        val flash = smoothStep(0.75f, 0.05f, time)
        if (flash > 0f) for (i in 0..2) sprites.add(dot, x, groundY + 0.6f, z, radius * (0.9f + i * 1.2f), radius * (0.9f + i * 1.2f), 0f, 0f, 6f, color.set(1f, 0.98f, 0.90f, flash))
    }

    private fun drawGround(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean) {
        val fade = smoothStep(LONGEST, LONGEST - 2.5f, time)
        // Scorched land, and the light of the fire on it
        ground.addFlat(dot, x, groundY + 0.03f, z, radius * 2.2f, radius * 2.2f, color.set(0.05f, 0.04f, 0.03f, 0.55f * fade * smoothStep(0.1f, 0.6f, time)))
        val glow = smoothStep(2.2f, 0.3f, time)
        if (glow > 0f) ground.addFlat(dot, x, groundY + 0.04f, z, height * 2.2f, height * 1.9f, color.set(1f, 0.70f, 0.30f, 0.60f * glow))

        // The shadow of the cloud lies away from the sun, once it no longer shines itself
        val dark = smoothStep(1.6f, 3f, time) * smoothStep(LONGEST + 1, LONGEST - 2, time)
        if (dark > 0f) {
            val away = height * 0.55f
            val wide = height * 0.75f
            ground.addFlat(dot, x + ShadowCasters.DIRECTION_X * away, groundY + 0.05f, z + ShadowCasters.DIRECTION_Z * away, wide, wide * 0.8f, color.set(0.02f, 0.03f, 0.08f, 0.50f * dark))
            ground.addFlat(dot, x + ShadowCasters.DIRECTION_X * away * 0.5f, groundY + 0.05f, z + ShadowCasters.DIRECTION_Z * away * 0.5f, away * 1.1f, height * 0.26f, color.set(0.02f, 0.03f, 0.08f, 0.45f * dark), ShadowCasters.DIRECTION_X, ShadowCasters.DIRECTION_Z)
        }

        // A thin bright line, and the dust it whirls up
        val t = min(time / SHOCK_SECONDS, 1f)
        val front = radius * 1.45f * (1 - (1 - t) * (1 - t))
        val strength = smoothStep(1f, 0.45f, t)
        if (strength <= 0f) return
        val pieces = if (isEconomical) 24 else 48
        val length = 2 * PI.toFloat() * front / pieces * 2.1f
        for (i in 0 until pieces) {
            val angle = i * 2 * PI.toFloat() / pieces
            val cos = MathUtils.cos(angle)
            val sin = MathUtils.sin(angle)
            ground.addFlat(dot, x + cos * front, groundY + 0.10f, z + sin * front, length, 0.34f, color.set(1f, 0.97f, 0.90f, 0.95f * strength), -sin, cos)
            val behind = front * (0.90f - 0.10f * chance(i, 7))
            val size = 0.45f + front * 0.17f
            sprites.add(puff, x + cos * behind, groundY + 0.16f + 0.10f * t, z + sin * behind, size, size * 0.62f, 0f, 0.08f, 1f, color.set(0.93f, 0.85f, 0.73f, 0.62f * strength))
        }
    }

    /** Where all the billows are now. @param step 2 leaves out every other one and makes the rest larger. @return how many there are */
    private fun place(step: Int): Int {
        val t = time
        // The stronger ones glow for longer
        val cooled = t / (1 + 2 * (girth - 1))
        val swelling = 1 - exp(-0.95f * t)
        val risen = height * (0.10f + 0.90f * (1 - exp(-0.85f * t)))
        val cap = height * girth * (0.060f + 0.122f * swelling + 0.008f * t)
        val tube = cap * 0.64f
        // Outwards over the top and in again from below
        val roll = 3.4f * (1 - exp(-0.45f * t)) + 0.12f * t
        val larger = if (step == 1) 1f else 1.35f
        var n = 0
        fun add(px: Float, py: Float, pz: Float, size: Float, heat: Float, shade: Float, alpha: Float, seed: Int) {
            val end = LONGEST + LONGEST_MORE * chance(seed, 5)
            val wind = max(0f, t - 2.2f).let { it * it * 0.022f } * (0.35f + py / height)
            val loose = smoothStep(4.5f, 9f, t)
            atX[n] = x + px * (1 + 0.35f * loose) + wind * height * 0.24f
            atY[n] = groundY + py
            // Leaning back, as one looks down on it from the front: else the cap would hide its stem
            atZ[n] = z + pz * (1 + 0.35f * loose) - LEAN * py
            sizes[n] = size * larger * (1 + 0.30f * loose)
            heats[n] = heat
            shades[n] = shade
            alphas[n] = alpha * smoothStep(end, end - 2.4f, t)
            n++
        }

        var i = 0
        while (i < SKIRT) {
            val angle = i * GOLDEN
            val out = height * girth * (0.04f + 0.15f * (1 - exp(-0.9f * t))) * (0.70f + 0.40f * chance(i, 1))
            add(MathUtils.cos(angle) * out, 0.035f * height, MathUtils.sin(angle) * out, height * (0.115f + 0.045f * swelling) * (0.8f + 0.4f * chance(i, 2)),
                0.55f - 0.55f * t, 0.98f - 0.18f * chance(i, 3), 0.75f * smoothStep(0.05f, 0.5f, t) * smoothStep(5.5f, 2.2f, t), i)
            i += step
        }
        i = 0
        while (i < STEM) {
            // It keeps streaming upwards
            val up = ((i + 0.5f) / STEM + t * 0.13f) % 1f
            val angle = i * GOLDEN + t * 0.5f
            val flare = (1 - up) * (1 - up) * (1 - up)
            val width = height * girth * (0.028f + 0.056f * flare + 0.016f * up) * swelling
            add(MathUtils.cos(angle) * width, risen * up * 0.96f, MathUtils.sin(angle) * width, height * girth * (0.130f + 0.050f * flare + 0.030f * up) * (0.45f + 0.55f * swelling),
                1.05f - 0.44f * cooled + 0.30f * up, 0.80f - 0.22f * MathUtils.cos(angle) + 0.06f * chance(i, 3), 0.90f * smoothStep(0f, 0.06f, up), 100 + i)
            i += step
        }
        i = 0
        // Two shares that have nothing to do with each other, or it would be a spiral
        while (i < CAP) {
            val angle = (i * 0.7548777f % 1f) * 2 * PI.toFloat()
            val turn = (i * 0.5698403f % 1f) * 2 * PI.toFloat() - roll
            val outwards = MathUtils.cos(turn)
            val upwards = MathUtils.sin(turn)
            val far = cap + tube * outwards
            // Lit from the upper left, dark below, and there the fire can be seen the longest
            val lit = 0.86f + 0.20f * upwards - 0.15f * MathUtils.cos(angle) * outwards - 0.06f * MathUtils.sin(angle) * outwards
            add(MathUtils.cos(angle) * far, risen + tube * 0.70f * upwards, MathUtils.sin(angle) * far, tube * (1.60f + 0.50f * chance(i, 2)),
                1.22f - 0.42f * cooled - 0.24f * upwards - 0.16f * outwards + 0.22f * (chance(i, 6) - 0.5f), lit, 0.88f, 200 + i)
            i += step
        }
        // The dome over the hole in the middle
        i = 0
        while (i < DOME) {
            val angle = i * GOLDEN
            val far = cap * 0.72f * chance(i, 8)
            add(MathUtils.cos(angle) * far, risen + tube * (0.72f + 0.30f * (1 - far / cap)), MathUtils.sin(angle) * far, tube * (1.75f + 0.40f * chance(i, 9)),
                1.10f - 0.46f * cooled + 0.20f * (chance(i, 6) - 0.5f), 1.0f - 0.16f * MathUtils.cos(angle) * far / cap, 0.80f, 300 + i)
            i += step
        }
        return n
    }

    /** White, yellow, orange, dark red, then smoke */
    private fun paint(heat: Float, shade: Float, alpha: Float) {
        val h = heat.coerceIn(0f, 1f)
        val smokeR = 0.94f * shade
        val smokeG = 0.85f * shade
        val smokeB = 0.77f * shade
        when {
            h > 0.75f -> mixed(1f, 0.78f, 0.34f, 1f, 0.98f, 0.86f, (h - 0.75f) * 4)
            h > 0.45f -> mixed(0.98f, 0.45f, 0.12f, 1f, 0.78f, 0.34f, (h - 0.45f) / 0.30f)
            h > 0.20f -> mixed(0.55f, 0.24f, 0.13f, 0.98f, 0.45f, 0.12f, (h - 0.20f) * 4)
            else -> mixed(smokeR, smokeG, smokeB, 0.55f, 0.24f, 0.13f, h * 5)
        }
        color.a = alpha
    }

    private fun mixed(r0: Float, g0: Float, b0: Float, r1: Float, g1: Float, b1: Float, t: Float) { color.set(mix(r0, r1, t), mix(g0, g1, t), mix(b0, b1, t), 1f) }

    private fun sort(count: Int) {
        for (i in count until MOST) depths[i] = Float.MAX_VALUE
        for (k in 1 until MOST) {
            val moved = order[k]
            val depth = depths[moved]
            var j = k - 1
            while (j >= 0 && depths[order[j]] > depth) {
                order[j + 1] = order[j]
                j--
            }
            order[j + 1] = moved
        }
    }

    /** 0 to 1, the same for each billow all the time */
    private fun chance(i: Int, salt: Int): Float {
        val hash = (i * 374761393 + salt * 668265263).let { (it xor (it ushr 13)) * 1274126177 }
        return ((hash xor (hash ushr 16)) and 0xFFFF) / 65535f
    }

    companion object {
        /** Its seconds in one of the player's */
        private const val PACE = 1.35f
        /** How far the cap is behind its foot, and how far it reaches above its middle and to its sides, all as shares of the height */
        const val LEAN = 0.16f
        const val WIDTH = 0.84f
        fun topOf(girth: Float) = 1 + 0.20f * girth
        private const val WORTH_LOOKING = 6f
        /** Of the player's seconds, that nothing else should take the view away from it */
        const val SECONDS_TO_LOOK = WORTH_LOOKING / PACE
        private const val SHOCK_SECONDS = 1.5f
        /** All of it is there until about then, and the last of it is gone so much later */
        private const val LONGEST = 7f
        private const val LONGEST_MORE = 3f
        private const val GOLDEN = 2.39996f
        private const val SKIRT = 20
        private const val STEM = 34
        private const val CAP = 64
        private const val DOME = 16
        private const val MOST = SKIRT + STEM + CAP + DOME
    }
}
