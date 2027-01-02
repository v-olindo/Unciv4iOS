package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.model.data.ModelNode
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.LongMap
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 *  What engines and guns with a crew need on the way and their models do not have. Added when a model is read, before anything is made of it, so the files stay as they are:
 *
 *  - Shells, shot in a heap and sandbags are part of the gun and would slide over the land with it. They go to the bone of a second axle on which nothing hangs, and [Gaits] sinks that.
 *  - People at an engine have arms that are one piece with the trunk. They get a bone of their own, [REACH].
 *  - Those engines have nothing at the height of a hand to push. They get two handles, left and right of the throwing arm.
 *  - A gun on a stand gets a carriage with two wheels. While it stands it is [DEPTH] below the ground.
 *
 *  Never changes once it is made, so the thread that reads the detailed mesh may use it.
 */
internal class EngineParts private constructor(private val bones: List<String>, private val stores: List<FloatArray>, private val shoulder: Vector3?, val hasCarriage: Boolean, private val hasHandles: Boolean,
    /** What people push who have no arms of their own bones: the top of the rearmost beam */
    val gripY: Float, val gripZ: Float) {
    val hasStores get() = stores.isNotEmpty()

    /** The same changes to another mesh of the model */
    fun addTo(mesh: ModelMesh) {
        if (hasStores) giveStoresAway(mesh)
        shoulder?.let { freeArms(mesh, it) }
        if (hasCarriage) addCarriage(mesh)
        if (hasHandles) addHandles(mesh)
    }

    private fun giveStoresAway(mesh: ModelMesh) {
        val v = mesh.vertices
        val to = bones.indexOf("axleB")
        val pieces = piecesOf(mesh, bones.indexOf("frame"))
        val boxes = boxesOf(mesh, pieces)
        for (i in pieces.indices) {
            if (pieces[i] < 0) continue
            val piece = boxes.getValue(pieces[i])
            if (stores.none { box -> (0..2).all { piece[it] >= box[it] - MARGIN && piece[it + 3] <= box[it + 3] + MARGIN } }) continue
            v[i * STRIDE + BONES] = withBones(v[i * STRIDE + BONES], to, to, 255)
        }
    }

    /** From the shoulder on they follow the new bone, more and more */
    private fun freeArms(mesh: ModelMesh, shoulder: Vector3) {
        val v = mesh.vertices
        val torso = bones.indexOf("torso")
        val pieces = piecesOf(mesh, torso)
        val boxes = boxesOf(mesh, pieces)
        for (i in 0 until v.size / STRIDE) {
            if (boneOf(v, i) != torso) continue
            val ahead = v[i * STRIDE + 2] - shoulder.z
            val share = ((ahead - ARM_FROM) / (ARM_ALL - ARM_FROM)).coerceIn(0f, 1f)
            if (share == 0f || v[i * STRIDE + 1] < shoulder.y - 0.18f) continue
            if (hasHandles) {
                // The inner hands meet in the middle. They move apart, each to its own handle, and the outer ones come in.
                val x = v[i * STRIDE]
                val box = boxes.getValue(pieces[i])
                val side = if (box[0] + box[3] < 0f) -1f else 1f
                val way = if (x * side < 0.16f) 0.13f else -0.02f
                v[i * STRIDE] = x + side * way * share
            }
            // The weight is that of the first bone, in steps as the files have them
            v[i * STRIDE + BONES] = if (share > 0.97f) withBones(v[i * STRIDE + BONES], bones.size, bones.size, 255)
                else withBones(v[i * STRIDE + BONES], torso, bones.size, ((1 - share) * 255).toInt())
        }
    }

    /** Adds simple shapes to a mesh, all on one bone */
    private inner class Joiner(private val mesh: ModelMesh, private val bone: Int, private val down: Float, material: Int?) {
        private val old = mesh.vertices
        private val vertices = ArrayList<Float>()
        private val indices = ArrayList<Int>()
        private val first = old.size / STRIDE
        /** The colour of the engine, on average */
        val paint: IntArray
        private val looks: Int

        init {
            val frame = bones.indexOf("frame")
            var r = 0L; var g = 0L; var b = 0L; var count = 0
            var own = 0
            for (i in 0 until first) if (boneOf(old, i) == frame) {
                val c = java.lang.Float.floatToRawIntBits(old[i * STRIDE + 4])
                r += c and 0xFF; g += c shr 8 and 0xFF; b += c shr 16 and 0xFF; count++
                own = java.lang.Float.floatToRawIntBits(old[i * STRIDE + BONES]) ushr 24
            }
            paint = if (count == 0) intArrayOf(80, 84, 60) else intArrayOf((r / count).toInt(), (g / count).toInt(), (b / count).toInt())
            looks = material ?: own
        }

        fun point(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, color: IntArray): Int {
            val at = first + vertices.size / STRIDE
            vertices.add(x); vertices.add(y - down); vertices.add(z)
            vertices.add(fourBytes((nx * 126).toInt(), (ny * 126).toInt(), (nz * 126).toInt(), 0))
            vertices.add(fourBytes(color[0] and 0xFC, color[1] and 0xFC, color[2] and 0xFC, 0xFE))
            vertices.add(fourBytes(bone, bone, 255, looks))
            vertices.add(0f)
            return at
        }

        fun triangles(vararg corners: Int) { for (corner in corners) indices.add(corner) }

        /** Lies across, around a line at [y], [z] */
        fun drum(from: Float, to: Float, y: Float, z: Float, radius: Float, sides: Int, color: IntArray, cap: IntArray, inner: Float) {
            for (k in 0 until sides) {
                val a = 2 * PI.toFloat() * k / sides
                val c = 2 * PI.toFloat() * (k + 1) / sides
                fun rim(x: Float, angle: Float) = point(x, y + cos(angle) * radius, z + sin(angle) * radius, 0f, cos(angle), sin(angle), color)
                val p = intArrayOf(rim(from, a), rim(to, a), rim(to, c), rim(from, c))
                triangles(p[0], p[2], p[1], p[0], p[3], p[2])
                for ((x, side) in listOf(from to -1f, to to 1f)) for ((outside, inside, tone) in listOf(Triple(radius, inner, color), Triple(inner, 0f, cap))) {
                    if (outside <= 0f) continue
                    fun flat(far: Float, angle: Float) = point(x + side * (if (tone === cap) 0.006f else 0f), y + cos(angle) * far, z + sin(angle) * far, side, 0f, 0f, tone)
                    val q = intArrayOf(flat(outside, a), flat(outside, c), flat(inside, c), flat(inside, a))
                    if (side > 0) triangles(q[0], q[1], q[2], q[0], q[2], q[3]) else triangles(q[0], q[2], q[1], q[0], q[3], q[2])
                }
            }
        }

        /** A square post that leans along z, from the bottom to the top */
        fun post(x: Float, fromY: Float, fromZ: Float, toY: Float, toZ: Float, half: Float, color: IntArray) {
            for ((nx, nz) in listOf(1f to 0f, 0f to 1f, -1f to 0f, 0f to -1f)) {
                fun corner(side: Int, y: Float, z: Float) = point(x + half * (nx + side * nz), y, z + half * (nz - side * nx), nx, 0f, nz, color)
                val p = intArrayOf(corner(-1, fromY, fromZ), corner(1, fromY, fromZ), corner(1, toY, toZ), corner(-1, toY, toZ))
                triangles(p[0], p[1], p[2], p[0], p[2], p[3])
            }
        }

        fun finish() {
            mesh.vertices = old + vertices.toFloatArray()
            mesh.parts[0].indices = mesh.parts[0].indices + ShortArray(indices.size) { indices[it].toShort() }
        }
    }

    private fun addHandles(mesh: ModelMesh) = Joiner(mesh, bones.indexOf("frame"), 0f, null).run {
        for (side in intArrayOf(-1, 1)) {
            drum(side * 0.225f - 0.115f, side * 0.225f + 0.115f, gripY - 0.030f, gripZ, 0.020f, 6, paint, paint, 0f)
            post(side * 0.225f, 0.24f, gripZ + 0.07f, gripY - 0.030f, gripZ, 0.019f, paint)
        }
        finish()
    }

    private fun addCarriage(mesh: ModelMesh) = Joiner(mesh, bones.indexOf("axleF"), DEPTH, METAL).run {
        val tyre = intArrayOf(34, 32, 30)
        val hub = IntArray(3) { (paint[it] * 1.15f).toInt().coerceAtMost(250) }
        // Spokes of a kind, or nobody would see it turn: four lighter bars across each hub
        for (side in intArrayOf(-1, 1)) {
            val x = side * TRACK
            drum(x - 0.026f, x + 0.026f, RADIUS, 0f, RADIUS, 14, tyre, hub, RADIUS * 0.62f)
            for (k in 0..1) {
                val angle = PI.toFloat() / 2 * k
                val long = RADIUS * 0.56f
                val dy = cos(angle); val dz = sin(angle)
                for (face in intArrayOf(-1, 1)) {
                    val fx = x + face * 0.036f
                    val p = listOf(1 to 1, 1 to -1, -1 to -1, -1 to 1).map { (along, across) ->
                        point(fx, RADIUS + dy * long * along - dz * 0.014f * across, dz * long * along + dy * 0.014f * across, face.toFloat(), 0f, 0f, tyre)
                    }
                    triangles(p[0], p[1], p[2], p[0], p[2], p[3], p[0], p[2], p[1], p[0], p[3], p[2])
                }
            }
        }
        drum(-TRACK, TRACK, RADIUS, 0f, 0.016f, 6, hub, hub, 0f)
        finish()
    }

    companion object {
        const val REACH = "reach"
        const val RADIUS = 0.15f
        /** Of a carriage that is not in use */
        const val DEPTH = 1f
        private const val TRACK = 0.36f
        private const val METAL = 3
        private const val STRIDE = 7
        private const val BONES = 5
        private const val MARGIN = 0.012f
        /** From the shoulder forward: where the arm begins, and where nothing of the trunk is left */
        private const val ARM_FROM = 0.13f
        private const val ARM_ALL = 0.23f
        /** Lower than a hand and what it holds */
        private const val BAG = 0.68f
        /** Of a wheel, or whatever hangs on a bone at all */
        private const val FEW_VERTICES = 12
        /** So many things on the ground are a nest of sandbags */
        private const val NEST = 15

        /** Finds what a model lacks and adds it to that. @return `null` for anything but engines and guns with a crew */
        fun addTo(data: ModelData): EngineParts? {
            val figure = data.nodes.firstOrNull { it.id == "figure" }?.parts?.firstOrNull() ?: return null
            val names = List(figure.bones.size) { figure.bones.getKeyAt(it) }
            // Those made in Blender, told by the feet of their crew, have all they need: see tools/models3d/studio/stage.py
            if ("axleF" !in names || "hips" !in names || "footR" in names) return null
            val mesh = data.meshes[0]
            val hasLooseArms = "b_torso" in names
            val stores = if (hasLooseArms && !hasWheel(data, "axleB")) findStores(mesh, names) else emptyList()
            // What stands on a tripod is carried by two men, what is taller than they are is not
            val height = figure.bones.get("barrel")?.getTranslation(Vector3())?.y ?: 0f
            val hasCarriage = hasLooseArms && !hasWheel(data, "axleF") && height > 0.6f
            val shoulder = if (hasLooseArms) null else figure.bones.get("torso").getTranslation(Vector3()).let { torso -> Vector3(torso.x, torso.y + SHOULDER * (figure.bones.get("head").getTranslation(Vector3()).y - torso.y), torso.z) }
            var back = 9f
            var top = 0f
            if (shoulder != null) {
                val frame = max(names.indexOf("frame"), names.indexOf("shed"))
                val v = mesh.vertices
                for (i in 0 until v.size / STRIDE) if (boneOf(v, i) == frame) back = min(back, v[i * STRIDE + 2])
                for (i in 0 until v.size / STRIDE) if (boneOf(v, i) == frame && v[i * STRIDE + 2] < back + 0.10f) top = max(top, v[i * STRIDE + 1])
            }
            val hasHandles = shoulder != null && "frame" in names
            val parts = EngineParts(names, stores, shoulder, hasCarriage, hasHandles, if (hasHandles) HANDLE else top.coerceIn(0.46f, 0.62f), back + 0.02f)
            if (shoulder != null) addBone(data, figure.bones, "torso", shoulder)
            if (hasCarriage) {
                val at = figure.bones.get("axleF").getTranslation(Vector3())
                find(data.nodes.asIterable(), "axleF")!!.translation.add(-at.x, RADIUS - DEPTH - at.y, -at.z)
                figure.bones.get("axleF").setToTranslation(0f, RADIUS - DEPTH, 0f)
            }
            parts.addTo(mesh)
            return parts
        }

        private const val SHOULDER = 0.835f
        /** How high the hands are on a handle */
        private const val HANDLE = 0.56f

        private fun find(nodes: Iterable<ModelNode>, id: String): ModelNode? = nodes.firstNotNullOfOrNull { node -> if (node.id == id) node else node.children?.let { find(it.asIterable(), id) } }

        private fun addBone(data: ModelData, bones: com.badlogic.gdx.utils.ArrayMap<String, Matrix4>, above: String, at: Vector3) {
            val parent = find(data.nodes.asIterable(), above)!!
            val node = ModelNode().apply {
                id = REACH
                translation = Vector3(at).sub(bones.get(above).getTranslation(Vector3()))
            }
            parent.children = if (parent.children == null) arrayOf(node) else parent.children + node
            bones.put(REACH, Matrix4().setToTranslation(at))
        }

        private fun findStores(mesh: ModelMesh, names: List<String>): List<FloatArray> {
            val pieces = boxesOf(mesh, piecesOf(mesh, names.indexOf("frame")))
            val low = pieces.values.filter { it[1] < 0.07f && it[4] < 0.14f }
            fun isPaired(box: FloatArray) = low.any { abs(it[0] + it[3] + box[0] + box[3]) < 0.10f && abs(it[2] + it[5] - box[2] - box[5]) < 0.10f }
            // The gun's own feet are in the middle or come in pairs
            return if (low.size >= NEST) pieces.values.filter { it[4] < 0.20f && it[4] - it[1] < 0.09f } else low.filter { abs(it[0] + it[3]) > 0.30f && !isPaired(it) }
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
            return IntArray(count) { if (boneOf(v, it) == bone) top(it) else -1 }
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
            return (0 until v.size / STRIDE).count { boneOf(v, it) == bone } > FEW_VERTICES
        }

        /** Whether something hangs from the left hand far below it */
        fun hasBag(data: ModelData): Boolean {
            val bones = data.nodes.firstOrNull { it.id == "figure" }?.parts?.firstOrNull()?.bones ?: return false
            val names = List(bones.size) { bones.getKeyAt(it) }
            if ("legR" !in names || "gun" in names || "frame" in names || "shed" in names) return false
            val bone = names.indexOf("foreL")
            val v = data.meshes[0].vertices
            return bone >= 0 && (0 until v.size / STRIDE).count { boneOf(v, it) == bone && v[it * STRIDE + 1] < BAG } > FEW_VERTICES
        }

        private fun boneOf(v: FloatArray, vertex: Int) = java.lang.Float.floatToRawIntBits(v[vertex * STRIDE + BONES]) and 0xFF
        private fun withBones(looks: Float, first: Int, second: Int, weight: Int) =
            java.lang.Float.intBitsToFloat((java.lang.Float.floatToRawIntBits(looks) and 0xFFFFFF.inv()) or first or (second shl 8) or (weight shl 16))
        private fun fourBytes(a: Int, b: Int, c: Int, d: Int) =
            java.lang.Float.intBitsToFloat((a and 0xFF) or ((b and 0xFF) shl 8) or ((c and 0xFF) shl 16) or ((d and 0xFF) shl 24))
    }
}
