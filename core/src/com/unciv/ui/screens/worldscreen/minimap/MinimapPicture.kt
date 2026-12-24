package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.glutils.PixmapTextureData
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.utils.Disposable
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  All tiles, borders and cities of the minimap as one picture with the pixels of the screen.
 *
 *  On a huge map a tile is little more than a point wide. Drawn as thousands of small hexagons these leave seams that hide what they are to show,
 *  while here every pixel belongs to a tile. The picture is painted anew only when something in it has changed.
 *
 *  @param centersX,centersY Middle of each tile, in units of the stage from the lower left of the minimap
 *  @param tileSize Corner to corner
 */
internal class MinimapPicture(width: Float, height: Float, private val centersX: FloatArray, private val centersY: FloatArray, private val tileSize: Float, private val pixelsPerUnit: Float) : Actor(), Disposable {
    private val columns = MathUtils.ceil(width * pixelsPerUnit).coerceIn(1, MAX_PIXELS)
    private val rows = MathUtils.ceil(height * pixelsPerUnit).coerceIn(1, MAX_PIXELS)
    /** Which tile each pixel shows, or -1. The first row is the lowest. */
    private val tiles = IntArray(columns * rows) { -1 }

    // By tile, 0 for what cannot be seen
    private val land = IntArray(centersX.size)
    private val edge = IntArray(centersX.size)
    /** Of its owner, 0 for nobody */
    private val owner = IntArray(centersX.size)
    private class City(val outer: Color, val inner: Color, val isCapital: Boolean)
    private val cities = HashMap<Int, City>()

    private val pixmap = Pixmap(columns, rows, Pixmap.Format.RGBA8888).apply { blending = Pixmap.Blending.None }
    private var texture: Texture? = null
    private var isStale = true

    init {
        setSize(width, height)
        val radius = tileSize / 2 * pixelsPerUnit
        val reach = max(radius, 1f)
        val distances = FloatArray(tiles.size) { Float.MAX_VALUE }
        for (tile in centersX.indices) {
            val x = centersX[tile] * pixelsPerUnit - 0.5f
            val y = centersY[tile] * pixelsPerUnit - 0.5f
            for (row in max(0, MathUtils.ceil(y - reach))..min(rows - 1, MathUtils.floor(y + reach)))
                for (column in max(0, MathUtils.ceil(x - reach))..min(columns - 1, MathUtils.floor(x + reach))) {
                    val distance = (column - x) * (column - x) + (row - y) * (row - y)
                    // Whatever is nearest: that makes hexagons without gaps. At the edge of the map they end in an arc, which is too small to be seen.
                    if (distance > reach * reach || distance >= distances[row * columns + column]) continue
                    distances[row * columns + column] = distance
                    tiles[row * columns + column] = tile
                }
        }
    }

    /** @return index of the tile at a place in units of the stage, or -1 */
    fun tileAt(x: Float, y: Float): Int {
        val column = MathUtils.floor(x * pixelsPerUnit)
        val row = MathUtils.floor(y * pixelsPerUnit)
        return if (column !in 0 until columns || row !in 0 until rows) -1 else tiles[row * columns + column]
    }

    /** @param color `null` for unknown land
     *  @param nation Different for each owner, 0 for nobody */
    fun setTile(tile: Int, color: Color?, nation: Int, borderColor: Color?) {
        val newLand = if (color == null) 0 else Color.rgba8888(color.r, color.g, color.b, 1f)
        val newEdge = if (borderColor == null) 0 else Color.rgba8888(borderColor.r, borderColor.g, borderColor.b, 1f)
        if (land[tile] == newLand && edge[tile] == newEdge && owner[tile] == nation) return
        land[tile] = newLand
        edge[tile] = newEdge
        owner[tile] = nation
        isStale = true
    }

    fun setCity(tile: Int, outer: Color?, inner: Color?, isCapital: Boolean) {
        val old = cities[tile]
        if (outer == null || inner == null) {
            if (old == null) return
            cities.remove(tile)
        } else {
            if (old != null && old.isCapital == isCapital && old.outer == outer && old.inner == inner) return
            cities[tile] = City(outer, inner, isCapital)
        }
        isStale = true
    }

    private fun paint() {
        // Thin lines on small tiles, or there would be nothing else left of a small country
        val line = max(1, MathUtils.round(tileSize * pixelsPerUnit * 0.13f))
        fun isForeign(column: Int, row: Int, nation: Int): Boolean {
            if (column !in 0 until columns || row !in 0 until rows) return false
            val tile = tiles[row * columns + column]
            return tile >= 0 && owner[tile] != nation && land[tile] != 0
        }
        val pixels = pixmap.pixels
        for (row in 0 until rows) for (column in 0 until columns) {
            val tile = tiles[row * columns + column]
            var color = if (tile < 0) 0 else land[tile]
            if (color != 0 && edge[tile] != 0) {
                val nation = owner[tile]
                if (isForeign(column - line, row, nation) || isForeign(column + line, row, nation) || isForeign(column, row - line, nation) || isForeign(column, row + line, nation)) color = edge[tile]
            }
            // The first row of a picture is its upper one
            val at = ((rows - 1 - row) * columns + column) * 4
            pixels.put(at, (color ushr 24).toByte())
            pixels.put(at + 1, (color ushr 16).toByte())
            pixels.put(at + 2, (color ushr 8).toByte())
            pixels.put(at + 3, color.toByte())
        }
        for ((tile, city) in cities) if (!city.isCapital) paintCity(tile, city)
        for ((tile, city) in cities) if (city.isCapital) paintCity(tile, city)
    }

    /** A ring in the colour of the land would be lost on it, so there is a dark one around that. Never too small to be seen, or to be told from the capital. */
    private fun paintCity(tile: Int, city: City) {
        val radius = max(tileSize * 0.62f, SMALLEST_CITY) * (if (city.isCapital) 1.4f else 1f) * pixelsPerUnit
        val x = centersX[tile] * pixelsPerUnit
        val y = centersY[tile] * pixelsPerUnit
        val reach = radius + 1.5f
        for (row in max(0, MathUtils.floor(y - reach))..min(rows - 1, MathUtils.ceil(y + reach)))
            for (column in max(0, MathUtils.floor(x - reach))..min(columns - 1, MathUtils.ceil(x + reach))) {
                val distance = sqrt((column + 0.5f - x) * (column + 0.5f - x) + (row + 0.5f - y) * (row + 0.5f - y))
                val cover = (radius + 0.5f - distance).coerceIn(0f, 1f)
                if (cover == 0f) continue
                val core = (radius * 0.62f + 0.5f - distance).coerceIn(0f, 1f)
                mixed.set(city.outer).lerp(city.inner, core).lerp(Color.BLACK, 0.55f * (distance - radius + 1.3f).coerceIn(0f, 1f))
                Color.rgba8888ToColor(below, pixmap.getPixel(column, rows - 1 - row))
                if (below.a == 0f) below.set(mixed).a = 0f
                pixmap.drawPixel(column, rows - 1 - row, Color.rgba8888(below.lerp(mixed.r, mixed.g, mixed.b, 1f, cover)))
            }
    }
    private val mixed = Color()
    private val below = Color()

    override fun draw(batch: Batch, parentAlpha: Float) {
        if (isDisposed) return
        if (isStale) {
            isStale = false
            paint()
            // An upload binds the texture on whatever unit was used last. The stage's batch keeps several bound and
            // does not know, so everything from that unit's atlas would be drawn from the minimap for this frame.
            batch.end()
            val old = texture
            // Kept in memory too, for devices that lose what is on the GPU
            if (old == null) texture = Texture(PixmapTextureData(pixmap, null, false, false, true)).apply { setFilter(Texture.TextureFilter.Linear, Texture.TextureFilter.Linear) }
            else {
                old.bind()
                // Texture.draw refuses, as the texture is one that can be restored. It will be, from this same pixmap.
                pixmap.pixels.position(0)
                Gdx.gl.glTexSubImage2D(old.glTarget, 0, 0, 0, columns, rows, pixmap.glFormat, pixmap.glType, pixmap.pixels)
            }
            batch.begin()
        }
        batch.setColor(color.r, color.g, color.b, color.a * parentAlpha)
        batch.draw(texture, x, y, columns / pixelsPerUnit, rows / pixelsPerUnit)
        batch.color = Color.WHITE
    }

    private var isDisposed = false
    override fun dispose() {
        if (isDisposed) return
        isDisposed = true
        texture?.dispose()
        pixmap.dispose()
    }

    companion object {
        /** In units of the stage, one of which is about 0.6 pt on a phone */
        private const val SMALLEST_CITY = 2.1f
        private const val MAX_PIXELS = 2048
    }
}
