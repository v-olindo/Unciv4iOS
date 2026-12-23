package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array
import com.badlogic.gdx.utils.Disposable
import com.badlogic.gdx.utils.IntArray
import com.badlogic.gdx.utils.NumberUtils
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.sqrt

/**
 *  A model made of far fewer triangles, for when its people are a finger's breadth or less. Points close to each other and facing the same way become one,
 *  so thin things (spears, bowstrings) keep both their sides and stay to be seen.
 *
 *  Made from the plain mesh when it is first needed. One for each of the three outfits, each without what only the others wear.
 */
class FarShape private constructor(
    /** x, y, z, then normal x, y, z */
    val places: FloatArray,
    val colors: FloatArray,
    /** In fours: first bone, second bone, material, whose colour (0: its own, 1: first of the nation, 2: second) */
    val kinds: ByteArray,
    val weights: FloatArray,
    val textures: FloatArray,
    val indices: ShortArray,
    /** Those before are always there, those after are flashes, smoke and shots */
    val lastingVertices: Int,
    val lastingIndices: ShortArray
) {
    val vertexCount get() = weights.size

    companion object {
        /** @param passing bones of what only appears for a moment */
        fun of(vertices: FloatArray, indices: ShortArray, passing: List<Int>, cell: Float = CELL): List<FarShape> {
            val isDressedAlike = (0 until vertices.size / STRIDE).all { maskOf(vertices, it) == 0 }
            if (isDressedAlike) return build(vertices, indices, passing, 1, cell).let { listOf(it, it, it) }
            return List(3) { build(vertices, indices, passing, 1 shl it, cell) }
        }

        private fun looks(vertices: FloatArray, vertex: Int, k: Int) = java.lang.Float.floatToRawIntBits(vertices[vertex * STRIDE + k])
        private fun maskOf(vertices: FloatArray, vertex: Int) = (looks(vertices, vertex, 5) ushr 24) shr 3
        private fun signedByte(value: Int, shift: Int) = (value shr shift).toByte() / 127f

        private fun build(vertices: FloatArray, indices: ShortArray, passing: List<Int>, outfit: Int, cell: Float): FarShape {
            val numbers = Numbers(vertices.size / STRIDE * 2)
            val sums = Array<FloatArray>()   // place, normal, colour, how many
            val firsts = IntArray()
            val groupOf = kotlin.IntArray(vertices.size / STRIDE) { -1 }
            /** @param isAlone Not to be joined with others */
            fun group(vertex: Int, isAlone: Boolean = false): Int {
                if (!isAlone && groupOf[vertex] >= 0) return groupOf[vertex]
                val at = vertex * STRIDE
                val normal = looks(vertices, vertex, 3)
                val nx = signedByte(normal, 0)
                val ny = signedByte(normal, 8)
                val nz = signedByte(normal, 16)
                val color = looks(vertices, vertex, 4)
                val bones = looks(vertices, vertex, 5)
                val side = when {
                    abs(nx) >= abs(ny) && abs(nx) >= abs(nz) -> if (nx > 0) 0 else 1
                    abs(ny) >= abs(nz) -> if (ny > 0) 2 else 3
                    else -> if (nz > 0) 4 else 5
                }
                fun step(value: Float) = (floor(value / cell).toLong() + 512) and 1023
                val key = step(vertices[at]) or (step(vertices[at + 1]) shl 10) or (step(vertices[at + 2]) shl 20) or
                    (side.toLong() shl 30) or ((bones and 0xFF).toLong() shl 33) or (((bones ushr 24) and 7).toLong() shl 41) or (ownerOf(color).toLong() shl 44)
                val name = if (isAlone) vertex.toLong() or (1L shl 62) else key
                var index = numbers.get(name, -1)
                if (isAlone && index >= 0) return index
                if (index < 0) {
                    index = sums.size
                    numbers.put(name, index)
                    sums.add(FloatArray(10))
                    firsts.add(vertex)
                }
                val sum = sums[index]
                for (k in 0..2) sum[k] += vertices[at + k]
                sum[3] += nx; sum[4] += ny; sum[5] += nz
                for (k in 0..2) sum[6 + k] += (color ushr k * 8 and 0xFF) / 255f
                sum[9]++
                if (!isAlone) groupOf[vertex] = index
                return index
            }

            val seen = Numbers(indices.size / 3)
            val lasting = IntArray(indices.size)
            val fleeting = IntArray()
            for (t in indices.indices step 3) {
                val a = indices[t].toInt() and 0xFFFF
                val b = indices[t + 1].toInt() and 0xFFFF
                val c = indices[t + 2].toInt() and 0xFFFF
                val mask = maskOf(vertices, a)
                if (mask != 0 && mask and outfit == 0) continue
                var i = group(a)
                var j = group(b)
                var k = group(c)
                if (i == j || j == k || i == k) {
                    // The side of an aerial, a mast or a blade: too narrow for two points, but it has to stay
                    if (maxOf(apart(vertices, a, b), apart(vertices, b, c), apart(vertices, a, c)) < cell * LONG) continue
                    i = group(a, true)
                    j = group(b, true)
                    k = group(c, true)
                }
                val least = minOf(i, j, k)
                val triangle = when (least) { i -> joined(i, j, k); j -> joined(j, k, i); else -> joined(k, i, j) }
                if (seen.get(triangle, -1) >= 0) continue
                seen.put(triangle, 0)
                val list = if ((looks(vertices, a, 5) and 0xFF) in passing) fleeting else lasting
                list.add(i); list.add(j); list.add(k)
            }

            // In the order they are used, what lasts first
            val order = kotlin.IntArray(sums.size) { -1 }
            val used = IntArray(sums.size)
            var lastingVertices = 0
            for (list in arrayOf(lasting, fleeting)) {
                for (at in 0 until list.size) list[at].let { if (order[it] < 0) { order[it] = used.size; used.add(it) } }
                if (list === lasting) lastingVertices = used.size
            }
            val places = FloatArray(used.size * 6)
            val colors = FloatArray(used.size * 3)
            val kinds = ByteArray(used.size * 4)
            val weights = FloatArray(used.size)
            val textures = FloatArray(used.size)
            for (to in 0 until used.size) {
                val index = used[to]
                val sum = sums[index]
                val first = firsts[index]
                for (k in 0..2) places[to * 6 + k] = sum[k] / sum[9]
                val length = sqrt(sum[3] * sum[3] + sum[4] * sum[4] + sum[5] * sum[5]).coerceAtLeast(0.001f)
                for (k in 3..5) places[to * 6 + k] = sum[k] / length
                for (k in 0..2) colors[to * 3 + k] = sum[6 + k] / sum[9]
                val bones = looks(vertices, first, 5)
                kinds[to * 4] = bones.toByte()
                kinds[to * 4 + 1] = (bones shr 8).toByte()
                kinds[to * 4 + 2] = ((bones ushr 24) and 7).toByte()
                kinds[to * 4 + 3] = ownerOf(looks(vertices, first, 4)).toByte()
                weights[to] = (bones ushr 16 and 0xFF) / 255f
                textures[to] = vertices[first * STRIDE + 6]
            }
            val lastingIndices = ShortArray(lasting.size) { order[lasting[it]].toShort() }
            return FarShape(places, colors, kinds, weights, textures, lastingIndices + ShortArray(fleeting.size) { order[fleeting[it]].toShort() }, lastingVertices, lastingIndices)
        }

        private fun joined(a: Int, b: Int, c: Int) = a.toLong() or (b.toLong() shl 20) or (c.toLong() shl 40)

        /** From numbers of 64 bits to small ones, without an object for each. Never full, as it knows how many will come at most. */
        private class Numbers(most: Int) {
            private val mask = MathUtils.nextPowerOfTwo(most * 2 + 2) - 1
            private val keys = LongArray(mask + 1)
            private val values = kotlin.IntArray(mask + 1)   // plus one, so that 0 is none

            private fun find(key: Long): Int {
                val mixed = key * -7046029254386353131L
                var at = (mixed xor (mixed ushr 32)).toInt() and mask
                while (values[at] != 0 && keys[at] != key) at = (at + 1) and mask
                return at
            }

            fun get(key: Long, none: Int) = values[find(key)].let { if (it == 0) none else it - 1 }
            fun put(key: Long, value: Int) = find(key).let { keys[it] = key; values[it] = value + 1 }
        }

        private fun apart(vertices: FloatArray, a: Int, b: Int) =
            Vector3.len(vertices[a * STRIDE] - vertices[b * STRIDE], vertices[a * STRIDE + 1] - vertices[b * STRIDE + 1], vertices[a * STRIDE + 2] - vertices[b * STRIDE + 2])

        private fun ownerOf(color: Int) = (color ushr 24).let { if (it > 191) 0 else if (it > 63) 1 else 2 }

        /** Floats per vertex of a [PackedModel] */
        private const val STRIDE = 7
        /** Points in the same cube of this size may become one. A man is about 1.1 high. */
        const val CELL = 0.066f
        private const val LONG = 1.35f
    }
}

/**
 *  All people of all units in one mesh, posed here and not by the graphics chip: a hundred units then take one or two draw calls instead of three or more each.
 *  Pays off as long as each has few points, see [FarShape].
 */
class Crowd : Disposable {
    private val writers = ArrayList<MeshWriter>()
    private val meshes = ArrayList<Mesh?>()
    private var filled = 0
    var triangles = 0
        private set
    var vertices = 0
        private set
    var hasTransparent = false
        private set
    val isEmpty get() = filled == 0

    /** For each owner of a colour and each material, what its colour is multiplied by */
    private val factors = FloatArray(3 * MATERIALS * 3)
    private var opacity = 1f

    fun clear() {
        for (writer in writers) writer.clear()
        filled = 0
        triangles = 0
        vertices = 0
        hasTransparent = false
    }

    /** What the members of a unit have in common */
    fun setUnit(alpha: Float) {
        opacity = alpha
        if (alpha < 1f) hasTransparent = true
    }

    /** The same as in the shader for models, see `MODEL_VERTEX` */
    fun setPerson(outer: Color, inner: Color, person: Individual, flash: Float, sunlit: Float) {
        for (owner in 0..2) {
            val nation = if (owner == 1) outer else inner
            val light = nation.r * 0.30f + nation.g * 0.59f + nation.b * 0.11f
            val fading = 0.46f + 0.24f * person.fading
            for (material in 0 until MATERIALS) for (k in 0..2) {
                var factor = 1f
                if (owner > 0) {
                    val own = (if (k == 0) nation.r else if (k == 1) nation.g else nation.b) * 0.80f
                    factor = own + (FADED[k] * (light * 0.72f + 0.10f) - own) * fading + 0.03f
                }
                factor *= when (material) { 0 -> person.cloth; 1 -> person.skinTone[k]; 4 -> person.hairTone[k]; else -> 1f }
                factors[(owner * MATERIALS + material) * 3 + k] = factor * COLOR_SCALE
            }
        }
        this.flash = flash
        this.sunlit = sunlit
    }
    private var flash = 0f
    private var sunlit = 1f
    private fun packLooks(material: Float, flash: Float, sunlit: Float) = MeshWriter.packBytes(material / 255f, flash, sunlit, 0f)

    private val joined = FloatArray(MAX_BONES * 12)
    private val stateOf = FloatArray(MATERIALS)

    /** Adds one person as the bones are now. @param bones sixteen floats for each */
    fun add(shape: FarShape, bones: FloatArray, world: Matrix4, isFleetingSeen: Boolean) {
        val count = if (isFleetingSeen) shape.vertexCount else shape.lastingVertices
        val indices = if (isFleetingSeen) shape.indices else shape.lastingIndices
        if (count == 0) return
        if (filled == 0 || !writers[filled - 1].hasRoomFor(count)) {
            if (filled == writers.size) { writers.add(MeshWriter(STRIDE)); meshes.add(null) }
            filled++
        }
        val writer = writers[filled - 1]
        val w = world.`val`
        for (bone in 0 until bones.size / 16) {
            val from = bone * 16
            val to = bone * 12
            // Rows of world * bone
            for (row in 0..2) for (column in 0..3) {
                val at = from + column * 4
                joined[to + row * 4 + column] = w[row] * bones[at] + w[row + 4] * bones[at + 1] + w[row + 8] * bones[at + 2] + if (column == 3) w[row + 12] else 0f
            }
        }
        for (material in 0 until MATERIALS) stateOf[material] = packLooks(material.toFloat(), flash, sunlit)
        val first = writer.vertexCount
        val out = writer.reserve(count * STRIDE)
        var at = writer.reservedAt
        val places = shape.places
        val kinds = shape.kinds
        val alpha = ((opacity * 127).toInt() and 0x7F) shl 25
        for (i in 0 until count) {
            val x = places[i * 6]
            val y = places[i * 6 + 1]
            val z = places[i * 6 + 2]
            val nx = places[i * 6 + 3]
            val ny = places[i * 6 + 4]
            val nz = places[i * 6 + 5]
            val a = (kinds[i * 4].toInt() and 0xFF) * 12
            val b = (kinds[i * 4 + 1].toInt() and 0xFF) * 12
            val share = shape.weights[i]
            var normalX = 0f
            var normalY = 0f
            var normalZ = 0f
            for (row in 0..2) {
                val p = a + row * 4
                var place = joined[p] * x + joined[p + 1] * y + joined[p + 2] * z + joined[p + 3]
                var normal = joined[p] * nx + joined[p + 1] * ny + joined[p + 2] * nz
                if (share < 0.99f) {
                    val q = b + row * 4
                    place = place * share + (joined[q] * x + joined[q + 1] * y + joined[q + 2] * z + joined[q + 3]) * (1 - share)
                    normal = normal * share + (joined[q] * nx + joined[q + 1] * ny + joined[q + 2] * nz) * (1 - share)
                }
                out[at + row] = place
                if (row == 0) normalX = normal else if (row == 1) normalY = normal else normalZ = normal
            }
            val scale = 126f / sqrt(normalX * normalX + normalY * normalY + normalZ * normalZ).coerceAtLeast(1e-6f)
            out[at + 3] = java.lang.Float.intBitsToFloat(((normalX * scale).toInt() and 0xFF) or (((normalY * scale).toInt() and 0xFF) shl 8) or (((normalZ * scale).toInt() and 0xFF) shl 16))
            val material = kinds[i * 4 + 2].toInt().coerceAtMost(MATERIALS - 1)
            val factor = (kinds[i * 4 + 3] * MATERIALS + material) * 3
            val colors = shape.colors
            out[at + 4] = NumberUtils.intBitsToFloat(channel(colors[i * 3] * factors[factor]) or (channel(colors[i * 3 + 1] * factors[factor + 1]) shl 8) or (channel(colors[i * 3 + 2] * factors[factor + 2]) shl 16) or alpha)
            out[at + 5] = stateOf[material]
            out[at + 6] = shape.textures[i]
            at += STRIDE
        }
        writer.indicesOf(indices, first)
        triangles += indices.size / 3
        vertices += count
    }

    private fun channel(value: Float) = (value * 255f + 0.5f).toInt().coerceIn(0, 255)

    /** Hands everything added since [clear] to the graphics chip */
    fun upload() {
        for (i in 0 until filled) meshes[i] = writers[i].refill(meshes[i]) {
            arrayOf(MeshWriter.position(), VertexAttribute(Usage.Normal, 4, GL20.GL_BYTE, true, ShaderProgram.NORMAL_ATTRIBUTE),
                MeshWriter.bytes("a_color"), MeshWriter.bytes("a_looks"),
                VertexAttribute(Usage.TextureCoordinates, 2, GL20.GL_SHORT, true, ShaderProgram.TEXCOORD_ATTRIBUTE + 0))
        }
    }

    /** @return number of draw calls */
    fun draw(shader: ShaderProgram): Int {
        for (i in 0 until filled) meshes[i]?.render(shader, GL20.GL_TRIANGLES)
        return filled
    }

    override fun dispose() {
        for (mesh in meshes) mesh?.dispose()
        meshes.clear()
        writers.clear()
        filled = 0
    }

    companion object {
        private const val STRIDE = 7
        private const val MATERIALS = 6
        private const val MAX_BONES = 24
        /** So that what is a little brighter than white still fits */
        const val COLOR_SCALE = 0.8f
        private val FADED = floatArrayOf(0.92f, 0.86f, 0.74f)
    }
}
