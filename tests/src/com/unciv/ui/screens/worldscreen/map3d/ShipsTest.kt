package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.model.data.ModelNode
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector3
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Fight3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Ramming
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Waterline
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BerthsProbe
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Furling
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.ShipGait
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

/** Of the ships that were modelled in Blender, see docs/ios-port/units/naval */
@RunWith(GdxTestRunner::class)
class ShipsTest {
    /** Floats per vertex */
    private val stride = 7

    private fun ships(): List<Pair<FileHandle, ModelData>> = Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION)
        .map { it to PackedModel.load(it) }.filter { (_, data) -> data.animations.any { it.id == ShipGait.SLACK } }

    private fun bonesOf(data: ModelData): List<String> = data.nodes.first { it.id == "figure" }.parts.single().bones.keys().toList()

    private fun waterline(mesh: ModelMesh, hull: Int): Waterline? = Waterline.of(mesh.vertices, stride, mesh.parts.single().indices) {
        PackedModel.boneOf(mesh.vertices, it) == hull && PackedModel.materialOf(mesh.vertices, it) in listOf(2, 3, 5)
    }

    /** Least and greatest of x, y and z of what hangs on a bone */
    private fun bounds(mesh: ModelMesh, bone: Int): FloatArray {
        val out = floatArrayOf(1e9f, 1e9f, 1e9f, -1e9f, -1e9f, -1e9f)
        for (v in mesh.vertices.indices step stride) if (PackedModel.boneOf(mesh.vertices, v) == bone) for (k in 0..2) {
            out[k] = minOf(out[k], mesh.vertices[v + k])
            out[k + 3] = maxOf(out[k + 3], mesh.vertices[v + k])
        }
        return out
    }

    @Test
    fun `those of the first stage are modelled in Blender`() {
        val names = ships().map { it.first.nameWithoutExtension() }
        for (name in listOf("Trireme", "Work Boats", "Galley", "Caravel", "Frigate")) assertTrue(name, name in names)
    }

    @Test
    fun `each lies in the water`() {
        for ((file, data) in ships()) {
            val hull = bonesOf(data).indexOf("hull")
            assertTrue(file.name(), hull >= 0)
            val line = waterline(data.meshes[0], hull)
            assertNotNull("${file.name()} floats above the sea or lies below it", line)
            assertTrue("${file.name()} is ${line!!.length} long where the sea cuts her", line.length in 0.6f..3.6f)
            assertTrue("${file.name()} is a ship, not a raft", line.half * 2 < line.length * 0.45f)
        }
    }

    @Test
    fun `what is seen from afar lies where it is from nearby`() {
        for ((file, data) in ships()) {
            val detail = PackedModel.loadDetail(file)
            for ((i, bone) in bonesOf(data).withIndex().filter { it.value.startsWith("hull") }) {
                val far = bounds(data.meshes[0], i)
                val near = bounds(detail, i)
                // Along and across. Masts and ropes may be simpler
                for (k in listOf(0, 2, 3, 5)) assertEquals("${file.name()}, $bone, side $k", near[k], far[k], 0.16f)
            }
        }
    }

    @Test
    fun `guns stand in threes on both sides`() {
        val frigate = ships().first { it.first.nameWithoutExtension() == "Frigate" }.second
        val guns = bonesOf(frigate).filter { it.startsWith("gun") }
        assertEquals(3, guns.count { it.startsWith("gunL") })
        assertEquals(3, guns.count { it.startsWith("gunR") })
    }

    /** Where the game lets smoke and balls come from (Map3DView.forEachGun) against what is modelled there */
    @Test
    fun `shots leave the mouths of guns`() {
        fun placeOf(nodes: Iterable<ModelNode>, bone: String, x: Float, y: Float, z: Float): FloatArray? {
            for (node in nodes) {
                val at = floatArrayOf(x + (node.translation?.x ?: 0f), y + (node.translation?.y ?: 0f), z + (node.translation?.z ?: 0f))
                if (node.id == bone) return at
                node.children?.let { children -> placeOf(children.asIterable(), bone, at[0], at[1], at[2]) }?.let { return it }
            }
            return null
        }
        var shots = 0
        for ((file, data) in ships()) {
            val detail = PackedModel.loadDetail(file)
            val guns = bonesOf(data).withIndex().filter { it.value.startsWith("gun") || it.value.startsWith("swivel") }
                .map { (i, bone) -> Triple(i, bone, placeOf(data.nodes.toList(), bone, 0f, 0f, 0f)!!) }
            for ((i, bone, at) in guns) {
                val isPort = at[0] > 0
                assertEquals("${file.name()}: $bone is on the side its name says", 'L' in bone, isPort)
                val barrels = bounds(detail, i)
                val mouth = if (isPort) barrels[3] else -barrels[0]
                assertEquals("${file.name()}: $bone, out", mouth, abs(at[0]) + 0.10f, 0.11f)
                val side = guns.filter { it.third[0] > 0 == isPort }.map { it.third[2] }.sortedDescending()
                val each = if (bone.startsWith("swivel")) 1 else 3
                for (k in 0 until each) {
                    val along = ShipGait.gunAlong(at[2], side[0] - side[1], each, k)
                    // The nearest corner of a barrel, near its mouth
                    val off = detail.vertices.indices.step(stride).filter { PackedModel.boneOf(detail.vertices, it) == i && abs(detail.vertices[it]) > mouth - 0.06f }
                        .minOf { hypot(detail.vertices[it + 1] - at[1], detail.vertices[it + 2] - along) }
                    assertTrue("${file.name()}: shot $k of $bone leaves $off beside a gun", off < 0.03f)
                    shots++
                }
            }
        }
        assertEquals("Nine a side on the frigate, two on the caravel", 2 * (9 + 2), shots)
    }

    /** They used to sail half through each other */
    @Test
    fun `a ram goes into the planks and no further`() {
        val ships = ships().associate { (file, data) -> file.nameWithoutExtension() to data }
        for (name in listOf("Trireme", "Galley")) {
            val ship = ships.getValue(name)
            val bow = ship.meshes[0].vertices.let { all -> all.indices.step(stride).maxOf { all[it + 2] } }
            val hull = ship.animations.first { it.id == "attack" }.nodeAnimations.first { it.nodeId == "hull" }.translation
            val rest = hull.first().value.z
            val blow = hull.minByOrNull { abs(it.keytime - Fight3D.STRIKE_AT) }!!.value.z - rest
            val furthest = hull.maxOf { it.value.z } - rest
            for ((other, data) in ships) {
                val half = waterline(data.meshes[0], bonesOf(data).indexOf("hull"))!!.half
                val apart = Ramming.apart(bow, half)
                assertEquals("$name into $other at the blow", Ramming.DEPTH, bow + blow + half - apart, 0.03f)
                assertTrue("$name into $other, at most", bow + furthest + half - apart < 0.09f)
            }
        }
    }

    @Test
    fun `sails go up to their yards`() {
        var sails = 0
        for ((file, data) in ships()) {
            val bones = bonesOf(data)
            val places = HashMap<String, Vector3>()
            fun walk(nodes: Iterable<ModelNode>, from: Vector3) {
                for (node in nodes) {
                    val at = Vector3(from).also { if (node.translation != null) it.add(node.translation) }
                    places[node.id] = at
                    node.children?.let { walk(it.asIterable(), at) }
                }
            }
            walk(data.nodes.toList(), Vector3())
            val slack = data.animations.first { it.id == ShipGait.SLACK }
            fun rest(nodes: Iterable<ModelNode>, bone: String): ModelNode? = nodes.firstOrNull { it.id == bone } ?: nodes.firstNotNullOfOrNull { node -> node.children?.let { rest(it.asIterable(), bone) } }
            val furling = Furling.of(bones, { places.getValue(bones[it]) }) { bone ->
                val hangs = slack.nodeAnimations.firstOrNull { it.nodeId == bones[bone] }?.translation?.firstOrNull()?.value
                if (hangs == null) Vector3() else Vector3(hangs).sub(rest(data.nodes.toList(), bones[bone])!!.translation)
            }
            // The frigate has four sails on each mast, and they all hang on one bone
            if (file.nameWithoutExtension() == "Frigate") assertTrue(furling == null) else assertNotNull("${file.name()} has no yards", furling)
            if (furling == null) continue
            // As she lies over in a swell
            val turn = Matrix4().setToRotation(0.3f, 0.9f, 0.2f, 20f).trn(0.1f, 0.05f, -0.2f)
            val matrices = FloatArray(bones.size * 16) { turn.`val`[it % 16] }
            furling.apply(matrices, 1f)
            val detail = PackedModel.loadDetail(file)
            for (belly in bones.filter { it.startsWith("belly") }) {
                val yard = bones.indexOf(belly.replace("belly", "yard"))
                val from = places.getValue(bones[yard])
                val down = Vector3(places.getValue(belly)).sub(from).nor()
                val back = Matrix4(turn).inv()
                var set = 0f
                var gathered = 0f
                for (bone in listOf(yard, bones.indexOf(belly))) for (v in detail.vertices.indices step stride) if (PackedModel.boneOf(detail.vertices, v) == bone) {
                    val spot = Vector3(detail.vertices[v], detail.vertices[v + 1], detail.vertices[v + 2])
                    set = maxOf(set, Vector3(spot).sub(from).dot(down))
                    val now = spot.mul(Matrix4(matrices.copyOfRange(bone * 16, bone * 16 + 16))).mul(back)
                    gathered = maxOf(gathered, abs(now.sub(from).dot(down)))
                }
                assertTrue("${file.name()}, $belly is $set deep", set > 0.10f)
                assertTrue("${file.name()}, $belly still hangs $gathered of $set", gathered < set * 0.25f)
                sails++
            }
        }
        assertEquals("Two on the trireme and the caravel, one on the galley and the fishing boat", 6, sails)
    }

    @Test
    fun `warships lie with their stern to the quay, in water all around`() {
        var found = 0
        for (seed in 0 until 60) {
            val random = Random(seed)
            val towards = random.nextFloat() * 6.28f
            val gap = seed % 6 * 0.04f
            fun isSea(x: Float, z: Float) = x * cos(towards) + z * sin(towards) > 0.66f + gap + 0.03f * sin((z * cos(towards) - x * sin(towards)) * 9 + seed)
            val berths = BerthsProbe.find({ 0.66f }, ::isSea, towards)
            if (berths.isNotEmpty()) found++
            for ((x, z, outX, outZ) in berths.map { it.toList() }) {
                assertTrue("Seed $seed: looks out to sea", outX * cos(towards) + outZ * sin(towards) > 0.2f)
                var out = 0.1f
                while (out < BerthsProbe.LENGTH) {
                    for (side in -1..1) assertTrue("Seed $seed: on dry land", isSea(x + outX * out + outZ * side * BerthsProbe.HALF, z + outZ * out - outX * side * BerthsProbe.HALF))
                    out += 0.1f
                }
            }
            if (berths.size > 1) assertTrue("Seed $seed: two ships in one place", hypot(berths[0][0] - berths[1][0], berths[0][1] - berths[1][1]) > 0.2f)
        }
        assertTrue("Only $found of 60 ports have room", found > 50)
    }

    @Test
    fun `a box in the water has the waterline of a box`() {
        // Two sides that lean out, from y = -1 to y = 1, 4 long and 1 wide where they meet the sea, and 0.5 aside
        fun corner(x: Float, y: Float, z: Float) = FloatArray(stride).also { it[0] = x; it[1] = y; it[2] = z }
        val corners = listOf(corner(0.25f, -1f, -2f), corner(0.25f, -1f, 2f), corner(-0.25f, 1f, 2f), corner(0.75f, -1f, 2f), corner(0.75f, -1f, -2f), corner(1.25f, 1f, 2f))
        val line = Waterline.of(corners.flatMap { it.toList() }.toFloatArray(), stride, shortArrayOf(0, 1, 2, 3, 4, 5)) { true }!!
        assertEquals(2f, line.bow, 1e-4f)
        assertTrue(abs(line.aside - 0.5f) < 1e-4f && abs(line.half - 0.5f) < 1e-4f)
    }
}
