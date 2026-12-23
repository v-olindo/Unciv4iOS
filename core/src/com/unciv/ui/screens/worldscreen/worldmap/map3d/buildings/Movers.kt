package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.FogTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Something that turns around its own z axis: the sails of a mill, the beam of a pump. Placed like the building it belongs to. */
internal class Mover(prefab: Prefab, private val x: Float, private val y: Float, private val z: Float, turn: Float, scale: Float, private val motion: Motion, private val phase: Float, private val isBroken: Boolean) : MovingPart() {
    /** [speed] in radians per second. Slow: the map is drawn about ten times a second, and faster sails would only flicker. */
    enum class Motion(val speed: Float, val swing: Float) {
        Sails(-0.9f, 0f), Rotor(-0.9f, 0f), Vanes(-0.5f, 0f), Nod(1.5f, 0.20f);

        /** Repeats after a full turn, or after one nod */
        fun angle(time: Float, phase: Float): Float {
            val at = (time * speed + phase) % (2 * PI.toFloat())
            return if (swing == 0f) at else sin(at) * swing
        }
    }

    private val cosTurn = cos(turn)
    private val sinTurn = sin(turn)
    private val shape = prefab.far.takeIf { motion == Motion.Vanes } ?: prefab.near
    /** x, y, z and the normal of each corner around the hub, in world size */
    private val corners = FloatArray(shape.x.size * 6)
    private val colors = FloatArray(shape.x.size)

    init {
        for (i in shape.x.indices) {
            corners[i * 6] = shape.x[i] * Prefab.UNIT * scale
            corners[i * 6 + 1] = shape.y[i] * Prefab.UNIT * scale
            corners[i * 6 + 2] = shape.z[i] * Prefab.UNIT * scale
            corners[i * 6 + 3] = shape.normalX[i] / 254f
            corners[i * 6 + 4] = shape.normalY[i] / 254f
            corners[i * 6 + 5] = shape.normalZ[i] / 254f
            val bright = (if (isBroken) 0.42f else 1f) / 127.5f / BuildingBatch.COLOR_RANGE
            colors[i] = MeshWriter.packBytes(
                ((shape.red[i].toInt() and 0xFF) * bright).coerceAtMost(1f), ((shape.green[i].toInt() and 0xFF) * bright).coerceAtMost(1f), ((shape.blue[i].toInt() and 0xFF) * bright).coerceAtMost(1f),
                (shape.occlusion[i].toInt() and 0xFF) / 255f
            )
        }
    }

    override val vertexCount get() = colors.size

    override fun write(writer: MeshWriter, time: Float, offsetX: Float) {
        val angle = motion.angle(if (isBroken) 0f else time, phase)
        val c = cos(angle)
        val s = sin(angle)
        val first = writer.vertexCount
        for (i in colors.indices) {
            val at = i * 6
            val localX = corners[at] * c - corners[at + 1] * s
            val localY = corners[at] * s + corners[at + 1] * c
            val localZ = corners[at + 2]
            writer.put(x + offsetX + localX * cosTurn + localZ * sinTurn)
            writer.put(y + localY)
            writer.put(z - localX * sinTurn + localZ * cosTurn)
            val nx = corners[at + 3] * c - corners[at + 4] * s
            val ny = corners[at + 3] * s + corners[at + 4] * c
            val nz = corners[at + 5]
            writer.put(MeshWriter.packBytes(nx * cosTurn + nz * sinTurn + 0.5f, ny + 0.5f, -nx * sinTurn + nz * cosTurn + 0.5f, 0f))
            writer.put(Float.fromBits(shape.uv[i]))
            writer.put(colors[i])
        }
        for (index in shape.indices) writer.index(first + index)
    }
}

/**
 *  All moving parts in view as one mesh. It is filled anew only for frames that are drawn anyway, never asks for one, and allocates nothing.
 *  In Economy quality, from afar and while nothing moves on the map, the parts stand still.
 */
internal class Movers : Disposable {
    private val writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX)
    private var reused: Mesh? = null
    private val attributes = BuildingBatch::attributes
    private var isEmpty = true
    private var shownTime = Float.NaN
    private var shownParts = 0
    private val movers = ArrayList<MovingPart>()
    private var offsets = FloatArray(16)

    val mesh get() = if (isEmpty) null else reused

    /** To be called before the parts in view are entered with [add] */
    fun begin() {
        movers.clear()
    }

    /** @param areSmallShown Whether people and carts are large enough to be seen */
    fun add(parts: List<MovingPart>, offsetX: Float, areSmallShown: Boolean) {
        for (i in parts.indices) {
            if (parts[i].isSmall && !areSmallShown) continue
            movers.add(parts[i])
            if (movers.size > offsets.size) offsets = offsets.copyOf(offsets.size * 2)
            offsets[movers.size - 1] = offsetX
        }
    }

    /** @param fog Where nobody is there to see it, everything stands still. */
    fun finish(time: Float, isCalm: Boolean, fog: FogTexture) {
        val moment = if (isCalm) 0f else time
        var parts = movers.size
        for (i in movers.indices) parts = (parts * 31 + System.identityHashCode(movers[i])) * 31 + offsets[i].toRawBits() + (if (fog.isInView(movers[i].tile)) 1 else 0)
        if (moment == shownTime && parts == shownParts) return
        shownTime = moment
        shownParts = parts
        writer.clear()
        for (i in movers.indices) if (writer.hasRoomFor(movers[i].vertexCount)) movers[i].write(writer, if (fog.isInView(movers[i].tile)) moment else 0f, offsets[i])
        isEmpty = writer.vertexCount == 0
        if (!isEmpty) reused = writer.refill(reused, attributes)
    }

    override fun dispose() {
        reused?.dispose()
        reused = null
        isEmpty = true
    }
}
