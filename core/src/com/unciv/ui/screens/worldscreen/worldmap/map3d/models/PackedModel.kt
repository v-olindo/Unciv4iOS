package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.badlogic.gdx.graphics.g3d.model.data.ModelAnimation
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMaterial
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.model.data.ModelMeshPart
import com.badlogic.gdx.graphics.g3d.model.data.ModelNode
import com.badlogic.gdx.graphics.g3d.model.data.ModelNodeAnimation
import com.badlogic.gdx.graphics.g3d.model.data.ModelNodeKeyframe
import com.badlogic.gdx.graphics.g3d.model.data.ModelNodePart
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Quaternion
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array
import com.badlogic.gdx.utils.ArrayMap
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MapMesh
import java.io.BufferedInputStream
import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.util.zip.GZIPInputStream
import kotlin.math.abs
import kotlin.math.roundToInt

/**
 *  Reads the compact files written by tools/models3d (see `Figure.write` in figure.py, which defines the layout).
 *
 *  A file has two parts that are read separately: what every unit in sight needs (skeleton, animations and the mesh seen from afar),
 *  and the detailed mesh, which takes ten times the memory and is only wanted up close.
 *
 *  Most models are stored as what sets them apart from another one of their family, their base (see share.py): reading one of those means reading two files.
 */
object PackedModel {
    const val EXTENSION = "u3d"
    private const val MAGIC = 0x55334436 // "U3D6"
    private const val FLOATS_PER_VERTEX = 7
    /** Against broken files, which could ask for gigabytes */
    private const val MAX_TRIANGLES = 100_000
    private const val MAX_BLOCK = 16_000_000
    /** Without the name of the base */
    private const val HEADER_BYTES = 10
    // As in pack.py
    private const val LOOKS = 11
    private const val NORMAL_STEPS = 40f
    private const val KNOWN = 3
    private const val SAME_WAY = 6
    private const val RESTART = 12
    private const val ELSEWHERE = 16
    private const val BONES_AT = 5
    private const val FUR = 4
    /** Added to what a vertex is made of: it belongs to a card of hair. HairShader takes it off again. */
    const val CARD = 64
    private const val TEXTURE_SHIFT = 32f
    /** Id of a mesh whose vertices say where on a picture they are */
    const val PICTURED = "pictured"
    /** Of places on a picture: its width is 32256 (UV_STEPS in studio/export.py), which the GPU reads as a fraction of 32767 */
    const val UV_SCALE = 1.015842f

    /** 28 bytes a vertex. Whole numbers of 8 and 16 bits are read by the GPU as fractions of 255 and 32767. */
    internal fun attributes() = arrayOf(
        VertexAttribute.Position(),
        VertexAttribute(Usage.Normal, 4, GL20.GL_BYTE, true, ShaderProgram.NORMAL_ATTRIBUTE),
        VertexAttribute.ColorPacked(),
        VertexAttribute(Usage.BoneWeight, 4, GL20.GL_UNSIGNED_BYTE, true, ShaderProgram.BONEWEIGHT_ATTRIBUTE + 0), // two bones, weight of the first, material + 8 * outfits it belongs to (0: all)
        VertexAttribute(Usage.TextureCoordinates, 2, GL20.GL_SHORT, true, ShaderProgram.TEXCOORD_ATTRIBUTE + 0)
    )

    /** Everything but the detailed mesh */
    fun load(file: FileHandle): ModelData = read(DataInputStream(ByteArrayInputStream(block(file, isDetail = false))))

    fun hasDetail(file: FileHandle) = open(file).use {
        val name = readBase(it, file)
        HEADER_BYTES + name.length + it.readInt() < file.length()
    }

    /** The name of the model it is stored as a difference from, or its own */
    fun baseOf(file: FileHandle) = open(file).use { readBase(it, file) }.ifEmpty { file.nameWithoutExtension() }

    fun loadDetail(file: FileHandle): ModelMesh = readMesh(DataInputStream(ByteArrayInputStream(block(file, isDetail = true))), "detail")

    private fun readBase(raw: DataInputStream, file: FileHandle): String {
        require(raw.readInt() == MAGIC) { "${file.name()} is not a packed model" }
        return raw.readUTF()
    }

    private fun block(file: FileHandle, isDetail: Boolean, mayHaveBase: Boolean = true): ByteArray = open(file).use { raw ->
        val base = readBase(raw, file)
        require(base.isEmpty() || mayHaveBase) { "${file.name()} is a base and has one itself" }
        var left = raw.readInt()
        if (isDetail) while (left > 0) left -= raw.skipBytes(left).also { require(it > 0) { "Cut short" } }
        val unpacked = GZIPInputStream(raw, 8192)
        if (base.isEmpty()) unpacked.readBytes()
        else restored(DataInputStream(BufferedInputStream(unpacked, 8192)), block(file.sibling("$base.$EXTENSION"), isDetail, mayHaveBase = false))
    }

    /** Undoes `difference` in tools/models3d/share.py: stretches of new bytes and of bytes copied from the base take turns */
    private fun restored(input: DataInputStream, base: ByteArray): ByteArray {
        val size = input.readInt()
        val copiesLength = input.readInt()
        require(size in 0..MAX_BLOCK && copiesLength in 0..MAX_BLOCK) { "Broken" }
        val copies = ByteArray(copiesLength).also(input::readFully)
        val out = ByteArray(size)
        var at = 0
        fun number(): Int {
            var value = 0
            var shift = 0
            while (true) {
                val byte = copies[at++].toInt()
                value = value or ((byte and 127) shl shift)
                if (byte >= 0) return value
                shift += 7
            }
        }
        var written = 0
        var source = 0
        while (at < copiesLength) {
            val before = number()
            val count = number()
            input.readFully(out, written, before)
            written += before
            source += before + number().signed()
            System.arraycopy(base, source, out, written, count)
            written += count
            source += count
        }
        input.readFully(out, written, size - written)
        return out
    }

    fun upload(mesh: ModelMesh): Mesh {
        val indices = mesh.parts[0].indices
        return MapMesh(mesh.vertices.size / FLOATS_PER_VERTEX, indices.size, *mesh.attributes).apply {
            setVertices(mesh.vertices)
            setIndices(indices)
        }
    }

    /**
     *  People modelled one by one share nothing with each other, so each only needs a stretch of the indices. Where those of each outfit begin and end,
     *  or `null` if they share triangles, as older models do, or lie mixed up.
     */
    fun stretches(vertices: FloatArray, indices: ShortArray): IntArray? {
        val out = intArrayOf(-1, -1, -1, -1, -1, -1)
        var last = -1
        for (i in indices.indices) {
            val outfit = when ((java.lang.Float.floatToRawIntBits(vertices[(indices[i].toInt() and 0xFFFF) * FLOATS_PER_VERTEX + BONES_AT]) ushr 24) shr 3) {
                1 -> 0
                2 -> 1
                4 -> 2
                else -> return null
            }
            if (outfit != last) {
                if (out[outfit * 2] >= 0) return null
                out[outfit * 2] = i
                last = outfit
            }
            out[outfit * 2 + 1] = i + 1
        }
        return out.takeIf { -1 !in it }
    }

    /**
     *  Cards of hair are drawn by themselves, see HairShader. Puts them at the end of each of the [stretches], or of everything if that is `null`, without changing the order among them.
     *  @return where they begin in each of the three, or `null` if there are none
     */
    fun cardsLast(vertices: FloatArray, indices: ShortArray, stretches: IntArray?): IntArray? {
        val found = IntArray(3)
        var isAny = false
        for (k in 0..2) {
            val from = stretches?.get(k * 2) ?: 0
            val to = stretches?.get(k * 2 + 1) ?: indices.size
            val (cards, others) = (from until to step 3).partition { isCard(vertices, indices[it].toInt() and 0xFFFF) }
            found[k] = from + others.size * 3
            if (cards.isEmpty()) continue
            isAny = true
            val old = indices.copyOfRange(from, to)
            for ((n, t) in (others + cards).withIndex()) System.arraycopy(old, t - from, indices, from + n * 3, 3)
        }
        return found.takeIf { isAny }
    }

    private fun isCard(vertices: FloatArray, vertex: Int) = (java.lang.Float.floatToRawIntBits(vertices[vertex * FLOATS_PER_VERTEX + 3]) ushr 24) and CARD != 0

    /** The first bone of a vertex, given all vertices of a mesh and where this one starts */
    fun boneOf(vertices: FloatArray, at: Int) = java.lang.Float.floatToRawIntBits(vertices[at + BONES_AT]) and 0xFF

    private fun open(file: FileHandle) = DataInputStream(BufferedInputStream(file.read(), 16384))

    private fun read(input: DataInputStream): ModelData {
        val data = ModelData()

        // Skeleton
        val bones = List(input.readUnsignedByte()) {
            val name = input.readUTF()
            val parent = input.readByte().toInt()
            Bone(name, parent, input.readVector(), input.readVector())
        }
        val nodes = bones.map { node(it.name, it.position) }
        for ((i, bone) in bones.withIndex()) {
            if (bone.parent < 0) data.nodes.add(nodes[i])
            else nodes[bone.parent].let { it.children = if (it.children == null) arrayOf(nodes[i]) else it.children + nodes[i] }
        }
        val figure = node("figure", Vector3())
        fun part(mesh: String) = ModelNodePart().apply {
            materialId = "plain"
            meshPartId = mesh
            this.bones = ArrayMap<String, Matrix4>(true, bones.size, String::class.java, Matrix4::class.java).also {
                for (bone in bones) it.put(bone.name, Matrix4().setToTranslation(bone.bind))
            }
        }
        data.nodes.add(figure)
        for (i in 0 until input.readUnsignedByte()) data.nodes.add(node("slot$i", input.readVector()))
        if (input.readBoolean()) data.nodes.add(node("broadside", Vector3()))

        // Animations
        for (i in 0 until input.readUnsignedByte()) {
            val animation = ModelAnimation()
            animation.id = input.readUTF()
            for (bone in bones) animation.nodeAnimations.add(input.readTrack(bone.name))
            data.animations.add(animation)
        }

        val mesh = readMesh(input, "body")
        data.meshes.add(mesh)
        figure.parts = arrayOf(part(mesh.id))
        data.materials.add(ModelMaterial().apply {
            id = "plain"
            diffuse = Color(1f, 1f, 1f, 1f)
        })
        return data
    }

    /** Undoes `packed` in tools/models3d/pack.py step by step: triangles follow each other like a strip, and each corner is written as its difference from a guess */
    private fun readMesh(input: DataInputStream, name: String): ModelMesh {
        val unit = input.readFloat()
        val pattern = input.readFloat()
        val placeCount = input.readUnsignedShort()
        val count = input.readUnsignedShort()
        val triangleCount = input.readInt()
        require(triangleCount in 0..MAX_TRIANGLES) { "$triangleCount triangles" }
        val jumpCount = input.readInt()
        val knownCount = input.readInt()
        val cornerCount = input.readInt()
        require(jumpCount in 0..triangleCount && knownCount in 0..triangleCount * 3 && cornerCount in 0..triangleCount * 3) { "Broken" }
        val steps = input.readBytes(triangleCount)
        val jumps = input.readWide(jumpCount)
        val known = input.readWide(knownCount)
        val corners = input.readBytes(cornerCount)
        val differences = kotlin.Array(3) { input.readWide(placeCount) }
        val looks = kotlin.Array(LOOKS) { input.readBytes(count) }
        // Models with pictures of their own say where on them each vertex is
        val isPictured = pattern < 0f
        val inPicture = if (isPictured) kotlin.Array(2) { input.readWide(count) } else emptyArray()

        // Places: x, y and z of each
        val places = IntArray(placeCount * 3)
        var placed = 0
        fun place(x: Int, y: Int, z: Int): Int {
            require(placed < placeCount) { "Too many places" }
            places[placed * 3] = x + differences[0][placed].signed()
            places[placed * 3 + 1] = y + differences[1][placed].signed()
            places[placed * 3 + 2] = z + differences[2][placed].signed()
            return placed++
        }
        var nextKnown = 0
        fun old(back: Int): Int = (placed - back).also { require(it in 0 until placed) { "Place $it of $placed" } }
        fun near(other: Int): Int {
            val back = known[nextKnown++]
            if (back > 0) return old(back)
            return if (other < 0) place(0, 0, 0) else place(places[other * 3], places[other * 3 + 1], places[other * 3 + 2])
        }

        // Vertices at the same place form a chain, the one used last first
        val latest = IntArray(placeCount) { -1 }
        val before = IntArray(count)
        val placeOf = IntArray(count)
        var vertexCount = 0
        var lastVertex = -1
        var nextCorner = 0

        val triangles = IntArray(triangleCount * 3)
        val indices = ShortArray(triangleCount * 3)
        var nextJump = 0
        for (t in 0 until triangleCount) {
            var step = steps[t].toInt()
            var reference = t - 1
            if (step >= ELSEWHERE) {
                step -= ELSEWHERE
                reference = t - jumps[nextJump++]
            }
            val a: Int
            val b: Int
            val c: Int
            if (step == RESTART) {
                a = near(placed - 1)
                b = near(a)
                c = near(b)
            } else {
                require(reference in 0 until t && step < RESTART) { "Broken" }
                val isSameWay = step >= SAME_WAY
                if (isSameWay) step -= SAME_WAY
                val isKnown = step >= KNOWN
                val edge = if (isKnown) step - KNOWN else step
                val from = triangles[reference * 3 + edge]
                val to = triangles[reference * 3 + (edge + 1) % 3]
                a = if (isSameWay) from else to
                b = if (isSameWay) to else from
                val opposite = triangles[reference * 3 + (edge + 2) % 3]
                fun guess(k: Int) = places[a * 3 + k] + places[b * 3 + k] - places[opposite * 3 + k]
                c = if (isKnown) old(known[nextKnown++]) else place(guess(0), guess(1), guess(2))
            }
            for (k in 0..2) {
                val at = when (k) { 0 -> a; 1 -> b; else -> c }
                triangles[t * 3 + k] = at
                // How far down the chain, or past its end for a new one
                var vertex = latest[at]
                if (vertex >= 0) {
                    var previous = -1
                    for (down in 0 until (corners[nextCorner++].toInt() and 0xFF)) {
                        require(vertex >= 0) { "Broken" }
                        previous = vertex
                        vertex = before[vertex]
                    }
                    if (vertex >= 0 && previous >= 0) {
                        before[previous] = before[vertex]
                        before[vertex] = latest[at]
                    }
                }
                if (vertex < 0) {
                    require(vertexCount < count) { "Too many vertices" }
                    vertex = vertexCount++
                    val like = if (latest[at] >= 0) latest[at] else lastVertex
                    for (look in looks) look[vertex] = (look[vertex].toInt().and(0xFF).signed() + (if (like < 0) 0 else look[like].toInt())).toByte()
                    placeOf[vertex] = at
                    before[vertex] = latest[at]
                }
                latest[at] = vertex
                lastVertex = vertex
                indices[t * 3 + k] = vertex.toShort()
            }
        }
        require(vertexCount == count) { "$vertexCount of $count vertices" }

        val vertices = FloatArray(count * FLOATS_PER_VERTEX)
        val normal = Vector3() // of its own, as several threads read models at once
        for (i in 0 until count) {
            val at = i * FLOATS_PER_VERTEX
            for (k in 0..2) vertices[at + k] = places[placeOf[i] * 3 + k] * unit
            // The last byte of each four stays below 127 or, for colours, is even: 127 or more could make a float that is not a number, and those may not survive copying
            unfold(looks[0][i] / NORMAL_STEPS, looks[1][i] / NORMAL_STEPS, normal)
            // Fur on models with pictures whose pattern would lie along the first axis: there are no patterns on those, so it says that this is a card of hair
            val card = if (isPictured && looks[10][i].toInt() and 3 == 0 && looks[9][i].toInt() and 7 == FUR) CARD else 0
            vertices[at + 3] = fourBytes((normal.x * 126f).roundToInt(), (normal.y * 126f).roundToInt(), (normal.z * 126f).roundToInt(), ((looks[10][i].toInt() and 0x7F) shr 2) + card)
            val green = looks[2][i].toInt()
            vertices[at + 4] = fourBytes((green + looks[3][i]) * 4, green * 4, (green + looks[4][i]) * 4, looks[5][i] * 127 and 0xFE)
            vertices[at + BONES_AT] = fourBytes(looks[6][i].toInt(), looks[7][i].toInt(), looks[8][i] * 17, looks[9][i].toInt())
            // Above that is what it is made of, see UnitMaterials
            // The material's pattern is laid on along one axis, or not at all
            val axis = looks[10][i].toInt() and 3
            val across = vertices[at + (if (axis == 0) 1 else 0)] * pattern
            val along = vertices[at + (if (axis == 2) 1 else 2)] * pattern
            vertices[at + 6] = if (isPictured) java.lang.Float.intBitsToFloat(inPicture[0][i] or (inPicture[1][i] shl 16)) else if (axis == 3) 0f else java.lang.Float.intBitsToFloat(textureShort(across) or (textureShort(along) shl 16))
        }

        return ModelMesh().apply {
            id = if (isPictured) PICTURED else name
            attributes = attributes()
            this.vertices = vertices
            parts = arrayOf(ModelMeshPart().apply {
                id = name
                primitiveType = GL20.GL_TRIANGLES
                this.indices = indices
            })
        }
    }

    /** Directions are stored as places on a square, onto which an octahedron is unfolded */
    private fun unfold(x: Float, y: Float, normal: Vector3) {
        val z = 1f - abs(x) - abs(y)
        if (z >= 0f) normal.set(x, y, z)
        else normal.set((1f - abs(y)) * (if (x >= 0f) 1f else -1f), (1f - abs(x)) * (if (y >= 0f) 1f else -1f), z)
        normal.nor()
    }

    /** 0, 1, 2, 3, 4 stand for 0, -1, 1, -2, 2 */
    private fun Int.signed() = if (this and 1 == 0) this shr 1 else -(this + 1 shr 1)

    /** In 256ths, moved by whole repetitions to where it is never negative */
    private fun textureShort(value: Float) = ((value + TEXTURE_SHIFT) * 256f).toInt().coerceIn(0, 0x7E00)

    private fun fourBytes(a: Int, b: Int, c: Int, d: Int) =
        java.lang.Float.intBitsToFloat((a and 0xFF) or ((b and 0xFF) shl 8) or ((c and 0xFF) shl 16) or ((d and 0xFF) shl 24))

    private fun DataInputStream.readBytes(count: Int) = ByteArray(count).also { readFully(it) }

    /** 16 bits each: first all high bytes, then all low ones */
    private fun DataInputStream.readWide(count: Int): IntArray {
        val high = readBytes(count)
        val low = readBytes(count)
        return IntArray(count) { ((high[it].toInt() and 0xFF) shl 8) or (low[it].toInt() and 0xFF) }
    }

    private class Bone(val name: String, val parent: Int, val position: Vector3, val bind: Vector3)

    private fun node(name: String, position: Vector3) = ModelNode().apply {
        id = name
        translation = position
    }

    private fun DataInputStream.readVector() = Vector3(readFloat(), readFloat(), readFloat())

    private fun DataInputStream.readTrack(bone: String): ModelNodeAnimation {
        val track = ModelNodeAnimation()
        track.nodeId = bone
        val count = readUnsignedByte()
        val isSliding = readBoolean()
        track.rotation = Array(count)
        if (isSliding) track.translation = Array(count)
        for (i in 0 until count) {
            val time = readUnsignedShort() / 1000f
            track.rotation.add(ModelNodeKeyframe<Quaternion>().apply {
                keytime = time
                value = Quaternion(readShort() / 32767f, readShort() / 32767f, readShort() / 32767f, readShort() / 32767f)
            })
            if (isSliding) track.translation.add(ModelNodeKeyframe<Vector3>().apply {
                keytime = time
                value = readVector()
            })
        }
        return track
    }
}
