package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.logic.map.MapShape
import com.unciv.logic.map.TileMap
import com.unciv.logic.map.tile.Tile
import com.unciv.view.TileView
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round
import kotlin.math.sin

/**
 *  Geometry of a [TileMap] in 3D world space, indexed by [Tile.zeroBasedIndex].
 *
 *  x is right, y is up, z is towards the viewer. One unit is a hexagon's corner radius, so this is
 *  `HexMath.hex2WorldCoords` with its y axis negated into z.
 *
 *  Edges and neighbours are numbered counter-clockwise from the upper right (2 o'clock); edge `k` lies between corners `k` and `k + 1`.
 */
class HexGrid3D(
    /** Replaced when the game state is cloned for a new turn; the geometry stays the same */
    var tileMap: TileMap
) {
    val size = tileMap.tileList.size
    val x = FloatArray(size)
    val z = FloatArray(size)
    /** Six per tile, -1 where the map ends */
    val neighbors = IntArray(size * 6)

    /** Texel of each tile in the per-tile highlight texture */
    val column = IntArray(size)
    val row = IntArray(size)
    val columns: Int
    val rows: Int

    /** Column and row 0, as `hex.y - hex.x` and `hex.x + hex.y` */
    val minLongitude: Int
    val minLatitude: Int

    val minX: Float
    val maxX: Float
    val minZ: Float
    val maxZ: Float

    /** World-space period along x, or 0 without world wrap */
    val wrapWidth: Float

    init {
        val params = tileMap.mapParameters
        val wrapRadius = if (params.shape == MapShape.rectangular) params.mapSize.width / 2 else params.mapSize.radius
        wrapWidth = if (params.worldWrap) wrapRadius * 2 * COLUMN_ADVANCE else 0f

        var minLongitude = Int.MAX_VALUE
        var maxLongitude = Int.MIN_VALUE
        var minLatitude = Int.MAX_VALUE
        var maxLatitude = Int.MIN_VALUE
        for (tile in tileMap.tileList) {
            val i = tile.zeroBasedIndex
            val longitude = tile.position.y - tile.position.x
            val latitude = tile.position.x + tile.position.y
            x[i] = longitude * COLUMN_ADVANCE
            z[i] = -latitude * HALF_ROW
            column[i] = longitude
            row[i] = latitude
            minLongitude = min(minLongitude, longitude)
            maxLongitude = max(maxLongitude, longitude)
            minLatitude = min(minLatitude, latitude)
            maxLatitude = max(maxLatitude, latitude)
            for (k in 0 until 6)
                neighbors[i * 6 + k] = tileMap.getClockPositionNeighborTile(tile, CLOCK_POSITIONS[k])?.zeroBasedIndex ?: -1
        }
        // Tiles of one column are two latitudes apart, so halving still gives every tile its own texel
        for (i in 0 until size) {
            column[i] -= minLongitude
            row[i] = (row[i] - minLatitude) / 2
        }
        this.minLongitude = minLongitude
        this.minLatitude = minLatitude
        columns = maxLongitude - minLongitude + 1
        rows = (maxLatitude - minLatitude) / 2 + 1
        minX = minLongitude * COLUMN_ADVANCE - 1f
        maxX = maxLongitude * COLUMN_ADVANCE + 1f
        minZ = -maxLatitude * HALF_ROW - HALF_ROW
        maxZ = -minLatitude * HALF_ROW + HALF_ROW
    }

    /**
     *  One more ring of hexagons around the map, for the land to run out on instead of being cut off along its last tiles.
     *  By the tile each lies next to, the directions it lies in.
     */
    val aprons: Map<Int, List<Int>>

    init {
        val seen = HashSet<Pair<Int, Int>>()
        val aprons = HashMap<Int, ArrayList<Int>>()
        for (i in 0 until size) for (k in 0 until 6) {
            if (neighbors[i * 6 + k] >= 0) continue
            // Where the world wraps around, one place has two addresses
            val place = round((wrapNear(x[i] + NEIGHBOR_X[k], 0.1f)) * 4).toInt() to round((z[i] + NEIGHBOR_Z[k]) * 4).toInt()
            if (seen.add(place)) aprons.getOrPut(i) { ArrayList() }.add(k)
        }
        this.aprons = aprons
    }

    /** The tile whose middle is nearest to a point just outside the map, or -1 if there is none within reach. */
    fun nearestTile(worldX: Float, worldZ: Float): Int {
        var best = -1
        var bestDistance = Float.MAX_VALUE
        for (k in -1 until 24) {
            // Three rings of probes around the point. The edge is jagged, so its far corners are some way out.
            val reach = if (k < 6) 1f else if (k < 12) 1.75f else 2.3f
            val angle = if (k < 12) k * PI.toFloat() / 3 + (if (k < 6) 0f else 0.5f) else k * PI.toFloat() / 6
            val tile = if (k < 0) tileAt(worldX, worldZ) else tileAt(worldX + cos(angle) * reach, worldZ + sin(angle) * reach)
            if (tile < 0) continue
            val dx = wrapNear(worldX, x[tile]) - x[tile]
            val dz = worldZ - z[tile]
            val distance = dx * dx + dz * dz
            if (distance >= bestDistance) continue
            best = tile
            bestDistance = distance
        }
        return best
    }

    fun indexOf(view: TileView) = tileMap[view.position()].zeroBasedIndex

    /** Index of the tile containing this point, or -1 outside the map */
    fun tileAt(worldX: Float, worldZ: Float): Int {
        val longitude = worldX / COLUMN_ADVANCE
        val latitude = -worldZ / HALF_ROW
        // Cube coordinates (a, b, c) with a + b + c = 0, where a = hex.x and b = -hex.y
        val a = (latitude - longitude) / 2
        val b = -(latitude + longitude) / 2
        val c = -a - b
        var ra = round(a)
        var rb = round(b)
        val rc = round(c)
        val da = abs(ra - a)
        val db = abs(rb - b)
        val dc = abs(rc - c)
        if (da > db && da > dc) ra = -rb - rc
        else if (db > dc) rb = -ra - rc
        return tileMap.getIfTileExistsOrNull(ra.toInt(), -rb.toInt())?.zeroBasedIndex ?: -1
    }

    /** The copy of [worldX] closest to [reference], on a wrapping map */
    fun wrapNear(worldX: Float, reference: Float): Float =
        if (wrapWidth == 0f) worldX else worldX + round((reference - worldX) / wrapWidth) * wrapWidth

    companion object {
        const val SQRT3 = 1.7320508f
        const val COLUMN_ADVANCE = 1.5f
        const val HALF_ROW = SQRT3 / 2
        /** How far the land runs on beyond the map */
        const val APRON = SQRT3

        private val CLOCK_POSITIONS = intArrayOf(2, 12, 10, 8, 6, 4)

        /** Offsets from a tile's centre to its corners; corner 0 is on the right */
        val CORNER_X = floatArrayOf(1f, 0.5f, -0.5f, -1f, -0.5f, 0.5f)
        val CORNER_Z = floatArrayOf(0f, -HALF_ROW, -HALF_ROW, 0f, HALF_ROW, HALF_ROW)
        /** Offsets from a tile's centre to its neighbours' centres */
        val NEIGHBOR_X = floatArrayOf(1.5f, 0f, -1.5f, -1.5f, 0f, 1.5f)
        val NEIGHBOR_Z = floatArrayOf(-HALF_ROW, -SQRT3, -HALF_ROW, HALF_ROW, SQRT3, HALF_ROW)
    }
}
