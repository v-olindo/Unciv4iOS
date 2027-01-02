package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModel
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.pow

/** Where the sea cuts a hull, in lengths of its model: bow and stern along it, half its breadth, and its middle aside (boats in pairs do not lie in the middle) */
class Waterline(val bow: Float, val stern: Float, val half: Float, val aside: Float) {
    val length get() = bow - stern
    val middle get() = (bow + stern) / 2

    companion object {
        /** Where triangles of the hull cross the surface of the sea, or `null` for what has no hull */
        fun of(vertices: FloatArray, stride: Int, indices: ShortArray, isHull: (Int) -> Boolean): Waterline? {
            var bow = -Float.MAX_VALUE
            var stern = Float.MAX_VALUE
            var left = -Float.MAX_VALUE
            var right = Float.MAX_VALUE
            for (t in 0 until indices.size / 3) for (k in 0..2) {
                val a = (indices[t * 3 + k].toInt() and 0xFFFF) * stride
                val b = (indices[t * 3 + (k + 1) % 3].toInt() and 0xFFFF) * stride
                val ya = vertices[a + 1]
                val yb = vertices[b + 1]
                if (ya < 0f == yb < 0f || !isHull(a) || !isHull(b)) continue
                val share = ya / (ya - yb)
                val x = mix(vertices[a], vertices[b], share)
                val z = mix(vertices[a + 2], vertices[b + 2], share)
                bow = max(bow, z)
                stern = kotlin.math.min(stern, z)
                left = max(left, x)
                right = kotlin.math.min(right, x)
            }
            if (bow - stern < 0.05f || left - right < 0.02f) return null
            return Waterline(bow, stern, (left - right) / 2, (left + right) / 2)
        }
    }
}

/**
 *  What a hull does to the sea around it: a torn white line where the water laps at it, a wave thrown to both sides by the bow, and [Froth] that stays behind. All of it follows the
 *  [Waterline] of the ship and lies on the ground as shadows do, in one draw call with them, above the waves that the ground's shader makes.
 */
internal object SeaFoam {
    private val color = Color()

    /**
     *  @param scale of the figure against its model
     *  @param wake how much way is on her, 0 to 1
     *  @param rolling seconds, for the water that laps up and down the side
     */
    fun around(ground: BillboardBatch, effects: GeneratedTextures.Effects, line: Waterline, x: Float, y: Float, z: Float, alongX: Float, alongZ: Float, scale: Float, alpha: Float, wake: Float, rolling: Float) {
        fun at(ahead: Float, region: TextureRegion, long: Float, wide: Float, strength: Float, aside: Float = line.aside) {
            val out = aside * scale
            val on = ahead * scale
            ground.addFlat(region, x + alongX * on + alongZ * out, y, z + alongZ * on - alongX * out, long * scale, wide * scale, color.set(0.93f, 0.98f, 1f, strength * alpha), alongX, alongZ)
        }
        val lap = 0.5f + 0.5f * MathUtils.sin(rolling * 1.7f)
        val length = line.length
        val beam = line.half * 2
        // The picture's hull is 0.88 of its length and 0.52 of its height
        // and a little wider than she is, as sides that lean out would hide it
        at(line.middle, effects.hullLine, length / 0.88f * (1.02f + 0.01f * lap), (beam + 0.07f) / 0.52f * (1.04f + 0.06f * lap + 0.15f * wake), 0.55f + 0.12f * lap + 0.25f * wake)
        if (wake <= 0f) return
        // Her bow is at 0.94 of the picture's length. It grows out of the bow as she gathers way.
        val long = length * (0.45f + 0.55f * wake)
        at(line.bow + 0.03f * long - long / 2, effects.bowWave, long, beam * (1.5f + 1.6f * wake), 0.95f * wake)
        // Churned water under the counter
        at(line.stern - beam * 0.35f, effects.froth, beam * 2.0f, beam * 1.15f, 0.75f * wake)
    }
}

/** A patch of white water that a ship leaves behind: it stays where it is or runs off to the side, spreads, and comes apart */
internal class Froth(
    private val region: TextureRegion, private val x: Float, private val z: Float, private val alongX: Float, private val alongZ: Float, private val long: Float, private val wide: Float,
    private val strength: Float, private val seconds: Float, private val spread: Float, private val driftX: Float = 0f, private val driftZ: Float = 0f
) : Effect {
    private var time = 0f

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < seconds
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time / seconds
        val alpha = strength * smoothStep(0f, 0.05f, t) * (1 - t).pow(1.6f)
        // Waves lose their speed as they run
        val run = (1f - exp(-DRAG * time)) / DRAG
        ground.addFlat(region, x + driftX * run, 0.014f, z + driftZ * run, long * (1f + 0.5f * spread * t), wide * (1f + spread * t), color.set(0.92f, 0.98f, 1f, alpha), alongX, alongZ)
    }

    companion object {
        private const val DRAG = 2.2f
        /** On either side of a ship with oars, as many as can be told apart */
        private const val SWIRLS = 5
        private val color = Color()

        /** As steep as the waves of every ship lie behind her, whatever her speed: Kelvin's 19.5 degrees */
        private const val ASIDE = 0.354f

        /** From 0 to 1, always the same for the same two */
        private fun random(number: Int, what: Int): Float {
            val wave = MathUtils.sin(number * 12.99f + what * 78.23f) * 437.585f
            return wave - MathUtils.floor(wave)
        }

        /** Where the wash of a ship comes from, ahead of her middle in lengths of the model */
        fun sternOf(line: Waterline) = line.stern + line.length * 0.06f

        /**
         *  What she leaves on a stretch of her way.
         *  @param number counts up, so that no patch lies as the last one did: each has its own size, turn and place, or the eye finds the pattern in them
         *  @param x of her stern on its way, which swings out as she turns, and [z]
         *  @param alongX where her stern goes
         *  @param speed of the ship over the map
         */
        fun behind(put: (Effect) -> Unit, effects: GeneratedTextures.Effects, line: Waterline, x: Float, z: Float, alongX: Float, alongZ: Float, headX: Float, headZ: Float, scale: Float, number: Int, speed: Float) {
            val beam = line.half * 2 * scale
            val turn = 1.1f * (random(number, 0) - 0.5f) + if (random(number, 1) < 0.5f) PI.toFloat() else 0f
            val cos = MathUtils.cos(turn)
            val sin = MathUtils.sin(turn)
            val out = (random(number, 2) - 0.5f) * 0.45f * beam
            val side = if (random(number, 3) < 0.5f) 1f else -1f
            val large = 0.75f + 0.65f * random(number, 4)
            put(Froth(effects.froth, x + alongZ * out, z - alongX * out, alongX * cos - alongZ * sin, alongZ * cos + alongX * sin, beam * 1.9f * large, beam * 1.15f * large * side,
                0.42f + 0.28f * random(number, 5), 1.9f + 1.1f * random(number, 6), 0.9f))
            // The bow wave runs off to both sides
            val bow = (line.bow - line.length * 0.08f - sternOf(line)) * scale
            val run = (speed * ASIDE).coerceAtMost(1.1f)
            for (to in -1..1 step 2) {
                val lean = 0.20f + 0.14f * random(number, 7 + to)
                val crestX = headX - to * headZ * lean
                val crestZ = headZ + to * headX * lean
                val size = hypot(crestX, crestZ)
                val long = 0.8f + 0.5f * random(number, 9 + to)
                put(Froth(effects.froth, x + headX * bow + headZ * to * beam * 0.42f, z + headZ * bow - headX * to * beam * 0.42f, crestX / size, crestZ / size, beam * 2.2f * long, beam * 0.42f * side, 0.50f, 1.5f, 0.8f,
                    headZ * to * run, -headX * to * run))
            }
        }

        /** Two rows of swirls where the oars have left the water */
        fun puddles(put: (Effect) -> Unit, effects: GeneratedTextures.Effects, line: Waterline, reach: Float, x: Float, z: Float, headX: Float, headZ: Float, scale: Float, number: Int) {
            val each = line.length * 0.80f / SWIRLS
            for (to in -1..1 step 2) for (i in 0 until SWIRLS) {
                val out = (line.aside + to * reach) * scale
                val on = (line.middle + (i - (SWIRLS - 1) / 2f) * each) * scale
                val mine = number * SWIRLS * 2 + i * 2 + (to + 1) / 2
                val turn = 1.4f * (random(mine, 0) - 0.5f) + if (random(mine, 1) < 0.5f) PI.toFloat() else 0f
                val cos = MathUtils.cos(turn)
                val sin = MathUtils.sin(turn)
                val large = 0.75f + 0.5f * random(mine, 2)
                put(Froth(effects.froth, x + headX * on + headZ * out, z + headZ * on - headX * out, headX * cos - headZ * sin, headZ * cos + headX * sin, each * 0.90f * large * scale, abs(reach - line.half) * 0.70f * large * scale, 0.55f, 1.5f, 0.6f))
            }
        }
    }
}
