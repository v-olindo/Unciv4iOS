package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.unciv.ui.images.ImageGetter
import kotlin.math.hypot
import kotlin.math.max

/**
 *  Where the player has lost a unit behind a mountain: its badge with a skull, over a red ring that spreads from the place, all drawn over the land.
 *  Everything else about its end happens out of sight.
 */
internal class LossMark(private val badge: Actor, val worldX: Float, val worldY: Float, val worldZ: Float, private val lift: Float) : Group() {
    private var age = 0f
    private var leaving = -1f
    private val rings = List(2) { ImageGetter.getImage("OtherIcons/LossRing").also { it.color = RED.cpy(); addActor(it) } }
    private val plate = ImageGetter.getImage("OtherIcons/Circle").also { it.color = RED.cpy(); it.setSize(SKULL * 1.65f, SKULL * 1.65f) }
    private val face = ImageGetter.getImage("OtherIcons/Circle").also { it.color = Color.WHITE.cpy(); it.setSize(SKULL * 1.40f, SKULL * 1.40f) }
    /** The image is black */
    private val skull = ImageGetter.getImage("OtherIcons/DisbandUnit").also { it.setSize(SKULL, SKULL) }

    init {
        addActor(badge)
        addActor(plate)
        addActor(face)
        addActor(skull)
    }

    /** @return whether there is more to show */
    fun advance(delta: Float, isViewLeaving: Boolean): Boolean {
        age += delta
        if (leaving >= 0f) leaving += delta else if (isViewLeaving) leaving = 0f
        return age < SECONDS && leaving < DamageNumbers.LEAVING_SECONDS
    }

    fun place(atX: Float, atY: Float) {
        setPosition(atX, atY)
        val fade = smoothStep(SECONDS, SECONDS * 0.8f, age) * if (leaving < 0f) 1f else 1f - leaving / DamageNumbers.LEAVING_SECONDS
        for ((i, ring) in rings.withIndex()) {
            val t = (age / PULSE + i * 0.5f) % 1f
            val wide = 24f + 66f * t
            // It lies on the ground, which is seen at an angle
            ring.setSize(wide, wide * 0.62f)
            ring.setPosition(-wide / 2, -wide * 0.31f)
            ring.color.a = (1f - t * t) * fade
        }
        // Drops into its place
        val height = lift + 14f * (1f - smoothStep(0f, 0.22f, age))
        badge.setPosition(-badge.width / 2, height)
        badge.color.a = fade
        val middleX = badge.width * 0.46f
        val middleY = height + 3f
        for (part in listOf(plate, face, skull)) {
            part.setPosition(middleX - part.width / 2, middleY - part.height / 2)
            part.color.a = fade
        }
    }

    companion object {
        private const val SECONDS = 2.8f
        private const val PULSE = 1.1f
        private const val SKULL = 15f
        private val RED = Color(0.88f, 0.14f, 0.10f, 1f)
    }
}

object Hidden {
    private const val STEP = 0.12f

    /** Whether land lies between a place and the eye at ([eyeX], [eyeY], [eyeZ]). [highest]: no land is higher. */
    inline fun isBehindLand(x: Float, y: Float, z: Float, eyeX: Float, eyeY: Float, eyeZ: Float, highest: Float, heightAt: (x: Float, z: Float) -> Float): Boolean {
        val dx = eyeX - x
        val dy = eyeY - y
        val dz = eyeZ - z
        // Looking up at it from below does not occur
        if (dy <= 0f) return false
        val steps = stepsOf(hypot(dx, dz) * max(0f, (highest - y) / dy))
        val far = ((highest - y) / dy).coerceIn(0f, 1f)
        for (i in 1..steps) {
            val t = far * i / steps
            // Not over the ground it stands on
            if (heightAt(x + dx * t, z + dz * t) > y + dy * t + 0.01f) return true
        }
        return false
    }

    /** @param hidden of so many places along it */
    fun isLostFromSight(hidden: Int, of: Int) = hidden * 5 >= of * 2

    fun stepsOf(length: Float) = (length / STEP).toInt().coerceIn(1, 60)
}
