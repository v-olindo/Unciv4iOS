package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector3
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.sqrt

/** Rockets over a city that celebrates: streaks that fly apart and fall. Their width follows from how far they fly, so that they never turn into discs. */
internal object Fireworks {
    /** Seconds until a rocket bursts */
    const val RISE = 0.7f
    /** Seconds from the start until the last spark is out */
    const val DURATION = RISE + 1.5f

    /**
     *  @param cameraUp The camera's upward direction
     *  @param x,y,z Where it starts
     *  @param topX,topY Where it bursts
     *  @param radius How far its sparks fly
     *  @param age Seconds since the start
     *  @param paint Of most sparks, [second] of every fourth
     *  @param width Of a streak at its bright end
     *  @param far Grows with the distance of the camera, 1 from close by
     *  @param strength 0 to 1, for all of it
     */
    fun draw(
        sprites: BillboardBatch, dot: TextureRegion, cameraUp: Vector3, x: Float, y: Float, z: Float, topX: Float, topY: Float, radius: Float, age: Float,
        paint: Color, second: Color, count: Int, width: Float, far: Float, strength: Float
    ) {
        if (age < 0f || age > DURATION || strength <= 0f) return
        // The trail stays for a moment after the burst
        if (age < RISE + TRAIL) {
            fun share(at: Float) = (at / RISE).coerceIn(0f, 1f).let { 1 - (1 - it) * (1 - it) }
            for (k in 0 until TRAIL_PARTS) {
                val from = share(age - TRAIL * (k + 1) / TRAIL_PARTS)
                val to = share(age - TRAIL * k / TRAIL_PARTS)
                if (to <= from) continue
                fun alpha(at: Int) = (1 - at / TRAIL_PARTS.toFloat()) * strength
                sprites.addBand(
                    dot, cameraUp, mix(x, topX, from), mix(y, topY, from), z, mix(x, topX, to), mix(y, topY, to), z, width * 0.7f, width,
                    tail.set(1f, 0.62f, 0.22f, alpha(k + 1)), head.set(1f, 0.86f, 0.52f, alpha(k)), TOWARDS_EYE
                )
            }
            if (age < RISE) sprites.add(dot, mix(x, topX, share(age)), mix(y, topY, share(age)), z, width * 2.4f, width * 2.4f, 0f, 0f, TOWARDS_EYE, head.set(1f, 0.97f, 0.85f, strength))
        }
        val since = age - RISE
        if (since < 0f) return
        // A dark cloud behind them, or light sparks would be lost over sand and fields. From close by it would only look like soot.
        val cloud = smoothStep(0f, 0.25f, since) * smoothStep(1.45f, 0.4f, since) * strength
        sprites.add(dot, topX, topY - 0.1f * radius, z, radius * 3f, radius * 2.8f, 0f, 0f, TOWARDS_EYE - 0.1f, head.set(0.08f, 0.09f, 0.20f, mix(0.08f, 0.42f, smoothStep(1f, 1.35f, far)) * cloud))
        if (since < FLASH) sprites.add(dot, topX, topY, z, radius * 0.8f, radius * 0.8f, 0f, 0f, TOWARDS_EYE, head.set(1f, 0.96f, 0.84f, 0.85f * (1 - since / FLASH) * strength))
        val before = max(0f, since - 0.24f - 0.12f * since)
        for (i in 0 until count) {
            // As if on a ball. Not all fly equally far, or last equally long.
            val angle = i * 2.39996f
            val height = 1 - 2 * (i + 0.5f) / count
            val around = sqrt(1 - height * height)
            val reach = radius * (0.86f + 0.14f * ((i * 7) % 5) / 4f)
            val life = 1.05f + 0.4f * ((i * 3) % 7) / 6f
            val fade = smoothStep(life, life * 0.45f, since) * strength
            if (fade <= 0f) continue
            fun out(at: Float) = reach * (1 - exp(-3.6f * at))
            fun fall(at: Float) = radius * 0.62f * at * at
            val colour = if (i % 4 == 0) second else paint
            // They glimmer before they go out
            val glimmer = if (since < 0.6f) 1f else 0.7f + 0.3f * MathUtils.sin(since * 34f + i * 1.9f)
            val headX = topX + MathUtils.cos(angle) * around * out(since)
            val headY = topY + height * out(since) - fall(since)
            val headZ = z + MathUtils.sin(angle) * around * out(since)
            sprites.addBand(
                dot, cameraUp, topX + MathUtils.cos(angle) * around * out(before), topY + height * out(before) - fall(before), z + MathUtils.sin(angle) * around * out(before),
                headX, headY, headZ, width * 0.3f, width, tail.set(colour.r, colour.g, colour.b, 0f), head.set(colour.r, colour.g, colour.b, fade), TOWARDS_EYE
            )
            sprites.add(dot, headX, headY, headZ, width * (0.5f + 0.85f * fade), width * (0.5f + 0.85f * fade), 0f, 0f, TOWARDS_EYE, head.set(mix(colour.r, 1f, 0.55f), mix(colour.g, 1f, 0.55f), mix(colour.b, 1f, 0.55f), fade * glimmer))
        }
    }

    /** Seconds that the rocket's trail glows */
    private const val TRAIL = 0.42f
    private const val TRAIL_PARTS = 4
    private const val FLASH = 0.14f
    private const val TOWARDS_EYE = 1.2f
    private val head = Color()
    private val tail = Color()
}
