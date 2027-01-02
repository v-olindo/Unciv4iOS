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
                                           /** By sixes: a place on the yard and the direction down from it */
                                           private val lines: FloatArray,
                                           /** By threes: where a sail without wind hangs, against how it was modelled */
                                           private val slack: FloatArray) {
    /** @param bones sixteen numbers for each, as they are after the ship has been posed
     *  @param share 0 set, 1 drawn up */
    fun apply(bones: FloatArray, share: Float) {
        if (share <= 0f) return
        val squeeze = share * GATHERED
        for (i in bellies.indices) {
            val y = yards[i] * 16
            val b = bellies[i] * 16
            val px = lines[i * 6]; val py = lines[i * 6 + 1]; val pz = lines[i * 6 + 2]
            val dx = lines[i * 6 + 3]; val dy = lines[i * 6 + 4]; val dz = lines[i * 6 + 5]
            // How far the wind holds the belly out now, in the axes of the ship
            val tx = bones[b + 12] - bones[y + 12]
            val ty = bones[b + 13] - bones[y + 13]
            val tz = bones[b + 14] - bones[y + 14]
            val outX = (bones[y] * tx + bones[y + 1] * ty + bones[y + 2] * tz).let { it + (slack[i * 3] - it) * share }
            val outY = (bones[y + 4] * tx + bones[y + 5] * ty + bones[y + 6] * tz).let { it + (slack[i * 3 + 1] - it) * share }
            val outZ = (bones[y + 8] * tx + bones[y + 9] * ty + bones[y + 10] * tz).let { it + (slack[i * 3 + 2] - it) * share }
            val lift = squeeze * (px * dx + py * dy + pz * dz)
            for (row in 0..2) {
                val a0 = bones[y + row]
                val a1 = bones[y + 4 + row]
                val a2 = bones[y + 8 + row]
                val down = (a0 * dx + a1 * dy + a2 * dz)
                bones[y + row] = a0 - squeeze * down * dx
                bones[y + 4 + row] = a1 - squeeze * down * dy
                bones[y + 8 + row] = a2 - squeeze * down * dz
                bones[y + 12 + row] += down * lift
                bones[b + row] = bones[y + row]
                bones[b + 4 + row] = bones[y + 4 + row]
                bones[b + 8 + row] = bones[y + 8 + row]
                bones[b + 12 + row] = bones[y + 12 + row] + a0 * outX + a1 * outY + a2 * outZ
            }
        }
    }

    companion object {
        /** How much of its height a sail loses */
        private const val GATHERED = 0.90f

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
            val lines = FloatArray(bellies.size * 6)
            val loose = FloatArray(bellies.size * 3)
            fun FloatArray.put(to: Int, value: Vector3) { this[to] = value.x; this[to + 1] = value.y; this[to + 2] = value.z }
            for (i in bellies.indices) {
                val yard = Vector3(places(yards[i]))
                lines.put(i * 6, yard)
                lines.put(i * 6 + 3, Vector3(places(bellies[i])).sub(yard).nor())
                loose.put(i * 3, hangs(bellies[i]))
            }
            return Furling(bellies.toIntArray(), yards.toIntArray(), lines, loose)
        }
    }
}
