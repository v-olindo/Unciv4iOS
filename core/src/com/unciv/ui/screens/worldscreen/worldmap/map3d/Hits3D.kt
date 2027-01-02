package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import kotlin.math.abs
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/** What strikes the target, which decides what is seen there */
enum class Weapon { Blade, Arrow, Stone, Bullet, Shell, Bomb }

internal interface Effect {
    /** @return whether there is more to show */
    fun advance(delta: Float): Boolean
    /** @param far Grows with the distance of the camera, for things to be seen from there */
    fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float)
}

/**
 *  Fire from the mouth of a big gun and the cloud that rolls out behind it, in the direction ([alongX], [alongZ]).
 *  @param delay seconds until it goes off
 *  @param seed of guns that fire together, each has another: no two clouds are alike, and side by side they become one bank
 *  @param seconds that it is seen. Black powder hangs over the water for longer than what came after it.
 */
internal class MuzzleBlast(
    private val x: Float, private val y: Float, private val z: Float, private val alongX: Float, private val alongZ: Float, private val usualSize: Float, private val delay: Float,
    private val seed: Int = 0, private val seconds: Float = SECONDS
) : Effect {
    private var time = 0f
    private val color = Color()

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < delay + seconds
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time - delay
        if (t < 0f) return
        val size = usualSize * far
        val puffs = if (isEconomical) 3 else 6
        for (i in 0 until puffs) {
            val share = ((i + 0.8f * (random(i, 0) - 0.5f)) / (puffs - 1f)).coerceIn(0f, 1f)
            val spread = 1 - exp(-(2.6f + 2.8f * random(i, 1)) * t)
            val out = size * (0.08f + (0.50f + 0.45f * random(i, 2)) * spread * share)
            val aside = size * 0.60f * (random(i, 3) - 0.5f) * spread
            val wide = size * (0.16f + (0.24f + 0.42f * random(i, 4)) * spread + 0.12f * t)
            val tall = wide * (0.72f + 0.40f * random(i, 5))
            val rise = size * ((0.05f + 0.30f * random(i, 6)) * spread + (0.05f + 0.12f * random(i, 7)) * t)
            // The wind takes all of it the same way
            val drift = size * 0.07f * t * t
            val fade = smoothStep(seconds * (0.62f + 0.38f * random(i, 8)), seconds * 0.12f, t)
            val shade = 0.90f + 0.10f * random(i, 9)
            sprites.add(
                puff, x + alongX * out - alongZ * aside + drift, y + rise, z + alongZ * out + alongX * aside, if (random(i, 10) < 0.5f) wide else -wide, tall, 0f, 0f, 1.6f,
                color.set(shade, shade * 0.985f, shade * 0.95f, (0.50f + 0.35f * random(i, 11)) * fade)
            )
        }
        val heat = 1 - t / 0.16f
        if (heat > 0f) {
            for (i in 0..2) {
                val out = size * (0.10f + 0.16f * i)
                val wide = size * (0.42f - 0.09f * i)
                sprites.add(dot, x + alongX * out, y, z + alongZ * out, wide, wide, 0f, 0f, 2.2f, color.set(1f, 0.80f - 0.12f * i, 0.36f, heat))
            }
            sprites.add(dot, x, y, z, size * 1.3f, size * 1.3f, 0f, 0f, 2.3f, color.set(1f, 0.93f, 0.70f, heat * if (seed == 0) 0.8f else 0.35f))
        }
    }

    private fun random(puff: Int, what: Int): Float {
        val wave = MathUtils.sin(seed * 12.99f + puff * 78.23f + what * 37.72f) * 437.585f
        return wave - MathUtils.floor(wave)
    }

    companion object {
        const val SECONDS = 1.7f
    }
}

/**
 *  Solid iron that goes into the side of a wooden ship: no fire, but splinters, the dust of old timber, and the sea thrown up under those that hit low.
 *  Along ([alongX], [alongZ]) her side, where [half] is half of it, one after the other.
 */
internal class SolidShotHit(
    private val x: Float, private val y: Float, private val z: Float, private val alongX: Float, private val alongZ: Float, private val half: Float, private val scale: Float, private val balls: Int, private val haste: Float = 1f
) : Effect {
    private var time = 0f
    private val color = Color()

    override fun advance(delta: Float): Boolean {
        time += delta * haste
        return time < SECONDS + balls * APART
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val size = scale * far
        for (ball in 0 until balls) {
            val t = time - ball * APART
            if (t < 0f || t > SECONDS) continue
            val at = ((ball * 0.618f + 0.2f) % 1f * 2 - 1) * 0.72f * half
            val atX = x + alongX * at
            val atZ = z + alongZ * at
            val isLow = ball % 3 == 2
            val atY = y + (if (isLow) 0.05f else 0.16f + 0.05f * (ball % 2)) * scale
            val spread = 1 - exp(-5f * t)
            val fade = smoothStep(SECONDS, 0.1f, t)
            if (isLow) {
                val up = t / 0.9f
                if (up < 1f) {
                    val tall = size * 0.75f * (1 - (2 * up - 1) * (2 * up - 1)).coerceAtLeast(0f)
                    sprites.add(puff, atX, atY + tall * 0.45f, atZ, size * (0.14f + 0.16f * up), tall, 0f, 0f, 1.4f, color.set(0.95f, 0.98f, 1f, 0.9f * (1 - up * up)))
                }
            } else for (i in 0 until if (isEconomical) 1 else 3) {
                val wide = size * (0.10f + (0.16f + 0.07f * i) * spread)
                sprites.add(puff, atX + size * 0.10f * (i - 1) * spread, atY + size * (0.03f + 0.07f * i) * spread, atZ, if ((i + ball) % 2 == 0) wide else -wide, wide * 0.8f, 0f, 0f, 1.4f, color.set(0.74f, 0.66f, 0.55f, 0.62f * fade))
            }
            val flash = 1 - t / 0.07f
            if (flash > 0f) sprites.add(dot, atX, atY, atZ, size * 0.22f, size * 0.22f, 0f, 0f, 1.8f, color.set(1f, 0.90f, 0.66f, flash))
            // Splinters, long and light, which turn as they fly
            for (i in 0 until if (isEconomical) 3 else 7) {
                val angle = i * 2.4f + ball * 1.3f
                val speed = size * (0.50f + 0.35f * MathUtils.sin(i * 3.7f + ball))
                val height = size * (1.15f + 0.45f * MathUtils.sin(i * 5.1f + ball)) * t - 2.4f * t * t
                if (height < -0.12f * scale) continue
                val turned = abs(MathUtils.sin(t * 9f + i * 1.7f))
                sprites.add(dot, atX + MathUtils.cos(angle) * speed * t, atY + height, atZ + MathUtils.sin(angle) * speed * t * 0.7f, size * (0.035f + 0.13f * turned), size * (0.155f - 0.11f * turned), 0f, 0f, 1.6f,
                    if (i % 2 == 0) color.set(0.30f, 0.19f, 0.11f, 1f) else color.set(0.62f, 0.46f, 0.28f, 1f))
            }
        }
    }

    private companion object {
        const val SECONDS = 1.5f
        const val APART = 0.085f
    }
}

/** What a blow leaves for a moment: sparks, dust, flying rubble, fire and smoke. Everything is a function of [time], so frames can be dropped. */
internal class Hit(private val weapon: Weapon, private val x: Float, private val y: Float, private val z: Float, private val isCity: Boolean, private val isAtSea: Boolean = false,
                   /** How high smoke has to rise to be seen above the name of a city */
                   private val clearHeight: Float = 0f,
                   /** If more than 1, smaller and over that much sooner, so as not to hide what comes of it */
                   private val haste: Float = 1f,
                   /** Of a missile, which comes once and is gone: larger, and with a ring of dust running away from it */
                   private val isMissile: Boolean = false) : Effect {
    private var time = 0f
    private val bursts = when {
        !isCity -> 1
        weapon == Weapon.Bomb -> 5
        weapon == Weapon.Shell -> 3
        weapon == Weapon.Stone -> 2
        else -> 5
    }

    override fun advance(delta: Float): Boolean {
        time += delta * haste
        return time < SECONDS + bursts * DELAY
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val far = (if (haste > 1f) 0.7f * sqrt(far) else far) * if (isMissile) 1.45f else 1f
        val ring = time / RING_SECONDS
        if (isMissile && ring < 1f) {
            val out = far * 1.5f * (1 - (1 - ring) * (1 - ring))
            val pieces = if (isEconomical) 14 else 28
            for (i in 0 until pieces) {
                val angle = i * 2 * PI.toFloat() / pieces
                val cos = MathUtils.cos(angle)
                val sin = MathUtils.sin(angle)
                ground.addFlat(dot, x + cos * out, y + 0.08f, z + sin * out, 2 * PI.toFloat() * out / pieces * 2.1f, 0.16f * far, color.set(1f, 0.95f, 0.84f, 0.85f * (1 - ring)), -sin, cos)
            }
        }
        for (i in 0 until bursts) {
            val since = time - i * DELAY
            if (since < 0f || since > SECONDS) continue
            // All over the town, first at the side that is seen
            val angle = 1.35f + i * 2.4f
            val out = if (isCity) 0.52f - 0.07f * i else 0f
            val atX = x + MathUtils.cos(angle) * out
            val atZ = z + MathUtils.sin(angle) * out * 0.9f
            val atY = y + if (isCity) 0.16f + 0.05f * (i % 3) else 0.10f
            when (weapon) {
                Weapon.Shell -> explode(sprites, ground, dot, puff, atX, atY, atZ, since, i, far * if (isCity) 0.85f else 0.72f, isEconomical)
                Weapon.Bomb -> explode(sprites, ground, dot, puff, atX, atY, atZ, since, i, far * if (isCity) 1.2f else 1f, isEconomical)
                Weapon.Stone -> crumble(sprites, dot, puff, atX, atY, atZ, since, i, far)
                Weapon.Bullet -> {
                    if (since < 0.14f) sprites.add(dot, atX, atY, atZ, 0.20f * far, 0.20f * far, 0f, 0f, 1.5f, color.set(1f, 0.88f, 0.55f, 0.95f * (1 - since / 0.14f)))
                    crumble(sprites, dot, puff, atX, atY, atZ, since * 1.3f, i, 0.58f * far)
                }
                else -> crumble(sprites, dot, puff, atX, atY, atZ, since * 1.2f, i, 0.62f * far)
            }
        }
    }

    private fun explode(
        sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, x: Float, y: Float, z: Float, t: Float, seed: Int, size: Float, isEconomical: Boolean
    ) {
        val fade = smoothStep(SECONDS, SECONDS * 0.35f, t)
        // Scorched ground
        if (!isAtSea) ground.addFlat(dot, x, y - 0.06f, z, 0.9f * size, 0.9f * size, color.set(0.05f, 0.04f, 0.03f, 0.5f * fade))
        // Black smoke that rolls upwards
        val puffs = if (isEconomical) 3 else 6
        val rise = 1 - exp(-1.5f * t)
        val height = max(size * 0.95f, clearHeight + 0.5f)
        for (i in 0 until puffs) {
            val share = i / (puffs - 1f)
            val sway = 0.13f * MathUtils.sin(seed * 2.1f + i * 2.6f)
            val wide = size * (0.34f + 0.46f * rise + 0.14f * share)
            val shade = 0.36f + 0.12f * MathUtils.sin(i * 1.9f + seed) + 0.22f * share
            sprites.add(
                puff, x + sway + 0.22f * t * share, y + rise * (size * 0.10f + height * share), z, wide, wide, 0f, 0f, 1.5f,
                color.set(shade * 1.05f, shade, shade * 0.94f, 0.92f * fade * smoothStep(0f, 0.12f, t))
            )
        }
        rubble(sprites, dot, x, y, z, t, seed, size, if (isEconomical) 4 else 9)
        // Dust along the ground, or water thrown up
        for (i in 0 until if (isEconomical) 3 else 6) {
            // Uneven, or it would look like a flower
            val angle = i * 1.047f + seed + 0.5f * MathUtils.sin(i * 4.3f + seed)
            val uneven = 0.75f + 0.35f * MathUtils.sin(i * 2.9f + seed * 1.7f)
            val out = size * 0.50f * rise * uneven
            val wide = size * (0.26f + 0.40f * rise) * uneven
            sprites.add(
                puff, x + MathUtils.cos(angle) * out, y, z + MathUtils.sin(angle) * out * 0.7f, wide, wide * 0.7f, 0f, 0.02f, 1.2f,
                if (isAtSea) color.set(0.94f, 0.98f, 1f, 0.70f * fade) else color.set(1f, 0.90f, 0.74f, 0.52f * fade)
            )
        }
        // Fire, brightest at first
        val heat = 1 - t / 0.62f
        if (heat > 0f) for (i in 0 until 4) {
            val angle = i * 1.9f + seed
            val out = size * (0.07f + 0.20f * (1 - heat)) * (0.6f + 0.4f * (i % 2))
            val wide = size * (0.30f + 0.36f * (1 - heat * heat)) * (1f - 0.12f * i)
            val atX = x + MathUtils.cos(angle) * out
            val atY = y + size * (0.10f + 0.24f * (1 - heat)) + 0.05f * i
            val strength = heat.pow(0.45f)
            sprites.add(puff, atX, atY, z, wide, wide, 0f, 0f, 2f, color.set(1f, mix(0.55f, 1f, heat), mix(0.12f, 0.75f, heat * heat), strength))
            // Glows from within
            sprites.add(dot, atX, atY, z, wide * 0.9f, wide * 0.9f, 0f, 0f, 2.1f, color.set(1f, mix(0.45f, 0.95f, heat), mix(0.05f, 0.60f, heat * heat), strength * 0.45f))
        }
        val flash = 1 - t / 0.13f
        if (flash > 0f) for (i in 0..1) sprites.add(dot, x, y + 0.12f, z, (1f + i) * size, (1f + i) * size, 0f, 0f, 3f, color.set(1f, 0.96f, 0.80f, flash))
    }

    /** Stones and dust where a wall is hit */
    private fun crumble(sprites: BillboardBatch, dot: TextureRegion, puff: TextureRegion, x: Float, y: Float, z: Float, t: Float, seed: Int, size: Float) {
        val fade = smoothStep(1.5f, 0.15f, t)
        if (fade <= 0f) return
        val spread = 1 - exp(-3f * t)
        for (i in 0 until 5) {
            val angle = i * 1.256f + seed
            val wide = size * (0.20f + 0.36f * spread)
            sprites.add(
                puff, x + MathUtils.cos(angle) * size * 0.34f * spread, y + size * (0.06f + 0.30f * spread * (0.6f + 0.4f * (i % 2))), z + MathUtils.sin(angle) * size * 0.2f * spread,
                wide, wide, 0f, 0f, 1.2f, color.set(1f, 0.93f, 0.80f, 0.80f * fade)
            )
        }
        rubble(sprites, dot, x, y, z, t, seed, size, 6)
    }

    private fun rubble(sprites: BillboardBatch, dot: TextureRegion, x: Float, y: Float, z: Float, t: Float, seed: Int, size: Float, count: Int) {
        if (t > 1f) return
        for (i in 0 until count) {
            val angle = i * 2.4f + seed * 1.3f
            val speed = size * (0.55f + 0.35f * MathUtils.sin(i * 3.7f + seed))
            val height = size * (1.5f + 0.5f * MathUtils.sin(i * 5.1f)) * t - 2.4f * t * t
            if (height < -0.1f) continue
            sprites.add(
                dot, x + MathUtils.cos(angle) * speed * t, y + max(0f, height), z + MathUtils.sin(angle) * speed * t * 0.7f,
                0.075f * size.coerceAtLeast(0.6f), 0.075f * size.coerceAtLeast(0.6f), 0f, 0f, 1.6f, color.set(0.16f, 0.13f, 0.11f, 1f)
            )
        }
    }

    companion object {
        private const val SECONDS = 2.4f
        /** Between one burst and the next */
        private const val DELAY = 0.13f
        private const val RING_SECONDS = 0.7f
        /** Share of the health gone from which there is fire, and more than one column of smoke */
        private const val FIRES = 0.45f
        private const val MANY_FIRES = 0.42f
        private val TALL = floatArrayOf(0.26f, 0.46f, 0.33f, 0.24f, 0.40f)
        private val color = Color()

        /** An open fire of about half of [size] in height, with sparks. The same one always looks the same for a [seed]. */
        fun flames(
            sprites: BillboardBatch, dot: TextureRegion, flames: Array<TextureRegion>, x: Float, y: Float, z: Float, time: Float, seed: Int, size: Float, isEconomical: Boolean, towardsEye: Float = 1f
        ) {
            val flicker = 0.92f + 0.08f * MathUtils.sin(time * 9f + seed * 4f)
            sprites.add(dot, x, y + 0.14f * size, z, 0.62f * flicker * size, 0.50f * flicker * size, 0f, 0.03f * size, towardsEye * 0.9f, color.set(1f, 0.50f, 0.14f, 0.30f))
            // Three of different height, each in turns of four shapes
            for (i in 0..2) {
                val turn = (time * 7f + i * 1.7f + seed * 2.3f).toInt()
                val tall = TALL[(i + seed * 2).mod(TALL.size)] * size * (0.88f + 0.16f * MathUtils.sin(time * 8f + i * 2.1f + seed))
                val wide = tall * 0.80f * (if (turn / 2 % 2 == 0) 1f else -1f)
                sprites.add(flames[turn % 2], x + (i - 1) * 0.12f * size, y + (0.045f * MathUtils.sin(i * 2.3f + seed * 1.3f) - 0.02f) * size, z, wide, tall, 0f, tall * 0.48f, towardsEye * (1f + 0.02f * i), color.set(1f, 1f, 1f, 1f))
            }
            if (isEconomical) return
            for (i in 0 until 5) {
                val age = (time * 0.75f + i * 0.2f + seed * 0.07f) % 1f
                val sway = 0.10f * MathUtils.sin(i * 2.7f + age * 5f) + 0.12f * age
                val spark = 0.030f * size * (1f - 0.5f * age)
                sprites.add(dot, x + sway * size, y + (0.25f + 0.85f * age) * size, z, spark, spark, 0f, 0f, towardsEye * 1.6f, color.set(1f, 0.80f - 0.45f * age, 0.30f * (1 - age), 1f - age * age))
            }
        }

        /** Smoke over a city that has suffered. [damage]: share of its health that is gone. [height]: up to where the smoke rises.
         *  [burnt]: x and z of burnt houses, seen from [x] and [z]. */
        fun smolder(sprites: BillboardBatch, dot: TextureRegion, puff: TextureRegion, flames: Array<TextureRegion>, x: Float, y: Float, z: Float, time: Float, damage: Float, seed: Int, isEconomical: Boolean, size: Float = 1f, height: Float = 1.25f * size, burnt: List<FloatArray> = emptyList()) {
            val columns = if (damage > 0.75f) 3 else if (damage > MANY_FIRES) 2 else 1
            // The higher, the more it takes to leave no gaps
            val puffs = ((if (isEconomical) 4 else 7) * (0.5f + 0.4f * height / size)).toInt().coerceIn(4, 14)
            for (column in 0 until columns) {
                val angle = seed * 1.7f + column * 2.3f
                // Over houses that have burnt, if there are any, and spread over the town
                val house = if (burnt.size < columns) null else burnt[column * burnt.size / columns]
                val atX = if (house != null) x + house[0] else x + MathUtils.cos(angle) * 0.36f * size
                val atZ = if (house != null) z + house[1] else z + MathUtils.sin(angle) * 0.32f * size
                if (damage > FIRES) flames(sprites, dot, flames, atX, y, atZ, time, column, size, isEconomical)
                for (i in 0 until puffs) {
                    val age = (time * 0.21f / height.coerceAtLeast(1f) + (i + column * 0.4f) / puffs) % 1f
                    val wide = (0.20f + 0.62f * age) * size
                    // Black over open fire
                    val shade = (if (damage > FIRES) 0.15f else 0.30f) + 0.26f * age
                    sprites.add(
                        puff, atX + (0.42f * age * age + 0.03f * MathUtils.sin(time + i)) * size, y + 0.20f * size + height * age, atZ, wide, wide, 0f, 0f, 1.5f,
                        color.set(shade, shade * 0.97f, shade * 0.93f, 0.90f * smoothStep(0f, 0.10f, age) * smoothStep(1f, 0.55f, age))
                    )
                }
            }
        }
    }
}
