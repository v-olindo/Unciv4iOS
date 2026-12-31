package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Disposable
import com.badlogic.gdx.utils.NumberUtils
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.random.Random

/** Colour of a prop surface; [sway] is how much it bends in the wind. What [isLeafy] gets a ragged outline.
 *  @param grain Which of the patterns in Foliage.png it gets */
internal class Paint(val r: Float, val g: Float, val b: Float, val sway: Float = 0f, isLeafy: Boolean = false, val grain: Int = if (isLeafy) LEAVES else PLAIN) {
    constructor(color: Color) : this(color.r, color.g, color.b)
    fun shade(factor: Float) = Paint(r * factor, g * factor, b * factor, sway, grain = grain)
    fun towards(other: Paint, amount: Float) = Paint(mix(r, other.r, amount), mix(g, other.g, amount), mix(b, other.b, amount), sway, grain = grain)
    fun with(grain: Int) = if (this.grain == grain) this else Paint(r, g, b, sway, grain = grain)

    companion object {
        /** Numbered as in the shader */
        const val PLAIN = 0
        const val LEAVES = 1
        const val NEEDLES = 2
        const val STONE = 3
    }
}

/** Scenery as a mesh with lists of triangles over the same vertices: those that can be seen, those on the side away from the player, and those that matter from afar */
internal class PropMesh(val mesh: Mesh, private val nearCount: Int, private val farCount: Int, private val rearCount: Int = 0) {
    fun first(isFar: Boolean) = if (isFar && farCount > 0) nearCount + rearCount else 0
    /** @param isTurned The camera does not look north */
    fun count(isFar: Boolean, isTurned: Boolean = false) = if (isFar && farCount > 0) farCount else if (isTurned) nearCount + rearCount else nearCount
}

/** Assembles low-poly scenery from simple solids into one mesh per chunk. Positions are in world space. */
/** @param hasFarView Also has fewer triangles for when it is seen from afar, see [PropMesh] */
/** @param isStill Never changes, so the sides that the player cannot see can be kept apart */
internal class PropBuilder(val shadows: ShadowCasters = ShadowCasters(), private val hasFarView: Boolean = false, private val isStill: Boolean = false) {
    private var writer = newWriter()
    private fun newWriter() = MeshWriter(FLOATS_PER_VERTEX).also { it.hasFarView = hasFarView; it.sortsHidden = isStill }
    private val full = ArrayList<MeshWriter>()

    /** Begins another mesh if this one cannot take as many more vertices: indices are 16 bit */
    fun reserve(vertices: Int) {
        if (writer.hasRoomFor(vertices)) return
        full.add(writer)
        writer = newWriter()
    }
    private var partingFrom = Float.NaN
    /** How burnt everything added from now on looks, 0 to 1 */
    var charring = 0f

    /** While [isParting], whatever is added sinks into the ground at [y] when a unit comes to stand there */
    fun partFrom(y: Float, isParting: Boolean) {
        partingFrom = if (isParting) y else Float.NaN
    }

    /** Lets something cast a shadow. The larger pieces below do so by themselves, single solids do not. */
    fun cast(x: Float, z: Float, radius: Float, height: Float) = shadows.add(x, z, radius, height)

    /** Darkens what lies in the shadow of other things. Shadows must have been entered in the [mask]. */
    fun shade(mask: ShadowMask, groundAt: AmountAt) {
        var groundX = Float.NaN
        var groundZ = 0f
        var ground = 0f
        for (part in full + writer) part.recolor(COLOR_AT, change = MeshWriter.Recoloring { x, y, z, first, vertices ->
            // The ground hardly changes from one corner of a thing to the next
            if (!(abs(x - groundX) < 0.12f && abs(z - groundZ) < 0.12f)) {
                groundX = x
                groundZ = z
                ground = groundAt(x, z)
            }
            val normal = NumberUtils.floatToIntColor(vertices[first + NORMAL_AT])
            fun axis(shift: Int) = (normal ushr shift and 0xFF) / 127.5f - 1f
            if (mask.isContactOnly) return@Recoloring mask.crowdingAt(x, y - ground, z) * 0.7f
            // What faces away from the sun is dark already
            val facing = axis(0) * ShadowCasters.SUN_X + axis(8) * ShadowCasters.SUN_Y + axis(16) * ShadowCasters.SUN_Z
            if (facing <= 0f) 0f else smoothStep(0f, 0.35f, facing) * mask.shadeAt(x, y - ground, z)
        })
    }

    /** For land that is only seen from high above */
    fun keepFarOnly() { for (part in full + writer) part.keepFarOnly() }

    /** The end of it: nothing is left here afterwards */
    fun toMeshes(): List<PropMesh> = (full + writer).mapNotNull { part ->
        val mesh = part.toMesh(*attributes())?.let { PropMesh(it, part.indexCount, part.farIndexCount, part.rearIndexCount) }
        part.release()
        mesh
    }

    /** Gives back its memory without having made anything */
    fun release() { for (part in full + writer) part.release() }

    private fun attributes() = arrayOf(MeshWriter.position(), MeshWriter.bytes("a_normal"), MeshWriter.bytes("a_color"))

    /** For small things that change all the time: starts anew, keeping the memory */
    fun clear() {
        if (full.isNotEmpty()) writer = full[0]
        full.clear()
        writer.clear()
    }

    /** Only what fits into one mesh, see [MeshWriter.refill] */
    fun refill(old: Mesh?): Mesh = (full.firstOrNull() ?: writer).refill(old, ::attributes)

    val nextVertex get() = writer.vertexCount
    fun triangle(a: Int, b: Int, c: Int) = writer.triangle(a, b, c)
    /** See [MeshWriter.outerTriangle] */
    fun outerTriangle(a: Int, b: Int, c: Int, x: Float, y: Float, z: Float) = writer.outerTriangle(a, b, c, x, y, z)

    /** @param light Brightens or darkens the paint */
    fun vertex(x: Float, y: Float, z: Float, nx: Float, ny: Float, nz: Float, paint: Paint, sway: Float = 0f, light: Float = 1f): Int {
        writer.put(x)
        writer.put(y)
        writer.put(z)
        writer.put(MeshWriter.packBytes(nx * 0.5f + 0.5f, ny * 0.5f + 0.5f, nz * 0.5f + 0.5f, if (partingFrom.isNaN()) 0f else ((y - partingFrom) / MAX_PLANT_HEIGHT).coerceIn(1 / 255f, 1f)))
        writer.put(MeshWriter.packBytes(mix(paint.r * light, 0.10f, charring), mix(paint.g * light, 0.09f, charring), mix(paint.b * light, 0.08f, charring), (paint.grain * 64 + (sway.coerceIn(0f, 1f) * 63f).toInt()) / 255f))
        return writer.vertexCount - 1
    }

    /** Tapering column with smooth sides: a cone when [topRadius] is 0. Tilting outward normals by [lift] makes foliage look soft. */
    fun cone(x: Float, y: Float, z: Float, radius: Float, topRadius: Float, height: Float, sides: Int, paint: Paint, lift: Float = 0.3f, turn: Float = 0f, isCapped: Boolean = topRadius > 0f, isNearOnly: Boolean = false) {
        reserve(sides * 2 + 1)
        val first = writer.vertexCount
        val length = sqrt(1 + lift * lift)
        for (i in 0 until sides) {
            val angle = turn + 2 * PI.toFloat() * i / sides
            val nx = cos(angle)
            val nz = sin(angle)
            vertex(x + nx * radius, y, z + nz * radius, nx / length, lift / length, nz / length, paint)
            vertex(x + nx * topRadius, y + height, z + nz * topRadius, nx / length, lift / length, nz / length, paint, paint.sway)
        }
        for (i in 0 until sides) {
            val a = first + i * 2
            val b = first + (i + 1) % sides * 2
            writer.outerTriangle(a, a + 1, b, x, y, z, isFar = !isNearOnly)
            if (topRadius > 0f) writer.outerTriangle(b, a + 1, b + 1, x, y, z, isFar = !isNearOnly)
        }
        if (isCapped) {
            val top = vertex(x, y + height, z, 0f, 1f, 0f, paint, paint.sway)
            for (i in 0 until sides) writer.triangle(top, first + (i + 1) % sides * 2 + 1, first + i * 2 + 1)
        }
    }

    /** Rounded lump: tree crowns, bushes, boulders */
    fun blob(x: Float, y: Float, z: Float, radius: Float, height: Float, sides: Int, paint: Paint, turn: Float = 0f, dark: Float = 0.72f) {
        reserve(sides * 2 + 1)
        val first = writer.vertexCount
        val shadowed = paint.shade(dark)
        for (i in 0 until sides) {
            val angle = turn + 2 * PI.toFloat() * i / sides
            val nx = cos(angle)
            val nz = sin(angle)
            vertex(x + nx * radius * 0.8f, y, z + nz * radius * 0.8f, nx * 0.9f, -0.43f, nz * 0.9f, shadowed)
            vertex(x + nx * radius, y + height * 0.5f, z + nz * radius, nx * 0.87f, 0.5f, nz * 0.87f, paint, paint.sway * 0.6f)
        }
        val top = vertex(x, y + height, z, 0f, 1f, 0f, paint.shade(1.12f), paint.sway)
        for (i in 0 until sides) {
            val a = first + i * 2
            val b = first + (i + 1) % sides * 2
            val middle = y + height * 0.4f
            writer.outerTriangle(a, a + 1, b, x, middle, z)
            writer.outerTriangle(b, a + 1, b + 1, x, middle, z)
            writer.outerTriangle(a + 1, top, b + 1, x, middle, z)
        }
    }

    private fun quad(points: FloatArray, a: Int, b: Int, c: Int, d: Int, nx: Float, ny: Float, nz: Float, paint: Paint) {
        fun add(p: Int) = vertex(points[p * 3], points[p * 3 + 1], points[p * 3 + 2], nx, ny, nz, paint)
        val first = add(a)
        add(b)
        add(c)
        add(d)
        writer.triangleFacing(first, first + 1, first + 2, nx, ny, nz)
        // Some are given with their last corner twice, to be triangles
        if (c != d) writer.triangleFacing(first, first + 2, first + 3, nx, ny, nz)
    }

    private val corners = FloatArray(10 * 3)
    private fun corner(index: Int, x: Float, y: Float, z: Float, localX: Float, localZ: Float, c: Float, s: Float, height: Float) {
        corners[index * 3] = x + localX * c + localZ * s
        corners[index * 3 + 1] = y + height
        corners[index * 3 + 2] = z - localX * s + localZ * c
    }

    /** Box standing on y, turned around its middle. Its bottom is left open. */
    fun box(x: Float, y: Float, z: Float, width: Float, height: Float, depth: Float, turn: Float, paint: Paint, roof: Paint = paint) {
        reserve(20)
        val c = cos(turn)
        val s = sin(turn)
        val w = width / 2
        val d = depth / 2
        for (level in 0..1) {
            corner(level * 4, x, y, z, -w, d, c, s, level * height)
            corner(level * 4 + 1, x, y, z, w, d, c, s, level * height)
            corner(level * 4 + 2, x, y, z, w, -d, c, s, level * height)
            corner(level * 4 + 3, x, y, z, -w, -d, c, s, level * height)
        }
        quad(corners, 0, 1, 5, 4, s, 0f, c, paint)
        quad(corners, 1, 2, 6, 5, c, 0f, -s, paint)
        quad(corners, 2, 3, 7, 6, -s, 0f, -c, paint)
        quad(corners, 3, 0, 4, 7, -c, 0f, s, paint)
        quad(corners, 4, 5, 6, 7, 0f, 1f, 0f, roof)
    }

    /** Pitched roof whose ridge runs along the width. With [paint] on the gables it also serves as a tent. */
    fun gable(x: Float, y: Float, z: Float, width: Float, height: Float, depth: Float, turn: Float, roof: Paint, paint: Paint) {
        reserve(16)
        val c = cos(turn)
        val s = sin(turn)
        val w = width / 2
        val d = depth / 2
        corner(0, x, y, z, -w, d, c, s, 0f)
        corner(1, x, y, z, w, d, c, s, 0f)
        corner(2, x, y, z, w, -d, c, s, 0f)
        corner(3, x, y, z, -w, -d, c, s, 0f)
        corner(4, x, y, z, -w, 0f, c, s, height)
        corner(5, x, y, z, w, 0f, c, s, height)
        val slope = sqrt(height * height + d * d)
        val up = d / slope
        val out = height / slope
        quad(corners, 0, 1, 5, 4, s * out, up, c * out, roof)
        quad(corners, 2, 3, 4, 5, -s * out, up, -c * out, roof)
        quad(corners, 1, 2, 5, 5, c, 0f, -s, paint)
        quad(corners, 3, 0, 4, 4, -c, 0f, s, paint)
    }

    /** Four-sided block that narrows towards the top: pyramids, pylons, hipped roofs. Size is width and depth below, then above. */
    fun frustum(
        x: Float, y: Float, z: Float, width: Float, depth: Float, topWidth: Float, topDepth: Float, height: Float, turn: Float, paint: Paint, top: Paint = paint
    ) {
        reserve(20)
        val c = cos(turn)
        val s = sin(turn)
        for (level in 0..1) {
            val w = (if (level == 0) width else topWidth) / 2
            val d = (if (level == 0) depth else topDepth) / 2
            corner(level * 4, x, y, z, -w, d, c, s, level * height)
            corner(level * 4 + 1, x, y, z, w, d, c, s, level * height)
            corner(level * 4 + 2, x, y, z, w, -d, c, s, level * height)
            corner(level * 4 + 3, x, y, z, -w, -d, c, s, level * height)
        }
        val slopeZ = (depth - topDepth) / 2
        val slopeX = (width - topWidth) / 2
        val lengthZ = sqrt(slopeZ * slopeZ + height * height)
        val lengthX = sqrt(slopeX * slopeX + height * height)
        val outZ = height / lengthZ
        val outX = height / lengthX
        quad(corners, 0, 1, 5, 4, s * outZ, slopeZ / lengthZ, c * outZ, paint)
        quad(corners, 1, 2, 6, 5, c * outX, slopeX / lengthX, -s * outX, paint)
        quad(corners, 2, 3, 7, 6, -s * outZ, slopeZ / lengthZ, -c * outZ, paint)
        quad(corners, 3, 0, 4, 7, -c * outX, slopeX / lengthX, s * outX, paint)
        if (topWidth > 0.01f) quad(corners, 4, 5, 6, 7, 0f, 1f, 0f, top)
    }

    /** Slope leaning against something behind it: stairs, waterfalls. Starts just before [z] and rises over [run] away from the viewer. */
    fun ramp(x: Float, y: Float, z: Float, width: Float, height: Float, run: Float, paint: Paint) {
        reserve(4)
        val length = sqrt(run * run + height * height)
        corner(0, x, y, z, -width / 2, 0.03f, 1f, 0f, -0.01f)
        corner(1, x, y, z, width / 2, 0.03f, 1f, 0f, -0.01f)
        corner(2, x, y, z, width / 2, -run, 1f, 0f, height)
        corner(3, x, y, z, -width / 2, -run, 1f, 0f, height)
        quad(corners, 0, 1, 2, 3, 0f, run / length, height / length, paint)
    }

    /**
     *  Round body from an outline
     *  @param profile Radius and height of each ring from bottom to top. The last one may have radius 0.
     *  @param paintOf Colour by ring and side
     *  @param bend Changes the radius of single points, by ring and side
     */
    inline fun lathe(x: Float, y: Float, z: Float, profile: FloatArray, sides: Int, turn: Float, paintOf: (Int, Int) -> Paint, bend: (Int, Int) -> Float) {
        val rings = profile.size / 2
        reserve(rings * sides)
        val first = nextVertex
        for (ring in 0 until rings) {
            // Direction across the outline, between the rings below and above
            val below = maxOf(0, ring - 1)
            val above = minOf(rings - 1, ring + 1)
            val rise = profile[above * 2 + 1] - profile[below * 2 + 1]
            val inward = profile[below * 2] - profile[above * 2]
            val length = sqrt(rise * rise + inward * inward).coerceAtLeast(0.0001f)
            for (side in 0 until sides) {
                val angle = turn + 2 * PI.toFloat() * side / sides
                val nx = cos(angle)
                val nz = sin(angle)
                val radius = profile[ring * 2] * bend(ring, side)
                val paint = paintOf(ring, side)
                vertex(x + nx * radius, y + profile[ring * 2 + 1], z + nz * radius, nx * rise / length, inward / length, nz * rise / length, paint, paint.sway)
            }
        }
        for (ring in 0 until rings - 1) for (side in 0 until sides) {
            val a = first + ring * sides + side
            val b = first + ring * sides + (side + 1) % sides
            val middle = y + (profile[ring * 2 + 1] + profile[ring * 2 + 3]) / 2
            outerTriangle(a, a + sides, b, x, middle, z)
            outerTriangle(b, a + sides, b + sides, x, middle, z)
        }
    }

    /**
     *  Any surface laid out as rings of points, with normals worked out from its shape
     *  @param position Sets the point for a column (around, closed) and row (from the outside in)
     *  @param paintAt Colour by position and the normal's y
     */
    inline fun surface(columns: Int, rows: Int, position: (Int, Int, Vector3) -> Unit, paintAt: (Float, Float, Float, Float) -> Paint) {
        val points = FloatArray(columns * rows * 3)
        val point = Vector3()
        for (row in 0 until rows) for (column in 0 until columns) {
            position(column, row, point)
            val at = (row * columns + column) * 3
            points[at] = point.x
            points[at + 1] = point.y
            points[at + 2] = point.z
        }
        reserve(columns * rows)
        val first = nextVertex
        val across = Vector3()
        for (row in 0 until rows) for (column in 0 until columns) {
            val at = (row * columns + column) * 3
            val left = (row * columns + (column + columns - 1) % columns) * 3
            val right = (row * columns + (column + 1) % columns) * 3
            val outer = (maxOf(0, row - 1) * columns + column) * 3
            val inner = (minOf(rows - 1, row + 1) * columns + column) * 3
            across.set(points[right] - points[left], points[right + 1] - points[left + 1], points[right + 2] - points[left + 2])
            point.set(points[inner] - points[outer], points[inner + 1] - points[outer + 1], points[inner + 2] - points[outer + 2])
            across.crs(point).nor()
            // All points of the innermost row coincide
            if (across.isZero) across.set(0f, 1f, 0f)
            if (across.y < 0f) across.scl(-1f)
            val paint = paintAt(points[at], points[at + 1], points[at + 2], across.y)
            vertex(points[at], points[at + 1], points[at + 2], across.x, across.y, across.z, paint, paint.sway)
        }
        for (row in 0 until rows - 1) for (column in 0 until columns) {
            val a = first + row * columns + column
            val b = first + row * columns + (column + 1) % columns
            triangle(a, a + columns, b)
            triangle(b, a + columns, b + columns)
        }
    }

    fun dome(x: Float, y: Float, z: Float, radius: Float, height: Float, sides: Int, paint: Paint) = lathe(
        x, y, z, floatArrayOf(radius, 0f, radius * 0.92f, height * 0.40f, radius * 0.66f, height * 0.76f, radius * 0.30f, height * 0.96f, 0f, height),
        sides, 0f, { ring, _ -> if (ring < 2) paint.shade(0.92f) else paint }, { _, _ -> 1f }
    )

    fun onion(x: Float, y: Float, z: Float, radius: Float, height: Float, sides: Int, paint: Paint) = lathe(
        x, y, z, floatArrayOf(radius * 0.62f, 0f, radius, height * 0.26f, radius * 0.82f, height * 0.46f, radius * 0.32f, height * 0.66f, radius * 0.10f, height * 0.84f, 0f, height),
        sides, 0f, { ring, side -> if ((ring + side) % 2 == 0) paint else paint.shade(0.86f) }, { _, _ -> 1f }
    )

    /** Tall ribbed tower with a rounded top */
    fun beehive(x: Float, y: Float, z: Float, radius: Float, height: Float, sides: Int, paint: Paint) = lathe(
        x, y, z, floatArrayOf(radius, 0f, radius * 0.98f, height * 0.25f, radius * 0.86f, height * 0.50f, radius * 0.64f, height * 0.74f, radius * 0.34f, height * 0.92f, 0f, height),
        sides, 0f, { ring, side -> paint.shade(if (side % 2 == 0) 1f + ring * 0.02f else 0.84f) }, { _, side -> if (side % 2 == 0) 1f else 0.9f }
    )

    /** Rounded roof whose ridge runs along the width */
    fun vault(x: Float, y: Float, z: Float, width: Float, height: Float, depth: Float, turn: Float, roof: Paint, ends: Paint) {
        val c = cos(turn)
        val s = sin(turn)
        val w = width / 2
        val out = floatArrayOf(1f, 0.80f, 0.40f, 0f, -0.40f, -0.80f, -1f)
        val up = floatArrayOf(0f, 0.52f, 0.88f, 1f, 0.88f, 0.52f, 0f)
        reserve(6 * 4 + 2 * 7)
        for (i in 0 until 6) {
            corner(0, x, y, z, -w, out[i] * depth / 2, c, s, up[i] * height)
            corner(1, x, y, z, w, out[i] * depth / 2, c, s, up[i] * height)
            corner(2, x, y, z, w, out[i + 1] * depth / 2, c, s, up[i + 1] * height)
            corner(3, x, y, z, -w, out[i + 1] * depth / 2, c, s, up[i + 1] * height)
            val outward = (out[i] + out[i + 1]) / 2
            val upward = (up[i] + up[i + 1]) / 2
            val length = sqrt(outward * outward + upward * upward).coerceAtLeast(0.01f)
            quad(corners, 0, 1, 2, 3, s * outward / length, upward / length, c * outward / length, if (i % 2 == 0) roof else roof.shade(0.93f))
        }
        for (end in intArrayOf(-1, 1)) {
            val first = nextVertex
            for (i in 0..6) {
                corner(0, x, y, z, w * end * 0.97f, out[i] * depth / 2, c, s, up[i] * height)
                vertex(corners[0], corners[1], corners[2], c * end, 0f, -s * end, ends)
            }
            for (i in 1..5) triangle(first, first + i, first + i + 1)
        }
    }

    /** Cloth flying from the top of a pole at y, waving in the wind */
    fun pennant(x: Float, y: Float, z: Float, length: Float, height: Float, cloth: Paint, trim: Paint) {
        reserve(8)
        val first = nextVertex
        for (i in 0..3) {
            val t = i / 3f
            val paint = if (i == 0) trim else cloth
            vertex(x + length * t, y - height * 0.12f * t, z + sin(t * 4f) * length * 0.06f, 0.1f, 0.35f, 0.93f, paint, t)
            vertex(x + length * t, y - height * (1f - 0.12f * t), z + sin(t * 4f) * length * 0.06f, 0.1f, 0.35f, 0.93f, paint, t)
        }
        for (i in 0 until 3) {
            val a = first + i * 2
            triangle(a, a + 1, a + 2)
            triangle(a + 1, a + 3, a + 2)
        }
    }

    fun house(x: Float, y: Float, z: Float, size: Float, turn: Float, walls: Paint, roof: Paint) {
        cast(x, z, size * 0.46f, size * 0.8f)
        box(x, y - 0.03f, z, size, size * 0.55f + 0.03f, size * 0.72f, turn, walls)
        gable(x, y + size * 0.55f, z, size * 1.12f, size * 0.42f, size * 0.9f, turn, roof, walls)
    }

    /** @param snow How much of it is white, from the top */
    fun conifer(x: Float, y: Float, z: Float, size: Float, paint: Paint, turn: Float, snow: Float = 0f) {
        cast(x, z, size * 0.24f, size * 0.75f)
        val leaves = paint.with(Paint.NEEDLES)
        val upper = if (snow > 0f) leaves.towards(SNOW, snow) else leaves.shade(1.12f)
        val lower = if (snow > 0f) leaves.towards(SNOW, snow * 0.55f) else leaves
        // Slender or broad, going by where it stands
        val girth = 0.86f + 0.30f * (turn * 7.3f - (turn * 7.3f).toInt())
        cone(x, y - 0.02f, z, size * 0.045f, size * 0.035f, size * 0.16f, 3, TRUNK, isCapped = false, isNearOnly = true)
        tier(x, y + size * 0.09f, z, size * 0.34f * girth, size * 0.44f, lower.shade(0.92f), turn)
        tier(x, y + size * 0.33f, z, size * 0.265f * girth, size * 0.40f, lower.shade(1.04f), turn + 0.55f, isNearOnly = true)
        tier(x, y + size * 0.56f, z, size * 0.185f * girth, size * 0.36f, upper, turn + 1.1f)
        tier(x, y + size * 0.77f, z, size * 0.105f * girth, size * 0.32f, upper.shade(1.08f), turn + 1.7f)
    }

    /** One skirt of branches, whose tips hang down and stick out: dark below and near the trunk */
    private fun tier(x: Float, y: Float, z: Float, radius: Float, height: Float, paint: Paint, turn: Float, isNearOnly: Boolean = false) {
        val sides = 10
        reserve(sides + 1)
        val first = writer.vertexCount
        val tips = paint.shade(0.98f)
        val gaps = paint.shade(0.46f)
        for (i in 0 until sides) {
            val angle = turn + 2 * PI.toFloat() * i / sides
            val nx = cos(angle)
            val nz = sin(angle)
            val isTip = i % 2 == 0
            val reach = if (isTip) radius * (1f + 0.16f * sin(turn * 5f + i * 2.3f)) else radius * 0.64f
            vertex(x + nx * reach, y + (if (isTip) 0f else height * 0.17f), z + nz * reach, nx * 0.80f, 0.60f, nz * 0.80f, if (isTip) tips else gaps, paint.sway * 0.4f)
        }
        val top = vertex(x, y + height, z, 0f, 1f, 0f, paint.shade(1.02f), paint.sway)
        for (i in 0 until sides) writer.outerTriangle(first + i, top, first + (i + 1) % sides, x, y, z, isFar = false)
        if (!isNearOnly) for (i in 0 until sides step 2) writer.outerTriangle(first + i, top, first + (i + 2) % sides, x, y, z, isNear = false)
    }

    /** @param trunk Height of the bare trunk as a fraction of the size */
    fun broadleaf(x: Float, y: Float, z: Float, size: Float, paint: Paint, turn: Float, random: Random, trunk: Float = 0.16f) {
        cast(x, z, size * 0.34f, size * 0.7f)
        cone(x, y - 0.02f, z, size * 0.06f, size * 0.04f, size * (trunk + 0.14f), 3, TRUNK, isCapped = false, isNearOnly = true)
        // From slender to spreading
        val girth = 0.74f + random.nextFloat() * 0.56f
        crown(x, y + size * trunk, z, size * 0.37f * girth, size * 0.72f / girth, if (size < 0.26f) 6 else 7, paint, turn, random, lean = 0.34f, rings = if (size < 0.30f) 2 else 3)
        // A second, smaller bulge makes each one different
        if (size < 0.30f) return
        val side = turn * 3f
        crown(x + cos(side) * size * 0.24f, y + size * (trunk + 0.06f), z + sin(side) * size * 0.24f, size * 0.26f, size * 0.44f, 5, paint.shade(1.08f), turn, random, rings = 2)
    }

    /** Slender and tall */
    fun poplar(x: Float, y: Float, z: Float, size: Float, paint: Paint, turn: Float, random: Random) {
        cast(x, z, size * 0.18f, size * 0.95f)
        cone(x, y - 0.02f, z, size * 0.05f, size * 0.04f, size * 0.2f, 3, TRUNK, isCapped = false, isNearOnly = true)
        crown(x, y + size * 0.10f, z, size * 0.19f, size * 0.98f, 5, paint, turn, random, lean = 0.2f, rings = 2)
    }

    /** A tree standing alone, seen better than one in a wood: a trunk that forks into several leafy masses */
    fun loneTree(x: Float, y: Float, z: Float, size: Float, paint: Paint, turn: Float, random: Random) {
        cast(x, z, size * 0.40f, size * 0.8f)
        tube(x, y - 0.02f, z, size * 0.075f, x, y + size * 0.34f, z, size * 0.05f, 5, TRUNK)
        for (i in 0 until 4) {
            val angle = turn + i * 1.57f + random.nextFloat() * 0.7f
            val out = size * (0.18f + random.nextFloat() * 0.10f)
            val atX = x + cos(angle) * out
            val atZ = z + sin(angle) * out
            val low = y + size * (0.30f + random.nextFloat() * 0.14f)
            tube(x, y + size * 0.26f, z, size * 0.035f, atX, low + size * 0.12f, atZ, size * 0.02f, 3, TRUNK)
            crown(atX, low, atZ, size * (0.21f + random.nextFloat() * 0.06f), size * 0.36f, 5, paint.shade(0.92f + random.nextFloat() * 0.16f), angle, random, rings = 2)
        }
        crown(x, y + size * 0.52f, z, size * 0.25f, size * 0.40f, 6, paint.shade(1.06f), turn, random, rings = 2)
    }

    /** Acacia: flat layers of leaves on slanting branches */
    fun acacia(x: Float, y: Float, z: Float, size: Float, paint: Paint, turn: Float, random: Random) {
        cast(x, z, size * 0.44f, size * 0.55f)
        tube(x, y - 0.02f, z, size * 0.055f, x + cos(turn) * size * 0.04f, y + size * 0.30f, z + sin(turn) * size * 0.04f, size * 0.04f, 4, TRUNK)
        for (i in 0 until 3) {
            val angle = turn + i * 2.09f
            val out = size * (0.20f + random.nextFloat() * 0.12f)
            val high = y + size * (0.56f + random.nextFloat() * 0.16f)
            tube(x, y + size * 0.26f, z, size * 0.03f, x + cos(angle) * out, high + size * 0.03f, z + sin(angle) * out, size * 0.018f, 3, TRUNK)
            crown(x + cos(angle) * out, high, z + sin(angle) * out, size * (0.25f + random.nextFloat() * 0.06f), size * 0.15f, 6, paint.shade(0.94f + random.nextFloat() * 0.14f), angle, random, rings = 2)
        }
    }

    /** A few blades leaning apart, perhaps with a flower among them */
    fun tuft(x: Float, y: Float, z: Float, height: Float, paint: Paint, flower: Paint?, random: Random) {
        reserve(4 * 3 + 4)
        val dark = paint.shade(0.62f)
        for (i in 0 until 4) {
            val angle = i * 1.57f + random.nextFloat()
            val dx = cos(angle)
            val dz = sin(angle)
            val tall = height * (0.65f + random.nextFloat() * 0.5f)
            // Lit like the ground they stand on, or they would look like thorns
            val first = vertex(x - dz * height * 0.10f, y - 0.004f, z + dx * height * 0.10f, dx * 0.2f, 0.96f, dz * 0.2f, dark)
            vertex(x + dz * height * 0.10f, y - 0.004f, z - dx * height * 0.10f, dx * 0.2f, 0.96f, dz * 0.2f, dark)
            vertex(x + dx * tall * 0.45f, y + tall, z + dz * tall * 0.45f, dx * 0.2f, 0.96f, dz * 0.2f, paint, paint.sway)
            writer.triangle(first, first + 1, first + 2)
        }
        if (flower == null) return
        val size = height * 0.20f
        val top = y + height * 1.05f
        val first = vertex(x - size, top, z, 0f, 1f, 0f, flower, 0.6f)
        vertex(x, top + size * 0.3f, z - size, 0f, 1f, 0f, flower, 0.6f)
        vertex(x + size, top, z, 0f, 1f, 0f, flower, 0.6f)
        vertex(x, top - size * 0.3f, z + size, 0f, 1f, 0f, flower, 0.6f)
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first, first + 2, first + 3)
    }

    /** One stem facing the viewer, bending over towards its tip: grass, corn, canes and their leaves. Lit like the ground, or it would look like a thorn.
     *  @param leanX,leanZ How far the tip is from above the foot
     *  @param ear What it carries at its tip, and how long that is */
    fun stem(x: Float, y: Float, z: Float, height: Float, width: Float, leanX: Float, leanZ: Float, foot: Paint, paint: Paint, ear: Paint? = null, earLength: Float = 0f, earWidth: Float = 0f) {
        reserve(9)
        val w = width / 2
        val first = vertex(x - w, y - 0.006f, z, 0f, 0.94f, 0.34f, foot)
        vertex(x + w, y - 0.006f, z, 0f, 0.94f, 0.34f, foot)
        // Straight at first
        vertex(x - w * 0.8f + leanX * 0.3f, y + height * 0.6f, z + leanZ * 0.3f, -0.2f, 0.9f, 0.38f, paint, paint.sway * 0.5f)
        vertex(x + w * 0.8f + leanX * 0.3f, y + height * 0.6f, z + leanZ * 0.3f, 0.2f, 0.9f, 0.38f, paint, paint.sway * 0.5f)
        vertex(x + leanX, y + height, z + leanZ, 0f, 0.94f, 0.34f, paint.shade(1.08f), paint.sway)
        writer.triangle(first, first + 1, first + 3)
        writer.triangle(first, first + 3, first + 2)
        writer.triangle(first + 2, first + 3, first + 4)
        if (ear == null) return
        val tipX = x + leanX * 1.5f
        val tipY = y + height + earLength * 0.72f
        val tipZ = z + leanZ * 1.5f
        val middle = 0.42f
        val a = vertex(x + leanX, y + height - earLength * 0.28f, z + leanZ, 0f, 0.80f, 0.60f, ear.shade(0.72f), paint.sway)
        vertex(mix(x + leanX, tipX, middle) - earWidth / 2, y + height + earLength * 0.15f, z + leanZ, -0.45f, 0.80f, 0.40f, ear.shade(0.92f), paint.sway)
        vertex(mix(x + leanX, tipX, middle) + earWidth / 2, y + height + earLength * 0.15f, z + leanZ, 0.45f, 0.80f, 0.40f, ear, paint.sway)
        vertex(tipX, tipY, tipZ, 0f, 0.94f, 0.34f, ear.shade(1.15f), paint.sway)
        writer.triangle(a, a + 2, a + 1)
        writer.triangle(a + 1, a + 2, a + 3)
    }

    /** Flat crown on a bare trunk, for dry country */
    fun umbrellaPine(x: Float, y: Float, z: Float, size: Float, paint: Paint, turn: Float, random: Random) {
        cast(x + ShadowCasters.DIRECTION_X * size * 0.35f, z + ShadowCasters.DIRECTION_Z * size * 0.35f, size * 0.36f, size * 0.35f)
        cone(x, y - 0.02f, z, size * 0.055f, size * 0.04f, size * 0.60f, 3, TRUNK, isCapped = false, isNearOnly = true)
        crown(x, y + size * 0.50f, z, size * 0.42f, size * 0.34f, 6, paint, turn, random, rings = 2)
    }

    /** Fruit, a flower or a boll: small enough that only the side of the player matters. A little longer than wide, lit from the upper left. */
    fun berry(x: Float, y: Float, z: Float, size: Float, paint: Paint) {
        reserve(4)
        val first = vertex(x - size, y + size * 0.3f, z, -0.7f, 0.6f, 0.3f, paint, light = 1.15f)
        vertex(x, y + size * 1.5f, z - size * 0.4f, 0f, 0.95f, 0.2f, paint, light = 1.15f)
        vertex(x + size, y + size * 0.3f, z, 0.7f, 0.2f, 0.6f, paint, light = 0.8f)
        vertex(x, y - size * 1.2f, z + size * 0.5f, 0f, -0.2f, 0.95f, paint, light = 0.6f)
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first, first + 2, first + 3)
    }

    fun bush(x: Float, y: Float, z: Float, size: Float, paint: Paint, random: Random) =
        crown(x, y - size * 0.3f, z, size, size * 1.5f, 5, paint, random.nextFloat() * 6f, random, rings = 2)

    /** Leafy lump, uneven all around, darker below and in its hollows. Its normals are nearly those of a ball, which makes it look soft.
     *  @param rings Of points between its foot and its top */
    private fun crown(x: Float, y: Float, z: Float, radius: Float, height: Float, sides: Int, paint: Paint, turn: Float, random: Random, lean: Float = 0f, rings: Int = 3) {
        reserve(sides * (rings + 1) + 1)
        val first = writer.vertexCount
        // The top is not above the middle
        val leanX = if (lean == 0f) 0f else (random.nextFloat() - 0.5f) * 2 * lean * radius
        val leanZ = if (lean == 0f) 0f else (random.nextFloat() - 0.5f) * 2 * lean * radius
        val each = rings + 1
        for (i in 0 until sides) {
            val angle = turn + 2 * PI.toFloat() * (i + 0.35f * (random.nextFloat() - 0.5f)) / sides
            val nx = cos(angle)
            val nz = sin(angle)
            val bulge = radius * (0.80f + random.nextFloat() * 0.36f)
            for (ring in 0..rings) {
                val up = if (rings == 3) CROWN_UP[ring] else CROWN_UP_LOW[ring]
                val wide = if (rings == 3) CROWN_WIDTH[ring] else CROWN_WIDTH_LOW[ring]
                // Boughs that come forward or stay behind
                val bough = if (ring == 0) 0f else random.nextFloat() - 0.5f
                val out = bulge * wide * (1 + 0.26f * bough)
                val rise = 1.30f * up - 0.50f
                val flat = sqrt(1f - (rise * rise).coerceAtMost(0.96f))
                vertex(
                    x + leanX * up + nx * out, y + height * (up + 0.10f * (random.nextFloat() - 0.5f) * (if (ring == 0) 0f else 1f)), z + leanZ * up + nz * out,
                    nx * flat, rise, nz * flat, paint, paint.sway * up, light = (0.44f + 0.66f * smoothStep(0f, 0.85f, up)) * (1 + 0.34f * bough)
                )
            }
        }
        val top = vertex(x + leanX, y + height, z + leanZ, 0f, 1f, 0f, paint.shade(1.12f), paint.sway)
        val middle = y + height * 0.45f
        for (i in 0 until sides) {
            val a = first + i * each
            val b = first + (i + 1) % sides * each
            for (ring in 0 until rings) {
                writer.outerTriangle(a + ring, a + ring + 1, b + ring, x, middle, z, isFar = false)
                writer.outerTriangle(b + ring, a + ring + 1, b + ring + 1, x, middle, z, isFar = false)
            }
            writer.outerTriangle(a + rings, top, b + rings, x, middle, z, isFar = false)
            // From afar, and that is from above, a leafy tent will do
            writer.outerTriangle(a + 1, top, b + 1, x, y, z, isNear = false)
        }
    }

    fun palm(x: Float, y: Float, z: Float, size: Float, turn: Float) {
        cast(x + ShadowCasters.DIRECTION_X * size * 0.6f, z + ShadowCasters.DIRECTION_Z * size * 0.6f, size * 0.24f, size * 0.2f)
        // The trunk bends a little to one side
        val tipX = x + cos(turn * 3f) * size * 0.10f
        val tipZ = z + sin(turn * 3f) * size * 0.06f
        val top = y + size * 0.84f
        trunk(x, y - 0.02f, z, size * 0.042f, tipX, top + size * 0.03f, tipZ, size * 0.026f)
        val fronds = 7
        reserve(fronds * 6)
        for (i in 0 until fronds) {
            val vary = sin(turn * 11f + i * 4.1f)
            val angle = turn + (i + 0.22f * vary) * 2 * PI.toFloat() / fronds
            val dx = cos(angle)
            val dz = sin(angle)
            // Every other one is old and hangs lower
            val isOld = i % 2 == 1
            val reach = size * (0.50f + 0.06f * vary)
            val arch = size * (if (isOld) 0.02f else 0.13f)
            val droop = size * (if (isOld) 0.30f else 0.12f)
            val half = size * 0.058f
            val leaf = if (isOld) PALM.shade(0.74f) else PALM.shade(1f + 0.14f * vary)
            // A fold along the middle: one half of each frond is in the light, the other is not
            val first = vertex(tipX, top + size * 0.02f, tipZ, dx * 0.3f, 0.95f, dz * 0.3f, leaf, 0.5f, light = 0.55f)
            val midX = tipX + dx * reach * 0.52f
            val midZ = tipZ + dz * reach * 0.52f
            vertex(midX, top + arch, midZ, dx * 0.3f, 0.95f, dz * 0.3f, leaf, 0.8f, light = 1.24f)
            vertex(midX - dz * half, top + arch - half * 0.8f, midZ + dx * half, dx * 0.2f - dz * 0.6f, 0.7f, dz * 0.2f + dx * 0.6f, leaf, 0.8f, light = 0.86f)
            vertex(midX + dz * half, top + arch - half * 0.8f, midZ - dx * half, dx * 0.2f + dz * 0.6f, 0.7f, dz * 0.2f - dx * 0.6f, leaf, 0.8f, light = 0.86f)
            vertex(tipX + dx * reach, top + arch - droop, tipZ + dz * reach, dx * 0.6f, 0.8f, dz * 0.6f, leaf, 1f, light = 0.96f)
            writer.nearTriangle(first, first + 1, first + 2)
            writer.nearTriangle(first, first + 3, first + 1)
            writer.nearTriangle(first + 1, first + 4, first + 2)
            writer.nearTriangle(first + 1, first + 3, first + 4)
            if (isOld) continue
            writer.farTriangle(first, first + 2, first + 4)
            writer.farTriangle(first, first + 4, first + 3)
        }
    }

    /** Three-sided and without ends, for trunks that only few pixels show */
    private fun trunk(x0: Float, y0: Float, z0: Float, r0: Float, x1: Float, y1: Float, z1: Float, r1: Float) {
        reserve(6)
        val first = writer.vertexCount
        for (i in 0 until 3) {
            // One edge towards the player
            val angle = (i * 2 + 0.75f) * PI.toFloat() / 1.5f / 2
            val nx = cos(angle)
            val nz = sin(angle)
            vertex(x0 + nx * r0, y0, z0 + nz * r0, nx, 0.2f, nz, PALM_TRUNK, light = 0.70f)
            vertex(x1 + nx * r1, y1, z1 + nz * r1, nx, 0.2f, nz, PALM_TRUNK)
        }
        for (i in 0 until 3) {
            val a = first + i * 2
            val b = first + (i + 1) % 3 * 2
            writer.outerTriangle(a, a + 1, b, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
            writer.outerTriangle(b, a + 1, b + 1, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        }
    }

    /** Upright sheet facing the viewer, given by its middle line and the way from there to its edge */
    fun sheet(x0: Float, y0: Float, x1: Float, y1: Float, sideX: Float, sideY: Float, z: Float, paint: Paint) {
        reserve(4)
        val first = writer.vertexCount
        vertex(x0, y0, z, -0.3f, 0.3f, 0.9f, paint)
        vertex(x1, y1, z, -0.3f, 0.3f, 0.9f, paint)
        vertex(x1 + sideX, y1 + sideY, z, -0.3f, 0.3f, 0.9f, paint)
        vertex(x0 + sideX, y0 + sideY, z, -0.3f, 0.3f, 0.9f, paint)
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first, first + 2, first + 3)
    }

    /** Round bar between two points, each with its own thickness and colour: limbs, necks, bodies */
    fun tube(x0: Float, y0: Float, z0: Float, r0: Float, x1: Float, y1: Float, z1: Float, r1: Float, sides: Int, from: Paint, to: Paint = from) {
        reserve(sides * 2 + 2)
        val length = sqrt((x1 - x0) * (x1 - x0) + (y1 - y0) * (y1 - y0) + (z1 - z0) * (z1 - z0)).coerceAtLeast(0.0001f)
        val ax = (x1 - x0) / length
        val ay = (y1 - y0) / length
        val az = (z1 - z0) / length
        // Two directions across it; the helper must not run along it
        val hx = if (abs(ay) > 0.9f) 1f else 0f
        val hy = 1f - hx
        var ux = -az * hy
        var uy = az * hx
        var uz = ax * hy - ay * hx
        val across = sqrt(ux * ux + uy * uy + uz * uz)
        ux /= across
        uy /= across
        uz /= across
        val vx = ay * uz - az * uy
        val vy = az * ux - ax * uz
        val vz = ax * uy - ay * ux
        val first = writer.vertexCount
        for (i in 0 until sides) {
            val angle = 2 * PI.toFloat() * i / sides
            val nx = ux * cos(angle) + vx * sin(angle)
            val ny = uy * cos(angle) + vy * sin(angle)
            val nz = uz * cos(angle) + vz * sin(angle)
            // Darker underneath
            val shade = 0.82f + 0.18f * ny
            vertex(x0 + nx * r0, y0 + ny * r0, z0 + nz * r0, nx, ny, nz, from, light = shade)
            vertex(x1 + nx * r1, y1 + ny * r1, z1 + nz * r1, nx, ny, nz, to, light = shade)
        }
        val start = vertex(x0 - ax * r0 * 0.5f, y0 - ay * r0 * 0.5f, z0 - az * r0 * 0.5f, -ax, -ay, -az, from)
        val end = vertex(x1 + ax * r1 * 0.5f, y1 + ay * r1 * 0.5f, z1 + az * r1 * 0.5f, ax, ay, az, to)
        for (i in 0 until sides) {
            val a = first + i * 2
            val b = first + (i + 1) % sides * 2
            val midX = (x0 + x1) / 2
            val midY = (y0 + y1) / 2
            val midZ = (z0 + z1) / 2
            writer.outerTriangle(a, a + 1, b, midX, midY, midZ)
            writer.outerTriangle(b, a + 1, b + 1, midX, midY, midZ)
            writer.outerTriangle(start, a, b, midX, midY, midZ)
            writer.outerTriangle(end, b + 1, a + 1, midX, midY, midZ)
        }
    }

    /** What fire has left of a tree */
    fun snag(x: Float, y: Float, z: Float, height: Float, paint: Paint, random: Random) {
        cast(x, z, 0.03f, height)
        val leanX = (random.nextFloat() - 0.5f) * 0.35f * height
        val leanZ = (random.nextFloat() - 0.5f) * 0.25f * height
        tube(x, y - 0.02f, z, height * 0.075f, x + leanX, y + height, z + leanZ, height * 0.014f, 4, paint.shade(0.8f), paint.shade(1.25f))
        val branches = 2 + random.nextInt(3)
        for (i in 0 until branches) {
            val t = 0.40f + 0.45f * i / branches
            val angle = random.nextFloat() * 2 * PI.toFloat()
            val reach = height * (0.18f + 0.20f * random.nextFloat())
            val fromX = x + leanX * t
            val fromZ = z + leanZ * t
            tube(fromX, y + height * t, fromZ, height * 0.030f, fromX + cos(angle) * reach, y + height * t + reach * 0.75f, fromZ + sin(angle) * reach * 0.8f, height * 0.006f, 3, paint, paint.shade(1.3f))
        }
    }

    fun boulder(x: Float, y: Float, z: Float, size: Float, paint: Paint, random: Random) {
        cast(x, z, size * 0.5f, size * 0.5f)
        // Broken, but worn: edges between its faces, no two sides alike
        val sides = 6
        val stone = paint.with(Paint.STONE)
        reserve(sides * 2 + 1)
        val first = writer.vertexCount
        val turn = random.nextFloat() * 6f
        val long = 0.75f + random.nextFloat() * 0.5f
        for (i in 0 until sides) {
            val angle = turn + 2 * PI.toFloat() * (i + 0.5f * random.nextFloat()) / sides
            val nx = cos(angle)
            val nz = sin(angle)
            val reach = size * (0.50f + 0.24f * random.nextFloat())
            val shoulder = reach * (0.55f + 0.30f * random.nextFloat())
            vertex(x + nx * reach * long, y - size * 0.12f, z + nz * reach, nx * 0.95f, 0.1f, nz * 0.95f, stone, light = 0.55f)
            vertex(x + nx * shoulder * long, y + size * (0.30f + 0.28f * random.nextFloat()), z + nz * shoulder, nx * 0.75f, 0.65f, nz * 0.75f, stone, light = 0.86f + 0.24f * random.nextFloat())
        }
        val top = vertex(x + size * 0.1f, y + size * (0.52f + 0.14f * random.nextFloat()), z, 0f, 1f, 0f, stone.shade(1.12f))
        for (i in 0 until sides) {
            val a = first + i * 2
            val b = first + (i + 1) % sides * 2
            writer.outerTriangle(a, a + 1, b, x, y, z)
            writer.outerTriangle(b, a + 1, b + 1, x, y, z)
            writer.outerTriangle(a + 1, top, b + 1, x, y, z)
        }
    }

    private val outline = FloatArray(3 * 13)
    private val face = FloatArray(4 * 3)

    /** A flat face between places in [outline], facing away from ([x], [z]). Give the last one twice for a triangle. */
    private fun facet(a: Int, b: Int, c: Int, d: Int, x: Float, y: Float, z: Float, paint: Paint) {
        val o = outline
        val ux = o[b * 3] - o[a * 3]; val uy = o[b * 3 + 1] - o[a * 3 + 1]; val uz = o[b * 3 + 2] - o[a * 3 + 2]
        val vx = o[c * 3] - o[a * 3]; val vy = o[c * 3 + 1] - o[a * 3 + 1]; val vz = o[c * 3 + 2] - o[a * 3 + 2]
        var nx = uy * vz - uz * vy
        var ny = uz * vx - ux * vz
        var nz = ux * vy - uy * vx
        val outwards = nx * (o[a * 3] - x) + ny * (o[a * 3 + 1] - y) + nz * (o[a * 3 + 2] - z)
        val length = sqrt(nx * nx + ny * ny + nz * nz).coerceAtLeast(0.000001f) * (if (outwards < 0) -1 else 1)
        nx /= length
        ny /= length
        nz /= length
        for ((i, corner) in intArrayOf(a, b, c, d).withIndex()) for (axis in 0..2) face[i * 3 + axis] = o[corner * 3 + axis]
        quad(face, 0, 1, 2, 3, nx, ny, nz, paint)
    }

    private fun point(index: Int, x: Float, y: Float, z: Float) {
        outline[index * 3] = x
        outline[index * 3 + 1] = y
        outline[index * 3 + 2] = z
    }

    /** A broken piece of rock with flat faces and a slanting top. [veins] show on some of them. */
    fun rock(x: Float, y: Float, z: Float, size: Float, height: Float, paint: Paint, random: Random, veins: Paint? = null) {
        cast(x, z, size * 0.5f, height)
        val stone = paint.with(Paint.STONE)
        val turn = random.nextFloat() * 6f
        val slantX = (random.nextFloat() - 0.5f) * 0.9f
        val slantZ = (random.nextFloat() - 0.5f) * 0.9f
        for (i in 0 until ROCK_SIDES) {
            val angle = turn + 2 * PI.toFloat() * (i + random.nextFloat() * 0.5f) / ROCK_SIDES
            val reach = size * (0.42f + random.nextFloat() * 0.2f)
            val narrow = 0.48f + random.nextFloat() * 0.3f
            val dx = cos(angle) * reach
            val dz = sin(angle) * reach
            point(i, x + dx, y - 0.03f, z + dz)
            point(ROCK_SIDES + i, x + dx * narrow, y + height * 0.85f + dx * narrow * slantX + dz * narrow * slantZ, z + dz * narrow)
        }
        reserve(ROCK_SIDES * 4 + 4 * (ROCK_SIDES - 2))
        val vein = random.nextInt(ROCK_SIDES)
        for (i in 0 until ROCK_SIDES) {
            val next = (i + 1) % ROCK_SIDES
            val isVein = veins != null && (i - vein + ROCK_SIDES) % ROCK_SIDES % 2 == 0
            facet(i, next, ROCK_SIDES + next, ROCK_SIDES + i, x, y, z, if (isVein) veins!! else stone.shade(0.88f + random.nextFloat() * 0.2f))
        }
        val lid = stone.shade(1.10f)
        for (i in 1 until ROCK_SIDES - 1) facet(ROCK_SIDES, ROCK_SIDES + i, ROCK_SIDES + i + 1, ROCK_SIDES + i + 1, x, y, z, lid)
    }

    /** A six-sided crystal with a pointed end, leaning towards ([leanX], [leanZ]) */
    fun crystal(x: Float, y: Float, z: Float, radius: Float, length: Float, leanX: Float, leanZ: Float, paint: Paint) {
        val sides = 6
        val shoulder = 0.70f
        for (i in 0 until sides) {
            val angle = PI.toFloat() * i / 3
            point(i, x + cos(angle) * radius, y - 0.02f, z + sin(angle) * radius)
            point(sides + i, x + leanX * length * shoulder + cos(angle) * radius * 0.9f, y + length * shoulder, z + leanZ * length * shoulder + sin(angle) * radius * 0.9f)
        }
        point(sides * 2, x + leanX * length, y + length, z + leanZ * length)
        reserve(sides * 8)
        for (i in 0 until sides) {
            val next = (i + 1) % sides
            // Light caught in some faces more than in others
            val glint = paint.shade(if (i % 2 == 0) 0.80f else 1.16f)
            facet(i, next, sides + next, sides + i, x + leanX * length * 0.35f, y, z + leanZ * length * 0.35f, glint)
            facet(sides + i, sides + next, sides * 2, sides * 2, x + leanX * length * 0.5f, y, z + leanZ * length * 0.5f, glint.shade(1.18f))
        }
    }

    /** A flat, dark pool that mirrors the sky towards its far side, with a film of colours on it */
    fun slick(x: Float, y: Float, z: Float, width: Float, depth: Float, random: Random) {
        val sides = 16
        reserve(sides * 2 + 1)
        val middle = vertex(x, y, z, 0f, 1f, 0f, Paint(0.05f, 0.05f, 0.06f))
        val first = middle + 1
        for (i in 0 until sides) {
            val angle = 2 * PI.toFloat() * i / sides
            val reach = 0.90f + 0.16f * random.nextFloat()
            val far = 0.5f - 0.5f * sin(angle)
            val film = SHEEN[(i * 5 / sides) % SHEEN.size]
            vertex(x + cos(angle) * width * 0.55f, y, z + sin(angle) * depth * 0.55f, 0f, 1f, 0f, Paint(0.08f, 0.08f, 0.10f).towards(film, 0.16f + 0.34f * far))
            vertex(x + cos(angle) * width * reach, y, z + sin(angle) * depth * reach, 0f, 1f, 0f, Paint(0.06f, 0.055f, 0.06f).towards(SKY, 0.30f * far * far))
        }
        for (i in 0 until sides) {
            val a = first + i * 2
            val b = first + (i + 1) % sides * 2
            writer.triangle(middle, a, b)
            writer.triangle(a, a + 1, b)
            writer.triangle(b, a + 1, b + 1)
        }
    }

    /** The long back of a whale at the surface, and behind it the tail lifted out of the water */
    fun whale(x: Float, z: Float, size: Float, turn: Float, paint: Paint) {
        val aheadX = cos(turn); val aheadZ = -sin(turn)
        val rings = 9
        val around = 6
        reserve(rings * (around + 1) + 14)
        val first = writer.vertexCount
        for (ring in 0 until rings) {
            val t = ring / (rings - 1f) // from the head to the root of the tail
            val girth = (sin(PI.toFloat() * (0.06f + 0.94f * t).pow(0.62f))).coerceAtLeast(0.04f)
            val along = size * (0.5f - t)
            for (k in 0..around) {
                val angle = PI.toFloat() * k / around
                val across = cos(angle) * girth * size * 0.13f
                val up = sin(angle)
                // The pale belly shines through where it meets the water
                vertex(
                    x + aheadX * along - aheadZ * across, -0.035f * size + up * girth * size * 0.155f, z + aheadZ * along + aheadX * across,
                    -aheadZ * cos(angle), up, aheadX * cos(angle), paint.shade(if (up < 0.3f) 1.35f else 0.90f + 0.18f * up)
                )
            }
        }
        for (ring in 0 until rings - 1) for (k in 0 until around) {
            val a = first + ring * (around + 1) + k
            val b = a + around + 1
            writer.triangle(a, a + 1, b)
            writer.triangle(b, a + 1, b + 1)
        }
        // The fin, small and far back
        fin(x - aheadX * size * 0.12f, size * 0.095f, z - aheadZ * size * 0.12f, -aheadX, -aheadZ, size * 0.075f, size * 0.055f, paint.shade(0.85f))
        // The tail: a stalk and its two lobes
        val tailX = x - aheadX * size * 0.68f; val tailZ = z - aheadZ * size * 0.68f
        val top = size * 0.24f
        for (side in intArrayOf(-1, 1)) {
            val outX = 0.92f * side; val outZ = 0.38f * side // turned so that its shape shows
            val dark = paint.shade(if (side < 0) 0.82f else 1.05f)
            val a = vertex(tailX - outX * size * 0.02f, -0.02f, tailZ - outZ * size * 0.02f, outX * 0.4f, 0.6f, 0.7f, dark)
            vertex(tailX + outX * size * 0.05f, -0.02f, tailZ + outZ * size * 0.05f, outX * 0.4f, 0.6f, 0.7f, dark)
            vertex(tailX + outX * size * 0.035f, top * 0.62f, tailZ + outZ * size * 0.035f, outX * 0.4f, 0.6f, 0.7f, dark)
            vertex(tailX + outX * size * 0.22f, top * 1.12f, tailZ + outZ * size * 0.22f, outX * 0.4f, 0.6f, 0.7f, dark.shade(1.2f))
            vertex(tailX + outX * size * 0.10f, top * 1.06f, tailZ + outZ * size * 0.10f, outX * 0.4f, 0.6f, 0.7f, dark.shade(1.1f))
            vertex(tailX, top * 0.90f, tailZ, 0f, 0.6f, 0.7f, dark)
            writer.triangle(a, a + 1, a + 2)
            writer.triangle(a, a + 2, a + 5)
            writer.triangle(a + 5, a + 2, a + 4)
            writer.triangle(a + 2, a + 3, a + 4)
        }
    }

    private fun fin(x: Float, y: Float, z: Float, backX: Float, backZ: Float, length: Float, height: Float, paint: Paint) {
        val a = vertex(x, y, z, 0f, 0.6f, 0.7f, paint)
        vertex(x + backX * length, y - height * 0.2f, z + backZ * length, 0f, 0.6f, 0.7f, paint)
        vertex(x + backX * length, y + height, z + backZ * length, 0f, 0.6f, 0.7f, paint)
        writer.triangle(a, a + 1, a + 2)
    }

    fun boat(x: Float, y: Float, z: Float, size: Float, turn: Float) {
        box(x, y - size * 0.05f, z, size, size * 0.2f, size * 0.34f, turn, Paint(0.45f, 0.30f, 0.18f), Paint(0.60f, 0.44f, 0.28f))
        gable(x, y + size * 0.15f, z, size * 0.06f, size * 0.85f, size * 0.62f, turn + 0.3f, Paint(0.93f, 0.89f, 0.78f), Paint(0.93f, 0.89f, 0.78f))
    }

    companion object {
        private const val FLOATS_PER_VERTEX = 5
        private const val NORMAL_AT = 3
        private const val ROCK_SIDES = 5
        private const val COLOR_AT = 4
        private val SKY = Paint(0.62f, 0.72f, 0.82f)
        private val SHEEN = arrayOf(Paint(0.42f, 0.30f, 0.56f), Paint(0.24f, 0.48f, 0.56f), Paint(0.56f, 0.50f, 0.26f), Paint(0.52f, 0.30f, 0.40f), Paint(0.26f, 0.38f, 0.60f))
        val TRUNK = Paint(0.36f, 0.26f, 0.17f)
        val PALM = Paint(0.33f, 0.47f, 0.18f, grain = Paint.NEEDLES)
        private val PALM_TRUNK = Paint(0.50f, 0.41f, 0.29f)
        /** Outline of a crown from its foot to its shoulder: height and width as parts of the whole */
        private val CROWN_UP = floatArrayOf(0f, 0.30f, 0.62f, 0.87f)
        private val CROWN_WIDTH = floatArrayOf(0.56f, 1f, 0.90f, 0.54f)
        /** The same with fewer points */
        private val CROWN_UP_LOW = floatArrayOf(0f, 0.36f, 0.78f)
        private val CROWN_WIDTH_LOW = floatArrayOf(0.56f, 1f, 0.72f)
        private val SNOW = Paint(0.88f, 0.91f, 0.95f)
        /** Also in the shader */
        private const val MAX_PLANT_HEIGHT = 1.275f
    }
}

/** Ribbons that follow the relief: borders, roads, ploughed fields */
internal class DecalBuilder(private val field: TerrainField, private val grid: HexGrid3D) {
    private val writer = MeshWriter(4).also { it.hasFarView = true }
    private val sample = TerrainField.Sample()
    val indexCount get() = writer.indexCount
    val farIndexCount get() = writer.farIndexCount

    fun keepFarOnly() = writer.keepFarOnly()

    /** The end of it: nothing is left here afterwards */
    fun release() = writer.release()
    fun toMesh(): PropMesh? = writer.toMesh(MeshWriter.position(), MeshWriter.bytes("a_color"))?.let { PropMesh(it, writer.indexCount, writer.farIndexCount) }.also { writer.release() }

    private fun vertex(tile: Int, localX: Float, localZ: Float, color: Float) {
        val x = grid.x[tile] + localX
        val z = grid.z[tile] + localZ
        writer.put(x)
        writer.put(field.surfaceHeight(tile, x, z, sample) + 0.012f)
        writer.put(z)
        writer.put(color)
    }

    /**
     *  Ribbon between two edges, each given by its start and end relative to the tile's centre
     *  @param colorA Packed colour along the first edge
     */
    fun ribbon(
        tile: Int, steps: Int, colorA: Float, colorB: Float,
        ax0: Float, az0: Float, ax1: Float, az1: Float,
        bx0: Float, bz0: Float, bx1: Float, bz1: Float
    ) {
        if (!writer.hasRoomFor((steps + 1) * 2)) return
        val first = writer.vertexCount
        for (i in 0..steps) {
            val t = i / steps.toFloat()
            vertex(tile, mix(ax0, ax1, t), mix(az0, az1, t), colorA)
            vertex(tile, mix(bx0, bx1, t), mix(bz0, bz1, t), colorB)
        }
        for (i in 0 until steps) {
            val a = first + i * 2
            writer.nearTriangle(a, a + 1, a + 2)
            writer.nearTriangle(a + 1, a + 3, a + 2)
        }
        val last = first + steps * 2
        writer.farTriangle(first, first + 1, last)
        writer.farTriangle(first + 1, last + 1, last)
    }

    private val place = FloatArray(2)

    /** Several ribbons side by side along a line of [count] points
     *  @param colors Packed, one for each of the [columns] across
     *  @param farStep,farColumns Which of them are enough from high above
     *  @param where Sets a point's place relative to the tile's centre */
    inline fun band(tile: Int, count: Int, columns: Int, colors: FloatArray, farStep: Int = 1, farColumns: IntArray = IntArray(columns) { it }, where: (i: Int, column: Int, place: FloatArray) -> Unit) {
        if (!writer.hasRoomFor(count * columns)) return
        val first = writer.vertexCount
        for (i in 0 until count) for (column in 0 until columns) {
            where(i, column, place)
            vertex(tile, place[0], place[1], colors[column])
        }
        for (i in 0 until count - 1) for (column in 0 until columns - 1) {
            val a = first + i * columns + column
            writer.nearTriangle(a, a + 1, a + columns)
            writer.nearTriangle(a + 1, a + columns + 1, a + columns)
        }
        for (i in 0 until count - 1 step farStep) for (k in 0 until farColumns.size - 1) {
            val a = first + i * columns + farColumns[k]
            val b = first + i * columns + farColumns[k + 1]
            val ahead = (min(count - 1, i + farStep) - i) * columns
            writer.farTriangle(a, b, a + ahead)
            writer.farTriangle(b, b + ahead, a + ahead)
        }
    }

    /** Round patch that follows the relief, from the colour in its middle to the one at its rim. Most of the change happens near the rim. */
    fun disc(tile: Int, localX: Float, localZ: Float, radius: Float, inner: Float, rim: Float) {
        val sides = 18
        if (!writer.hasRoomFor(sides * 3 + 1)) return
        val first = writer.vertexCount
        vertex(tile, localX, localZ, inner)
        for (i in 0 until sides) {
            val angle = 2 * PI.toFloat() * i / sides
            for (ring in 1..3) {
                val at = radius * (if (ring == 1) 0.42f else if (ring == 2) 0.78f else 1f)
                vertex(tile, localX + cos(angle) * at, localZ + sin(angle) * at, if (ring == 3) rim else inner)
            }
        }
        for (i in 0 until sides) {
            val a = first + 1 + i * 3
            val b = first + 1 + (i + 1) % sides * 3
            writer.nearTriangle(first, a, b)
            for (ring in 0..1) {
                writer.nearTriangle(a + ring, a + ring + 1, b + ring)
                writer.nearTriangle(b + ring, a + ring + 1, b + ring + 1)
            }
            if (i % 2 == 0) writer.farTriangle(first, a + 2, first + 1 + (i + 2) % sides * 3 + 2)
        }
    }

    /** Ragged patch that fades towards its edge, for what grows or was spilled */
    fun blot(tile: Int, localX: Float, localZ: Float, radius: Float, inner: Float, rim: Float, random: Random) {
        val sides = 9
        if (!writer.hasRoomFor(sides * 2 + 1)) return
        val first = writer.vertexCount
        vertex(tile, localX, localZ, inner)
        val turn = random.nextFloat() * 6f
        for (i in 0 until sides) {
            val angle = turn + 2 * PI.toFloat() * i / sides
            val at = radius * (0.40f + 0.75f * random.nextFloat())
            vertex(tile, localX + cos(angle) * at * 0.62f, localZ + sin(angle) * at * 0.62f, inner)
            vertex(tile, localX + cos(angle) * (at + radius * 0.35f), localZ + sin(angle) * (at + radius * 0.35f), rim)
        }
        for (i in 0 until sides) {
            val a = first + 1 + i * 2
            val b = first + 1 + (i + 1) % sides * 2
            writer.nearTriangle(first, a, b)
            writer.nearTriangle(a, a + 1, b)
            writer.nearTriangle(b, a + 1, b + 1)
            if (i % 3 != 2) continue
            // Three thirds of it, from the middle to the rim
            writer.farTriangle(first, first + 1 + (i - 2) * 2 + 1, a + 1)
            writer.farTriangle(first, a + 1, first + 1 + (i + 1) % sides * 2 + 1)
        }
    }

    /** Band along a line, between two distances to its left (negative) or right, each side with its own packed colour */
    fun path(tile: Int, xs: FloatArray, zs: FloatArray, from: Float, to: Float, colorFrom: Float, colorTo: Float) {
        if (!writer.hasRoomFor(xs.size * 2)) return
        val first = writer.vertexCount
        for (i in xs.indices) {
            val before = max(0, i - 1)
            val after = min(xs.size - 1, i + 1)
            val dx = xs[after] - xs[before]
            val dz = zs[after] - zs[before]
            val length = sqrt(dx * dx + dz * dz).coerceAtLeast(0.0001f)
            vertex(tile, xs[i] - dz / length * from, zs[i] + dx / length * from, colorFrom)
            vertex(tile, xs[i] - dz / length * to, zs[i] + dx / length * to, colorTo)
        }
        for (i in 0 until xs.size - 1) {
            val a = first + i * 2
            writer.triangle(a, a + 1, a + 2)
            writer.triangle(a + 1, a + 3, a + 2)
        }
    }

    /** Straight strip of constant width */
    fun strip(tile: Int, x0: Float, z0: Float, x1: Float, z1: Float, width: Float, color: Float, steps: Int) {
        val length = sqrt((x1 - x0) * (x1 - x0) + (z1 - z0) * (z1 - z0))
        val sideX = -(z1 - z0) / length * width / 2
        val sideZ = (x1 - x0) / length * width / 2
        ribbon(tile, steps, color, color, x0 - sideX, z0 - sideZ, x1 - sideX, z1 - sideZ, x0 + sideX, z0 + sideZ, x1 + sideX, z1 + sideZ)
    }
}

/** Arrows arching over the land from tile to tile */
internal class ArrowBuilder(private val field: TerrainField, private val grid: HexGrid3D) : Disposable {
    private val sample = TerrainField.Sample()
    private val writer = MeshWriter(4)
    private var reused: Mesh? = null
    /** `null` if there is nothing to draw */
    val mesh get() = reused?.takeIf { writer.indexCount > 0 }

    fun begin() = writer.clear()

    /** @param referenceX Draw the copy of the world nearest to this */
    fun add(from: Int, to: Int, color: Color, referenceX: Float) {
        val x0 = grid.wrapNear(grid.x[from], referenceX)
        val x1 = grid.wrapNear(grid.x[to], x0)
        val z0 = grid.z[from]
        val z1 = grid.z[to]
        val length = sqrt((x1 - x0) * (x1 - x0) + (z1 - z0) * (z1 - z0))
        if (length < 0.1f || !writer.hasRoomFor(2 * STEPS + 5)) return
        val y0 = field.groundHeight(from, sample) + 0.10f
        val y1 = field.groundHeight(to, sample) + 0.10f
        val rise = min(0.22f * length, 1.2f)
        val dirX = (x1 - x0) / length
        val dirZ = (z1 - z0) / length
        val headStart = 1 - min(0.45f, HEAD_LENGTH / length)

        fun vertex(t: Float, side: Float, alpha: Float) {
            writer.put(mix(x0, x1, t) - dirZ * side)
            writer.put(mix(y0, y1, t) + rise * 4 * t * (1 - t))
            writer.put(mix(z0, z1, t) + dirX * side)
            writer.put(MeshWriter.packBytes(color.r, color.g, color.b, color.a * alpha))
        }
        val first = writer.vertexCount
        for (step in 0..STEPS) {
            val t = step / STEPS.toFloat() * headStart
            // Fades in from where it starts
            val alpha = min(1f, 0.25f + t * 2)
            vertex(t, -HALF_WIDTH, alpha)
            vertex(t, HALF_WIDTH, alpha)
        }
        for (step in 0 until STEPS) {
            val a = first + step * 2
            writer.triangle(a, a + 1, a + 2)
            writer.triangle(a + 1, a + 3, a + 2)
        }
        val head = writer.vertexCount
        vertex(headStart, -HALF_WIDTH * 2.6f, 1f)
        vertex(headStart, HALF_WIDTH * 2.6f, 1f)
        vertex(1f, 0f, 1f)
        writer.triangle(head, head + 1, head + 2)
    }

    /** An arrow or bullet in flight, as a short streak
     *  @param t How much of the way it has covered */
    fun addShot(x0: Float, y0: Float, z0: Float, x1: Float, y1: Float, z1: Float, t: Float, rise: Float, color: Color, size: Float = 1f) {
        if (!writer.hasRoomFor(4)) return
        val length = sqrt((x1 - x0) * (x1 - x0) + (z1 - z0) * (z1 - z0)).coerceAtLeast(0.1f)
        val sideX = -(z1 - z0) / length * SHOT_HALF_WIDTH * size
        val sideZ = (x1 - x0) / length * SHOT_HALF_WIDTH * size
        val packed = MeshWriter.packBytes(color.r, color.g, color.b, color.a)
        val first = writer.vertexCount
        for (at in floatArrayOf(t, (t + SHOT_LENGTH * size / length).coerceAtMost(1f))) for (side in intArrayOf(-1, 1)) {
            writer.put(mix(x0, x1, at) + sideX * side)
            writer.put(mix(y0, y1, at) + rise * length * at * (1 - at))
            writer.put(mix(z0, z1, at) + sideZ * side)
            writer.put(packed)
        }
        writer.triangle(first, first + 1, first + 2)
        writer.triangle(first + 1, first + 3, first + 2)
    }

    fun finish() {
        if (writer.indexCount > 0) reused = writer.refill(reused) { arrayOf(MeshWriter.position(), MeshWriter.bytes("a_color")) }
    }

    override fun dispose() {
        reused?.dispose()
        reused = null
    }

    companion object {
        private const val STEPS = 12
        private const val HALF_WIDTH = 0.055f
        private const val HEAD_LENGTH = 0.34f
        private const val SHOT_HALF_WIDTH = 0.018f
        private const val SHOT_LENGTH = 0.34f
    }
}
