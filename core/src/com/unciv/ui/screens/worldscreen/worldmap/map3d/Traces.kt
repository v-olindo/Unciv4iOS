package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import kotlin.math.exp
import kotlin.math.max

/** A little cloud that rises, spreads and is gone: dust under feet and hooves, exhaust, spray */
internal class Puff(
    private val x: Float, private val y: Float, private val z: Float, private val size: Float, private val tint: Color,
    private val seconds: Float, private val rise: Float, private val driftX: Float = 0f, private val driftZ: Float = 0f
) : Effect {
    private var time = 0f
    /** From where it is, so that no two neighbours are alike */
    private val chance = (x * 37.7f + z * 91.3f).mod(1f)
    private val variety = 0.65f + 0.75f * chance
    private val isMirrored = (chance * 7).toInt() % 2 == 0

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < seconds
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time / seconds
        val wide = size * variety * (0.55f + 0.95f * (1 - exp(-2.5f * t)))
        val alpha = tint.a * smoothStep(0f, 0.12f, t) * (1 - t * t)
        val atX = x + driftX * time
        val atY = y + size * 0.25f + rise * time
        val atZ = z + driftZ * time
        // A soft haze with some shape in it, mirrored for every other one, or they would look like rows of the same thing
        sprites.add(dot, atX, atY, atZ, wide * 1.35f, wide * 1.1f, 0f, 0f, 0.8f, color.set(tint.r * 0.88f, tint.g * 0.88f, tint.b * 0.88f, alpha * 0.55f))
        sprites.add(puff, atX, atY, atZ, if (isMirrored) -wide else wide, wide * 0.85f, 0f, 0f, 0.8f, color.set(tint.r, tint.g, tint.b, alpha * 0.55f))
    }

    companion object {
        private val color = Color()
        val EXHAUST = Color(0.34f, 0.33f, 0.33f, 0.95f)
        val SPRAY = Color(1f, 1f, 1f, 0.85f)
        val POWDER = Color(0.97f, 0.96f, 0.93f, 0.80f)
        /** Made to hide behind */
        val SCREEN = Color(0.86f, 0.87f, 0.88f, 1f)
        private val GRASS = Color(1f, 0.92f, 0.70f, 0.80f)
        private val PLAINS = Color(1f, 0.90f, 0.66f, 0.90f)
        private val DESERT = Color(1f, 0.95f, 0.80f, 1f)
        private val SNOW = Color(1f, 1f, 1f, 1f)
        private val TUNDRA = Color(0.94f, 0.92f, 0.86f, 0.80f)

        /** What is stirred up on this kind of ground */
        fun dustOf(terrain: String) = when (terrain) {
            "Desert" -> DESERT
            "Snow" -> SNOW
            "Tundra" -> TUNDRA
            "Plains" -> PLAINS
            else -> GRASS
        }
    }
}

/** Something a fight or a march has left on the ground, for a few turns */
class Trace(val kind: Kind, val tile: Int, val x: Float, val z: Float, val alongX: Float, val alongZ: Float, val turn: Int, val size: Float = 1f) {
    enum class Kind(val turns: Int) { Tracks(1), Crater(3), Arrows(2) }

    /** 1 when it is new */
    fun freshness(now: Int) = max(0f, 1f - (now - turn) / kind.turns.toFloat())
}

/** The swing of a tool: a blow, and a moment to straighten up. All in one place follow the same beat, one after the other. */
object WorkBeat {
    private const val SECONDS = 1.7f
    private const val SWING = 0.9f

    /** Moment of the swing, or negative in between */
    fun swing(time: Float, seed: Int): Float = moment(time, seed).let { if (it < SWING) it else -1f }
    /** Seconds since the tool last hit the ground, or negative */
    fun sinceBlow(time: Float, seed: Int) = moment(time, seed) - Fight3D.STRIKE_AT
    private fun moment(time: Float, seed: Int) = (time + MathUtils.sin(seed * 1.7f) * 2f).mod(SECONDS)
}
