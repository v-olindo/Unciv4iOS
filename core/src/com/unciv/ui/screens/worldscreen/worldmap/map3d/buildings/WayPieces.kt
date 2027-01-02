package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.Mesh
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import kotlin.math.sqrt

/**
 *  Copies pieces modelled in Blender by tools/tracks3d into meshes like those of buildings: set down somewhere, or bent along a way.
 *  A piece lies along x from 0 on, its y is up and its z to the right of the way.
 *  @param originX,originZ Added to all places
 */
internal class WayPieces(private val originX: Float, private val originZ: Float, private val isSimple: Boolean) {
    private var writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX)
    private val full = ArrayList<MeshWriter>()
    val triangles get() = (full + writer).sumOf { it.indexCount } / 3

    /** Colour of the ground that all pieces added from now on belong to */
    var paint = Paint(1f, 1f, 1f)

    /** Where so much lies on top of each other that nobody can tell bolts and single stones apart */
    var isCrowded = false

    private fun shapeOf(name: String) = Prefabs[name]?.let { if (isSimple || isCrowded) it.far else it.near }

    /** What a piece is called that changes with the age, such as rail and rail@6 */
    fun nameOf(name: String, era: Int): String {
        for (from in era downTo 1) if (Prefabs["$name@$from"] != null) return "$name@$from"
        return name
    }

    private inline fun copy(shape: Prefab.Shape, isMirrored: Boolean, place: (x: Float, y: Float, z: Float, out: FloatArray) -> Unit, along: Float, up: Float, aside: Float, begin: Float = 0f) {
        val red = paint.r * BRIGHT
        val green = paint.g * BRIGHT
        val blue = paint.b * BRIGHT
        // How far along the texture it begins. That repeats 16 times over the range of a coordinate.
        val shift = ((begin - kotlin.math.floor(begin)) * 4096).toInt()
        val count = shape.x.size
        if (!writer.hasRoomFor(count)) {
            full.add(writer)
            writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX)
        }
        val first = writer.vertexCount
        val target = writer.reserve(count * BuildingBatch.FLOATS_PER_VERTEX)
        var at = writer.reservedAt
        for (i in 0 until count) {
            // Its place and the direction of the way there
            place(shape.x[i] * Prefab.UNIT, shape.y[i] * Prefab.UNIT, shape.z[i] * Prefab.UNIT, found)
            target[at] = found[0] + originX
            target[at + 1] = found[1]
            target[at + 2] = found[2] + originZ
            var nx = shape.normalX[i] / along
            var ny = shape.normalY[i] / up
            var nz = shape.normalZ[i] / aside
            val length = 2 * sqrt(nx * nx + ny * ny + nz * nz).coerceAtLeast(1e-5f)
            nx /= length; ny /= length; nz /= length
            target[at + 3] = MeshWriter.packBytes(nx * found[3] - nz * found[4] + 0.5f, ny + 0.5f, nx * found[4] + nz * found[3] + 0.5f, (shape.matter[i].toInt() and 0xFF) / 255f)
            target[at + 4] = Float.fromBits(shape.uv[i] + shift)
            target[at + 5] = MeshWriter.packBytes((shape.red[i].toInt() and 0xFF) * red, (shape.green[i].toInt() and 0xFF) * green, (shape.blue[i].toInt() and 0xFF) * blue, (shape.occlusion[i].toInt() and 0xFF) / 255f)
            at += BuildingBatch.FLOATS_PER_VERTEX
        }
        val faces = shape.indices
        for (i in faces.indices step 3) {
            writer.index(first + (faces[i].toInt() and 0xFFFF))
            writer.index(first + (faces[if (isMirrored) i + 2 else i + 1].toInt() and 0xFFFF))
            writer.index(first + (faces[if (isMirrored) i + 1 else i + 2].toInt() and 0xFFFF))
        }
    }

    /** @param dx,dz Direction of its x. [along], [up], [aside]: how much larger it is made, less than 0 for its mirror image */
    fun put(name: String, x: Float, y: Float, z: Float, dx: Float, dz: Float, along: Float = 1f, up: Float = 1f, aside: Float = 1f) {
        val shape = shapeOf(name) ?: return
        copy(shape, along * aside < 0f, { px, py, pz, out ->
            val a = px * along
            val b = pz * aside
            out[0] = x + a * dx - b * dz
            out[1] = y + py * up
            out[2] = z + a * dz + b * dx
            out[3] = dx
            out[4] = dz
        }, along, up, aside)
    }

    /** The same for what lies aslant: [tilt] higher at its right end for each unit across */
    fun putTilted(name: String, x: Float, y: Float, z: Float, dx: Float, dz: Float, along: Float, tilt: Float) {
        val shape = shapeOf(name) ?: return
        copy(shape, along < 0f, { px, py, pz, out ->
            val a = px * along
            out[0] = x + a * dx - pz * dz
            out[1] = y + py + pz * tilt
            out[2] = z + a * dz + pz * dx
            out[3] = dx
            out[4] = dz
        }, along, 1f, 1f)
    }

    /**
     *  @param from Where its x = 0 lies along the way
     *  @param along How much longer it is made, less than 0 if it runs against the way
     *  @param side Its middle lies so far to the right of the way. [isFlipped]: what is to the right of it goes to the left
     *  @param begin Repeats of the texture before it, for a picture that goes on from one piece to the next
     *  @param lean How much higher the way is at the right than at the left, for each unit across
     */
    fun bend(name: String, way: TrackWork.Route, from: Float, along: Float, side: Float = 0f, isFlipped: Boolean = false, lift: Float = 0f, lean: (at: Float) -> Float = { 0f }, width: Float = 1f, begin: Float = 0f, shift: (at: Float) -> Float = { 0f }) {
        val shape = shapeOf(name) ?: return
        val aside = if (isFlipped) -width else width
        copy(shape, along * aside < 0f, { px, py, pz, out ->
            val at = from + px * along
            val across = side + pz * aside + shift(at)
            way.goTo(at, across)
            out[0] = way.x
            out[1] = way.y + py + lift + across * lean(at)
            out[2] = way.z
            out[3] = way.dx
            out[4] = way.dz
        }, along, 1f, aside, begin)
    }

    fun toMeshes(): List<Mesh> = (full + writer).mapNotNull { part -> part.toMesh(*BuildingBatch.attributes()).also { part.release() } }
    fun release() { for (part in full + writer) part.release() }

    companion object {
        private const val BRIGHT = 1f / 127.5f / BuildingBatch.COLOR_RANGE
        private val found = FloatArray(5)
    }
}
