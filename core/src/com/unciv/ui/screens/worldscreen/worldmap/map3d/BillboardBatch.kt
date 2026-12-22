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
internal class BillboardBatch : Disposable {
    private class Run(val texture: Texture, val firstIndex: Int) { var indexCount = 0 }

    /** Multiplies the colours of tile images */
    val tone = Color(Color.WHITE)

    private var writer = MeshWriter(FLOATS_PER_VERTEX)
    private var indexCount = 0
    private val toned = Color()
    private val runs = ArrayList<Run>()
    private var mesh: Mesh? = null

    /**
     *  @param right Offset of the image's centre from the world position, along the screen
     *  @param towardsEye Depth test as if this much closer, for images that would otherwise sink into the ground
     */
    fun add(region: TextureRegion, x: Float, y: Float, z: Float, width: Float, height: Float, right: Float, up: Float, towardsEye: Float, color: Color) =
        quad(region, color) { cornerX, cornerY ->
            writer.put(x)
            writer.put(y)
            writer.put(z)
            writer.put(right + cornerX * width)
            writer.put(up + cornerY * height)
            writer.put(towardsEye)
        }

    /** Image lying flat on the ground, with its width along the direction ([alongX], [alongZ]) */
    fun addFlat(region: TextureRegion, x: Float, y: Float, z: Float, width: Float, depth: Float, color: Color, alongX: Float = 1f, alongZ: Float = 0f) =
        quad(region, color) { cornerX, cornerY ->
            writer.put(x + cornerX * width * alongX + cornerY * depth * alongZ)
            writer.put(y)
            writer.put(z + cornerX * width * alongZ - cornerY * depth * alongX)
            writer.put(0f)
            writer.put(0f)
            writer.put(0.25f)
        }

    private inline fun quad(region: TextureRegion, color: Color, corner: (Float, Float) -> Unit) {
        if (!writer.hasRoomFor(4)) return
        val first = writer.vertexCount
        val packed = MeshWriter.packBytes(color.r, color.g, color.b, color.a)
        for (i in 0 until 4) {
            val isRight = i == 1 || i == 2
            val isTop = i >= 2
            corner(if (isRight) 0.5f else -0.5f, if (isTop) 0.5f else -0.5f)
            writer.put(if (isRight) region.u2 else region.u)
            writer.put(if (isTop) region.v else region.v2)
            writer.put(packed)
        }
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first, first + 2, first + 3)
        if (runs.isEmpty() || runs.last().texture !== region.texture) runs.add(Run(region.texture, indexCount))
        runs.last().indexCount += 6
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
        runs.clear()
        indexCount = 0
    }

    /** Uploads what was added since [begin] */
    fun finish() {
        mesh?.dispose()
        mesh = writer.toMesh(
            MeshWriter.position(), MeshWriter.floats(3, "a_offset"), MeshWriter.floats(2, "a_texCoord0"), MeshWriter.bytes("a_color")
        )
        writer = MeshWriter(FLOATS_PER_VERTEX)
    }

    /** @return number of draw calls */
    fun draw(shader: ShaderProgram): Int {
        val mesh = mesh ?: return 0
        for (run in runs) {
            run.texture.bind(0)
            mesh.render(shader, GL20.GL_TRIANGLES, run.firstIndex, run.indexCount)
        }
        return runs.size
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
