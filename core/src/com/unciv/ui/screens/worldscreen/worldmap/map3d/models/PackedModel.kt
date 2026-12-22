package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.g3d.model.data.ModelAnimation
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMaterial
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.model.data.ModelMeshPart
import com.badlogic.gdx.graphics.g3d.model.data.ModelNode
import com.badlogic.gdx.graphics.g3d.model.data.ModelNodeAnimation
import com.badlogic.gdx.graphics.g3d.model.data.ModelNodeKeyframe
import com.badlogic.gdx.graphics.g3d.model.data.ModelNodePart
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Quaternion
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Array
import com.badlogic.gdx.utils.ArrayMap
import java.io.BufferedInputStream
import java.io.DataInputStream

/**
 *  Reads the compact files written by tools/models3d (see `Figure.write` in figure.py, which defines the layout).
 *  A quarter of the size of the same model as G3DJ, with no text to parse. Everything is big-endian.
 */
object PackedModel {
    const val EXTENSION = "u3d"
    private const val MAGIC = 0x55334432 // "U3D2"
    private const val FLOATS_PER_VERTEX = 16

    fun load(file: FileHandle): ModelData = DataInputStream(BufferedInputStream(file.read(), 16384)).use { read(it) }

    private fun read(input: DataInputStream): ModelData {
        require(input.readInt() == MAGIC) { "Not a packed model" }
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

        // The mesh seen from afar, then the detailed one if there is any
        val meshes = List(input.readUnsignedByte()) { readMesh(input, "body$it") }
        for (mesh in meshes) data.meshes.add(mesh)
        figure.parts = Array(meshes.size) { part(meshes[it].id) }
        data.materials.add(ModelMaterial().apply {
            id = "plain"
            diffuse = Color(1f, 1f, 1f, 1f)
        })
        return data
    }

    private fun readMesh(input: DataInputStream, name: String): ModelMesh {
        val mesh = ModelMesh()
        mesh.id = name
        mesh.attributes = arrayOf(
            VertexAttribute.Position(), VertexAttribute.Normal(), VertexAttribute.ColorUnpacked(),
            VertexAttribute.BoneWeight(0), // the two bones
            VertexAttribute.BoneWeight(1), // weight of the first, material
            VertexAttribute.TexCoords(0)
        )
        val unit = input.readFloat()
        val vertices = FloatArray(input.readUnsignedShort() * FLOATS_PER_VERTEX)
        val isDetailed = input.readBoolean()
        for (at in vertices.indices step FLOATS_PER_VERTEX) {
            for (k in 0..2) vertices[at + k] = input.readShort() * unit
            for (k in 3..5) vertices[at + k] = input.readByte() / 127f
            for (k in 6..8) vertices[at + k] = input.readUnsignedByte() / 255f
            vertices[at + 9] = input.readUnsignedByte() / 2f
            vertices[at + 10] = input.readUnsignedByte().toFloat()
            if (isDetailed) {
                vertices[at + 11] = input.readUnsignedByte().toFloat()
                vertices[at + 12] = input.readUnsignedByte() / 255f
                vertices[at + 13] = input.readUnsignedByte().toFloat()
                vertices[at + 14] = input.readShort() / 256f
                vertices[at + 15] = input.readShort() / 256f
            } else {
                vertices[at + 11] = vertices[at + 10]
                vertices[at + 12] = 1f
            }
        }
        mesh.vertices = vertices
        mesh.parts = arrayOf(ModelMeshPart().apply {
            id = name
            primitiveType = GL20.GL_TRIANGLES
            indices = ShortArray(input.readInt()) { input.readShort() }
        })
        return mesh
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
