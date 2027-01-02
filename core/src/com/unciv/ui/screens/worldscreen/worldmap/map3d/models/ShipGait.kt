package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.g3d.model.Animation
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.min

/**
 *  Ships modelled in Blender (tools/models3d/studio/shipyard.py) under way. Their `walk` clip is one stroke of the oars, `idle` how everything lies still, and `slack` the sails without wind.
 *  The stroke follows the way covered, sails fill as she gathers way and shake in a turn, and the crew leans against the roll. All of that moves bones without turning them: an oar hangs between
 *  one bone at its handle and one at its blade, a sail between the yard and one for its belly. Allocates nothing once it is made.
 */
class ShipGait private constructor(private val skeleton: GaitSkeleton, private val moving: IntArray, private val cycle: FloatArray, private val still: FloatArray,
                                   private val sails: IntArray, private val slack: FloatArray) {
    private val hull = skeleton.find("hull")
    private val sway = skeleton.find("sway")
    private val helms = intArrayOf(skeleton.find("steer"), skeleton.find("steerL"))
    private val hasOars = skeleton.find("bladeR") >= 0

    fun pose(step: Step) {
        val going = smoothStep(0.05f, 0.9f, step.speed)
        val t = step.time + step.chance * 20f
        // One long swell and a shorter one across it
        val pitch = 1.1f * MathUtils.sin(t * 2.1f) + 0.4f * MathUtils.sin(t * 3.7f + 1f)
        val rolling = 1.7f * MathUtils.sin(t * 1.5f + 0.7f) + 0.6f * MathUtils.sin(t * 2.9f)
        // She leaps ahead with every stroke
        val beat = MathUtils.PI2 * step.phase
        val surge = if (hasOars) 0.016f * MathUtils.sin(beat - 0.6f) * going else 0f
        val heel = (step.turning * 0.07f).coerceIn(-9f, 9f)
        skeleton.straighten(hull)
        skeleton.turn(hull, pitch * (0.6f + 0.7f * going) - 1.4f * going - step.acceleration.coerceIn(-4f, 4f) * 0.7f, 0f, rolling + heel)
        skeleton.shift(hull, 0f, 0.010f * MathUtils.sin(t * 2.1f + 1f), surge)

        val at = (step.phase - floor(step.phase)) * MOMENTS
        val first = min(at.toInt(), MOMENTS - 1)
        val k = at - first
        for ((i, bone) in moving.withIndex()) {
            val a = (first * moving.size + i) * 3
            val b = ((first + 1) % MOMENTS * moving.size + i) * 3
            skeleton.straighten(bone)
            fun now(axis: Int) = mix(still[i * 3 + axis], cycle[a + axis] * (1 - k) + cycle[b + axis] * k, going)
            skeleton.shift(bone, now(0), now(1), now(2))
        }

        // The wind is always with her, as in a play. A gust now and then, and less of it while she comes round.
        val gust = 0.5f * MathUtils.sin(t * 1.3f) + 0.3f * MathUtils.sin(t * 3.1f + 2f)
        val full = (0.46f + 0.16f * gust + 0.50f * going - min(0.45f, abs(step.turning) * 0.004f)).coerceIn(0f, 1.04f)
        for ((i, bone) in sails.withIndex()) {
            // Those behind one another fill one after the other
            val own = 1f - (full + 0.05f * MathUtils.sin(t * 2.3f - i * 0.9f)).coerceIn(0f, 1.05f)
            skeleton.straighten(bone)
            skeleton.shift(bone, slack[i * 3] * own, slack[i * 3 + 1] * own, slack[i * 3 + 2] * own)
        }
        if (sway >= 0) {
            skeleton.straighten(sway)
            skeleton.shift(sway, 0.005f * (rolling + heel), 0f, -0.006f * step.acceleration.coerceIn(-4f, 4f) + 0.004f * pitch)
        }
        for (helm in helms) {
            skeleton.straighten(helm)
            skeleton.turn(helm, 0f, (step.turning * 0.25f).coerceIn(-28f, 28f) + 2f * MathUtils.sin(t * 1.3f), 0f)
        }
    }

    companion object {
        /**
         *  Where along a ship one of several guns stands that share a bone, which is where the middle one is. Bones are as far apart as [each] guns and one more, so that the shots come out of ports and not
         *  out of the wood between them: see `ports` in tools/models3d/studio/sailing.py.
         *  @param apart from one bone to the next
         *  @param number from 0, at the bow
         */
        fun gunAlong(bone: Float, apart: Float, each: Int, number: Int) = bone + apart * ((each - 1) / 2f - number) / (each + 1)

        private const val MOMENTS = 24
        /** The clip that only those of the Blender studio have */
        const val SLACK = "slack"
        /** What the code above moves by itself */
        private val STEERED = setOf("hull", "sway", "steer", "steerL")

        /** `null` for ships of the older kind */
        fun of(skeleton: GaitSkeleton, clips: Array<Animation>): ShipGait? {
            val slack = clips.firstOrNull { it.id == SLACK } ?: return null
            val walk = clips.firstOrNull { it.id == "walk" } ?: return null
            val idle = clips.firstOrNull { it.id == "idle" } ?: return null
            val at = Vector3()
            fun shiftOf(clip: Animation, bone: String, time: Float): Vector3 {
                val track = clip.nodeAnimations.firstOrNull { it.node.id == bone }
                val keys = track?.translation ?: return at.setZero()
                if (keys.isEmpty) return at.setZero()
                val next = (0 until keys.size).firstOrNull { keys[it].keytime > time } ?: (keys.size - 1)
                val last = maxOf(0, next - 1)
                at.set(keys[last].value)
                val span = keys[next].keytime - keys[last].keytime
                if (span > 0f) at.lerp(keys[next].value, ((time - keys[last].keytime) / span).coerceIn(0f, 1f))
                return at.sub(track.node.translation)
            }
            val names = walk.nodeAnimations.map { it.node.id }
            val sails = names.filter { shiftOf(slack, it, 0f).len2() > 1e-8f }
            val moving = names.filter { it !in sails && it !in STEERED && walk.nodeAnimations.first { track -> track.node.id == it }.translation != null }
            fun FloatArray.put(to: Int, value: Vector3) { this[to] = value.x; this[to + 1] = value.y; this[to + 2] = value.z }
            val cycle = FloatArray(MOMENTS * moving.size * 3)
            for (moment in 0 until MOMENTS) for ((i, bone) in moving.withIndex()) cycle.put((moment * moving.size + i) * 3, shiftOf(walk, bone, walk.duration * moment / MOMENTS))
            val still = FloatArray(moving.size * 3)
            for ((i, bone) in moving.withIndex()) still.put(i * 3, shiftOf(idle, bone, 0f))
            val loose = FloatArray(sails.size * 3)
            for ((i, bone) in sails.withIndex()) loose.put(i * 3, shiftOf(slack, bone, 0f))
            return ShipGait(skeleton, IntArray(moving.size) { skeleton.find(moving[it]) }, cycle, still, IntArray(sails.size) { skeleton.find(sails[it]) }, loose)
        }
    }
}
