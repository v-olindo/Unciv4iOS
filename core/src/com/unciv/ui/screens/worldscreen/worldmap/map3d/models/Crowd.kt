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
import com.badlogic.gdx.utils.LongMap
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ArrayPool
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.UnitMaterials
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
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
    /** In fours: first bone, second bone, material (as in [PackedModel], or [CANVAS]), whose colour (0: its own, 1: first of the nation, 2: second) */
    val kinds: ByteArray,
    val weights: FloatArray,
    val textures: FloatArray,
    val indices: ShortArray,
    /** Those before are always there, those after are flashes, smoke and shots */
    val lastingVertices: Int,
    val lastingIndices: ShortArray
) {
    val vertexCount get() = weights.size
    /** Those on flags */
    internal val flagPoints = (0 until vertexCount).filter { kinds[it * 4 + 2].toInt() == FLAG }.toIntArray()

    companion object {
        /**
         *  @param passing bones of what only appears for a moment
         *  @param raised bones that hang down in the model but never on the map: arms. What faces down there, as the front of a shield does, is to be seen.
         */
        fun of(vertices: FloatArray, indices: ShortArray, passing: List<Int>, cell: Float = CELL, raised: List<Int> = emptyList()): List<FarShape> {
            val isDressedAlike = (0 until vertices.size / STRIDE).all { maskOf(vertices, it) == 0 }
            if (isDressedAlike) return build(vertices, indices, passing, raised, 1, cell).let { listOf(it, it, it) }
            return List(3) { build(vertices, indices, passing, raised, 1 shl it, cell) }
        }

        private fun looks(vertices: FloatArray, vertex: Int, k: Int) = java.lang.Float.floatToRawIntBits(vertices[vertex * STRIDE + k])
        private fun maskOf(vertices: FloatArray, vertex: Int) = (looks(vertices, vertex, 5) ushr 24) shr 3
        /** Whether anything in the vertices of a model is a flag */
        fun hasFlag(vertices: FloatArray) = (0 until vertices.size / STRIDE).any { (looks(vertices, it, 5) ushr 24) and 7 == FLAG }
        /** As in [PackedModel], and [CANVAS] for what is known by its roughness alone: a crowd has no room for that of everything else */
        private fun materialOf(vertices: FloatArray, vertex: Int): Int {
            val material = ((looks(vertices, vertex, 5) ushr 24) and 7).coerceAtMost(FLAG)
            val isCanvas = (material == 0 || material == PAINT) && looks(vertices, vertex, 3) ushr 24 == UnitMaterials.CANVAS_CODE.toFloat().toInt()
            return if (isCanvas) CANVAS else material
        }
        private fun signedByte(value: Int, shift: Int) = (value shr shift).toByte() / 127f

        private fun build(vertices: FloatArray, indices: ShortArray, passing: List<Int>, raised: List<Int>, outfit: Int, cell: Float): FarShape {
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
                    (side.toLong() shl 30) or ((bones and 0xFF).toLong() shl 33) or (materialOf(vertices, vertex).toLong() shl 41) or (ownerOf(color).toLong() shl 44)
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
                // What only appears for a moment is hidden in one point far away. A triangle that is half of that would then lie across the map.
                val isFleeting = (looks(vertices, a, 5) and 0xFF) in passing
                if ((looks(vertices, b, 5) and 0xFF) in passing != isFleeting || (looks(vertices, c, 5) and 0xFF) in passing != isFleeting) continue
                if (!isFleeting && (looks(vertices, a, 5) and 0xFF) !in raised && isFacingDown(vertices, a, b, c)) continue
                // Points on a flag say where on it they are, so none may move
                val isFlag = (looks(vertices, a, 5) ushr 24) and 7 == FLAG
                var i = group(a, isFlag)
                var j = group(b, isFlag)
                var k = group(c, isFlag)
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
                val list = if (isFleeting) fleeting else lasting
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
                kinds[to * 4 + 2] = materialOf(vertices, first).toByte()
                kinds[to * 4 + 3] = ownerOf(looks(vertices, first, 4)).toByte()
                weights[to] = (bones ushr 16 and 0xFF) / 255f
                textures[to] = vertices[first * STRIDE + 6]
            }
            val lastingIndices = ShortArray(lasting.size) { order[lasting[it]].toShort() }
            return FarShape(places, colors, kinds, weights, textures, lastingIndices + ShortArray(fleeting.size) { order[fleeting[it]].toShort() }, lastingVertices, lastingIndices)
        }

        /** The soles of feet, the bellies of horses and the bottoms of tanks: nobody ever sees them on the map, as it is always looked at from above */
        private fun isFacingDown(vertices: FloatArray, a: Int, b: Int, c: Int): Boolean {
            fun down(vertex: Int) = signedByte(looks(vertices, vertex, 3), 8)
            return down(a) < DOWN && down(b) < DOWN && down(c) < DOWN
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
        /** The same from farther away, where it takes up as many pixels as the other at the zoom from which on there is a crowd */
        const val FARTHER_CELL = 0.088f
        /** How far normals of hidden surfaces point down: up to 37 degrees off. The camera looks down by 44 degrees or more, and by at least 30 in the farthest rows, where the rest is seen edge-on. */
        private const val DOWN = -0.80f
        /** The material of flags, see tools/models3d/figure.py */
        const val FLAG = 6
        private const val PAINT = 5
        /** Sailcloth, through which the sun shines. Painted otherwise. Only in the crowd, see `CROWD_VERTEX`. */
        const val CANVAS = 7
        private const val LONG = 1.35f
    }
}

/**
 *  All people of all units in one mesh, posed here and not by the graphics chip: a hundred units then take one or two draw calls instead of three or more each.
 *  Everybody keeps their place in it from one frame to the next, so only those who have moved have to be posed again.
 *
 *  For each frame: [begin], [join] for each person, [arrange], [pose] for those that are new or changed, [upload].
 */
class Crowd : Disposable {
    /** The place of one person in the mesh */
    class Member internal constructor(internal val key: Long, internal val shape: FarShape) {
        internal var part = -1
        internal var first = 0
        internal var frame = 0
        internal var isFleetingHidden = false
        /** The opacity its colours were written with, or negative */
        internal var colored = -1f
        /** Has never been posed, or has to be again for another reason */
        var isStale = true
        /** For the caller to tell whether something has changed since */
        var x = 0f
        var z = 0f
        var facing = 0f
        var alpha = 1f
        var sunlit = 1f
        var sunlitAt = -1
        var scale = 0f
        /** Whose colours it has. Units can be captured and given away. */
        var owner: String? = null
            set(value) {
                if (value != field) isStale = true
                field = value
            }
    }

    /** One mesh. Indices have 16 bits, so there may have to be more. */
    private class Part {
        var vertices = FloatArray(0)
        /** Where they were until now, only while ranks are closed */
        var old = FloatArray(0)
        var indices = ShortArray(0)
        var vertexCount = 0
        var indexCount = 0
        /** How many vertices [mesh] has. A buffer only grows when it is filled as a whole. */
        var handedOver = -1
        /** The stretch of vertices that is not in [mesh] yet */
        var dirtyFrom = Int.MAX_VALUE
        var dirtyTo = 0
        var areIndicesChanged = false
        var mesh: Mesh? = null
    }

    private val parts = ArrayList<Part>()
    private val byKey = LongMap<Member>()
    private var members = ArrayList<Member>()
    private var before = ArrayList<Member>()
    private var frame = 0
    private var filled = 0
    val isEmpty get() = members.isEmpty()
    val triangles get() = (0 until filled).sumOf { parts[it].indexCount } / 3
    /** With those of people who have left, as they are still handed over */
    val vertices get() = (0 until filled).sumOf { parts[it].vertexCount }
    val hasTransparent get() = members.any { it.alpha < 1f }

    fun clear() {
        if (members.isEmpty() && byKey.isEmpty) return
        members.clear()
        before.clear()
        byKey.clear()
        filled = 0
        holes = 0
    }

    fun begin() {
        frame++
        val swap = before
        before = members
        members = swap
        members.clear()
    }

    /** @param key the same for the same person in every frame */
    fun join(key: Long, shape: FarShape): Member {
        val known = byKey[key]
        val member = if (known != null && known.frame == frame) Member(key, shape) // twice in one frame: only one of them can be remembered
            else if (known != null && known.shape === shape) known else Member(key, shape).also { byKey.put(key, it) }
        member.frame = frame
        members.add(member)
        return member
    }

    /** The shape this person has in the crowd at present */
    fun shapeOf(key: Long): FarShape? = byKey[key]?.shape

    /** Whether this person is in the crowd already */
    fun knows(key: Long) = byKey.containsKey(key)

    /** Vertices of those who have left */
    private var holes = 0
    /** Whether it is worth closing them when there is time */
    val hasHoles get() = holes > vertices / FEW_HOLES

    /** Gives everyone their place. Those who were there before keep it, and whoever has left leaves a hole until there are too many of them. */
    fun arrange(isAtRest: Boolean = false) {
        for (member in before) if (member.frame != frame) {
            if (byKey[member.key] === member) byKey.remove(member.key)
            val part = parts[member.part]
            val start = member.first * STRIDE
            // All in one point
            part.vertices.fill(0f, start, start + member.shape.vertexCount * STRIDE)
            part.markDirty(member)
            holes += member.shape.vertexCount
        }
        if (holes > vertices / MOST_HOLES || isAtRest && hasHoles) closeRanks()
        for (member in members) if (member.part < 0) place(member, null, 0)
    }

    private fun Part.markDirty(member: Member) {
        dirtyFrom = min(dirtyFrom, member.first)
        dirtyTo = max(dirtyTo, member.first + member.shape.vertexCount)
    }

    /** Everybody anew, without holes. They take their vertices with them. */
    private fun closeRanks() {
        for (part in parts) {
            part.old = part.vertices
            // At once as large as it will be, not little by little. Borrowed, as with very many units these are megabytes, and only needed here.
            part.vertices = ArrayPool.floats(part.vertexCount * STRIDE)
            part.vertexCount = 0
            part.indexCount = 0
        }
        filled = 0
        holes = 0
        for (member in members) if (member.part >= 0) place(member, parts[member.part].old, member.first)
        for (part in parts) {
            ArrayPool.give(part.old)
            part.old = NONE
        }
    }

    /** At the end of the last mesh, or of a new one */
    private fun place(member: Member, from: FloatArray?, at: Int) {
        val shape = member.shape
        if (filled == 0 || parts[filled - 1].vertexCount + shape.vertexCount > MAX_VERTICES) {
            if (filled == parts.size) parts.add(Part())
            parts[filled++].let {
                it.vertexCount = 0
                it.indexCount = 0
            }
        }
        val part = parts[filled - 1]
        val first = part.vertexCount
        val floats = shape.vertexCount * STRIDE
        if (first * STRIDE + floats > part.vertices.size) part.vertices = part.vertices.copyOf(max(part.vertices.size * 3 / 2, first * STRIDE + floats))
        if (from != null) System.arraycopy(from, at * STRIDE, part.vertices, first * STRIDE, floats)
        else member.isStale = true
        member.part = filled - 1
        member.first = first
        part.vertexCount += shape.vertexCount
        val indices = shape.indices
        if (part.indexCount + indices.size > part.indices.size) part.indices = part.indices.copyOf(max(part.indices.size * 3 / 2, part.indexCount + indices.size))
        val target = part.indices
        val start = part.indexCount
        for (i in indices.indices) target[start + i] = (first + (indices[i].toInt() and 0xFFFF)).toShort()
        part.indexCount += indices.size
        part.areIndicesChanged = true
        part.markDirty(member)
    }

    /** For each owner of a colour and each material, what its colour is multiplied by */
    private val factors = FloatArray(3 * MATERIALS * 3)

    /** The same as in the shader for models, see `MODEL_VERTEX` */
    private fun mix(outer: Color, inner: Color, person: Individual) {
        for (owner in 0..2) {
            val nation = if (owner == 1) outer else inner
            val light = nation.r * 0.30f + nation.g * 0.59f + nation.b * 0.11f
            val fading = 0.46f + 0.24f * person.fading
            for (material in 0 until MATERIALS) for (k in 0..2) {
                var factor = 1f
                if (owner > 0) {
                    val own = (if (k == 0) nation.r else if (k == 1) nation.g else nation.b) * 0.80f
                    factor = if (material == PAINT || material == FarShape.CANVAS) own * 1.175f + 0.02f else own + (FADED[k] * (light * 0.72f + 0.10f) - own) * fading + 0.03f
                }
                factor *= when (material) { 0 -> person.cloth; 1 -> person.skinTone[k]; 4 -> person.hairTone[k]; else -> 1f }
                factors[(owner * MATERIALS + material) * 3 + k] = factor * COLOR_SCALE
            }
        }
    }

    private val joined = FloatArray(MAX_BONES * 12)
    private val stateOf = FloatArray(MATERIALS)

    /**
     *  Writes the vertices of one person as the bones are now
     *  @param bones sixteen floats for each
     *  @param flag its place in [FlagTexture]
     *  @param flash how much they are reddened
     *  @param isFleetingSeen whether there is a flash, smoke or a shot
     */
    fun pose(member: Member, bones: FloatArray, world: Matrix4, outer: Color, inner: Color, person: Individual, flag: FloatArray, flash: Float, isFleetingSeen: Boolean) {
        val shape = member.shape
        val part = parts[member.part]
        part.markDirty(member)
        if (member.isStale) member.colored = -1f
        member.isStale = false
        val w = world.`val`
        for (bone in 0 until bones.size / 16) {
            val from = bone * 16
            val to = bone * 12
            // Rows of world * bone
            for (row in 0..2) {
                val a = w[row]
                val b = w[row + 4]
                val c = w[row + 8]
                for (column in 0..3) {
                    val at = from + column * 4
                    joined[to + row * 4 + column] = a * bones[at] + b * bones[at + 1] + c * bones[at + 2]
                }
                joined[to + row * 4 + 3] += w[row + 12]
            }
        }
        for (material in 0 until MATERIALS) stateOf[material] = MeshWriter.packBytes(material / 255f, flash, member.sunlit, 0f)
        val out = part.vertices
        val count = if (isFleetingSeen) shape.vertexCount else shape.lastingVertices
        transform(shape, count, out, member.first * STRIDE)
        turnFlags(shape, out, member.first * STRIDE)
        if (isFleetingSeen && member.isFleetingHidden) member.colored = -1f
        if (member.colored != member.alpha) {
            mix(outer, inner, person)
            color(shape, flag, out, member.first * STRIDE, ((member.alpha * 127).toInt() and 0x7F) shl 25)
            member.colored = member.alpha
        }
        if (isFleetingSeen) member.isFleetingHidden = false
        else if (!member.isFleetingHidden) {
            // All in one point
            for (i in (member.first + count) * STRIDE until (member.first + shape.vertexCount) * STRIDE) out[i] = 0f
            member.isFleetingHidden = true
        }
    }

    /** The innermost loop: some hundred points for each of a hundred people. No calls, no loops within. */
    private fun transform(shape: FarShape, count: Int, out: FloatArray, start: Int) {
        val places = shape.places
        val kinds = shape.kinds
        val weights = shape.weights
        val m = joined
        var at = start
        var from = 0
        for (i in 0 until count) {
            val x = places[from]
            val y = places[from + 1]
            val z = places[from + 2]
            val nx = places[from + 3]
            val ny = places[from + 4]
            val nz = places[from + 5]
            from += 6
            val kind = i * 4
            val a = kinds[kind] * 12
            var px = m[a] * x + m[a + 1] * y + m[a + 2] * z + m[a + 3]
            var py = m[a + 4] * x + m[a + 5] * y + m[a + 6] * z + m[a + 7]
            var pz = m[a + 8] * x + m[a + 9] * y + m[a + 10] * z + m[a + 11]
            var qx = m[a] * nx + m[a + 1] * ny + m[a + 2] * nz
            var qy = m[a + 4] * nx + m[a + 5] * ny + m[a + 6] * nz
            var qz = m[a + 8] * nx + m[a + 9] * ny + m[a + 10] * nz
            val share = weights[i]
            if (share < 0.99f) {
                val b = kinds[kind + 1] * 12
                val rest = 1f - share
                px = px * share + (m[b] * x + m[b + 1] * y + m[b + 2] * z + m[b + 3]) * rest
                py = py * share + (m[b + 4] * x + m[b + 5] * y + m[b + 6] * z + m[b + 7]) * rest
                pz = pz * share + (m[b + 8] * x + m[b + 9] * y + m[b + 10] * z + m[b + 11]) * rest
                qx = qx * share + (m[b] * nx + m[b + 1] * ny + m[b + 2] * nz) * rest
                qy = qy * share + (m[b + 4] * nx + m[b + 5] * ny + m[b + 6] * nz) * rest
                qz = qz * share + (m[b + 8] * nx + m[b + 9] * ny + m[b + 10] * nz) * rest
            }
            val square = qx * qx + qy * qy + qz * qz
            val scale = if (square > 1e-12f) 126f / sqrt(square) else 0f
            out[at] = px
            out[at + 1] = py
            out[at + 2] = pz
            out[at + 3] = java.lang.Float.intBitsToFloat(((qx * scale).toInt() and 0xFF) or (((qy * scale).toInt() and 0xFF) shl 8) or (((qz * scale).toInt() and 0xFF) shl 16))
            out[at + 5] = stateOf[kinds[kind + 2].toInt()]
            at += STRIDE
        }
    }

    /** Into the wind, as the shader does for single models, see WIND there */
    private fun turnFlags(shape: FarShape, out: FloatArray, start: Int) {
        val m = joined
        for (i in shape.flagPoints) {
            val bone = shape.kinds[i * 4] * 12
            val backX = -m[bone + 2]
            val backY = -m[bone + 6]
            val backZ = -m[bone + 10]
            val scale = sqrt(backX * backX + backY * backY + backZ * backZ)
            if (scale < 1e-6f) continue
            var x = backX / scale + 0.3f
            var y = backY / scale
            var z = backZ / scale * 0.3f
            val length = sqrt(x * x + y * y + z * z)
            x /= length
            y /= length
            z /= length
            val size = shape.colors[i * 3 + 2] * FLAG_STEPS * 2f - 1f
            val along = abs(size) * shape.colors[i * 3] * FLAG_STEPS
            val up = (FlagTexture.MOST - 1f) * FlagTexture.SHAPE * abs(size) * scale * (0.5f - shape.colors[i * 3 + 1] * FLAG_STEPS)
            val at = start + i * STRIDE
            out[at] += (x * scale * FlagTexture.MOST - backX) * along
            out[at + 1] += (y * scale * FlagTexture.MOST - backY) * along + up
            out[at + 2] += (z * scale * FlagTexture.MOST - backZ) * along
            val side = if (size > 0f) 126f else -126f
            out[at + 3] = java.lang.Float.intBitsToFloat(((-z * side).toInt() and 0xFF) or (((x * side).toInt() and 0xFF) shl 16))
        }
    }

    /** What stays the same while someone moves */
    private fun color(shape: FarShape, flag: FloatArray, out: FloatArray, start: Int, alpha: Int) {
        val kinds = shape.kinds
        val colors = shape.colors
        var at = start
        for (i in 0 until shape.vertexCount) {
            if (kinds[i * 4 + 2].toInt() == FarShape.FLAG) {
                // Where on the flag it is, for the shader to let it wave, and where on the texture
                val across = colors[i * 3] * FLAG_STEPS
                val down = colors[i * 3 + 1] * FLAG_STEPS
                out[at + 4] = java.lang.Float.intBitsToFloat((colors[i * 3] * 255f + 0.5f).toInt() or ((colors[i * 3 + 1] * 255f + 0.5f).toInt() shl 8) or ((colors[i * 3 + 2] * 255f + 0.5f).toInt() shl 16) or alpha)
                out[at + 6] = java.lang.Float.intBitsToFloat(((flag[0] + across * flag[2]) * 32767f).toInt() or (((flag[1] + down * flag[3]) * 32767f).toInt() shl 16))
                at += STRIDE
                continue
            }
            val factor = (kinds[i * 4 + 3] * MATERIALS + kinds[i * 4 + 2]) * 3
            var r = (colors[i * 3] * factors[factor] * 255f + 0.5f).toInt()
            var g = (colors[i * 3 + 1] * factors[factor + 1] * 255f + 0.5f).toInt()
            var b = (colors[i * 3 + 2] * factors[factor + 2] * 255f + 0.5f).toInt()
            if (r > 255) r = 255
            if (g > 255) g = 255
            if (b > 255) b = 255
            out[at + 4] = java.lang.Float.intBitsToFloat(r or (g shl 8) or (b shl 16) or alpha)
            out[at + 6] = shape.textures[i]
            at += STRIDE
        }
    }

    /** Hands what has changed to the graphics chip */
    fun upload() {
        for (i in 0 until filled) {
            val part = parts[i]
            var mesh = part.mesh
            if (mesh == null || mesh.maxVertices < part.vertexCount || mesh.maxIndices < part.indexCount) {
                mesh?.dispose()
                mesh = Mesh(false, max(64, part.vertexCount * 5 / 4).coerceAtMost(MAX_VERTICES), max(128, part.indexCount * 5 / 4),
                    *attributes())
                part.mesh = mesh
                part.handedOver = -1
                part.areIndicesChanged = true
            }
            if (part.vertexCount != part.handedOver) mesh.setVertices(part.vertices, 0, part.vertexCount * STRIDE)
            else if (part.dirtyTo > part.dirtyFrom) mesh.updateVertices(part.dirtyFrom * STRIDE, part.vertices, part.dirtyFrom * STRIDE, (part.dirtyTo - part.dirtyFrom) * STRIDE)
            part.dirtyFrom = Int.MAX_VALUE
            part.dirtyTo = 0
            if (part.areIndicesChanged) mesh.setIndices(part.indices, 0, part.indexCount)
            part.handedOver = part.vertexCount
            part.areIndicesChanged = false
        }
    }

    /** @return number of draw calls */
    fun draw(shader: ShaderProgram): Int {
        for (i in 0 until filled) parts[i].mesh?.render(shader, GL20.GL_TRIANGLES)
        return filled
    }

    /** For tests: x, y, z of the points of someone */
    fun placesOf(member: Member) = FloatArray(member.shape.vertexCount * 3) { parts[member.part].vertices[(member.first + it / 3) * STRIDE + it % 3] }

    override fun dispose() {
        for (part in parts) part.mesh?.dispose()
        parts.clear()
        clear()
    }

    companion object {
        fun attributes() = arrayOf(
            MeshWriter.position(), VertexAttribute(Usage.Normal, 4, GL20.GL_BYTE, true, ShaderProgram.NORMAL_ATTRIBUTE),
            MeshWriter.bytes("a_color"), MeshWriter.bytes("a_looks"),
            VertexAttribute(Usage.TextureCoordinates, 2, GL20.GL_SHORT, true, ShaderProgram.TEXCOORD_ATTRIBUTE + 0)
        )

        private val NONE = FloatArray(0)
        private const val STRIDE = 7
        /** Of ships and machines, and of sails from afar */
        private const val PAINT = 5
        private const val MATERIALS = 8
        private const val MAX_BONES = 24
        private const val MAX_VERTICES = 65000
        /** No more than one in so many vertices may belong to nobody */
        private const val MOST_HOLES = 5
        /** While the map rests, where they would be drawn in vain for a long time */
        private const val FEW_HOLES = 40
        /** Colours in a model go up to 252 of 255 */
        const val FLAG_STEPS = 255f / 252f
        /** So that what is a little brighter than white still fits */
        const val COLOR_SCALE = 0.8f
        private val FADED = floatArrayOf(0.92f, 0.86f, 0.74f)
    }
}
