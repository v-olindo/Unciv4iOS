package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.glutils.ShaderProgram

/**
 *  What sets one person of a group apart from the next: build, colouring, place in the group, and how it passes the time.
 *  All of it follows from the unit's id, so that everybody looks the same tomorrow. One model file serves all of them.
 */
/**
 *  @param flagBearer which of the group carries a flag, below 0 if nobody does
 *  @param outfits how many different people the model has: 3, or 2 of large things
 */
class Individual(unitId: Int, index: Int, flagBearer: Int = -1, outfits: Int = 3) {
    private var seed = (unitId * 73_856_093) xor ((index + 1) * 19_349_663)

    /** Between -1 and 1 */
    private fun next(): Float {
        seed = seed * 1_664_525 + 1_013_904_223
        return ((seed ushr 8) and 0xFFFF) / 32_767.5f - 1f
    }

    val asideX = next()
    val asideZ = next()
    private val turning = next() * 9f
    val height = 1f + next() * 0.04f
    val girth = 1f + next() * 0.04f
    private val phase = (next() + 1f) * 30f
    private val pace = 1f + next() * 0.10f
    /** Neighbours never stand alike, but not every group is arranged the same */
    private val stance = (if (flagBearer < 0) (unitId * 7 / 3).mod(3) + index else index - flagBearer + WITH_FLAG).mod(3)
    /** Degrees. They look about them, not all the same way. */
    val turn = TURNS[stance] + turning
    /** Seconds behind the first one when a group strikes */
    private val hesitation = (next() + 1f) * 0.05f

    private val skin = next()
    private val hair = next()
    internal val cloth = 1f + next() * 0.16f
    internal val fading = 0.5f + next() * 0.5f
    /** From paler to more tanned; from fair or grey to dark */
    internal val skinTone = floatArrayOf(1f + skin * 0.09f, 1f + skin * 0.12f, 1f + skin * 0.14f)
    internal val hairTone = floatArrayOf(0.92f + hair * 0.20f, 0.94f + hair * 0.19f, 0.98f + hair * 0.17f)
    /** Which of the three it wears. Of two, neighbours never are the same. */
    internal val outfit = if (outfits == 3) stance else (unitId + index).mod(outfits)

    fun clip(clip: String, isAsleep: Boolean, isDugIn: Boolean, model: UnitModel): String {
        if (clip != "idle") return clip
        val wanted = when {
            // Not everybody can sit down in what they wear
            isAsleep -> if (stance == 1 && model.hasClip("rest2")) "rest2" else if (stance < 2) "rest" else "idle3"
            isDugIn -> if (stance < 2) "guard" else "idle2"
            else -> STANCES[stance]
        }
        return if (model.hasClip(wanted)) wanted else clip
    }

    /** Where in a clip that goes on and on it is after [time] seconds */
    fun loopTime(time: Float) = time * pace + phase

    fun strikeTime(time: Float) = (time - hesitation).coerceAtLeast(0f)

    private companion object {
        /** The third outfit has it, see _pennant in tools/models3d/real_modern.py */
        const val WITH_FLAG = 2
        val STANCES = arrayOf("idle", "idle2", "idle3")
        /** Their bits in a vertex's mask */
        val OUTFITS = floatArrayOf(1f, 2f, 4f)
        val TURNS = floatArrayOf(-4f, 24f, -24f)
    }

    fun setLooks(shader: ShaderProgram) {
        if (!shader.hasUniform("u_skin")) return
        shader.setUniformf("u_skin", skinTone[0], skinTone[1], skinTone[2])
        shader.setUniformf("u_hair", hairTone[0], hairTone[1], hairTone[2])
        // How deeply it is dyed, and how much sun and rain have taken of that
        shader.setUniformf("u_cloth", cloth, fading)
    }

    /** Also for shadows. Everybody in a group wears something else, see tools/models3d/outfits.py. */
    fun setOutfit(shader: ShaderProgram) = shader.setUniformf("u_outfit", OUTFITS[outfit])
}
