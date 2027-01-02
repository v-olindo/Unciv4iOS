package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.g3d.model.Animation
import com.badlogic.gdx.graphics.g3d.model.Node
import com.badlogic.gdx.graphics.g3d.model.NodePart
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array

/**
 *  Draws the sails of ships from the Blender studio up to their yards, as crews did in port and before they rammed. Such a sail hangs on two bones, `yard` and `belly` with the same ending
 *  (see `Build._hang` in tools/models3d/studio/fittings.py): the first lies on the yard just where that is nearest to the second. So the line from one to the other is the way the cloth goes up,
 *  for square sails and for slanting ones alike. Both bones get the same squeeze along it, and what the wind has blown out falls in. Allocates nothing once it is made.
 */
class Furling private constructor(private val bellies: IntArray, private val yards: IntArray,
                                           /** By nines: a place on the yard, the direction down from it, and the one the wind blows in */
                                           private val lines: FloatArray,
                                           /** By threes: where a sail without wind hangs, against how it was modelled */
                                           private val slack: FloatArray) {
    /** Rows of the squeeze, and what it shifts */
    private val squeeze = FloatArray(12)

    /** @param bones sixteen numbers for each, as they are after the ship has been posed
     *  @param share 0 set, 1 drawn up */
    fun apply(bones: FloatArray, share: Float) {
        if (share <= 0f) return
        for (i in bellies.indices) {
            val y = yards[i] * 16
            val b = bellies[i] * 16
            // How far the wind holds the belly out now, in the axes of the ship
            val tx = bones[b + 12] - bones[y + 12]
            val ty = bones[b + 13] - bones[y + 13]
            val tz = bones[b + 14] - bones[y + 14]
            val outX = (bones[y] * tx + bones[y + 1] * ty + bones[y + 2] * tz).let { it + (slack[i * 3] - it) * share }
            val outY = (bones[y + 4] * tx + bones[y + 5] * ty + bones[y + 6] * tz).let { it + (slack[i * 3 + 1] - it) * share }
            val outZ = (bones[y + 8] * tx + bones[y + 9] * ty + bones[y + 10] * tz).let { it + (slack[i * 3 + 2] - it) * share }
            squeezeOf(i, share)
            // How it is for the belly: blown out or not, and then squeezed
            val atX = squeeze[0] * outX + squeeze[1] * outY + squeeze[2] * outZ
            val atY = squeeze[4] * outX + squeeze[5] * outY + squeeze[6] * outZ
            val atZ = squeeze[8] * outX + squeeze[9] * outY + squeeze[10] * outZ
            for (row in 0..2) {
                val a0 = bones[y + row]
                val a1 = bones[y + 4 + row]
                val a2 = bones[y + 8 + row]
                for (column in 0..2) {
                    bones[y + column * 4 + row] = a0 * squeeze[column] + a1 * squeeze[4 + column] + a2 * squeeze[8 + column]
                    bones[b + column * 4 + row] = bones[y + column * 4 + row]
                }
                bones[y + 12 + row] += a0 * squeeze[3] + a1 * squeeze[7] + a2 * squeeze[11]
                bones[b + 12 + row] = bones[y + 12 + row] + a0 * atX + a1 * atY + a2 * atZ
            }
        }
    }

    /** Everything nearer to the yard: most of all from below, and also from before and behind, as the cloth is bundled */
    private fun squeezeOf(i: Int, share: Float) {
        val up = share * GATHERED
        val together = share * BUNDLED
        for (row in 0..2) {
            var shift = 0f
            for (column in 0..2) {
                val value = up * lines[i * 9 + 3 + row] * lines[i * 9 + 3 + column] + together * lines[i * 9 + 6 + row] * lines[i * 9 + 6 + column]
                squeeze[row * 4 + column] = (if (row == column) 1f else 0f) - value
                shift += value * lines[i * 9 + column]
            }
            squeeze[row * 4 + 3] = shift
        }
    }

    companion object {
        /** How much of its height a sail loses */
        private const val GATHERED = 0.91f
        private const val BUNDLED = 0.70f

        /** At rest, whatever clip has just been played */
        private fun placeOf(node: Node): Vector3 = generateSequence(node) { it.parent }.fold(Vector3()) { sum, it -> sum.add(it.translation) }

        fun of(part: NodePart, clips: Array<Animation>): Furling? {
            val slack = clips.firstOrNull { it.id == ShipGait.SLACK } ?: return null
            val nodes = List<Node>(part.invBoneBindTransforms.size) { part.invBoneBindTransforms.getKeyAt(it) }
            return of(nodes.map { it.id }, { placeOf(nodes[it]) }) { bone ->
                val hangs = slack.nodeAnimations.firstOrNull { it.node === nodes[bone] }?.translation?.firstOrNull()?.value
                if (hangs == null) Vector3() else Vector3(hangs).sub(nodes[bone].translation)
            }
        }

        /** @param places where a bone is in the ship
         *  @param hangs how far it moves when there is no wind */
        fun of(bones: List<String>, places: (bone: Int) -> Vector3, hangs: (bone: Int) -> Vector3): Furling? {
            val bellies = bones.indices.filter { bones[it].startsWith("belly") && bones[it].replace("belly", "yard") in bones }
            if (bellies.isEmpty()) return null
            val yards = bellies.map { bones.indexOf(bones[it].replace("belly", "yard")) }
            val lines = FloatArray(bellies.size * 9)
            val loose = FloatArray(bellies.size * 3)
            fun FloatArray.put(to: Int, value: Vector3) { this[to] = value.x; this[to + 1] = value.y; this[to + 2] = value.z }
            for (i in bellies.indices) {
                val yard = Vector3(places(yards[i]))
                val down = Vector3(places(bellies[i])).sub(yard).nor()
                val blown = Vector3(hangs(bellies[i]))
                lines.put(i * 9, yard)
                lines.put(i * 9 + 3, down)
                lines.put(i * 9 + 6, Vector3(blown).mulAdd(down, -blown.dot(down)).nor())
                loose.put(i * 3, blown)
            }
            return Furling(bellies.toIntArray(), yards.toIntArray(), lines, loose)
        }
    }
}
