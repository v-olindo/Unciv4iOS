package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.model.data.ModelNode
import com.badlogic.gdx.utils.LongMap
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 *  What a gun crew has laid out on the ground: shot in a heap, shells, sandbags. In the models it is part of the gun, and would slide over the land with it.
 *  All guns with a crew have a bone for a second axle that nothing hangs on. So these things are given to that one when a model is read, and [Gaits] puts them away on the way.
 */
internal class GunStores private constructor(private val from: Int, private val to: Int, private val boxes: List<FloatArray>) {
    /** The same for another mesh of the model */
    fun giveAway(mesh: ModelMesh) {
        val v = mesh.vertices
        val pieces = piecesOf(mesh, from)
        val boxesOfPieces = boxesOf(mesh, pieces)
        for (i in pieces.indices) {
            if (pieces[i] < 0) continue
            val piece = boxesOfPieces.getValue(pieces[i])
            if (boxes.none { box -> (0..2).all { piece[it] >= box[it] - MARGIN && piece[it + 3] <= box[it + 3] + MARGIN } }) continue
            val looks = java.lang.Float.floatToRawIntBits(v[i * STRIDE + BONES])
            v[i * STRIDE + BONES] = java.lang.Float.intBitsToFloat((looks and 0xFFFF.inv()) or to or (to shl 8))
        }
    }

    companion object {
        private const val STRIDE = 7
        private const val BONES = 5
        private const val MARGIN = 0.012f
        /** Of a wheel, or whatever hangs on a bone at all */
        private const val FEW_VERTICES = 12
        /** So many things on the ground are a nest of sandbags */
        private const val NEST = 15

        /** @return `null` if there is nothing of the kind */
        fun find(data: ModelData): GunStores? {
            val bones = data.nodes.firstOrNull { it.id == "figure" }?.parts?.firstOrNull()?.bones ?: return null
            val names = List(bones.size) { bones.getKeyAt(it) }
            val frame = names.indexOf("frame")
            val spare = names.indexOf("axleB")
            if (frame < 0 || spare < 0 || "b_torso" !in names) return null
            val mesh = data.meshes[0]
            val v = mesh.vertices
            val count = v.size / STRIDE
            fun boneOf(i: Int) = java.lang.Float.floatToRawIntBits(v[i * STRIDE + BONES]) and 0xFF
            if ((0 until count).count { boneOf(it) == spare } > FEW_VERTICES) return null

            val pieces = boxesOf(mesh, piecesOf(mesh, frame))
            val low = pieces.values.filter { it[1] < 0.07f && it[4] < 0.14f }
            fun isPaired(box: FloatArray) = low.any { abs(it[0] + it[3] + box[0] + box[3]) < 0.10f && abs(it[2] + it[5] - box[2] - box[5]) < 0.10f }
            // The gun's own feet are in the middle or come in pairs
            val stores = if (low.size >= NEST) pieces.values.filter { it[4] < 0.20f && it[4] - it[1] < 0.09f } else low.filter { abs(it[0] + it[3]) > 0.30f && !isPaired(it) }
            return if (stores.isEmpty()) null else GunStores(frame, spare, stores).also { it.giveAway(mesh) }
        }

        /** For each vertex the piece it belongs to, as the number of one of its vertices. Negative for those on other bones. */
        private fun piecesOf(mesh: ModelMesh, bone: Int): IntArray {
            val v = mesh.vertices
            val count = v.size / STRIDE
            val above = IntArray(count) { it }
            fun top(i: Int): Int { var at = i; while (above[at] != at) { above[at] = above[above[at]]; at = above[at] }; return at }
            val places = LongMap<Int>()
            fun step(value: Float) = (value * 4096f).toLong() and 0x1FFFFF
            for (i in 0 until count) {
                val key = step(v[i * STRIDE]) or (step(v[i * STRIDE + 1]) shl 21) or (step(v[i * STRIDE + 2]) shl 42)
                val other = places.get(key)
                if (other == null) places.put(key, i) else above[top(i)] = top(other)
            }
            val indices = mesh.parts[0].indices
            for (t in indices.indices step 3) for (k in 1..2) above[top(indices[t + k].toInt() and 0xFFFF)] = top(indices[t].toInt() and 0xFFFF)
            return IntArray(count) { if (java.lang.Float.floatToRawIntBits(v[it * STRIDE + BONES]) and 0xFF == bone) top(it) else -1 }
        }

        private fun boxesOf(mesh: ModelMesh, pieces: IntArray): Map<Int, FloatArray> {
            val v = mesh.vertices
            val boxes = HashMap<Int, FloatArray>()
            for (i in pieces.indices) if (pieces[i] >= 0) {
                val box = boxes.getOrPut(pieces[i]) { floatArrayOf(9f, 9f, 9f, -9f, -9f, -9f) }
                for (k in 0..2) { box[k] = min(box[k], v[i * STRIDE + k]); box[k + 3] = max(box[k + 3], v[i * STRIDE + k]) }
            }
            return boxes
        }

        /** Whether anything to speak of turns with a bone */
        fun hasWheel(data: ModelData, name: String): Boolean {
            val bones = data.nodes.firstOrNull { it.id == "figure" }?.parts?.firstOrNull()?.bones ?: return false
            val bone = (0 until bones.size).firstOrNull { bones.getKeyAt(it) == name } ?: return false
            val v = data.meshes[0].vertices
            return (0 until v.size / STRIDE).count { java.lang.Float.floatToRawIntBits(v[it * STRIDE + BONES]) and 0xFF == bone } > FEW_VERTICES
        }
    }
}
