package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.g3d.model.Animation
import com.badlogic.gdx.graphics.g3d.model.Node
import com.badlogic.gdx.graphics.g3d.model.NodeKeyframe
import com.badlogic.gdx.graphics.g3d.model.NodePart
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Quaternion
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array

/**
 *  The bones of a model for poses that are worked out in the moment instead of being read from a clip, see [Gaits].
 *
 *  Every pose begins with a [carry]: how the arms hold what is in them, taken from one of the model's clips. Bones are then turned on top of that.
 *  All of it is arrays of numbers that are made once, so posing allocates nothing. It takes less time than sampling a clip.
 */
class GaitSkeleton(part: NodePart, clips: Array<Animation>) {
    val count = part.bones.size
    private val names = kotlin.Array(count) { part.invBoneBindTransforms.getKeyAt(it).id }
    private val parents = IntArray(count) { i -> part.invBoneBindTransforms.getKeyAt(i).parent?.let { above -> names.indexOf(above.id) } ?: -1 }
    /** Parents before their children */
    private val order: IntArray
    /** Relative to the parent */
    private val rest = FloatArray(count * 3)
    /** In the model */
    private val places = FloatArray(count * 3)
    /** Turns and shifts of the bones by carry: x, y, z, w and x, y, z */
    private val carried = kotlin.Array(CARRIES.size) { FloatArray(count * 7) }
    private val hasCarry = BooleanArray(CARRIES.size) { k -> clips.any { it.id == CARRIES[k].first } }
    /** Fires, smoke and flashes, which wait out of sight */
    private val isHidden = BooleanArray(count) { names[it] == "flash" || names[it] == "smoke" }

    private val turns = FloatArray(count * 4)
    private val shifts = FloatArray(count * 3)
    /** Does not follow its parent: legs do not bounce with the cart they push */
    private val isLoose = BooleanArray(count)
    private val axes = FloatArray(count * 9)
    private val at = FloatArray(count * 3)

    private val nodes = List<Node>(count) { part.invBoneBindTransforms.getKeyAt(it) }

    init {
        for ((i, node) in nodes.withIndex()) {
            rest[i * 3] = node.translation.x
            rest[i * 3 + 1] = node.translation.y
            rest[i * 3 + 2] = node.translation.z
        }
        fun depth(i: Int): Int = if (parents[i] < 0) 0 else 1 + depth(parents[i])
        order = (0 until count).sortedBy(::depth).toIntArray()
        for (i in order) for (k in 0..2) places[i * 3 + k] = rest[i * 3 + k] + if (parents[i] < 0) 0f else places[parents[i] * 3 + k]
        val turn = Quaternion()
        val shift = Vector3()
        for ((carry, source) in CARRIES.withIndex()) {
            val clip = clips.firstOrNull { it.id == source.first } ?: clips.firstOrNull { it.id == "walk" } ?: clips.firstOrNull { it.id == "idle" }
            for ((i, node) in nodes.withIndex()) {
                val track = clip?.nodeAnimations?.firstOrNull { it.node === node }
                rotationAt(track?.rotation, source.second, turn)
                translationAt(track?.translation, source.second, node.translation, shift)
                val to = i * 7
                carried[carry][to] = turn.x
                carried[carry][to + 1] = turn.y
                carried[carry][to + 2] = turn.z
                carried[carry][to + 3] = turn.w
                carried[carry][to + 4] = shift.x - node.translation.x
                carried[carry][to + 5] = shift.y - node.translation.y
                carried[carry][to + 6] = shift.z - node.translation.z
            }
        }
    }

    /**
     *  People animated in Blender (tools/models3d/studio, told by their feet) have whole cycles of running: turns of the bones by outfit, moment and bone. Trunks are as they
     *  stand over the ground, with the turn of the hips in it, because here hips only follow the feet.
     */
    private val acted: kotlin.Array<FloatArray>? = if (names.indexOf("footR") < 0) null else kotlin.Array(3) { outfit ->
        val clip = clips.firstOrNull { it.id == RUNS[outfit] } ?: clips.firstOrNull { it.id == RUNS[0] }
        val values = FloatArray(MOMENTS * count * 4)
        val turn = Quaternion()
        val below = Quaternion()
        val hips = names.indexOf("hips")
        val torso = names.indexOf("torso")
        fun track(bone: Int) = clip?.nodeAnimations?.firstOrNull { it.node === nodes[bone] }?.rotation
        for (moment in 0 until MOMENTS) for (bone in 0 until count) {
            val time = (clip?.duration ?: 0f) * moment / MOMENTS
            rotationAt(track(bone), time, turn)
            if (bone == torso && hips >= 0) {
                rotationAt(track(hips), time, below)
                turn.mulLeft(below)
            }
            val to = (moment * count + bone) * 4
            values[to] = turn.x
            values[to + 1] = turn.y
            values[to + 2] = turn.z
            values[to + 3] = turn.w
        }
        values
    }
    val isActed get() = acted != null

    /** A bone as it is in the run of an outfit, [phase] of the way through. [share]: how much of that, against what it is now. */
    fun act(outfit: Int, phase: Float, bone: Int, share: Float) {
        val values = acted ?: return
        if (bone < 0 || share <= 0f) return
        val at = (phase - MathUtils.floor(phase)) * MOMENTS
        val first = at.toInt().coerceIn(0, MOMENTS - 1)
        val a = (first * count + bone) * 4
        val b = ((first + 1) % MOMENTS * count + bone) * 4
        val to = bone * 4
        val run = values[outfit]
        // Neighbouring moments are so close that going straight is as good as going round. Towards the pose it stands in, the shorter way.
        val k = at - first
        val near = if (run[a] * run[b] + run[a + 1] * run[b + 1] + run[a + 2] * run[b + 2] + run[a + 3] * run[b + 3] < 0f) -k else k
        var dot = 0f
        for (i in 0..3) dot += (run[a + i] * (1 - k) + run[b + i] * near) * turns[to + i]
        val sign = if (dot < 0f) -share else share
        var size = 0f
        for (i in 0..3) {
            turns[to + i] = turns[to + i] * (1 - share) + (run[a + i] * (1 - k) + run[b + i] * near) * sign
            size += turns[to + i] * turns[to + i]
        }
        size = 1f / kotlin.math.sqrt(size)
        for (i in 0..3) turns[to + i] *= size
    }

    /**
     *  Horses animated in Blender (tools/models3d/studio, told by their hooves) have a clip for each gait with the rider in it: walk, trot, canter, gallop.
     *  Turns and shifts of the bones by gait, moment and bone.
     */
    private val rides: kotlin.Array<FloatArray>? = if (names.indexOf("foreHoofR") < 0 || clips.none { it.id == GAITS[0] }) null else kotlin.Array(GAITS.size) { gait ->
        val clip = clips.first { it.id == GAITS[gait] }
        val values = FloatArray(MOMENTS * count * 7)
        val turn = Quaternion()
        val shift = Vector3()
        for ((bone, node) in nodes.withIndex()) {
            val track = clip.nodeAnimations.firstOrNull { it.node === node }
            for (moment in 0 until MOMENTS) {
                val time = clip.duration * moment / MOMENTS
                rotationAt(track?.rotation, time, turn)
                translationAt(track?.translation, time, node.translation, shift)
                val to = (moment * count + bone) * 7
                values[to] = turn.x
                values[to + 1] = turn.y
                values[to + 2] = turn.z
                values[to + 3] = turn.w
                values[to + 4] = shift.x - node.translation.x
                values[to + 5] = shift.y - node.translation.y
                values[to + 6] = shift.z - node.translation.z
            }
        }
        values
    }
    val isRidden get() = rides != null

    /** Everything as in a gait, [phase] of the way through a stride. [share]: how much of that, against what it is now. */
    fun ride(gait: Int, phase: Float, share: Float) {
        val values = (rides ?: return)[gait]
        if (share <= 0f) return
        val at = (phase - MathUtils.floor(phase)) * MOMENTS
        val first = at.toInt().coerceIn(0, MOMENTS - 1)
        val k = at - first
        for (bone in 0 until count) {
            val a = (first * count + bone) * 7
            val b = ((first + 1) % MOMENTS * count + bone) * 7
            val to = bone * 4
            val near = if (values[a] * values[b] + values[a + 1] * values[b + 1] + values[a + 2] * values[b + 2] + values[a + 3] * values[b + 3] < 0f) -k else k
            var dot = 0f
            for (i in 0..3) dot += (values[a + i] * (1 - k) + values[b + i] * near) * turns[to + i]
            val sign = if (dot < 0f) -share else share
            var size = 0f
            for (i in 0..3) {
                turns[to + i] = turns[to + i] * (1 - share) + (values[a + i] * (1 - k) + values[b + i] * near) * sign
                size += turns[to + i] * turns[to + i]
            }
            size = 1f / kotlin.math.sqrt(size)
            for (i in 0..3) turns[to + i] *= size
            for (i in 0..2) shifts[bone * 3 + i] = shifts[bone * 3 + i] * (1 - share) + (values[a + 4 + i] * (1 - k) + values[b + 4 + i] * k) * share
        }
    }

    /** Where the joint of a bone is now, before [finish]: height and way ahead in the model. Goes up the chain it hangs on. */
    fun jointNow(bone: Int, into: Vector3): Vector3 {
        into.set(rest[bone * 3] + shifts[bone * 3], rest[bone * 3 + 1] + shifts[bone * 3 + 1], rest[bone * 3 + 2] + shifts[bone * 3 + 2])
        var above = parents[bone]
        while (above >= 0) {
            val q = above * 4
            // The vector turned by the quaternion, and then moved to where that bone is
            val tx = 2 * (turns[q + 1] * into.z - turns[q + 2] * into.y)
            val ty = 2 * (turns[q + 2] * into.x - turns[q] * into.z)
            val tz = 2 * (turns[q] * into.y - turns[q + 1] * into.x)
            val w = turns[q + 3]
            into.set(into.x + w * tx + turns[q + 1] * tz - turns[q + 2] * ty,
                into.y + w * ty + turns[q + 2] * tx - turns[q] * tz,
                into.z + w * tz + turns[q] * ty - turns[q + 1] * tx)
            into.add(rest[above * 3] + shifts[above * 3], rest[above * 3 + 1] + shifts[above * 3 + 1], rest[above * 3 + 2] + shifts[above * 3 + 2])
            above = parents[above]
        }
        return into
    }

    private fun rotationAt(keys: Array<NodeKeyframe<Quaternion>>?, time: Float, into: Quaternion) {
        if (keys == null || keys.isEmpty) { into.idt(); return }
        val next = (0 until keys.size).firstOrNull { keys[it].keytime > time } ?: keys.size - 1
        val last = maxOf(0, next - 1)
        into.set(keys[last].value)
        val span = keys[next].keytime - keys[last].keytime
        if (span > 0f) into.slerp(keys[next].value, ((time - keys[last].keytime) / span).coerceIn(0f, 1f))
    }

    private fun translationAt(keys: Array<NodeKeyframe<Vector3>>?, time: Float, usual: Vector3, into: Vector3) {
        if (keys == null || keys.isEmpty) { into.set(usual); return }
        val next = (0 until keys.size).firstOrNull { keys[it].keytime > time } ?: keys.size - 1
        val last = maxOf(0, next - 1)
        into.set(keys[last].value)
        val span = keys[next].keytime - keys[last].keytime
        if (span > 0f) into.lerp(keys[next].value, ((time - keys[last].keytime) / span).coerceIn(0f, 1f))
    }

    fun find(name: String) = names.indexOf(name)
    fun x(bone: Int) = places[bone * 3]
    fun y(bone: Int) = places[bone * 3 + 1]
    fun z(bone: Int) = places[bone * 3 + 2]

    /** How far around x a bone is turned in a carry, in degrees. For bones that hardly turn any other way. */
    fun carriedPitch(carry: Int, bone: Int) = 2 * MathUtils.atan2(carried[carry][bone * 7], carried[carry][bone * 7 + 3]) * MathUtils.radiansToDegrees

    fun carriedShift(bone: Int, axis: Int) = carried[READY][bone * 7 + 4 + axis]

    /** Everything as in this carry */
    fun begin(carry: Int) {
        val from = carried[carry]
        for (i in 0 until count) {
            for (k in 0..3) turns[i * 4 + k] = from[i * 7 + k]
            for (k in 0..2) shifts[i * 3 + k] = from[i * 7 + 4 + k]
            isLoose[i] = false
        }
    }

    /** Takes the arms, and what they hold, from another carry */
    fun takeFrom(carry: Int, bone: Int) {
        if (bone < 0) return
        val from = carried[carry]
        for (k in 0..3) turns[bone * 4 + k] = from[bone * 7 + k]
        for (k in 0..2) shifts[bone * 3 + k] = from[bone * 7 + 4 + k]
    }

    /** At rest, whatever the carry says */
    fun straighten(bone: Int) {
        if (bone < 0) return
        for (k in 0..2) { turns[bone * 4 + k] = 0f; shifts[bone * 3 + k] = 0f }
        turns[bone * 4 + 3] = 1f
    }

    /** Whether a clip was there for this carry, and not another one in its place */
    fun has(carry: Int) = hasCarry[carry]

    fun setLoose(bone: Int) { if (bone >= 0) isLoose[bone] = true }

    fun shift(bone: Int, x: Float, y: Float, z: Float) {
        if (bone < 0) return
        shifts[bone * 3] += x
        shifts[bone * 3 + 1] += y
        shifts[bone * 3 + 2] += z
    }

    /** Turns it further, around the axes of its parent: first z, then x, then y. In degrees. */
    fun turn(bone: Int, x: Float, y: Float = 0f, z: Float = 0f) {
        if (bone < 0) return
        if (z != 0f) turnAround(bone, 2, z)
        if (x != 0f) turnAround(bone, 0, x)
        if (y != 0f) turnAround(bone, 1, y)
    }

    private fun turnAround(bone: Int, axis: Int, degrees: Float) {
        val sin = MathUtils.sinDeg(degrees * 0.5f)
        val cos = MathUtils.cosDeg(degrees * 0.5f)
        val i = bone * 4
        val x = turns[i]
        val y = turns[i + 1]
        val z = turns[i + 2]
        val w = turns[i + 3]
        when (axis) {
            0 -> { turns[i] = cos * x + sin * w; turns[i + 1] = cos * y - sin * z; turns[i + 2] = cos * z + sin * y; turns[i + 3] = cos * w - sin * x }
            1 -> { turns[i] = cos * x + sin * z; turns[i + 1] = cos * y + sin * w; turns[i + 2] = cos * z - sin * x; turns[i + 3] = cos * w - sin * y }
            else -> { turns[i] = cos * x - sin * y; turns[i + 1] = cos * y + sin * x; turns[i + 2] = cos * z + sin * w; turns[i + 3] = cos * w - sin * z }
        }
    }

    /**
     *  Works out where everything is.
     *  @param out sixteen numbers for each bone, as the shader and the crowd take them
     *  @param share of this pose; the rest stays what is in [out] already
     */
    fun finish(out: FloatArray, share: Float) {
        for (i in order) {
            val q = i * 4
            val x = turns[q]
            val y = turns[q + 1]
            val z = turns[q + 2]
            val w = turns[q + 3]
            // Rows of the turn
            val r00 = 1 - 2 * (y * y + z * z)
            val r01 = 2 * (x * y - z * w)
            val r02 = 2 * (x * z + y * w)
            val r10 = 2 * (x * y + z * w)
            val r11 = 1 - 2 * (x * x + z * z)
            val r12 = 2 * (y * z - x * w)
            val r20 = 2 * (x * z - y * w)
            val r21 = 2 * (y * z + x * w)
            val r22 = 1 - 2 * (x * x + y * y)
            val m = i * 9
            val p = i * 3
            val parent = parents[i]
            if (parent < 0 || isLoose[i]) {
                axes[m] = r00; axes[m + 1] = r01; axes[m + 2] = r02
                axes[m + 3] = r10; axes[m + 4] = r11; axes[m + 5] = r12
                axes[m + 6] = r20; axes[m + 7] = r21; axes[m + 8] = r22
                at[p] = places[p] + shifts[p]
                at[p + 1] = places[p + 1] + shifts[p + 1]
                at[p + 2] = places[p + 2] + shifts[p + 2]
            } else {
                val a = parent * 9
                val b = parent * 3
                val tx = rest[p] + shifts[p]
                val ty = rest[p + 1] + shifts[p + 1]
                val tz = rest[p + 2] + shifts[p + 2]
                for (row in 0..2) {
                    val a0 = axes[a + row * 3]
                    val a1 = axes[a + row * 3 + 1]
                    val a2 = axes[a + row * 3 + 2]
                    axes[m + row * 3] = a0 * r00 + a1 * r10 + a2 * r20
                    axes[m + row * 3 + 1] = a0 * r01 + a1 * r11 + a2 * r21
                    axes[m + row * 3 + 2] = a0 * r02 + a1 * r12 + a2 * r22
                    at[p + row] = a0 * tx + a1 * ty + a2 * tz + at[b + row]
                }
            }
            val to = i * 16
            if (isHidden[i]) {
                for (k in 0..14) out[to + k] = 0f
                out[to + 15] = 1f
                continue
            }
            val left = 1 - share
            for (row in 0..2) {
                val m0 = axes[m + row * 3]
                val m1 = axes[m + row * 3 + 1]
                val m2 = axes[m + row * 3 + 2]
                val moved = at[p + row] - m0 * places[p] - m1 * places[p + 1] - m2 * places[p + 2]
                if (left <= 0f) {
                    out[to + row] = m0; out[to + 4 + row] = m1; out[to + 8 + row] = m2; out[to + 12 + row] = moved
                } else {
                    out[to + row] = out[to + row] * left + m0 * share
                    out[to + 4 + row] = out[to + 4 + row] * left + m1 * share
                    out[to + 8 + row] = out[to + 8 + row] * left + m2 * share
                    out[to + 12 + row] = out[to + 12 + row] * left + moved * share
                }
            }
            out[to + 3] = 0f
            out[to + 7] = 0f
            out[to + 11] = 0f
            out[to + 15] = 1f
        }
    }

    /** For tests: where a point of the model is that belongs to a bone, after [finish] with a share of 1 */
    fun placeOf(bone: Int, x: Float, y: Float, z: Float, bones: FloatArray, into: Vector3): Vector3 {
        val m = bone * 16
        return into.set(
            bones[m] * x + bones[m + 4] * y + bones[m + 8] * z + bones[m + 12],
            bones[m + 1] * x + bones[m + 5] * y + bones[m + 9] * z + bones[m + 13],
            bones[m + 2] * x + bones[m + 6] * y + bones[m + 10] * z + bones[m + 14])
    }

    companion object {
        /** As on the march; over the shoulder; hanging at arm's length, or for those with long guns over the shoulder */
        const val READY = 0
        const val SLOPED = 1
        const val HANGING = 2
        const val STANDING = 3
        /** As on the march, for the second and the third of a group. Models without clips of that name all go like the first. */
        const val READY_SECOND = 4
        const val READY_THIRD = 5
        private val RUNS = arrayOf("walk", "walk2", "walk3")
        private val GAITS = arrayOf("gait0", "gait1", "gait2", "gait3")
        /** Of a cycle, that are kept */
        private const val MOMENTS = 24
        /** From which clip, at which moment. In the middle of a step the arms are in the middle of their swing. */
        private val CARRIES = arrayOf("walk" to 0.18f, "idle2" to 0f, "idle3" to 0f, "idle" to 0f, "walk2" to 0.18f, "walk3" to 0.18f)
    }
}
