package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.badlogic.gdx.utils.NumberUtils
import com.unciv.ui.screens.worldscreen.worldmap.map3d.AmountAt
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DCamera
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.PropMesh
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowCasters
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowMask
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** Colours of one particular building. The order is that of the slots in tools/buildings3d/mesh.py. */
/** @param royal For the roofs of palaces
 *  @param usualWall,usualRoof What others are compared with: materials have a colour of their own, of which a house only differs a little */
internal class Tints(wall: Paint, roof: Paint, nation1: Paint, nation2: Paint, royal: Paint = roof, private val usualWall: Paint? = null, private val usualRoof: Paint? = null) {
    val paints = arrayOf(Paint(1f, 1f, 1f), wall, roof, dyed(nation1), dyed(nation2), royal, varied(wall, usualWall, 0.6f), varied(roof, usualRoof, 0.5f))

    /** The same under another roof, which is then the usual one: straw is not compared with tiles */
    fun under(roof: Paint) = Tints(paints[1], roof, paints[3], paints[4], paints[5], usualWall, null)

    /** With other colours of its materials, each `null` for what it has */
    fun colored(wall: Paint?, roof: Paint?): Tints {
        if (wall == null && roof == null) return this
        val result = Tints(paints[1], paints[2], paints[3], paints[4], paints[5], usualWall, usualRoof)
        wall?.let { result.paints[6] = it.shade(ownShade(paints[1])) }
        roof?.let { result.paints[7] = it.shade(ownShade(paints[2])) }
        return result
    }

    companion object {
        /** A little brighter or darker from house to house. Not as dark as the old colours are: its material has a brightness of its own. */
        private fun ownShade(paint: Paint) = 0.95f + 0.10f * ((paint.r + paint.g + paint.b) * 7f).mod(1f)

        private fun varied(paint: Paint, usual: Paint?, share: Float): Paint {
            if (usual == null) return (0.5f + 0.5f * (paint.r * 0.30f + paint.g * 0.59f + paint.b * 0.11f) / 0.85f).coerceIn(0.85f, 1.08f).let { Paint(it, it, it) }
            fun of(own: Float, other: Float) = (1f + share * (own / max(other, 0.1f) - 1f)).coerceIn(0.6f, 1.12f)
            return Paint(of(paint.r, usual.r), of(paint.g, usual.g), of(paint.b, usual.b))
        }
        /** Cloth and roof tiles in the open are never as pure as a colour on a screen. Bright ones lose more; what is grey already stays as it is, also when this is done twice, nearly. */
        private fun dyed(paint: Paint): Paint {
            val strongest = maxOf(paint.r, paint.g, paint.b)
            val purity = strongest - minOf(paint.r, paint.g, paint.b)
            if (purity < 0.45f) return paint
            val grey = paint.r * 0.30f + paint.g * 0.59f + paint.b * 0.11f
            return paint.towards(Paint(grey * 0.7f + 0.10f, grey * 0.7f + 0.095f, grey * 0.7f + 0.085f), 0.55f * (purity - 0.45f))
        }
        val PLAIN = Paint(1f, 1f, 1f).let { Tints(it, it, it, it) }
    }
}

/** Copies buildings into meshes: one draw call for all of a chunk, in three levels of detail. */
/** @param hasDetails Not needed where only the view from afar is ever drawn, and by far the larger part
 *  @param isDistant Only for the view from high above */
internal class BuildingBatch(private val shadows: ShadowCasters, private val hasDetails: Boolean = true, private val isDistant: Boolean = false) {
    private val near = Output()
    // Where there are no detailed ones, these are drawn from near as well, and from there all sides may be seen
    private val far = Output(isTrimmed = hasDetails)
    private val distant = Output(isTrimmed = hasDetails)
    /** How burnt everything added from now on looks, 0 to 1 */
    var charring = 0f
    /** How much of the height of everything added from now on is built already. Walls end level at that height, roofs are not on yet. */
    var rise = 1f

    /**
     *  @param turn Counterclockwise from above, in radians
     *  @param scaleX,scaleY,scaleZ Along the building's own width, height and depth
     *  @param isSmall Not worth drawing from afar
     *  @param standIn Drawn from afar instead, in the same size
     */
    /** What is covered with one strip of the atlas gets another: a bridge the paving of the road that leads over it, whatever that is in this country and age */
    class Cover(val from: Prefabs.Strip, val to: Prefabs.Strip)

    /** @param slope Rises by this along its x, while all that is upright stays upright: for bridges
     *  @param scaleZ Negative: mirrored */
    fun add(prefab: Prefab, x: Float, y: Float, z: Float, turn: Float, tints: Tints, scaleX: Float = 1f, scaleY: Float = scaleX, scaleZ: Float = scaleX, isSmall: Boolean = false, isCasting: Boolean = true, standIn: Prefab? = null, slope: Float = 0f, cover: Cover? = null) {
        if (hasDetails && !isDistant) near.copy(prefab.near, x, y, z, turn, tints, scaleX, scaleY, scaleZ, prefab.height * rise, slope, cover)
        if (standIn != null) {
            fun copyTo(output: Output, shape: Prefab.Shape) =
                output.copy(shape, x, y, z, turn, tints, scaleX * prefab.width / standIn.width, scaleY * prefab.height / standIn.height, scaleZ * prefab.depth / standIn.depth, standIn.height * rise)
            if (!isDistant) copyTo(far, standIn.far)
            copyTo(distant, standIn.distant)
        } else if (!isSmall) {
            if (!isDistant) far.copy(prefab.far, x, y, z, turn, tints, scaleX, scaleY, scaleZ, prefab.height * rise, slope, cover)
            // A few pixels at most
            if (max(prefab.width * scaleX, prefab.depth * scaleZ) > SMALLEST) distant.copy(prefab.distant, x, y, z, turn, tints, scaleX, scaleY, scaleZ, prefab.height * rise, slope, cover)
        }
        if (isCasting) cast(prefab, x, z, turn, scaleX, scaleY, scaleZ)
    }

    /** A shadow for something put together of pieces that were added without one */
    fun cast(x: Float, z: Float, radius: Float, height: Float) = shadows.add(x, z, radius, height)

    /** As one or two posts along its longer side */
    private fun cast(prefab: Prefab, x: Float, z: Float, turn: Float, scaleX: Float, scaleY: Float, scaleZ: Float) {
        val width = prefab.width * scaleX
        val depth = prefab.depth * scaleZ
        val radius = min(width, depth) * 0.42f
        val count = (max(width, depth) / min(width, depth) + 0.4f).toInt().coerceIn(1, 4)
        val reach = max(width, depth) - min(width, depth)
        val middleX = (prefab.minX + prefab.maxX) / 2 * scaleX
        val middleZ = (prefab.minZ + prefab.maxZ) / 2 * scaleZ
        for (i in 0 until count) {
            val along = if (count == 1) 0f else (i / (count - 1f) - 0.5f) * reach
            val localX = middleX + (if (width > depth) along else 0f)
            val localZ = middleZ + (if (width > depth) 0f else along)
            shadows.add(x + localX * cos(turn) + localZ * sin(turn), z - localX * sin(turn) + localZ * cos(turn), radius, prefab.height * scaleY * 0.85f * rise)
        }
    }

    /** In steps. Darkens what lies in the shadow of other things, where no [ShadowMap][com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowMap] does it */
    fun shade(mask: ShadowMask, groundAt: AmountAt, isFarOnly: Boolean = false): Sequence<Unit> = sequence {
        if (mask.isContactOnly) return@sequence
        for (output in if (isFarOnly) listOf(far, distant) else listOf(near, far, distant)) for (writer in output.writers) for (from in 0 until writer.vertexCount step SHADED_AT_ONCE)
            yield(output.shade(writer, from, min(from + SHADED_AT_ONCE, writer.vertexCount), mask, groundAt))
    }

    /** Triangles seen from near and from afar, and a number that changes with every detail */
    fun measure() = intArrayOf(near.triangles(), far.triangles(), near.fingerprint() * 31 + far.fingerprint())

    /** The detailed ones, made one by one */
    fun detailedMeshes(): Sequence<Mesh> = near.meshes()
    /** Gives back its memory without having made anything */
    fun release() { for (output in listOf(near, far, distant)) for (writer in output.writers) writer.release() }
    fun toFarMeshes() = far.toMeshes()
    fun toDistantMeshes() = distant.toMeshes()

    /** @param isTrimmed Without the faces that can never be seen, see [isEverSeen] */
    private inner class Output(private val isTrimmed: Boolean = false) {
        private var writer = MeshWriter(FLOATS_PER_VERTEX)
        private val full = ArrayList<MeshWriter>()

        fun copy(shape: Prefab.Shape, x: Float, y: Float, z: Float, turn: Float, tints: Tints, scaleX: Float, scaleY: Float, scaleZ: Float, top: Float, slope: Float = 0f, cover: Cover? = null) {
            val isMirrored = scaleZ < 0f
            if (!writer.hasRoomFor(shape.x.size)) {
                full.add(writer)
                writer = MeshWriter(FLOATS_PER_VERTEX)
            }
            val c = cos(turn)
            val s = sin(turn)
            val count = shape.x.size
            val corners = places(count * 3)
            for (i in 0 until count) {
                val localX = shape.x[i] * Prefab.UNIT * scaleX
                val localZ = shape.z[i] * Prefab.UNIT * scaleZ
                corners[i * 3] = x + localX * c + localZ * s
                corners[i * 3 + 1] = y + min(shape.y[i] * Prefab.UNIT, top) * scaleY + localX * slope
                corners[i * 3 + 2] = z - localX * s + localZ * c
            }
            // Where each of its points goes, or -1 if nothing that can be seen needs it
            val numbers = numbers(count)
            var kept = count
            val faces = shape.indices
            var faceCount = 0
            val seen = faces(faces.size)
            if (isTrimmed) {
                numbers.fill(-1, 0, count)
                kept = 0
            }
            for (face in faces.indices step 3) {
                if (isTrimmed && !isMirrored && !isEverSeen(corners, faces, face)) continue
                for (k in 0..2) {
                    // In a mirror corners go around the other way
                    val corner = faces[face + if (isMirrored) 2 - k else k].toInt() and 0xFFFF
                    seen[faceCount++] = corner
                    if (isTrimmed && numbers[corner] < 0) {
                        numbers[corner] = 0
                        kept++
                    }
                }
            }
            var next = writer.vertexCount
            val target = writer.reserve(kept * FLOATS_PER_VERTEX)
            var at = writer.reservedAt
            val bright = (1 - 0.72f * charring) / 127.5f / COLOR_RANGE
            for (i in 0 until count) {
                if (isTrimmed && numbers[i] < 0) continue
                numbers[i] = next++
                target[at] = corners[i * 3]
                target[at + 1] = corners[i * 3 + 1]
                target[at + 2] = corners[i * 3 + 2]
                val nx = shape.normalX[i] / 254f
                val nz = (if (isMirrored) -1 else 1) * shape.normalZ[i] / 254f
                val isCovered = cover != null && isWithin(cover.from, shape.uv[i])
                target[at + 3] = MeshWriter.packBytes(nx * c + nz * s + 0.5f, shape.normalY[i] / 254f + 0.5f, -nx * s + nz * c + 0.5f, (if (isCovered) cover!!.to.matter else shape.matter[i].toInt() and 0xFF) / 255f)
                // The upper half stays far below 0x7F80, so this is never read as "not a number", which some hardware would alter
                target[at + 4] = Float.fromBits(if (isCovered) moved(cover!!, shape.uv[i]) else shape.uv[i])
                // Where it ends for now there are joists and boards, whatever will be above
                val isOpen = shape.y[i] * Prefab.UNIT > top + 0.0005f
                val tint = if (isOpen) BOARDS else tints.paints[shape.slot[i].toInt()]
                val occlusion = (shape.occlusion[i].toInt() and 0xFF) / 255f
                target[at + 5] = if (isOpen) MeshWriter.packBytes(127f * bright * tint.r, 127f * bright * tint.g, 127f * bright * tint.b, occlusion)
                    else MeshWriter.packBytes((shape.red[i].toInt() and 0xFF) * bright * tint.r, (shape.green[i].toInt() and 0xFF) * bright * tint.g, (shape.blue[i].toInt() and 0xFF) * bright * tint.b, occlusion)
                if (isCovered) cover!!.to.tint?.let { target[at + 5] = MeshWriter.packBytes(it.r / COLOR_RANGE, it.g / COLOR_RANGE, it.b / COLOR_RANGE, occlusion) }
                at += FLOATS_PER_VERTEX
            }
            for (i in 0 until faceCount) writer.index(numbers[seen[i]])
        }

        fun shade(part: MeshWriter, from: Int, to: Int, mask: ShadowMask, groundAt: AmountAt) {
            var groundX = Float.NaN
            var groundZ = 0f
            var ground = 0f
            part.recolor(5, from, to, MeshWriter.Recoloring { x, y, z, first, vertices ->
                val normal = NumberUtils.floatToIntColor(vertices[first + 3])
                fun axis(shift: Int) = (normal ushr shift and 0xFF) / 127.5f - 1f
                // What faces away from the sun is dark already
                val facing = axis(0) * ShadowCasters.SUN_X + axis(8) * ShadowCasters.SUN_Y + axis(16) * ShadowCasters.SUN_Z
                if (facing <= 0f) return@Recoloring 0f
                // The ground hardly changes from one corner of a thing to the next
                if (!(abs(x - groundX) < 0.12f && abs(z - groundZ) < 0.12f)) {
                    groundX = x
                    groundZ = z
                    ground = groundAt(x, z)
                }
                smoothStep(0f, 0.35f, facing) * mask.shadeAt(x, y - ground, z)
            })
        }

        fun triangles() = (full + writer).sumOf { it.indexCount } / 3
        fun fingerprint() = (full + writer).fold(0) { hash, part -> hash * 31 + part.fingerprint() }
        val writers get() = full + writer
        /** The end of it: nothing is left here afterwards */
        fun meshes(): Sequence<Mesh> = writers.asSequence().mapNotNull { part -> part.toMesh(*attributes()).also { part.release() } }
        fun toMeshes(): List<Mesh> = meshes().toList()
    }

    companion object {
        private const val HALF_TEXEL = 0.0004f
        private fun isWithin(strip: Prefabs.Strip, uv: Int) = (uv shr 16 and 0xFFFF) / 32767f in strip.top - HALF_TEXEL..strip.bottom + HALF_TEXEL
        private fun moved(cover: Cover, uv: Int): Int {
            val across = ((uv shr 16 and 0xFFFF) / 32767f - cover.from.bottom) / (cover.from.top - cover.from.bottom)
            return (((cover.to.bottom + (cover.to.top - cover.to.bottom) * across) * 32767).toInt() shl 16) or (uv and 0xFFFF)
        }

        private var places = FloatArray(0)
        private fun places(size: Int): FloatArray {
            if (places.size < size) places = FloatArray(size * 2)
            return places
        }
        private var numbers = IntArray(0)
        private fun numbers(size: Int): IntArray {
            if (numbers.size < size) numbers = IntArray(size * 2)
            return numbers
        }
        private var faces = IntArray(0)
        private fun faces(size: Int): IntArray {
            if (faces.size < size) faces = IntArray(size * 2)
            return faces
        }

        /**
         *  Whether a face is more than a speck, and the camera can ever be in front of it, wherever on the screen that is: it looks north and down, except in close views.
         *  Faces seen from behind are not drawn anyway. The shadow map does without them too: it has both sides of all others, and what is in
         *  the shadow of the back of a building is also in that of its front.
         *  @param corners x, y and z of each point
         */
        fun isEverSeen(corners: FloatArray, indices: ShortArray, face: Int): Boolean {
            val a = (indices[face].toInt() and 0xFFFF) * 3
            val b = (indices[face + 1].toInt() and 0xFFFF) * 3
            val c = (indices[face + 2].toInt() and 0xFFFF) * 3
            val abX = corners[b] - corners[a]; val abY = corners[b + 1] - corners[a + 1]; val abZ = corners[b + 2] - corners[a + 2]
            val acX = corners[c] - corners[a]; val acY = corners[c + 1] - corners[a + 1]; val acZ = corners[c + 2] - corners[a + 2]
            val east = abY * acZ - abZ * acY
            val up = abZ * acX - abX * acZ
            val south = abX * acY - abY * acX
            return east * east + up * up + south * south > SMALLEST_FACE * SMALLEST_FACE && Map3DCamera.canSee(east, up, south)
        }

        private val BOARDS = Paint(0.86f, 0.66f, 0.44f)
        internal const val FLOATS_PER_VERTEX = 6
        /** Points. That takes about a millisecond. */
        private const val SHADED_AT_ONCE = 4000
        /** What is not even this wide is not drawn from high above */
        private const val SMALLEST = 0.06f
        /** Twice the area of the smallest face worth drawing from afar: about a pixel on a phone where these shapes are first seen */
        private const val SMALLEST_FACE = 0.0001f
        /** Colours up to this bright fit into a byte. Also in the shader. */
        const val COLOR_RANGE = 1.25f

        fun attributes() = arrayOf(
            MeshWriter.position(), MeshWriter.bytes("a_normal"), VertexAttribute(Usage.Generic, 2, GL20.GL_UNSIGNED_SHORT, true, "a_texCoord0"), MeshWriter.bytes("a_color")
        )

        /** The atlas repeats 16 times over the range of a coordinate; the other one uses half of its range */
        fun packCoordinates(u: Float, v: Float) = Float.fromBits(((v * 32767).toInt() shl 16) or ((u / 16 * 65535).toInt().coerceIn(0, 65535)))
    }
}

/** Textured patches and ribbons lying on the ground: pavements, roads, fields. They follow the relief and can fade out at their edges. */
internal class GroundBatch(private val field: TerrainField, private val grid: HexGrid3D) {
    private val writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX).also { it.hasFarView = true }
    private val sample = TerrainField.Sample()
    /** How dead everything that grows in gardens and fields added from now on looks, 0 to 1 */
    var scorch = 0f
    private val growing by lazy { GROWING.map { Prefabs.strip(it) } }

    private fun packPaint(strip: Prefabs.Strip, paint: Paint, alpha: Float): Float {
        // Green turns brown when most of it is taken away
        val dead = if (scorch > 0f && strip in growing) scorch else 0f
        val range = BuildingBatch.COLOR_RANGE
        strip.tint?.let {
            // The material has its colour; only how bright it is meant to be counts
            val light = ((paint.r * 0.30f + paint.g * 0.59f + paint.b * 0.11f) / 0.92f).coerceIn(0.85f, 1.1f) / range
            return MeshWriter.packBytes(it.r * light, it.g * light, it.b * light, alpha)
        }
        return MeshWriter.packBytes(paint.r * mix(1f, 0.60f, dead) / range, paint.g * mix(1f, 0.42f, dead) / range, paint.b * mix(1f, 0.52f, dead) / range, alpha)
    }

    fun keepFarOnly() = writer.keepFarOnly()
    fun release() = writer.release()

    /** The end of it: nothing is left here afterwards */
    fun toMesh(): PropMesh? = writer.toMesh(*BuildingBatch.attributes())?.let { PropMesh(it, writer.indexCount, writer.farIndexCount) }.also { writer.release() }
    fun hasRoomFor(vertices: Int) = writer.hasRoomFor(vertices)
    fun height(tile: Int, localX: Float, localZ: Float) = field.surfaceHeight(tile, grid.x[tile] + localX, grid.z[tile] + localZ, sample)
    fun measure() = intArrayOf(writer.indexCount / 3, writer.fingerprint())

    /** How much is seen of what lies on the ground: less where a river runs over it */
    fun dryness(tile: Int, localX: Float, localZ: Float): Float {
        field.surfaceHeight(tile, grid.x[tile] + localX, grid.z[tile] + localZ, sample)
        return mix(0.34f, 1f, smoothStep(0.26f, 0.42f, sample.river))
    }

    /** @param v 0 to 1 across the strip
     *  @param u in repeats of the atlas */
    fun vertex(tile: Int, localX: Float, localZ: Float, strip: Prefabs.Strip, u: Float, v: Float, paint: Paint, alpha: Float, lift: Float = 0f): Int {
        val x = grid.x[tile] + localX
        val z = grid.z[tile] + localZ
        writer.put(x)
        writer.put(field.surfaceHeight(tile, x, z, sample) + 0.010f + lift)
        writer.put(z)
        writer.put(up(strip))
        writer.put(BuildingBatch.packCoordinates(u, strip.bottom + (strip.top - strip.bottom) * v))
        writer.put(packPaint(strip, paint, alpha))
        return writer.vertexCount - 1
    }

    /** The same for a place that may lie on another tile. It cannot be seen over water, nor on cliffs. @param isLevel Known not to be one */
    fun vertexAnywhere(tile: Int, localX: Float, localZ: Float, strip: Prefabs.Strip, u: Float, v: Float, paint: Paint, alpha: Float, lift: Float = 0f, isLevel: Boolean = false): Int {
        val x = grid.x[tile] + localX
        val z = grid.z[tile] + localZ
        val there = grid.tileAt(x, z)
        val height = if (there < 0) 0f else field.surfaceHeight(there, grid.wrapNear(x, grid.x[there]), z, sample)
        val visible = alpha * smoothStep(0.015f, 0.07f, height) * if (there < 0 || isLevel) 1f else levelness(there, grid.wrapNear(x, grid.x[there]), z, height)
        writer.put(x)
        writer.put(height + 0.010f + lift)
        writer.put(z)
        writer.put(up(strip))
        writer.put(BuildingBatch.packCoordinates(u, strip.bottom + (strip.top - strip.bottom) * v))
        writer.put(packPaint(strip, paint, visible))
        return writer.vertexCount - 1
    }

    /** 1 where people walk and dig, 0 on a cliff. Tracks and ditches end softly before it. */
    private fun levelness(tile: Int, x: Float, z: Float, height: Float): Float {
        if (!field.isHill(tile) && !field.hasRiver(tile)) return 1f
        val slope = max(abs(field.surfaceHeight(tile, x + 0.06f, z, sample) - height), abs(field.surfaceHeight(tile, x, z + 0.06f, sample) - height)) / 0.06f
        return smoothStep(1.30f, 0.90f, slope)
    }

    fun triangle(a: Int, b: Int, c: Int) = writer.triangle(a, b, c)
    /** Only to be seen from nearby, or only from high above */
    fun nearTriangle(a: Int, b: Int, c: Int) = writer.nearTriangle(a, b, c)
    fun farTriangle(a: Int, b: Int, c: Int) = writer.farTriangle(a, b, c)

    /**
     *  A triangle covered with a material that has no direction, always in line with the map, so that several of them make one surface. Only to be seen from nearby.
     *  @param width Of the strip of the atlas where it lies. Every other one is mirrored, so that no seam shows.
     */
    fun area(tile: Int, xs: FloatArray, zs: FloatArray, ys: FloatArray, strip: Prefabs.Strip, width: Float, paint: Paint, lift: Float) {
        val repeats = repeatsPerUnit(width)
        val originX = kotlin.math.floor(grid.x[tile])
        val from = kotlin.math.floor((grid.z[tile] + zs.minOrNull()!!) / width).toInt()
        val to = kotlin.math.floor((grid.z[tile] + zs.maxOrNull()!!) / width).toInt()
        for (band in from..to) {
            // Cut to what lies in this band
            var corners = List(3) { floatArrayOf(xs[it], zs[it], ys[it]) }
            for (isLower in booleanArrayOf(true, false)) {
                val edge = (if (isLower) band else band + 1) * width - grid.z[tile]
                fun inside(point: FloatArray) = if (isLower) point[1] - edge else edge - point[1]
                val kept = ArrayList<FloatArray>()
                for (i in corners.indices) {
                    val a = corners[i]
                    val b = corners[(i + 1) % corners.size]
                    val ia = inside(a)
                    val ib = inside(b)
                    if (ia >= 0f) kept.add(a)
                    if (ia > 0f && ib < 0f || ia < 0f && ib > 0f) (ia / (ia - ib)).let { t -> kept.add(FloatArray(3) { mix(a[it], b[it], t) }) }
                }
                corners = kept
            }
            if (corners.size < 3 || !hasRoomFor(corners.size)) continue
            var first = -1
            for (corner in corners) {
                val across = ((grid.z[tile] + corner[1]) / width - band).coerceIn(0f, 1f)
                val id = vertex(tile, corner[0], corner[1], strip, (grid.x[tile] - originX + corner[0] + 2f) * repeats, if (band and 1 == 0) across else 1f - across, paint, 1f, max(0f, corner[2] - height(tile, corner[0], corner[1])) + lift)
                if (first < 0) first = id
            }
            for (i in 1 until corners.size - 1) nearTriangle(first, first + i, first + i + 1)
        }
    }

    /** What was entered as [rows] of [columns] rectangles from [first] on, each row from its lower to its upper edge, as one row of larger ones */
    fun farStrip(first: Int, columns: Int, rows: Int, step: Int) {
        val upper = (rows - 1) * (columns + 1) * 2 + 1
        for (column in 0 until columns step step) {
            val a = first + column * 2
            val b = first + min(columns, column + step) * 2
            farTriangle(a, b, a + upper)
            farTriangle(b, b + upper, a + upper)
        }
    }

    /** A lane along some points of a tile, fading out at its ends.
     *  @param isBeaten Only a track, that is lost where it gets steep */
    fun lane(tile: Int, points: List<FloatArray>, strip: Prefabs.Strip, halfWidth: Float, paint: Paint, alphaFrom: Float, alphaTo: Float, lift: Float = 0f, isSoft: Boolean = true, isBeaten: Boolean = false) {
        if (points.size < 2) return
        if (!hasRoomFor(points.size * 4)) return MeshWriter.noteDropped("roads and fields")
        var u = 0f
        val first = writer.vertexCount
        for ((i, point) in points.withIndex()) {
            val before = points[max(0, i - 1)]
            val after = points[min(points.size - 1, i + 1)]
            val dx = after[0] - before[0]
            val dz = after[1] - before[1]
            val length = hypot(dx, dz).coerceAtLeast(0.0001f)
            if (i > 0) u += hypot(point[0] - before[0], point[1] - before[1]) * repeatsPerUnit(halfWidth * 2)
            var alpha = if (i == 0) alphaFrom else if (i == points.size - 1) alphaTo else 1f
            if (isBeaten) {
                val x = grid.x[tile] + point[0]
                val z = grid.z[tile] + point[1]
                alpha *= levelness(tile, x, z, field.surfaceHeight(tile, x, z, sample))
            }
            for (across in LANE_ACROSS) {
                val side = (across - 0.5f) * 2 * halfWidth
                val x = point[0] - dz / length * side
                val z = point[1] + dx / length * side
                val cover = if (isSoft && (across == 0f || across == 1f)) 0f else alpha
                // Tracks go on over the edge of their tile
                if (isBeaten) vertexAnywhere(tile, x, z, strip, u, across, paint, cover, 0.003f + lift, isLevel = true)
                else vertex(tile, x, z, strip, u, across, paint, cover, 0.003f + lift)
            }
        }
        for (i in 0 until points.size - 1) for (c in 0 until 3) {
            val a = first + i * 4 + c
            nearTriangle(a, a + 1, a + 4)
            nearTriangle(a + 1, a + 5, a + 4)
        }
        // The middle of it, with fewer bends
        for (i in 0 until points.size - 1 step 3) {
            val a = first + i * 4 + 1
            val b = first + min(points.size - 1, i + 3) * 4 + 1
            farTriangle(a, a + 1, b)
            farTriangle(a + 1, b + 1, b)
        }
    }

    companion object {
        /** Of the strips of the atlas, those that die next to fallout */
        private val GROWING = listOf("garden", "crops", "wheat")
        private val LANE_ACROSS = floatArrayOf(0f, 0.2f, 0.8f, 1f)
        private val UP = MeshWriter.packBytes(0.5f, 1f, 0.5f, 0f)
        private fun up(strip: Prefabs.Strip) = if (strip.matter == 0) UP else MeshWriter.packBytes(0.5f, 1f, 0.5f, strip.matter / 255f)
        /** How often the atlas repeats per world unit, when a strip of 48 pixels is as wide as this */
        fun repeatsPerUnit(stripWidth: Float) = 48f / 512f / stripWidth
    }
}
