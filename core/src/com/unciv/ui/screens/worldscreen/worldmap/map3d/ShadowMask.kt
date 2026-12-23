package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.Texture.TextureWrap
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.utils.Disposable
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** Things that cast a shadow, as upright round posts: position, radius and height of each */
internal class ShadowCasters {
    var values = FloatArray(256)
        private set
    var size = 0
        private set
    var minX = Float.MAX_VALUE
        private set
    var maxX = -Float.MAX_VALUE
        private set
    var minZ = Float.MAX_VALUE
        private set
    var maxZ = -Float.MAX_VALUE
        private set

    fun add(x: Float, z: Float, radius: Float, height: Float) {
        if (size + 4 > values.size) values = values.copyOf(values.size * 2)
        values[size++] = x
        values[size++] = z
        values[size++] = radius
        values[size++] = height
        val reach = height * LENGTH + radius + ShadowMask.SOFTNESS + ShadowMask.CONTACT
        minX = min(minX, x - reach)
        maxX = max(maxX, x + reach)
        minZ = min(minZ, z - reach)
        maxZ = max(maxZ, z + reach)
    }

    companion object {
        /** Where the light comes from: the side and slightly behind, so that shadows fall where the player can see them. The shaders have the same numbers. */
        const val SUN_X = -0.735f
        const val SUN_Y = 0.640f
        const val SUN_Z = -0.224f
        private val HORIZONTAL = sqrt(SUN_X * SUN_X + SUN_Z * SUN_Z)
        /** Length of the shadow of something one unit high, and the direction it falls */
        val LENGTH = HORIZONTAL / SUN_Y
        val DIRECTION_X = -SUN_X / HORIZONTAL
        val DIRECTION_Z = -SUN_Z / HORIZONTAL
    }
}

/**
 *  The shadows of all scenery, as one byte per place on the ground (255 is darkest).
 *
 *  Scenery stands still and so does the sun, so this only changes when a chunk is rebuilt. Drawing with it costs one texture read per pixel of
 *  ground and no second pass over the scene, unlike a real shadow map.
 */
internal class ShadowMask(private val grid: HexGrid3D) : Disposable {
    /** With a [ShadowMap], this holds only the darkness around the foot of things. Everything must be entered again after a change. */
    var isContactOnly = false

    private val worldWidth = if (grid.wrapWidth > 0f) grid.wrapWidth else grid.maxX - grid.minX
    private val worldHeight = grid.maxZ - grid.minZ
    private val width = sizeFor(worldWidth)
    private val height = sizeFor(worldHeight)
    private val pixmap = Pixmap(width, height, Pixmap.Format.Alpha)
    private val pixels = pixmap.pixels
    private val chunks = HashMap<Int, ShadowCasters>()
    /** How far it is from each place to the near side of the furthest thing whose shadow falls there. Whatever is nearer than that is in it, too. */
    private val reaches = ByteArray(width * height)

    val originX = grid.minX
    val originZ = grid.minZ
    val scaleX = 1 / worldWidth
    val scaleZ = 1 / worldHeight

    val texture = Texture(pixmap).apply {
        setFilter(TextureFilter.Linear, TextureFilter.Linear)
        setWrap(if (grid.wrapWidth > 0f) TextureWrap.Repeat else TextureWrap.ClampToEdge, TextureWrap.ClampToEdge)
    }

    /** Replaces the shadows of one chunk, a few at a time. It is done when nothing is left to iterate over. */
    fun set(chunk: Int, casters: ShadowCasters): Iterator<Unit> = iterator {
        val old = chunks.put(chunk, casters)
        // The old ones have to go from wherever they were
        val both = listOfNotNull(old, casters).filter { it.size > 0 }
        if (both.isNotEmpty()) redraw(both.minOf { it.minX }, both.maxOf { it.maxX }, both.minOf { it.minZ }, both.maxOf { it.maxZ })
    }

    private suspend fun SequenceScope<Unit>.redraw(minX: Float, maxX: Float, minZ: Float, maxZ: Float) {
        val left = column(minX)
        val right = min(column(maxX) + 1, left + width - 1)
        val top = max(0, row(minZ))
        val bottom = min(height - 1, row(maxZ) + 1)
        if (bottom < top) return
        for (y in top..bottom) for (x in left..right) {
            val at = y * width + x.mod(width)
            pixels.put(at, 0)
            reaches[at] = 0
        }
        yield(Unit)
        // Shadows from next door reach in here too
        for (casters in chunks.values) {
            if (casters.maxZ < minZ || casters.minZ > maxZ) continue
            for (i in 0 until casters.size step 4) {
                draw(casters.values[i], casters.values[i + 1], casters.values[i + 2], casters.values[i + 3], left, right, top, bottom)
                if (i % 400 == 396) yield(Unit)
            }
        }

        yield(Unit)
        // Whole rows, so that they are one piece of memory
        texture.bind()
        pixels.position(top * width)
        Gdx.gl.glPixelStorei(GL20.GL_UNPACK_ALIGNMENT, 1)
        Gdx.gl.glTexSubImage2D(GL20.GL_TEXTURE_2D, 0, 0, top, width, bottom - top + 1, pixmap.glFormat, pixmap.glType, pixels)
        pixels.position(0)
    }

    private fun column(x: Float) = floor((x - originX) * scaleX * width).toInt()
    private fun row(z: Float) = floor((z - originZ) * scaleZ * height).toInt()

    /** The shadow of a post is the area around a line: a disc at its foot, smeared away from the sun */
    private fun draw(casterX: Float, z: Float, radius: Float, tall: Float, left: Int, right: Int, top: Int, bottom: Int) {
        // In the copy of the world the area is in
        val x = grid.wrapNear(casterX, originX + (left + right + 1) / 2f / width * worldWidth)
        val length = tall * ShadowCasters.LENGTH
        val endX = x + ShadowCasters.DIRECTION_X * length
        val endZ = z + ShadowCasters.DIRECTION_Z * length
        val outer = radius * 1.12f + SOFTNESS
        val inner = radius * 0.75f
        // The foot alone
        val farX = if (isContactOnly) x else endX
        val farZ = if (isContactOnly) z else endZ
        val fromColumn = max(left, column(min(x - CONTACT, farX) - outer))
        val toColumn = min(right, column(max(x + CONTACT, farX) + outer) + 1)
        val fromRow = max(top, row(min(z - CONTACT, farZ) - outer))
        val toRow = min(bottom, row(max(z + CONTACT, farZ) + outer) + 1)
        if (fromColumn > toColumn || fromRow > toRow) return
        for (rowIndex in fromRow..toRow) {
            val pz = originZ + (rowIndex + 0.5f) / height * worldHeight
            for (columnIndex in fromColumn..toColumn) {
                val px = originX + (columnIndex + 0.5f) / width * worldWidth
                val along = ((px - x) * ShadowCasters.DIRECTION_X + (pz - z) * ShadowCasters.DIRECTION_Z).coerceIn(0f, length)
                val dx = px - x - ShadowCasters.DIRECTION_X * along
                val dz = pz - z - ShadowCasters.DIRECTION_Z * along
                val distance = sqrt(dx * dx + dz * dz)
                val footDistance = sqrt((px - x) * (px - x) + (pz - z) * (pz - z))
                // Little light from the sky gets to the foot of things, on every side
                val contact = smoothStep(outer + CONTACT, inner, footDistance)
                val value = if (isContactOnly) contact
                    // Lighter towards the tip, where it would blur
                    else max(smoothStep(outer, inner, distance) * (1 - 0.40f * along / (length + 0.01f)), contact * 0.55f)
                if (value <= 0f) continue
                val at = rowIndex * width + columnIndex.mod(width)
                val byte = (value * 255).toInt()
                if (distance < outer) {
                    val reach = ((along - radius) * REACH_STEPS).toInt().coerceIn(0, 255)
                    if (reach > reaches[at].toInt() and 0xFF) reaches[at] = reach.toByte()
                }
                if (byte > pixels.get(at).toInt() and 0xFF) pixels.put(at, byte.toByte())
            }
        }
    }

    /** How little of the sky a place near the ground sees because of what stands around it, 0 to 1. For [isContactOnly]. */
    fun crowdingAt(worldX: Float, above: Float, worldZ: Float): Float {
        val y = row(worldZ)
        val x = if (grid.wrapWidth > 0f) column(worldX).mod(width) else column(worldX)
        if (y < 0 || y >= height || x < 0 || x >= width) return 0f
        return smoothStep(0.26f, 0f, above) * (pixels.get(y * width + x).toInt() and 0xFF) / 255f
    }

    /** How much a place some way above the ground lies in the shadow of something else, 0 to 1 */
    fun shadeAt(worldX: Float, above: Float, worldZ: Float): Float {
        // Where the ray of the sun through it meets the ground
        val length = max(0f, above) * ShadowCasters.LENGTH
        val y = row(worldZ + ShadowCasters.DIRECTION_Z * length)
        var x = column(worldX + ShadowCasters.DIRECTION_X * length)
        if (y < 0 || y >= height) return 0f
        if (grid.wrapWidth > 0f) x = x.mod(width) else if (x < 0 || x >= width) return 0f
        val at = y * width + x
        val reach = (reaches[at].toInt() and 0xFF) / REACH_STEPS
        return smoothStep(0.02f, 0.10f, reach - length) * (pixels.get(at).toInt() and 0xFF) / 255f
    }

    override fun dispose() {
        texture.dispose()
        pixmap.dispose()
    }

    companion object {
        const val SOFTNESS = 0.06f
        /** How much wider than a thing the dark ground around its foot is */
        const val CONTACT = 0.10f
        private const val REACH_STEPS = 100f
        private const val TEXELS_PER_UNIT = 14
        private fun sizeFor(length: Float) = MathUtils.nextPowerOfTwo((length * TEXELS_PER_UNIT / 1.4f).toInt()).coerceIn(64, 2048)
    }
}
