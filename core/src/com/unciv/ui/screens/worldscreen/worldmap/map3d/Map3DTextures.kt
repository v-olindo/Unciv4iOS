package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.Texture.TextureWrap
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.utils.Disposable
import com.badlogic.gdx.utils.IntArray as IntList
import com.unciv.logic.map.MapShape
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.round
import kotlin.math.sin
import kotlin.math.sqrt

// Sizes are powers of two throughout: GLES 2 cannot repeat or mipmap anything else

/** A texture whose pixels are kept in memory and uploaded again when they change */
internal abstract class LiveTexture(protected val width: Int, protected val height: Int, filter: TextureFilter, wrapU: TextureWrap) : Disposable {
    private val pixmap = Pixmap(width, height, Pixmap.Format.RGBA8888)
    protected val pixels: java.nio.ByteBuffer = pixmap.pixels
    val texture = Texture(pixmap).apply {
        setFilter(filter, filter)
        setWrap(wrapU, TextureWrap.ClampToEdge)
    }

    /** Only these rows, which are one piece of memory */
    protected fun uploadRows(first: Int, last: Int) {
        texture.bind()
        pixels.position(first * width * 4)
        Gdx.gl.glPixelStorei(GL20.GL_UNPACK_ALIGNMENT, 1)
        Gdx.gl.glTexSubImage2D(GL20.GL_TEXTURE_2D, 0, 0, first, width, last - first + 1, GL20.GL_RGBA, GL20.GL_UNSIGNED_BYTE, pixels)
        pixels.position(0)
    }

    protected fun upload() {
        pixels.position(0)
        texture.draw(pixmap, 0, 0)
    }

    override fun dispose() {
        texture.dispose()
        pixmap.dispose()
    }
}

/** What the player knows about each place, blurred across tile borders. Red: explored, green: in view now. */
internal class FogTexture private constructor(private val grid: HexGrid3D, width: Int, height: Int) :
    LiveTexture(width, height, TextureFilter.Linear, if (grid.wrapWidth > 0f) TextureWrap.Repeat else TextureWrap.ClampToEdge) {

    val originX: Float
    val originZ: Float
    val scaleX: Float
    val scaleZ: Float

    // Each texel mixes the tiles around it: up to four of them, as index and weight
    private val sources = IntArray(width * height * SOURCES)
    private val weights = ByteArray(width * height * SOURCES)
    private val explored = BooleanArray(grid.size)
    private val visible = BooleanArray(grid.size)
    private var isEmpty = true

    constructor(grid: HexGrid3D) : this(grid, sizeFor(grid.maxX - grid.minX), sizeFor(grid.maxZ - grid.minZ))

    init {
        val worldWidth: Float
        if (grid.wrapWidth > 0f) {
            worldWidth = grid.wrapWidth
            originX = grid.minX
        } else {
            worldWidth = grid.maxX - grid.minX + 2 * MARGIN
            originX = grid.minX - MARGIN
        }
        val worldHeight = grid.maxZ - grid.minZ + 2 * MARGIN
        originZ = grid.minZ - MARGIN
        scaleX = 1 / worldWidth
        scaleZ = 1 / worldHeight

        // A lot of them, and each only looks at the grid
        val bands = (0 until BANDS).map { band -> Thread { findSources(height * band / BANDS until height * (band + 1) / BANDS, worldWidth, worldHeight) } }
        bands.forEach { it.start() }
        bands.forEach { it.join() }
    }

    private fun findSources(rows: IntRange, worldWidth: Float, worldHeight: Float) {
        val candidate = FloatArray(7)
        for (row in rows) for (column in 0 until width) {
            val x = originX + (column + 0.5f) / width * worldWidth
            val z = originZ + (row + 0.5f) / height * worldHeight
            val texel = (row * width + column) * SOURCES
            val tile = grid.tileAt(x, z)
            if (tile < 0) {
                for (i in 0 until SOURCES) sources[texel + i] = -1
                fadeOut(x, z, texel)
                continue
            }
            val localX = grid.wrapNear(x, grid.x[tile]) - grid.x[tile]
            val localZ = z - grid.z[tile]
            var sum = 0f
            for (k in 0..6) {
                val dx = localX - (if (k == 6) 0f else HexGrid3D.NEIGHBOR_X[k])
                val dz = localZ - (if (k == 6) 0f else HexGrid3D.NEIGHBOR_Z[k])
                val falloff = max(0f, 1 - (dx * dx + dz * dz) / (TerrainField.REACH * TerrainField.REACH))
                candidate[k] = falloff * falloff
                sum += candidate[k]
            }
            for (i in 0 until SOURCES) {
                var best = 0
                for (k in 1..6) if (candidate[k] > candidate[best]) best = k
                // Beyond the map's edge it goes on like here
                sources[texel + i] = if (best == 6) tile else grid.neighbors[tile * 6 + best].let { if (it < 0) tile else it }
                weights[texel + i] = (candidate[best] / sum * 255).toInt().toByte()
                candidate[best] = 0f
            }
        }
    }

    /** Beyond the map what is known runs out along a line that is straight where the map's edge is, whatever the shape of its tiles */
    private fun fadeOut(x: Float, z: Float, texel: Int) {
        val nearest = grid.nearestTile(x, z)
        if (nearest < 0) return
        val dx = grid.wrapNear(x, grid.x[nearest]) - grid.x[nearest]
        val dz = z - grid.z[nearest]
        // Other shapes have slanting edges, which this follows more loosely
        val beyondCorner = if (grid.tileMap.mapParameters.shape == MapShape.rectangular) 0f else sqrt(dx * dx + dz * dz) - 1f
        val beyondZ = max(grid.minZ - z, z - grid.maxZ)
        val beyondX = if (grid.wrapWidth > 0f) 0f else max(grid.minX - x, x - grid.maxX)
        // Drawn by hand, not with a ruler. Repeats where the world does.
        val period = if (grid.wrapWidth > 0f) max(1, round(grid.wrapWidth * 0.6f).toInt()) else 0
        val along = if (period > 0) x * period / grid.wrapWidth else x * 0.6f
        val wobble = 0.45f * (Noise3D.fractal(along, z * 0.6f, 43, 2, period) - 0.4f)
        val weight = smoothStep(FADE, 0f, max(beyondCorner, max(beyondX, beyondZ)) + wobble)
        sources[texel] = nearest
        weights[texel] = (weight * 255).toInt().toByte()
    }

    /** @param held Tiles that stay in sight if they were, as the player has not been shown yet how they lost sight of them
     *  @param isRevealHeld Nothing new comes into sight for now
     *  @return whether anything changed */
    fun update(isExplored: (Int) -> Boolean, isVisible: (Int) -> Boolean, held: Set<Int> = emptySet(), isRevealHeld: Boolean = false): Boolean {
        changedTiles.clear()
        for (i in 0 until grid.size) {
            val nowExplored = isExplored(i) && (explored[i] || !isRevealHeld)
            val nowVisible = nowExplored && (isVisible(i) && (visible[i] || !isRevealHeld) || visible[i] && i in held)
            if (nowExplored == explored[i] && nowVisible == visible[i]) continue
            explored[i] = nowExplored
            visible[i] = nowVisible
            changedTiles.add(i)
        }
        if (changedTiles.size == 0 && !isEmpty) return false
        // Around each tile, or everything if that is less work
        if (isEmpty || changedTiles.size > grid.size / 8) {
            mixTexels(0, width - 1, 0, height - 1)
            upload()
        } else {
            var top = height
            var bottom = -1
            for (i in 0 until changedTiles.size) {
                val tile = changedTiles[i]
                val firstRow = floor((grid.z[tile] - INFLUENCE - originZ) * scaleZ * height).toInt().coerceIn(0, height - 1)
                val lastRow = ceil((grid.z[tile] + INFLUENCE - originZ) * scaleZ * height).toInt().coerceIn(0, height - 1)
                val firstColumn = floor((grid.x[tile] - INFLUENCE - originX) * scaleX * width).toInt()
                val lastColumn = ceil((grid.x[tile] + INFLUENCE - originX) * scaleX * width).toInt()
                mixTexels(firstColumn, min(lastColumn, firstColumn + width - 1), firstRow, lastRow)
                top = min(top, firstRow)
                bottom = max(bottom, lastRow)
            }
            uploadRows(top, bottom)
        }
        isEmpty = false
        return true
    }
    private val changedTiles = IntList()

    /** @param firstColumn May be left of the texture or, like [lastColumn], right of it, if the world wraps around */
    private fun mixTexels(firstColumn: Int, lastColumn: Int, firstRow: Int, lastRow: Int) {
        for (row in firstRow..lastRow) for (at in firstColumn..lastColumn) {
            if (grid.wrapWidth == 0f && (at < 0 || at >= width)) continue
            val texel = row * width + at.mod(width)
            var red = 0
            var green = 0
            for (i in texel * SOURCES until (texel + 1) * SOURCES) {
                val tile = sources[i]
                if (tile < 0) continue
                val weight = weights[i].toInt() and 0xFF
                if (explored[tile]) red += weight
                if (visible[tile]) green += weight
            }
            pixels.put(texel * 4, red.toByte())
            pixels.put(texel * 4 + 1, green.toByte())
            pixels.put(texel * 4 + 3, -1)
        }
    }

    val columns get() = width
    val rows get() = height

    /** Mixes something else of each tile in the same way. @param step Only every so many texels, each way
     *  @param colors Of the tiles, as RGBA */
    fun mix(colors: IntArray, step: Int, out: java.nio.ByteBuffer) {
        var at = 0
        for (row in 0 until height / step) for (column in 0 until width / step) {
            val texel = (row * step * width + column * step) * SOURCES
            var total = 0
            var r = 0
            var g = 0
            var b = 0
            var a = 0
            for (i in texel until texel + SOURCES) {
                val tile = sources[i]
                if (tile < 0) continue
                val weight = weights[i].toInt() and 0xFF
                val color = colors[tile]
                total += weight
                r += weight * (color ushr 24)
                g += weight * (color ushr 16 and 0xFF)
                b += weight * (color ushr 8 and 0xFF)
                a += weight * (color and 0xFF)
            }
            if (total == 0) total = 1
            out.put(at++, (r / total).toByte())
            out.put(at++, (g / total).toByte())
            out.put(at++, (b / total).toByte())
            out.put(at++, (a / total).toByte())
        }
    }

    fun isExplored(tile: Int) = explored[tile]
    fun isInView(tile: Int) = visible[tile]

    companion object {
        private const val SOURCES = 4
        /** Threads that find out, once, which tiles matter where */
        private const val BANDS = 4
        private const val MARGIN = HexGrid3D.APRON
        /** No tile has a say farther away than this from its middle, also beyond the edge of the map */
        private const val INFLUENCE = 3.2f
        /** Over this distance */
        private const val FADE = 0.95f
        private const val TEXELS_PER_UNIT = 4
        private fun sizeFor(length: Float) = MathUtils.nextPowerOfTwo((length * TEXELS_PER_UNIT / 1.4f).toInt()).coerceIn(64, 1024)
    }
}

/** Highlights of tiles, as RGBA */
object TileMarks {
    /** Its alpha marks the one tile that the player has chosen. See PAINT in [Map3DShaders]. */
    const val CHOSEN = 0xFF

    /** Whether there is no line between a tile and a neighbour of it. The chosen tile has all of its sides, whatever is around it: the tiles a unit can reach are white too. */
    fun isSameArea(highlight: Int, neighbor: Int) =
        highlight and 0xFF != CHOSEN && highlight ushr 8 == neighbor ushr 8 && neighbor and 0xFF != 0
}

/**
 *  What to paint on each tile. The texture has four parts of one texel per tile, from top to bottom. The row after the last is always empty.
 *  0. Highlight colour, outlined
 *  1. Red: which of the tile's edges are the outer edges of an area with the same highlight (bit k for edge k), so that an area gets one
 *     outline instead of one per tile. Green: 128 if the hex grid is shown here, plus 0 to 127 for how far woods have made way for a unit. Blue: outer edges of the movement range, like red.
 *     Alpha: whether there is anything at all to paint on this tile, so that the shader can skip the rest.
 *  2. Tint from the active lens
 *  3. Color of the lens outline; a: which edges have it (6 bits), and whether the tile is hatched
 */
internal class TilePaintTexture(private val grid: HexGrid3D) : LiveTexture(
    MathUtils.nextPowerOfTwo(grid.columns), MathUtils.nextPowerOfTwo(grid.rows + 1) * PARTS, TextureFilter.Nearest, TextureWrap.ClampToEdge
) {
    private val highlights = IntArray(grid.size)
    private val tints = IntArray(grid.size)
    private val owners = IntArray(grid.size)
    private val outlines = IntArray(grid.size)
    private val hatched = BooleanArray(grid.size)
    private val inGrid = BooleanArray(grid.size)
    private val inRange = BooleanArray(grid.size)
    private val partings = IntArray(grid.size)
    val sizeX get() = width.toFloat()
    val sizeY get() = height.toFloat()
    private var changed = true
    /** Leaves out all marks for a while, to show nothing but the land */
    var isBlank = false
        set(value) {
            if (field != value) changed = true
            field = value
        }

    /** Paints the land in the colours of its owners, unless there is a lens */
    var isPolitical = false
        set(value) {
            if (field != value) changed = true
            field = value
        }

    /** @param level How far woods on the tile have made way for a unit, 0 to 1 */
    fun setParting(tile: Int, level: Float) {
        val value = (level * 127).toInt()
        if (partings[tile] == value) return
        partings[tile] = value
        changed = true
    }

    fun setHighlight(tile: Int, color: Color?) = set(highlights, tile, color)
    fun setTint(tile: Int, color: Color?) = set(tints, tile, color)
    /** For [isPolitical] */
    fun setOwner(tile: Int, color: Color?) = set(owners, tile, color)
    /** A line just inside the border of each area sharing [color], and diagonal lines of that color if [isHatched] */
    fun setOutline(tile: Int, color: Color?, isHatched: Boolean) {
        set(outlines, tile, color)
        set(hatched, tile, isHatched && color != null)
    }
    fun setInGrid(tile: Int, value: Boolean) = set(inGrid, tile, value)
    fun setInRange(tile: Int, value: Boolean) = set(inRange, tile, value)

    private fun set(array: IntArray, tile: Int, color: Color?) {
        val rgba = if (color == null) 0 else Color.rgba8888(color)
        if (array[tile] == rgba) return
        array[tile] = rgba
        changed = true
    }

    private fun set(array: BooleanArray, tile: Int, value: Boolean) {
        if (array[tile] == value) return
        array[tile] = value
        changed = true
    }

    private inline fun outerEdges(tile: Int, isSameArea: (Int) -> Boolean): Int {
        var edges = 0
        for (k in 0 until 6) {
            val neighbor = grid.neighbors[tile * 6 + k]
            if (neighbor < 0 || !isSameArea(neighbor)) edges = edges or (1 shl k)
        }
        return edges
    }

    fun uploadIfChanged() {
        if (!changed) return
        changed = false
        for (tile in 0 until grid.size) {
            val highlight = highlights[tile]
            put(0, tile, highlight)
            val outline = if (highlight == 0) 0
                else outerEdges(tile) { TileMarks.isSameArea(highlight, highlights[it]) }
            val range = if (inRange[tile]) outerEdges(tile) { inRange[it] } else 0
            val lensOutline = outlines[tile]
            val lensEdges = if (lensOutline == 0) 0 else outerEdges(tile) { outlines[it] == lensOutline }
            val tint = if (isPolitical && tints[tile] == 0) owners[tile] else tints[tile]
            val isPainted = highlight != 0 || tint != 0 || lensOutline != 0 || inGrid[tile] || inRange[tile]
            put(1, tile, (outline shl 24) or (((if (inGrid[tile]) 128 else 0) + partings[tile]) shl 16) or (range shl 8) or (if (isPainted) 0xFF else 0))
            put(2, tile, tint)
            put(3, tile, (lensOutline and 0xFF.inv()) or lensEdges or (if (hatched[tile]) HATCHED else 0))
            if (isBlank) {
                for (part in 0 until PARTS) put(part, tile, 0)
                put(1, tile, partings[tile] shl 16)
            }
        }
        upload()
    }

    private fun put(part: Int, tile: Int, rgba: Int) {
        val offset = ((part * (height / PARTS) + grid.row[tile]) * width + grid.column[tile]) * 4
        pixels.put(offset, (rgba ushr 24).toByte())
        pixels.put(offset + 1, (rgba ushr 16).toByte())
        pixels.put(offset + 2, (rgba ushr 8).toByte())
        pixels.put(offset + 3, rgba.toByte())
    }

    companion object {
        private const val PARTS = 4
        /** In the same byte as the six edges of the lens outline */
        private const val HATCHED = 1 shl 6
    }
}

internal object GeneratedTextures {
    private const val DETAIL_SIZE = 256

    /** Tiling patterns for the ground. Red: grass, green: sand ripples, blue: rock cracks, alpha: soft clouds. */
    fun createDetail(): Texture {
        val pixmap = Pixmap(DETAIL_SIZE, DETAIL_SIZE, Pixmap.Format.RGBA8888)
        pixmap.blending = Pixmap.Blending.None
        for (row in 0 until DETAIL_SIZE) for (column in 0 until DETAIL_SIZE) {
            val x = column / DETAIL_SIZE.toFloat()
            val y = row / DETAIL_SIZE.toFloat()
            val grass = 0.55f * Noise3D.fractal(x * 24, y * 24, 41, 3, 24, 24) + 0.45f * Noise3D.fractal(x * 6, y * 6, 44, 2, 6, 6)
            val bend = Noise3D.fractal(x * 4, y * 4, 51, 3, 4, 4)
            val sand = 0.5f + 0.35f * sin(2 * PI.toFloat() * (y * 14 + x * 3 + bend * 3f)) * bend + 0.15f * (Noise3D.value(x * 64, y * 64, 54, 64, 64) - 0.5f)
            val cracks = 1 - abs(2 * Noise3D.fractal(x * 9, y * 9, 61, 4, 9, 9) - 1)
            val rock = 1 - cracks * cracks * cracks
            val clouds = Noise3D.fractal(x * 5, y * 5, 71, 4, 5, 5)
            pixmap.drawPixel(column, row, Color.rgba8888(stretch(grass), sand.coerceIn(0f, 1f), rock, stretch(clouds)))
        }
        val texture = Texture(pixmap, true)
        texture.setFilter(TextureFilter.MipMapLinearLinear, TextureFilter.Linear)
        texture.setWrap(TextureWrap.Repeat, TextureWrap.Repeat)
        pixmap.dispose()
        return texture
    }

    /** Averaged noise bunches up around the middle; spread it out again */
    private fun stretch(value: Float) = ((value - 0.5f) * 1.7f + 0.5f).coerceIn(0f, 1f)

    /** What sprites on the map are made of, in one texture, as changing from one to the next costs a draw call */
    class Effects(val texture: Texture) : Disposable {
        private fun region(x: Int, y: Int, size: Int) = TextureRegion(texture, x, y, size, size)
        val ring = region(0, 0, RING)
        val puff = region(RING + GAP, 0, PUFF)
        val dot = region(RING + GAP, PUFF + GAP, DOT)
        val tread = region(RING + GAP + DOT + GAP, PUFF + GAP, DOT)
        /** Pointing right */
        val shell = TextureRegion(texture, RING + GAP, PUFF + DOT + 2 * GAP, DOT, SHELL_HEIGHT)
        /** Tongues of fire in their own colours, to be shown in turns */
        val flames = arrayOf(TextureRegion(texture, FLAMES_AT, 0, FLAME_WIDTH, FLAME_HEIGHT), TextureRegion(texture, FLAMES_AT, FLAME_HEIGHT + GAP, FLAME_WIDTH, FLAME_HEIGHT))
        /** Of ships, see [SeaFoam]. The line where the sea laps at a hull whose bow is to the right; the wave her bow throws to both sides; a patch of churned water */
        val hullLine = TextureRegion(texture, 0, HULL_LINE_AT, BOW_WIDTH, HULL_LINE_HEIGHT)
        val bowWave = TextureRegion(texture, 0, SEA_AT, BOW_WIDTH, BOW_HEIGHT)
        val froth = region(RING + GAP, SEA_AT, FROTH)
        override fun dispose() = texture.dispose()

        companion object {
            /** Below is what belongs to the sea */
            const val SEA_AT = 272
            const val BOW_WIDTH = 256
            const val BOW_HEIGHT = 128
            const val FROTH = 128
            const val HULL_LINE_AT = 416
            const val HULL_LINE_HEIGHT = 64
            const val RING = 256
            const val PUFF = 128
            const val DOT = 64
            const val SHELL_HEIGHT = 32
            const val FLAMES_AT = 432
            const val FLAME_WIDTH = 80
            const val FLAME_HEIGHT = 112
            /** Keeps neighbours apart in smaller copies of the texture too */
            const val GAP = 16
        }
    }

    fun createEffects(): Effects {
        val pixmap = Pixmap(512, 512, Pixmap.Format.RGBA8888)
        pixmap.blending = Pixmap.Blending.None
        val right = Effects.RING + Effects.GAP
        val below = Effects.PUFF + Effects.GAP
        drawRing(pixmap)
        drawPuff(pixmap, right, 0)
        stencil(pixmap, right, below, Effects.DOT) { x, y -> smoothStep(1f, 0.15f, sqrt(x * x + y * y)) }
        drawTread(pixmap, right + Effects.DOT + Effects.GAP, below)
        drawShell(pixmap, right, below + Effects.DOT + Effects.GAP)
        for (i in 0..1) drawFlame(pixmap, Effects.FLAMES_AT, i * (Effects.FLAME_HEIGHT + Effects.GAP), i)
        drawSea(pixmap, 0, Effects.SEA_AT, Effects.BOW_WIDTH, Effects.BOW_HEIGHT, ::bowWaveAt)
        drawSea(pixmap, 0, Effects.HULL_LINE_AT, Effects.BOW_WIDTH, Effects.HULL_LINE_HEIGHT, ::hullLineAt)
        drawSea(pixmap, Effects.RING + Effects.GAP, Effects.SEA_AT, Effects.FROTH, Effects.FROTH, ::frothAt)
        val texture = Texture(pixmap, true)
        texture.setFilter(TextureFilter.MipMapLinearLinear, TextureFilter.Linear)
        pixmap.dispose()
        return Effects(texture)
    }

    /** Drawn with a formula, as white of varying strength: [alphaAt] gets places from -1 to 1 */
    private inline fun stencil(pixmap: Pixmap, left: Int, top: Int, size: Int, alphaAt: (x: Float, y: Float) -> Float) {
        for (row in 0 until size) for (column in 0 until size)
            pixmap.drawPixel(left + column, top + row, Color.rgba8888(1f, 1f, 1f, alphaAt((column + 0.5f) / size * 2 - 1, (row + 0.5f) / size * 2 - 1).coerceIn(0f, 1f)))
    }

    /** A long dark body with a pointed nose, bright along its upper side, and a copper band */
    private fun drawShell(pixmap: Pixmap, left: Int, top: Int) {
        val width = Effects.DOT
        val height = Effects.SHELL_HEIGHT
        for (row in 0 until height) for (column in 0 until width) {
            val along = (column + 0.5f) / width // 0 at its base
            val across = (row + 0.5f) / height * 2 - 1 // -1 at the upper side
            val half = 0.62f * (if (along < 0.52f) 1f else sqrt(max(0f, 1f - ((along - 0.52f) / 0.42f).pow(2)))) * smoothStep(0.03f, 0.06f, along)
            val alpha = smoothStep(half, half - 0.16f, abs(across))
            val light = 0.16f + 0.55f * smoothStep(0.35f, 0f, abs(across / 0.62f + 0.42f))
            if (along in 0.14f..0.22f) pixmap.setColor(light + 0.42f, light + 0.20f, light, alpha) else pixmap.setColor(light, light, light * 1.05f, alpha)
            pixmap.drawPixel(left + column, top + row)
        }
    }

    /** A fire of several tongues: nearly white inside, yellow around that, red at the tips and edges */
    private fun drawFlame(pixmap: Pixmap, left: Int, top: Int, variant: Int) {
        val width = Effects.FLAME_WIDTH
        val height = Effects.FLAME_HEIGHT
        // Where it stands, how far its tip leans over, its width and height
        val tongues = if (variant == 0) arrayOf(
            floatArrayOf(-0.06f, 0.16f, 0.46f, 0.96f), floatArrayOf(-0.46f, -0.22f, 0.32f, 0.62f), floatArrayOf(0.44f, 0.18f, 0.34f, 0.72f), floatArrayOf(0.20f, -0.10f, 0.30f, 0.50f)
        ) else arrayOf(
            floatArrayOf(0.12f, -0.22f, 0.44f, 0.88f), floatArrayOf(-0.38f, 0.10f, 0.36f, 0.78f), floatArrayOf(0.52f, 0.12f, 0.28f, 0.54f), floatArrayOf(-0.10f, 0.12f, 0.30f, 0.46f)
        )
        for (row in 0 until height) for (column in 0 until width) {
            val x = (column + 0.5f) / width * 2 - 1
            val up = 1 - (row + 0.5f) / height
            var edge = 0f
            var heat = 0f
            for ((i, tongue) in tongues.withIndex()) {
                val (at, lean, wide, tall) = tongue
                val share = up / tall
                if (share >= 1f) continue
                val middle = at + lean * share * share + 0.07f * sin(share * 6f + i * 1.9f + variant)
                // A drop with a long point
                val half = wide * 1.35f * sqrt(share + 0.10f) * (1 - share).pow(0.85f)
                val inside = 1 - abs(x - middle) / half
                if (inside <= 0f) continue
                edge = max(edge, smoothStep(0f, 0.34f, inside) * (1f - 0.35f * share))
                heat = max(heat, inside * (1.15f - 0.80f * share))
            }
            val yellow = smoothStep(0.12f, 0.62f, heat)
            val white = smoothStep(0.62f, 1.05f, heat)
            pixmap.setColor(0.92f + 0.08f * yellow, 0.20f + 0.42f * yellow + 0.30f * white, 0.02f + 0.08f * yellow + 0.58f * white, edge * smoothStep(0.02f + 0.16f * x * x, 0.16f + 0.20f * x * x, up))
            pixmap.drawPixel(left + column, top + row)
        }
    }

    /** Ring around the chosen unit: a fine line with a soft glow inside, open in four places */
    private fun drawRing(pixmap: Pixmap) = stencil(pixmap, 0, 0, Effects.RING) { x, y ->
        val far = sqrt(x * x + y * y)
        val line = smoothStep(0.045f, 0.018f, abs(far - 0.88f))
        val glow = smoothStep(0.45f, 0.88f, far) * (if (far < 0.88f) 0.42f else 0f)
        val along = abs(atan2(y, x).mod(PI.toFloat() / 2) - PI.toFloat() / 4) // 0 in the middle of each quarter
        val open = smoothStep(PI.toFloat() / 4 - 0.05f, PI.toFloat() / 4 - 0.12f, along)
        max(line * open, glow * 0.75f)
    }

    /** White water from a formula: how much of it there is at a place, from -1 to 1 either way */
    private inline fun drawSea(pixmap: Pixmap, left: Int, top: Int, width: Int, height: Int, alphaAt: (x: Float, y: Float) -> Float) {
        for (row in 0 until height) for (column in 0 until width) {
            val alpha = alphaAt((column + 0.5f) / width * 2 - 1, (row + 0.5f) / height * 2 - 1).coerceIn(0f, 1f)
            pixmap.drawPixel(left + column, top + row, Color.rgba8888(1f, 1f, 1f, alpha))
        }
    }

    /** Foam comes apart into threads around holes. 0 where there is none, 1 where it is thick. */
    private fun laceAt(x: Float, y: Float, seed: Int): Float {
        val bentX = x + 0.55f * (Noise3D.fractal(x * 1.3f + 9f, y * 1.3f, seed + 5, 2) - 0.5f)
        val bentY = y + 0.55f * (Noise3D.fractal(x * 1.3f, y * 1.3f + 7f, seed + 6, 2) - 0.5f)
        val thread = 1f - abs(Noise3D.fractal(bentX * 2.1f + 30f, bentY * 2.1f + 30f, seed, 3) * 2f - 1f)
        val lump = smoothStep(0.50f, 0.74f, Noise3D.fractal(x * 3.1f + 50f, y * 3.1f + 50f, seed + 9, 3))
        return max(smoothStep(0.80f, 0.99f, thread), 0.72f * lump)
    }

    /** A hull with a fine bow (to the right) and a fuller stern, 0.88 of the length and 0.52 of the height, with water breaking along it */
    private fun hullLineAt(x: Float, y: Float): Float {
        val along = (x / 0.88f).coerceIn(-1.2f, 1.2f)
        val half = if (abs(along) >= 1f) 0f else 0.52f * (1f - abs(along).pow(if (along > 0f) 2.1f else 4.5f)).pow(0.72f)
        val beyond = if (abs(along) >= 1f) hypot((abs(along) - 1f) * 3.2f, y) else abs(y) - half
        val reach = 0.17f + 0.13f * Noise3D.fractal(x * 5f + 20f, y * 2f + 20f, 3, 2)
        if (beyond < 0f) return 0.9f * smoothStep(-0.30f, -0.02f, beyond) // under her, where nobody sees it unless she rolls
        val torn = 0.30f + 0.85f * laceAt(x * 5f, y * 1.3f, 11)
        return smoothStep(reach, 0f, beyond) * torn.coerceAtMost(1f) * 1.05f
    }

    /** Two crests that spread from the bow on the right: sharp in front, drawn out into lace behind */
    private fun bowWaveAt(x: Float, y: Float): Float {
        val back = (0.94f - x) / 1.94f
        if (back <= 0f) return 0f
        val crest = 0.05f + 0.82f * back.pow(0.82f)
        val beyond = abs(y) - crest
        val front = smoothStep(0.035f + 0.05f * back, 0f, beyond)
        val tail = smoothStep(-(0.10f + 0.34f * back), 0f, beyond)
        val lace = laceAt(x * 3.2f, y * 1.6f, 21)
        val thick = smoothStep(-(0.05f + 0.05f * back), 0f, beyond) * (1f - 0.55f * back)
        return front * max(thick, tail * tail * (0.25f + 0.75f * lace)) * (1f - back).pow(0.75f) * smoothStep(0f, 0.03f, back) * 1.15f
    }

    /** How far the nearest of scattered bubbles is, 0 to about 1 */
    private fun bubbleAt(x: Float, y: Float, seed: Int): Float {
        val column = floor(x)
        val row = floor(y)
        var nearest = 9f
        for (i in -1..1) for (j in -1..1) {
            val atX = column + i
            val atY = row + j
            val awayX = atX + 0.5f + 0.9f * (Noise3D.fractal(atX * 3.7f + 60f, atY * 5.3f + 60f, seed, 1) - 0.5f) - x
            val awayY = atY + 0.5f + 0.9f * (Noise3D.fractal(atX * 4.9f + 90f, atY * 3.1f + 90f, seed + 1, 1) - 0.5f) - y
            nearest = min(nearest, hypot(awayX, awayY))
        }
        return nearest
    }

    /** Churned water: a white body that has come open in round holes, large and small */
    private fun frothAt(x: Float, y: Float): Float {
        val edge = smoothStep(1f, 0.15f, hypot(x, y) + 0.50f * (Noise3D.fractal(x * 2.4f + 40f, y * 2.4f + 40f, 31, 3) - 0.5f))
        val body = smoothStep(0.30f, 0.62f, Noise3D.fractal(x * 2.6f + 50f, y * 2.6f + 50f, 41, 3))
        val large = smoothStep(0.22f, 0.50f, bubbleAt(x * 4.5f + 20f, y * 4.5f + 20f, 43))
        val small = smoothStep(0.16f, 0.46f, bubbleAt(x * 11f + 20f, y * 11f + 20f, 47))
        return edge * (0.18f + 0.82f * body * large * (0.45f + 0.55f * small))
    }

    /** Two tracks of a tank: cross bars pressed into the ground, over their full width and length */
    private fun drawTread(pixmap: Pixmap, left: Int, top: Int) = stencil(pixmap, left, top, Effects.DOT) { x, y ->
        val side = abs(y)
        val belt = smoothStep(0.50f, 0.56f, side) * smoothStep(0.98f, 0.92f, side)
        belt * (0.55f + 0.45f * cos(x * PI.toFloat() * 4))
    }

    /** A billow of smoke: lumpy, lit from above, dense in the middle and torn at its edge. Tinted, it is dust and fire too. */
    private fun drawPuff(pixmap: Pixmap, left: Int, top: Int) {
        val size = Effects.PUFF
        // Balls that overlap: x, y, radius
        val balls = arrayOf(
            floatArrayOf(0f, 0.05f, 0.52f), floatArrayOf(-0.36f, 0.18f, 0.34f), floatArrayOf(0.36f, 0.12f, 0.36f), floatArrayOf(-0.16f, -0.34f, 0.36f), floatArrayOf(0.24f, -0.32f, 0.34f),
            floatArrayOf(0.04f, 0.42f, 0.32f), floatArrayOf(-0.46f, -0.12f, 0.28f), floatArrayOf(0.50f, -0.12f, 0.26f)
        )
        for (py in 0 until size) for (px in 0 until size) {
            val x = (px + 0.5f) / size * 2 - 1
            val y = (py + 0.5f) / size * 2 - 1
            var clear = 1f
            var light = 0f
            var weight = 0f
            for ((bx, by, r) in balls) {
                val dx = (x - bx) / r
                val dy = (y - by) / r
                val near = 1 - (dx * dx + dy * dy)
                if (near <= 0f) continue
                val dense = smoothStep(0f, 1f, near)
                clear *= 1 - dense * 0.62f
                // The upper left of each ball is lit
                light += dense * dense * (0.70f - 0.30f * dy - 0.12f * dx)
                weight += dense * dense
            }
            val shade = (if (weight > 0f) light / weight else 0.7f).coerceIn(0f, 1f)
            // Thin at the rim, or the balls would show as such
            pixmap.setColor(shade, shade, shade, (1 - clear) * smoothStep(1f, 0.35f, hypot(x, y)))
            pixmap.drawPixel(left + px, top + py)
        }
    }

    /** Detail repeats per world unit along x, adjusted so the pattern closes on itself around a wrapping world */
    fun detailScaleX(wrapWidth: Float): Float {
        if (wrapWidth == 0f) return DETAIL_SCALE
        return max(1f, round(wrapWidth * DETAIL_SCALE / 4)) * 4 / wrapWidth
    }
    const val DETAIL_SCALE = 0.3f
}
