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
    /** Of the player's seconds, since it went off */
    val secondsSince get() = time / speed
    /** What is seen of it from then on. It outlasts this. */
    fun cloud() = Mushroom(toX, groundY, toZ, radius)
    private val flight = (sqrt((toX - fromX) * (toX - fromX) + (toZ - fromZ) * (toZ - fromZ)) * 0.13f).coerceIn(0.7f, 1.6f)
    val hasGoneOff get() = time >= 0f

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

    companion object {
        private const val SECONDS = 5f
    }
}
