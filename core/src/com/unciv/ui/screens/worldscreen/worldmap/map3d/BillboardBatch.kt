package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.images.ImageGetter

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
        var firstIndex = 0
        var indexCount = 0
    }

    /** Multiplies the colours of tile images */
    val tone = Color(Color.WHITE)

    private var writer: MeshWriter? = null
    private fun writer() = writer ?: MeshWriter(FLOATS_PER_VERTEX).also { writer = it }
    private var indexCount = 0
    private val toned = Color()
    /** Only the first [runCount] are in use */
    private val runs = ArrayList<Run>()
    private var runCount = 0
    private var mesh: Mesh? = null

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
    fun addFlat(region: TextureRegion, x: Float, y: Float, z: Float, width: Float, depth: Float, color: Color, alongX: Float = 1f, alongZ: Float = 0f) =
        quad(region, color) { writer, cornerX, cornerY ->
            writer.put(x + cornerX * width * alongX + cornerY * depth * alongZ)
            writer.put(y)
            writer.put(z + cornerX * width * alongZ - cornerY * depth * alongX)
            writer.put(0f)
            writer.put(0f)
            writer.put(0.25f)
        }

    private inline fun quad(region: TextureRegion, color: Color, corner: (MeshWriter, Float, Float) -> Unit) {
        val writer = writer()
        if (!writer.hasRoomFor(4)) return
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
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first, first + 2, first + 3)
        if (runCount == 0 || runs[runCount - 1].texture !== region.texture) {
            if (runCount == runs.size) runs.add(Run())
            runs[runCount++].let {
                it.texture = region.texture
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
        writer?.clear()
    }

    /** Uploads what was added since [begin] */
    fun finish() {
        if (isRefilled) {
            if (indexCount > 0) mesh = writer().refill(mesh, ::attributes)
            return
        }
        mesh?.dispose()
        mesh = writer?.toMesh(*attributes())
        writer = null
    }

    private fun attributes() = arrayOf(MeshWriter.position(), MeshWriter.floats(3, "a_offset"), MeshWriter.floats(2, "a_texCoord0"), MeshWriter.bytes("a_color"))

    /** @return number of draw calls */
    fun draw(shader: ShaderProgram): Int {
        val mesh = mesh ?: return 0
        for (i in 0 until runCount) {
            val run = runs[i]
            run.texture.bind(0)
            mesh.render(shader, GL20.GL_TRIANGLES, run.firstIndex, run.indexCount)
        }
        return runCount
    }

    override fun dispose() {
        mesh?.dispose()
        mesh = null
    }

    companion object {
        private const val FLOATS_PER_VERTEX = 9
        /** Tile images span a hexagon corner to corner */
        const val TILE_IMAGE_WIDTH = 2f
    }
}
