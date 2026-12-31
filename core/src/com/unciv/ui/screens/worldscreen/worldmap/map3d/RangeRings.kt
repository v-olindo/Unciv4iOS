package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.roundToInt

/**
 *  How far something reaches, as a line of dashes on the land. Colouring every tile, as the flat map does, would hide half the world once a bomber is
 *  selected. Borders are unbroken and may have any colour, so what tells these lines apart is their form: dashes with a dark outline, marching on
 *  while the map is alive. The dashes are made by the shader, see `RANGE_FRAGMENT`.
 */
internal class RangeRings(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    /** @property rim Around each dash, inside its dark outline
     *  @property width Compared with that of the others */
    enum class Kind(val color: Color, val rim: Color, val width: Float) {
        /** Where it can go. Before the other, which is more important where both meet. */
        Rebase(Color(0.62f, 0.93f, 1.0f, 1f), Color(0.62f, 0.93f, 1.0f, 1f), 0.72f),
        /** Where it can strike */
        Strike(Color(1.0f, 0.27f, 0.08f, 1f), Color(1f, 0.95f, 0.82f, 1f), 1f),
        /** What a bomb would destroy */
        Blast(Color(1.0f, 0.84f, 0.10f, 1f), Color(1.0f, 0.84f, 0.10f, 1f), 0.9f)
    }

    private val tiles = Kind.entries.map { BooleanArray(grid.size) }
    private val meshes = arrayOfNulls<Mesh>(Kind.entries.size)
    private val sample = TerrainField.Sample()
    private var hasAny = false
    private var isStale = false

    fun clear() {
        if (!hasAny) return
        for (kind in tiles) kind.fill(false)
        hasAny = false
        isStale = true
    }

    fun add(kind: Kind, tile: Int) {
        tiles[kind.ordinal][tile] = true
        hasAny = true
        isStale = true
    }

    /** `null` if there is nothing of this kind to show */
    fun mesh(kind: Kind): Mesh? {
        if (isStale) build()
        return meshes[kind.ordinal]
    }

    private fun build() {
        isStale = false
        for (kind in Kind.entries) {
            meshes[kind.ordinal]?.dispose()
            meshes[kind.ordinal] = null
            if (!hasAny) continue
            val writer = MeshWriter(FLOATS_PER_VERTEX)
            val isInside = tiles[kind.ordinal]
            val seen = BooleanArray(grid.size * 6)
            for (tile in 0 until grid.size) if (isInside[tile]) for (k in 0 until 6)
                if (!seen[tile * 6 + k] && isRim(isInside, tile, k)) trace(isInside, seen, tile, k, writer)
            meshes[kind.ordinal] = writer.toMesh(*attributes())
        }
    }

    private fun neighbor(tile: Int, k: Int) = grid.neighbors[tile * 6 + (k + 6) % 6]
    /** The edge of the world is none, as there is nowhere to go beyond it */
    private fun isRim(isInside: BooleanArray, tile: Int, k: Int) = neighbor(tile, k).let { it >= 0 && !isInside[it] }

    /** Follows the rim from edge to edge, first back to where it begins, if it is not a ring */
    private fun trace(isInside: BooleanArray, seen: BooleanArray, startTile: Int, startEdge: Int, writer: MeshWriter) {
        var tile = startTile
        var edge = startEdge
        var x = grid.x[tile]
        var z = grid.z[tile]
        /** @return whether there is a next edge */
        fun step(direction: Int): Boolean {
            val side = (edge + direction + 6) % 6
            val third = neighbor(tile, side)
            if (third < 0) return false
            if (isInside[third]) {
                x += NEIGHBOR_X[side]
                z += NEIGHBOR_Z[side]
                tile = third
                edge = (edge - direction + 6) % 6
            } else edge = side
            return isRim(isInside, tile, edge)
        }
        fun isAtStart() = tile == startTile && edge == startEdge
        var isRing = false
        // A step that fails may have moved on already, but only onto an edge of the world
        while (true) {
            val beforeTile = tile; val beforeEdge = edge; val beforeX = x; val beforeZ = z
            if (!step(-1)) { tile = beforeTile; edge = beforeEdge; x = beforeX; z = beforeZ; break }
            if (isAtStart()) { isRing = true; break }
        }
        val xs = ArrayList<Float>()
        val zs = ArrayList<Float>()
        val owners = ArrayList<Int>()
        do {
            if (seen[tile * 6 + edge]) break
            seen[tile * 6 + edge] = true
            // The middles of the edges zigzag less than the corners
            xs.add(x + (CORNER_X[edge] + CORNER_X[(edge + 1) % 6]) / 2)
            zs.add(z + (CORNER_Z[edge] + CORNER_Z[(edge + 1) % 6]) / 2)
            owners.add(tile)
        } while (step(1))
        if (xs.size < 2) return
        // On the way around a world that wraps, the end is not where the beginning was
        if (isRing && hypot(xs.last() - xs[0], zs.last() - zs[0]) > 2f) isRing = false
        ribbon(smooth(xs, isRing), smooth(zs, isRing), owners, isRing, writer)
    }

    private fun smooth(values: List<Float>, isRing: Boolean): FloatArray {
        var now = values.toFloatArray()
        val last = now.size - 1
        repeat(SMOOTHING) {
            now = FloatArray(now.size) { i ->
                if (!isRing && (i == 0 || i == last)) now[i]
                else now[i] * 0.5f + (now[if (i == 0) last else i - 1] + now[if (i == last) 0 else i + 1]) * 0.25f
            }
        }
        return now
    }

    private fun ribbon(xs: FloatArray, zs: FloatArray, owners: List<Int>, isRing: Boolean, writer: MeshWriter) {
        val size = xs.size
        val count = (if (isRing) size else size - 1) * PARTS + 1
        fun at(i: Int) = if (isRing) i.mod(size) else i.coerceIn(0, size - 1)
        val x = FloatArray(count)
        val z = FloatArray(count)
        val along = FloatArray(count)
        for (i in 0 until count) {
            val k = i / PARTS
            val t = (i % PARTS) / PARTS.toFloat()
            x[i] = spline(xs[at(k - 1)], xs[at(k)], xs[at(k + 1)], xs[at(k + 2)], t)
            z[i] = spline(zs[at(k - 1)], zs[at(k)], zs[at(k + 1)], zs[at(k + 2)], t)
            if (i > 0) along[i] = along[i - 1] + hypot(x[i] - x[i - 1], z[i] - z[i - 1])
        }
        // A whole number of dashes, or there would be a seam
        val length = along[count - 1]
        val dashes = max(1, (length / DASH).roundToInt())
        if (!writer.hasRoomFor(count * 2)) return MeshWriter.noteDropped("lines of ranges")
        val first = writer.vertexCount
        for (i in 0 until count) {
            val before = if (i > 0) i - 1 else if (isRing) count - 2 else 0
            val after = if (i < count - 1) i + 1 else if (isRing) 1 else i
            val dx = x[after] - x[before]
            val dz = z[after] - z[before]
            val scale = 1 / max(hypot(dx, dz), 0.0001f)
            val y = field.surfaceHeight(owners[at((i + PARTS / 2) / PARTS)], x[i], z[i], sample)
            for (side in -1..1 step 2) {
                writer.put(x[i])
                writer.put(y)
                writer.put(z[i])
                writer.put(-dz * scale * side)
                writer.put(dx * scale * side)
                writer.put(along[i] / length * dashes)
                writer.put(side.toFloat())
            }
            if (i == 0) continue
            val a = first + i * 2
            writer.triangle(a - 2, a - 1, a)
            writer.triangle(a, a - 1, a + 1)
        }
    }

    private fun spline(a: Float, b: Float, c: Float, d: Float, t: Float) =
        b + 0.5f * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))

    override fun dispose() {
        for (i in meshes.indices) {
            meshes[i]?.dispose()
            meshes[i] = null
        }
    }

    companion object {
        fun attributes() = arrayOf(MeshWriter.position(), MeshWriter.floats(4, "a_line"))
        private const val FLOATS_PER_VERTEX = 7
        private const val SMOOTHING = 4
        private const val PARTS = 5
        /** From one dash to the next, in world units */
        private const val DASH = 0.95f
        /** Half the width of the line at zoom 1, in world units */
        const val HALF_WIDTH = 0.125f
        /** In dashes per second */
        const val PACE = 0.55f
    }
}
