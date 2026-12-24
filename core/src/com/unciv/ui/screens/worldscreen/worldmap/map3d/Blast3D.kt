package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import kotlin.math.PI
import kotlin.math.max
import kotlin.math.sin
import kotlin.math.sqrt

/**
 *  A nuclear strike: the missile's or bomber's way to the target, a flash, a shock wave along the ground, and a cloud on its stem.
 *  Everything is a function of [time], so frames can be dropped.
 */
internal class Blast3D(
    /** `null` if there is no model for it */
    val weapon: Figure?,
    private val fromX: Float, private val fromZ: Float,
    private val toX: Float, private val toZ: Float, private val groundY: Float,
    /** How far it destroys, in world units */
    private val radius: Float
) {
    /** Seconds since it went off, negative before */
    var time: Float
        private set
    var speed = 1f
    private val flight = (sqrt((toX - fromX) * (toX - fromX) + (toZ - fromZ) * (toZ - fromZ)) * 0.13f).coerceIn(0.7f, 1.6f)
    val hasGoneOff get() = time >= 0f

    /** Only smoke is left, thin enough to read a name over it */
    val isBurntOut get() = time > FIREBALL_SECONDS

    init { time = -flight }

    /** @return whether there is more to show */
    fun advance(delta: Float): Boolean {
        time += delta * speed
        return time < SECONDS
    }

    fun placeWeapon() {
        val figure = weapon ?: return
        val t = 1 + time / flight
        figure.stand()
        figure.x = mix(fromX, toX, t)
        figure.z = mix(fromZ, toZ, t)
        figure.y = groundY + 2.2f * sin(t.coerceIn(0f, 1f) * PI.toFloat())
        figure.clip = "walk"
        figure.heading = MathUtils.atan2(toX - fromX, toZ - fromZ) * MathUtils.radiansToDegrees
        figure.alpha = if (hasGoneOff) 0f else 1f
    }

    private val color = Color()

    fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, isEconomical: Boolean) {
        if (!hasGoneOff) return
        val fade = smoothStep(SECONDS, SECONDS - 1.3f, time)
        fun puff(x: Float, y: Float, z: Float, size: Float, alpha: Float, heat: Float, shade: Float) {
            // Cools from white over orange to grey smoke
            if (heat > 0.5f) color.set(1f, mix(0.55f, 0.95f, heat * 2 - 1), mix(0.18f, 0.80f, heat * 2 - 1), alpha)
            else color.set(mix(0.62f * shade, 1f, heat * 2), mix(0.57f * shade, 0.55f, heat * 2), mix(0.53f * shade, 0.18f, heat * 2), alpha)
            sprites.add(dot, x, y, z, size, size, 0f, 0f, 3f, color)
        }

        // Shock wave: a ring of dust racing outwards
        val front = radius * 1.25f * (1 - (1 - (time / 1.5f).coerceAtMost(1f)).let { it * it })
        val ringAlpha = 0.55f * smoothStep(1.7f, 0.5f, time)
        val pieces = if (isEconomical) 14 else 30
        if (ringAlpha > 0f) for (i in 0 until pieces) {
            val angle = i * 2 * PI.toFloat() / pieces
            val size = 0.5f + front * 0.22f
            color.set(0.86f, 0.78f, 0.66f, ringAlpha)
            sprites.add(dot, toX + MathUtils.cos(angle) * front, groundY + 0.12f, toZ + MathUtils.sin(angle) * front, size, size * 0.6f, 0f, 0.1f, 1f, color)
        }
        // Scorched ground under it all
        color.set(0.05f, 0.04f, 0.03f, 0.55f * fade * smoothStep(0.1f, 0.6f, time))
        ground.addFlat(dot, toX, groundY + 0.03f, toZ, radius * 2.2f, radius * 2.2f, color)

        // Stem and cap rise together and roll outwards
        val rise = 3.4f * (1 - 1 / (1 + time * 0.9f))
        val heat = max(0f, 1 - time * 0.62f)
        val stem = if (isEconomical) 5 else 10
        for (i in 0 until stem) {
            val t = i / (stem - 1f)
            val sway = 0.10f * MathUtils.sin(i * 2.3f + time)
            puff(toX + sway, groundY + rise * t * 0.9f, toZ, 0.62f + 0.55f * (1 - t) * (1 - t) + 0.12f * time, 0.80f * fade, heat * (1 - t * 0.4f), 0.75f)
        }
        val cap = if (isEconomical) 8 else 20
        val width = 0.35f + 1.15f * (1 - 1 / (1 + time * 0.8f))
        for (i in 0 until cap) {
            // From back to front
            val angle = i * PI.toFloat() / (cap - 1) * (if (i % 2 == 0) 1 else -1) - PI.toFloat() / 2
            val inner = if (i % 3 == 0) 0.45f else 1f
            val roll = 0.10f * MathUtils.sin(time * 2f + i)
            puff(
                toX + MathUtils.cos(angle) * width * inner, groundY + rise + roll + 0.28f * (1 - inner), toZ + MathUtils.sin(angle) * width * inner * 0.7f,
                0.85f + 0.30f * time.coerceAtMost(2f), 0.85f * fade, heat * (0.75f + 0.25f * inner), 0.80f + 0.35f * MathUtils.sin(i * 1.7f)
            )
        }
        // The flash outshines everything
        val flash = smoothStep(0.55f, 0.03f, time)
        if (flash > 0f) {
            color.set(1f, 0.98f, 0.90f, flash)
            for (i in 0..2) sprites.add(dot, toX, groundY + 0.6f, toZ, radius * (0.8f + i * 1.1f), radius * (0.8f + i * 1.1f), 0f, 0f, 6f, color)
        }
    }

    companion object {
        private const val SECONDS = 5f
        /** Until it no longer glows, see `heat` */
        private const val FIREBALL_SECONDS = 1.6f
    }
}
