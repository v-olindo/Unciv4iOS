package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.images.ImageGetter
import kotlin.math.hypot
import kotlin.math.max

/**
 *  2D images standing in the 3D world, always facing the camera. Which way that is gets decided in the shader, so the mesh only
 *  changes when its content does. Images are drawn in the order they were added.
 */
internal class BillboardBatch(
    /** Whether it gets new content all the time. Then it keeps its memory for the next. */
    private val isRefilled: Boolean = false
) : Disposable {
    private class Run {
        lateinit var texture: Texture
        /** Number of the mesh it is in */
        var page = 0
        var firstIndex = 0
        var indexCount = 0
    }

    /** Multiplies the colours of tile images */
    val tone = Color(Color.WHITE)

    /** A mesh takes some 16,000 images. The signs of a very large map can be more. */
    private val writers = ArrayList<MeshWriter>()
    private var page = 0
    /** The one to write into, with room for another image */
    private fun writer(): MeshWriter {
        if (writers.isEmpty()) writers.add(MeshWriter(FLOATS_PER_VERTEX))
        if (!writers[page].hasRoomFor(4)) {
            page++
            indexCount = 0
            if (page == writers.size) writers.add(MeshWriter(FLOATS_PER_VERTEX))
        }
        return writers[page]
    }
    /** Of this page */
    private var indexCount = 0
    private val toned = Color()
    /** Only the first [runCount] are in use */
    private val runs = ArrayList<Run>()
    private var runCount = 0
    private val meshes = ArrayList<Mesh?>()

    /**
     *  @param right Offset of the image's centre from the world position, along the screen
     *  @param towardsEye Depth test as if this much closer, for images that would otherwise sink into the ground
     */
    fun add(region: TextureRegion, x: Float, y: Float, z: Float, width: Float, height: Float, right: Float, up: Float, towardsEye: Float, color: Color) =
        quad(region, color) { writer, cornerX, cornerY ->
            writer.put(x)
            writer.put(y)
            writer.put(z)
            writer.put(right + cornerX * width)
            writer.put(up + cornerY * height)
            writer.put(towardsEye)
        }

    /** Image lying flat on the ground, with its width along the direction ([alongX], [alongZ]) */
    fun addFlat(region: TextureRegion, x: Float, y: Float, z: Float, width: Float, depth: Float, color: Color, alongX: Float = 1f, alongZ: Float = 0f, slopeX: Float = 0f, slopeZ: Float = 0f) =
        quad(region, color) { writer, cornerX, cornerY ->
            val awayX = cornerX * width * alongX + cornerY * depth * alongZ
            val awayZ = cornerX * width * alongZ - cornerY * depth * alongX
            writer.put(x + awayX)
            writer.put(y + awayX * slopeX + awayZ * slopeZ)
            writer.put(z + awayZ)
            writer.put(0f)
            writer.put(0f)
            writer.put(0.25f)
        }

    /**
     *  A band from one place in the world to another, always turned towards the camera, for what flies fast and the trails it leaves.
     *  @param cameraUp The camera's upward direction
     *  @param isWhole Whether to show the image from end to end, pointing to the second place. Otherwise only its middle, so that bands can follow each other without a seam.
     */
    fun addBand(
        region: TextureRegion, cameraUp: Vector3, x0: Float, y0: Float, z0: Float, x1: Float, y1: Float, z1: Float,
        width0: Float, width1: Float, color0: Color, color1: Color, towardsEye: Float, isWhole: Boolean = false
    ) {
        val writer = writer()
        val right = x1 - x0
        val up = right * cameraUp.x + (y1 - y0) * cameraUp.y + (z1 - z0) * cameraUp.z
        val length = hypot(right, up)
        if (length < 1e-5f) return
        val first = writer.vertexCount
        val middle = (region.u + region.u2) / 2
        for (i in 0 until 4) {
            val isEnd = i == 1 || i == 2
            val side = if (i >= 2) 0.5f else -0.5f
            val width = side * (if (isEnd) width1 else width0)
            writer.put(if (isEnd) x1 else x0)
            writer.put(if (isEnd) y1 else y0)
            writer.put(if (isEnd) z1 else z0)
            writer.put(-up / length * width)
            writer.put(right / length * width)
            writer.put(towardsEye)
            writer.put(if (!isWhole) middle else if (isEnd) region.u2 else region.u)
            writer.put(if (i >= 2) region.v else region.v2)
            val color = if (isEnd) color1 else color0
            writer.put(MeshWriter.packBytes(color.r, color.g, color.b, color.a))
        }
        finishQuad(writer, first, region)
    }

    /**
     *  A line through [points] (x, y, z each) and back to the first, always turned towards the camera, with its corners filled
     *  @param cameraUp The camera's upward direction
     */
    fun addLoop(region: TextureRegion, cameraUp: Vector3, points: FloatArray, width: Float, color: Color, towardsEye: Float) {
        val packed = MeshWriter.packBytes(color.r, color.g, color.b, color.a)
        val middle = (region.u + region.u2) / 2
        for (from in points.indices step 3) {
            val to = (from + 3) % points.size
            val writer = writer()
            val first = writer.vertexCount
            for (i in 0 until 4) {
                val at = if (i == 1 || i == 2) to else from
                val before = (at + points.size - 3) % points.size
                val after = (at + 3) % points.size
                // Both sides are at right angles to the line, as it looks on the screen; where it bends they meet halfway
                val inRight = points[at] - points[before]
                val inUp = rise(points, before, at, cameraUp)
                val outRight = points[after] - points[at]
                val outUp = rise(points, at, after, cameraUp)
                val inLength = max(1e-5f, hypot(inRight, inUp))
                val outLength = max(1e-5f, hypot(outRight, outUp))
                val right = -(inUp / inLength + outUp / outLength)
                val up = inRight / inLength + outRight / outLength
                // Longer at corners, but no spikes
                val reach = (if (i >= 2) 0.5f else -0.5f) * width * 2 / max(1f, right * right + up * up)
                writer.put(points[at])
                writer.put(points[at + 1])
                writer.put(points[at + 2])
                writer.put(right * reach)
                writer.put(up * reach)
                writer.put(towardsEye)
                writer.put(middle)
                writer.put(if (i >= 2) region.v else region.v2)
                writer.put(packed)
            }
            finishQuad(writer, first, region)
        }
    }

    /** How far up the screen the way between two of [points] leads */
    private fun rise(points: FloatArray, from: Int, to: Int, cameraUp: Vector3) =
        (points[to] - points[from]) * cameraUp.x + (points[to + 1] - points[from + 1]) * cameraUp.y + (points[to + 2] - points[from + 2]) * cameraUp.z

    private inline fun quad(region: TextureRegion, color: Color, corner: (MeshWriter, Float, Float) -> Unit) {
        val writer = writer()
        val first = writer.vertexCount
        val packed = MeshWriter.packBytes(color.r, color.g, color.b, color.a)
        for (i in 0 until 4) {
            val isRight = i == 1 || i == 2
            val isTop = i >= 2
            corner(writer, if (isRight) 0.5f else -0.5f, if (isTop) 0.5f else -0.5f)
            writer.put(if (isRight) region.u2 else region.u)
            writer.put(if (isTop) region.v else region.v2)
            writer.put(packed)
        }
        finishQuad(writer, first, region)
    }

    private fun finishQuad(writer: MeshWriter, first: Int, region: TextureRegion) {
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first, first + 2, first + 3)
        if (runCount == 0 || runs[runCount - 1].texture !== region.texture || runs[runCount - 1].page != page) {
            if (runCount == runs.size) runs.add(Run())
            runs[runCount++].let {
                it.texture = region.texture
                it.page = page
                it.firstIndex = indexCount
                it.indexCount = 0
            }
        }
        runs[runCount - 1].indexCount += 6
        indexCount += 6
    }

    /** Adds a tileset image as it would lie on a tile in the 2D map, along with its coloured layers "-1", "-2"... */
    fun addTileImage(location: String, x: Float, y: Float, z: Float, scale: Float, up: Float, towardsEye: Float, vararg layerColors: Color): Boolean {
        val drawable = ImageGetter.getDrawableOrNull(location) ?: return false
        fun add(region: TextureRegion, color: Color) {
            val width = TILE_IMAGE_WIDTH * scale
            add(region, x, y, z, width, width * region.regionHeight / region.regionWidth, 0f, up, towardsEye, toned.set(color).mul(tone))
        }
        add(drawable.region, Color.WHITE)
        for ((i, color) in layerColors.withIndex()) {
            val layer = ImageGetter.getDrawableOrNull("$location-${i + 1}") ?: break
            add(layer.region, color)
        }
        return true
    }

    fun begin() {
        runCount = 0
        indexCount = 0
        page = 0
        for (writer in writers) writer.clear()
    }

    /** Uploads what was added since [begin] */
    fun finish() {
        if (isRefilled) {
            for (i in 0..page) {
                val writer = writers.getOrNull(i)?.takeIf { it.vertexCount > 0 } ?: break
                if (i == meshes.size) meshes.add(null)
                meshes[i] = writer.refill(meshes[i], ::attributes)
            }
            return
        }
        dispose()
        writers.mapTo(meshes) { writer -> writer.toMesh(*attributes()).also { writer.release() } }
        writers.clear()
        page = 0
    }

    private fun attributes() = arrayOf(MeshWriter.position(), MeshWriter.floats(3, "a_offset"), MeshWriter.floats(2, "a_texCoord0"), MeshWriter.bytes("a_color"))

    /** @return number of draw calls */
    fun draw(shader: ShaderProgram): Int {
        for (i in 0 until runCount) {
            val run = runs[i]
            val mesh = meshes.getOrNull(run.page) ?: continue
            run.texture.bind(0)
            mesh.render(shader, GL20.GL_TRIANGLES, run.firstIndex, run.indexCount)
        }
        return runCount
    }

    override fun dispose() {
        for (mesh in meshes) mesh?.dispose()
        meshes.clear()
    }

    companion object {
        private const val FLOATS_PER_VERTEX = 9
        /** Tile images span a hexagon corner to corner */
        const val TILE_IMAGE_WIDTH = 2f
        /** Added to how far something is towards the eye if it is a sign for the player, not a thing in the world: fog and blank paper do not cover it */
        const val SIGN = 10f
    }
}
