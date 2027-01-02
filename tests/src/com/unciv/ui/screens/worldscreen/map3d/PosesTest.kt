package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.math.Vector3
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.acos

/** People stand and go with bent limbs. Every key of every clip of every person made in Blender (tools/models3d/studio, told by their feet) is looked at. */
@RunWith(GdxTestRunner::class)
class PosesTest {
    private val models = Gdx.files.internal("Models3D/Units").list().filter { it.extension() == PackedModel.EXTENSION }.sortedBy { it.name() }

    /** Degrees between the two parts of a limb at each key: 0 if it is stretched */
    private fun bends(data: ModelData, clip: String, upper: String, lower: String, end: String): List<Float> {
        fun find(nodes: Array<com.badlogic.gdx.graphics.g3d.model.data.ModelNode>, id: String): com.badlogic.gdx.graphics.g3d.model.data.ModelNode? {
            for (node in nodes) { if (node.id == id) return node; find(node.children ?: continue, id)?.let { return it } }
            return null
        }
        val nodes = data.nodes.toArray(com.badlogic.gdx.graphics.g3d.model.data.ModelNode::class.java)
        find(nodes, upper) ?: return emptyList()
        val above = find(nodes, lower)!!.translation
        val below = find(nodes, end)?.translation ?: Vector3(0f, -above.len(), 0f)
        val track = data.animations.firstOrNull { it.id == clip }?.nodeAnimations?.firstOrNull { it.nodeId == lower } ?: return emptyList()
        return track.rotation.map { key ->
            val turned = Vector3(below).mul(key.value)
            acos((turned.dot(above) / (turned.len() * above.len())).coerceIn(-1f, 1f)) * 57.29578f
        }
    }

    @Test
    fun noLimbIsLocked() {
        val faults = ArrayList<String>()
        var looked = 0
        for (file in models) {
            val data = PackedModel.load(file)
            val bones = data.nodes.first { it.id == "figure" }.parts[0].bones
            val names = (0 until bones.size).map { bones.getKeyAt(it) }
            if ("footR" !in names) continue
            looked++
            for (clip in listOf("idle", "idle2", "idle3", "walk", "walk2", "walk3", "attack", "guard", "rest")) {
                for (side in "RL") if (bends(data, clip, "arm$side", "fore$side", "hand$side").any { it < STIFF }) faults += "${file.nameWithoutExtension()} $clip: elbow $side"
                if (clip.startsWith("idle") && "hips" in names && "frame" !in names && "shed" !in names && "hull" !in names) // whose legs are out of sight
                    for (side in "RL") if (bends(data, clip, "leg$side", "shin$side", "foot$side").any { it < 4f }) faults += "${file.nameWithoutExtension()} $clip: knee $side"
            }
        }
        assertTrue("Nobody was made in Blender", looked > 0)
        assertEquals(emptyList<String>(), faults)
    }

    @Test
    fun noTwoOfAGroupStandAlike() {
        val data = PackedModel.load(Gdx.files.internal("Models3D/Units/Warrior.u3d"))
        fun first(clip: String, bone: String) = data.animations.first { it.id == clip }.nodeAnimations.first { it.nodeId == bone }.rotation.first().value
        for ((one, other) in listOf("idle" to "idle2", "idle2" to "idle3", "idle" to "idle3")) {
            val apart = listOf("torso", "head", "armR", "armL", "legR", "legL").sumOf { 2.0 * acos(kotlin.math.abs(first(one, it).dot(first(other, it))).coerceAtMost(1f)) * 57.3 }
            assertTrue("$one and $other are $apart degrees apart in all", apart > 120)
        }
    }

    private companion object {
        /** Degrees. A stretched arm of the living has some left. */
        const val STIFF = 9f
    }
}
