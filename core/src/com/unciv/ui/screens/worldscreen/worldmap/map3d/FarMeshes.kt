package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Mesh
import kotlin.math.max

/**
 *  From high above more than forty chunks are in view, and each would need a draw call for its fields, borders, trees and houses. So what is drawn from there of
 *  several chunks beside each other, a block, is copied into meshes of its own. Until that has been done, and where something has just changed, the chunks are drawn one by one.
 */
internal class FarMeshes {
    enum class Layer { Pavements, Decals, Props, Buildings }

    class Block {
        /** What has been copied */
        var members: List<ChunkScenery> = emptyList()
        val meshes = Array<List<Mesh>>(Layer.entries.size) { emptyList() }
        /** Where its chunks are seen: more than once where the world meets itself */
        val offsets = ArrayList<Float>()
        val visible = ArrayList<ChunkScenery>()
        val visibleOffsets = ArrayList<Float>()
        /** One of its chunks is still being built */
        var isWaiting = false
        var isCurrent = false
        var lastVisible = 0L

        fun dispose() {
            for (layer in meshes.indices) {
                for (mesh in meshes[layer]) mesh.dispose()
                meshes[layer] = emptyList()
            }
            members = emptyList()
            isCurrent = false
        }
    }

    private val blocks = HashMap<Int, Block>()
    val visibleBlocks = ArrayList<Block>()
    val bytes get() = blocks.values.sumOf { block -> block.meshes.sumOf { meshes -> meshes.sumOf { it.bytes } } }
    private var frame = 0L

    fun begin() {
        frame++
        visibleBlocks.clear()
    }

    /** Enters a chunk that is in view. @param scenery null if there is none yet */
    fun add(key: Int, scenery: ChunkScenery?, offset: Float, isStale: Boolean) {
        val block = blocks.getOrPut(key) { Block() }
        if (block.lastVisible != frame) {
            block.lastVisible = frame
            block.visible.clear()
            block.visibleOffsets.clear()
            block.offsets.clear()
            block.isWaiting = false
            visibleBlocks.add(block)
        }
        if (isStale) block.isWaiting = true
        if (scenery == null) return
        block.visible.add(scenery)
        block.visibleOffsets.add(offset)
        if (offset !in block.offsets) block.offsets.add(offset)
    }

    /** Copies what is missing, until there is no more time.
     *  @return whether there is more to do */
    fun update(deadline: Long): Boolean {
        for (block in visibleBlocks) block.isCurrent = block.visible.all { scenery -> block.members.any { it === scenery } }
        for (block in visibleBlocks) {
            if (block.isCurrent || block.isWaiting) continue
            if (System.nanoTime() > deadline) return true
            copy(block)
        }
        // Those of elsewhere are quickly made again
        if (blocks.size > KEPT) {
            val gone = blocks.entries.filter { it.value.lastVisible < frame - 60 }.map { it.key }
            for (key in gone) blocks.remove(key)?.dispose()
        }
        return false
    }

    /** Gives up all blocks that are not in view, for want of memory */
    fun freeUnseen() {
        val gone = blocks.entries.filter { it.value !in visibleBlocks }.map { it.key }
        for (key in gone) blocks.remove(key)?.dispose()
    }

    fun clear() {
        for (block in blocks.values) block.dispose()
        blocks.clear()
        visibleBlocks.clear()
    }

    private var vertices = FloatArray(0)
    private var indices = ShortArray(0)
    private var fromVertices = FloatArray(0)
    private var fromIndices = ShortArray(0)
    private var places = IntArray(0)

    private fun copy(block: Block) {
        // What has been seen before may come back with the next step
        val members = block.visible.distinct()
        block.dispose()
        for (layer in Layer.entries) {
            val built = ArrayList<Mesh>()
            var pattern: Mesh? = null
            var vertexCount = 0
            var indexCount = 0
            fun finish() {
                val like = pattern ?: return
                if (indexCount > 0) built.add(MapMesh(vertexCount, indexCount, *like.vertexAttributes.toList().toTypedArray()).also {
                    it.setVertices(vertices, 0, vertexCount * like.vertexSize / 4)
                    it.setIndices(indices, 0, indexCount)
                })
                vertexCount = 0
                indexCount = 0
            }
            for (scenery in members) forEachPart(scenery, layer) { mesh, first, count ->
                pattern = mesh
                val size = mesh.vertexSize / 4
                if (vertexCount + minOf(mesh.numVertices, count) > MOST_VERTICES) finish()
                if (fromVertices.size < mesh.numVertices * size) fromVertices = FloatArray(mesh.numVertices * size)
                mesh.getVertices(0, mesh.numVertices * size, fromVertices)
                if (fromIndices.size < count) fromIndices = ShortArray(count)
                mesh.getIndices(first, count, fromIndices, 0)
                if (places.size < mesh.numVertices) places = IntArray(mesh.numVertices)
                places.fill(-1, 0, mesh.numVertices)
                if (indices.size < indexCount + count) indices = indices.copyOf(max(indices.size * 2, indexCount + count))
                for (i in 0 until count) {
                    val old = fromIndices[i].toInt() and 0xFFFF
                    if (places[old] < 0) {
                        if (vertices.size < (vertexCount + 1) * size) vertices = vertices.copyOf(max(vertices.size * 2, 4096 * size))
                        System.arraycopy(fromVertices, old * size, vertices, vertexCount * size, size)
                        places[old] = vertexCount++
                    }
                    indices[indexCount++] = places[old].toShort()
                }
            }
            finish()
            block.meshes[layer.ordinal] = built
        }
        block.members = members
        block.isCurrent = true
    }

    companion object {
        private const val KEPT = 48
        private const val MOST_VERTICES = 65000

        /** What of a chunk is drawn from high above */
        inline fun forEachPart(scenery: ChunkScenery, layer: Layer, action: (mesh: Mesh, first: Int, count: Int) -> Unit) {
            when (layer) {
                Layer.Pavements -> scenery.pavements?.let { action(it.mesh, it.first(true), it.count(true)) }
                Layer.Decals -> scenery.decals?.let { action(it.mesh, it.first(true), it.count(true)) }
                Layer.Props -> for (part in scenery.props) action(part.mesh, part.first(true), part.count(true))
                Layer.Buildings -> for (mesh in scenery.buildingsDistant) action(mesh, 0, mesh.numIndices)
            }
        }
    }
}
