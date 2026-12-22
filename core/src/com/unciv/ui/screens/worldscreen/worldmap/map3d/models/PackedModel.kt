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
import java.io.BufferedInputStream
import java.io.DataInputStream
import java.util.zip.GZIPInputStream

/**
 *  Reads the compact files written by tools/models3d (see `Figure.write` in figure.py, which defines the layout).
 *
 *  A file has two parts that are read separately: what every unit in sight needs (skeleton, animations and the mesh seen from afar),
 *  and the detailed mesh, which takes ten times the memory and is only wanted up close.
 */
object PackedModel {
    const val EXTENSION = "u3d"
    private const val MAGIC = 0x55334434 // "U3D4"
    private const val HEADER_BYTES = 8
    private const val FLOATS_PER_VERTEX = 7
    /** Against broken files, which could ask for gigabytes */
    private const val MAX_INDICES = 300_000
    private const val BONES_AT = 5
    private const val TEXTURE_SHIFT = 32f

    /** 28 bytes a vertex. Whole numbers of 8 and 16 bits are read by the GPU as fractions of 255 and 32767. */
    private fun attributes() = arrayOf(
        VertexAttribute.Position(),
        VertexAttribute(Usage.Normal, 4, GL20.GL_BYTE, true, ShaderProgram.NORMAL_ATTRIBUTE),
        VertexAttribute.ColorPacked(),
        VertexAttribute(Usage.BoneWeight, 4, GL20.GL_UNSIGNED_BYTE, true, ShaderProgram.BONEWEIGHT_ATTRIBUTE + 0), // two bones, weight of the first, material
        VertexAttribute(Usage.TextureCoordinates, 2, GL20.GL_SHORT, true, ShaderProgram.TEXCOORD_ATTRIBUTE + 0)
    )

    /** Everything but the detailed mesh */
    fun load(file: FileHandle): ModelData = open(file).use { raw ->
        require(raw.readInt() == MAGIC) { "Not a packed model" }
        raw.readInt()
        unpacked(raw).let(::read)
    }

    fun hasDetail(file: FileHandle) = open(file).use { it.readInt() == MAGIC && HEADER_BYTES + it.readInt() < file.length() }

    fun loadDetail(file: FileHandle): ModelMesh = open(file).use { raw ->
        require(raw.readInt() == MAGIC) { "Not a packed model" }
        var left = raw.readInt()
        while (left > 0) left -= raw.skipBytes(left).also { require(it > 0) { "Cut short" } }
        readMesh(unpacked(raw), "detail")
    }

    fun upload(mesh: ModelMesh): Mesh {
        val indices = mesh.parts[0].indices
        return Mesh(true, mesh.vertices.size / FLOATS_PER_VERTEX, indices.size, VertexAttributes(*mesh.attributes)).apply {
            setVertices(mesh.vertices)
            setIndices(indices)
        }
    }

    /** The first bone of a vertex, given all vertices of a mesh and where this one starts */
    fun boneOf(vertices: FloatArray, at: Int) = java.lang.Float.floatToRawIntBits(vertices[at + BONES_AT]) and 0xFF

    private fun open(file: FileHandle) = DataInputStream(BufferedInputStream(file.read(), 16384))
    private fun unpacked(raw: DataInputStream) = DataInputStream(BufferedInputStream(GZIPInputStream(raw, 8192), 16384))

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

    private fun readMesh(input: DataInputStream, name: String): ModelMesh {
        val unit = input.readFloat()
        val pattern = input.readFloat()
        val count = input.readUnsignedShort()
        val indexCount = input.readInt()
        require(indexCount in 0..MAX_INDICES) { "$indexCount indices" }

        val positions = kotlin.Array(3) { input.readShorts(count) }
        val bytes = kotlin.Array(12) { input.readBytes(count) }
        val vertices = FloatArray(count * FLOATS_PER_VERTEX)
        for (i in 0 until count) {
            val at = i * FLOATS_PER_VERTEX
            for (k in 0..2) vertices[at + k] = positions[k][i] * unit
            // The last byte of each four stays below 127 or, for colours, is even: 127 or more could make a float that is not a number, and those may not survive copying
            vertices[at + 3] = fourBytes(bytes[0][i], bytes[1][i], bytes[2][i], 0)
            vertices[at + 4] = fourBytes(bytes[3][i], bytes[4][i], bytes[5][i], bytes[6][i])
            vertices[at + BONES_AT] = fourBytes(bytes[7][i], bytes[8][i], bytes[9][i], bytes[10][i])
            // The material's pattern is laid on along one axis, or not at all
            val axis = bytes[11][i].toInt()
            val across = vertices[at + (if (axis == 0) 1 else 0)] * pattern
            val along = vertices[at + (if (axis == 2) 1 else 2)] * pattern
            vertices[at + 6] = if (axis == 3) 0f else java.lang.Float.intBitsToFloat(textureShort(across) or (textureShort(along) shl 16))
        }

        val high = ByteArray(indexCount).also { input.readFully(it) }
        val low = ByteArray(indexCount).also { input.readFully(it) }
        var next = 0
        val indices = ShortArray(indexCount) {
            val back = ((high[it].toInt() and 0xFF) shl 8) or (low[it].toInt() and 0xFF)
            val index = next - back
            require(index in 0 until count) { "Vertex $index of $count" }
            if (back == 0) next++
            index.toShort()
        }

        return ModelMesh().apply {
            id = name
            attributes = attributes()
            this.vertices = vertices
            parts = arrayOf(ModelMeshPart().apply {
                id = name
                primitiveType = GL20.GL_TRIANGLES
                this.indices = indices
            })
        }
    }

    /** In 256ths, moved by whole repetitions to where it is never negative */
    private fun textureShort(value: Float) = ((value + TEXTURE_SHIFT) * 256f).toInt().coerceIn(0, 0x7E00)

    private fun fourBytes(a: Byte, b: Byte, c: Byte, d: Byte) =
        java.lang.Float.intBitsToFloat((a.toInt() and 0xFF) or ((b.toInt() and 0xFF) shl 8) or ((c.toInt() and 0xFF) shl 16) or ((d.toInt() and 0xFF) shl 24))

    /** A column of differences */
    private fun DataInputStream.readShorts(count: Int): ShortArray {
        val high = ByteArray(count).also { readFully(it) }
        val low = ByteArray(count).also { readFully(it) }
        var value = 0
        return ShortArray(count) {
            value += ((high[it].toInt() and 0xFF) shl 8) or (low[it].toInt() and 0xFF)
            value.toShort()
        }
    }

    private fun DataInputStream.readBytes(count: Int): ByteArray {
        val out = ByteArray(count).also { readFully(it) }
        var value = 0
        for (i in out.indices) {
            value += out[i]
            out[i] = value.toByte()
        }
        return out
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
