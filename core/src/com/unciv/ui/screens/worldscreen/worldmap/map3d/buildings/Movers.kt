package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.FogTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.utils.Log
import kotlin.math.PI
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.min
import kotlin.math.sin

/** A model that is written anew for every frame in which it moves */
internal abstract class Moving(shape: Prefab.Shape, scale: Float, tints: Tints, bright: Float) {
    /** Where it belongs. Nothing moves where nobody is there to see it. */
    var tile = 0
    /** Too small to be drawn from afar */
    open val isSmall get() = false
    /** Only there while the city celebrates, and in the way of who looks at a wonder from close by */
    open val isFestive get() = false
    /** Has it gone somewhere out of sight? */
    open fun isHidden(time: Float) = false

    protected val uv = shape.uv
    private val matter = shape.matter
    protected val indices = shape.indices
    /** x, y, z and the normal of each corner around its own origin, in world size */
    protected val corners = FloatArray(shape.x.size * 6)
    protected val colors = FloatArray(shape.x.size)
    val vertexCount get() = colors.size

    init {
        for (i in shape.x.indices) {
            corners[i * 6] = shape.x[i] * Prefab.UNIT * scale
            corners[i * 6 + 1] = shape.y[i] * Prefab.UNIT * scale
            corners[i * 6 + 2] = shape.z[i] * Prefab.UNIT * scale
            corners[i * 6 + 3] = shape.normalX[i] / 254f
            corners[i * 6 + 4] = shape.normalY[i] / 254f
            corners[i * 6 + 5] = shape.normalZ[i] / 254f
            val tint = tints.paints[shape.slot[i].toInt()]
            val level = bright / 127.5f / BuildingBatch.COLOR_RANGE
            colors[i] = MeshWriter.packBytes(
                ((shape.red[i].toInt() and 0xFF) * level * tint.r).coerceAtMost(1f), ((shape.green[i].toInt() and 0xFF) * level * tint.g).coerceAtMost(1f), ((shape.blue[i].toInt() and 0xFF) * level * tint.b).coerceAtMost(1f),
                (shape.occlusion[i].toInt() and 0xFF) / 255f
            )
        }
    }

    abstract fun write(writer: MeshWriter, time: Float, offsetX: Float)

    /** @param turn Around the upright axis. @param roll Around its own z axis before that, @param tilt around its own x axis */
    protected fun put(writer: MeshWriter, x: Float, y: Float, z: Float, turn: Float, roll: Float, tilt: Float, size: Float = 1f) {
        val c = cos(roll)
        val s = sin(roll)
        val cosTurn = cos(turn)
        val sinTurn = sin(turn)
        val cosTilt = cos(tilt)
        val sinTilt = sin(tilt)
        val first = writer.vertexCount
        for (i in colors.indices) {
            val at = i * 6
            val localX = (corners[at] * c - corners[at + 1] * s) * size
            val up = corners[at] * s + corners[at + 1] * c
            val localY = (up * cosTilt - corners[at + 2] * sinTilt) * size
            val localZ = (up * sinTilt + corners[at + 2] * cosTilt) * size
            writer.put(x + localX * cosTurn + localZ * sinTurn)
            writer.put(y + localY)
            writer.put(z - localX * sinTurn + localZ * cosTurn)
            val nx = corners[at + 3] * c - corners[at + 4] * s
            val upwards = corners[at + 3] * s + corners[at + 4] * c
            val ny = upwards * cosTilt - corners[at + 5] * sinTilt
            val nz = upwards * sinTilt + corners[at + 5] * cosTilt
            writer.put(MeshWriter.packBytes(nx * cosTurn + nz * sinTurn + 0.5f, ny + 0.5f, -nx * sinTurn + nz * cosTurn + 0.5f, (matter[i].toInt() and 0xFF) / 255f))
            writer.put(Float.fromBits(uv[i]))
            writer.put(colors[i])
        }
        for (index in indices) writer.index(first + index)
    }
}

/** Something that turns around its own z axis: the sails of a mill, the beam of a pump. Placed like the building it belongs to. */
internal class Mover(prefab: Prefab, private val x: Float, private val y: Float, private val z: Float, private val turn: Float, scale: Float, private val motion: Motion, private val phase: Float, private val isBroken: Boolean) :
    Moving(prefab.far.takeIf { motion == Motion.Vanes } ?: prefab.near, scale, Tints.PLAIN, if (isBroken) 0.42f else 1f) {

    /** [speed] in radians per second. Slow: the map is drawn about ten times a second, and faster sails would only flicker. */
    enum class Motion(val speed: Float, val swing: Float) {
        Sails(-0.9f, 0f), Rotor(-0.9f, 0f), Vanes(-0.5f, 0f), Nod(1.5f, 0.20f), Water(-0.7f, 0f),
        /** Up with one cage and down with the other, and a rest in between */
        Wind(0.45f, 5f);

        /** Repeats after a full turn, or after one nod */
        fun angle(time: Float, phase: Float): Float {
            val at = (time * speed + phase) % (2 * PI.toFloat())
            return if (swing == 0f) at else sin(at) * swing
        }
    }

    override fun write(writer: MeshWriter, time: Float, offsetX: Float) = put(writer, x + offsetX, y, z, turn, motion.angle(if (isBroken) 0f else time, phase), 0f)
}

/**
 *  Something that goes round and round along a closed [way]: an ox team, a cart, a boat around its net. Where it is depends only on the time.
 *  @param way x, y and z of its points in turn; the last leads back to the first
 *  @param start Where on it things begin, as a length
 *  @param rest Share of the way at whose ends it stops for a while, twice in a round: 0 for never
 *  @param sway Rolls like a boat
 *  @param hidden Pairs of lengths between which it cannot be seen, for instance inside a city. Before and after, it grows and shrinks.
 *  @param shuttle If given, the way is not closed: it goes from this length to the end and back again without turning, and stops at both ends
 *  @param lag How far behind the first one it is: the cars of a train
 */
internal class Walker(
    prefab: Prefab, val tints: Tints, scale: Float, private val way: FloatArray, private val speed: Float, private val start: Float, private val rest: Float = 0f, private val sway: Float = 0f,
    override val isSmall: Boolean = true, private val hidden: FloatArray = NOWHERE, private val shuttle: Float = -1f, private val lag: Float = 0f
) : Moving(prefab.near, scale, tints, 1f) {
    private val isOpen = shuttle >= 0f
    val isTrain get() = isOpen
    private val lengths = FloatArray(way.size / 3 + if (isOpen) 0 else 1)
    val length: Float

    init {
        for (i in 1 until lengths.size) {
            val a = (i - 1) * 3
            val b = i % (way.size / 3) * 3
            lengths[i] = lengths[i - 1] + hypot(way[b] - way[a], way[b + 2] - way[a + 2])
        }
        length = lengths.last().coerceAtLeast(0.001f)
    }

    /** Of the last [find] */
    var foundX = 0f
        private set
    var foundY = 0f
        private set
    var foundZ = 0f
        private set

    /** How far along it is */
    fun distance(time: Float): Float {
        if (isOpen) {
            // There, a stop, back, a stop
            val run = length - shuttle
            val travel = run / speed + EASE
            val at = (start + time).mod(2 * (travel + STOP))
            val isBack = at > travel + STOP
            val t = min(if (isBack) at - travel - STOP else at, travel)
            // Gathers speed and loses it again
            val gone = (when {
                t < EASE -> t * t / (2 * EASE)
                t > travel - EASE -> travel - EASE - (travel - t) * (travel - t) / (2 * EASE)
                else -> t - EASE / 2
            } / (travel - EASE)).coerceIn(0f, 1f) * run
            return (if (isBack) length - gone else shuttle + gone) - lag
        }
        val even = start + time * speed
        // Twice in a round it slows down until it stands
        val at = if (rest == 0f) even else even - rest * length / (4 * PI.toFloat()) * sin(4 * PI.toFloat() * even / length)
        return at.mod(length)
    }

    fun find(distance: Float) {
        val at = if (isOpen) distance.coerceIn(0f, length) else distance.mod(length)
        var i = 1
        while (i < lengths.size - 1 && lengths[i] < at) i++
        val a = (i - 1) * 3
        val b = i % (way.size / 3) * 3
        val part = ((at - lengths[i - 1]) / (lengths[i] - lengths[i - 1]).coerceAtLeast(0.0001f)).coerceIn(0f, 1f)
        foundX = way[a] + (way[b] - way[a]) * part
        foundY = way[a + 1] + (way[b + 1] - way[a + 1]) * part
        foundZ = way[a + 2] + (way[b + 2] - way[a + 2]) * part
    }

    override fun isHidden(time: Float): Boolean {
        if (hidden.isEmpty()) return false
        val at = distance(time)
        for (i in hidden.indices step 2) if (at in hidden[i]..hidden[i + 1]) return true
        return false
    }

    /** 1 in the open, less where it is about to go out of sight */
    private fun size(at: Float): Float {
        var size = 1f
        for (i in hidden.indices step 2) {
            if (at < hidden[i]) size = min(size, (hidden[i] - at) / FADE)
            if (at > hidden[i + 1]) size = min(size, (at - hidden[i + 1]) / FADE)
        }
        return size
    }

    override fun write(writer: MeshWriter, time: Float, offsetX: Float) {
        val at = distance(time)
        find(at - LOOK)
        val behindX = foundX
        val behindZ = foundZ
        find(at + LOOK)
        val dx = foundX - behindX
        val dz = foundZ - behindZ
        find(at)
        val turn = if (dx * dx + dz * dz < 1e-7f) 0f else atan2(-dz, dx)
        put(writer, foundX + offsetX, foundY + if (sway == 0f) 0f else 0.004f * sin(time * 1.3f + start * 9f), foundZ, turn, sway * 0.5f * sin(time * 1.1f + start * 5f), sway * sin(time * 1.6f + start * 7f), if (hidden.isEmpty()) 1f else size(at))
    }

    companion object {
        /** Turns around within this length */
        private const val LOOK = 0.03f
        private const val FADE = 0.10f
        /** In seconds: to gather speed, and at a station */
        private const val EASE = 2.2f
        private const val STOP = 5f
        private val NOWHERE = FloatArray(0)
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
    private val movers = ArrayList<Moving>()
    /** Failed once. Nothing the map should fail for. */
    private val broken = HashSet<Moving>()
    private var offsets = FloatArray(16)

    val mesh get() = if (isEmpty) null else reused

    /** To be called before the parts in view are entered with [add] */
    fun begin() {
        movers.clear()
    }

    fun add(parts: List<Moving>, offsetX: Float) {
        for (i in parts.indices) add(parts[i], offsetX)
    }

    fun add(part: Moving, offsetX: Float) {
        movers.add(part)
        if (movers.size > offsets.size) offsets = offsets.copyOf(offsets.size * 2)
        offsets[movers.size - 1] = offsetX
    }

    /** @param fog Where nobody is there to see it, everything stands still.
     *  @param isFar Small ones are left out */
    fun finish(time: Float, isCalm: Boolean, isFar: Boolean, fog: FogTexture) {
        val moment = if (isCalm) 0f else time
        var parts = movers.size * 2 + (if (isFar) 1 else 0)
        for (i in movers.indices) parts = (parts * 31 + System.identityHashCode(movers[i])) * 31 + offsets[i].toRawBits() + (if (fog.isInView(movers[i].tile)) 1 else 0)
        if (moment == shownTime && parts == shownParts) return
        shownTime = moment
        shownParts = parts
        writer.clear()
        for (i in movers.indices) {
            val mover = movers[i]
            if (isFar && mover.isSmall || !writer.hasRoomFor(mover.vertexCount)) continue
            val isInView = fog.isInView(mover.tile)
            // Who has gone out of sight of our people is not known
            if ((mover is Walker || mover is Traveller) && !isInView || mover.isHidden(moment)) continue
            if (mover in broken) continue
            // What has been written of it so far has no triangles yet
            try {
                mover.write(writer, if (isInView) moment else 0f, offsets[i])
            } catch (ex: Exception) {
                broken.add(mover)
                Log.error("Something that moves is left out from now on", ex)
            }
        }
        isEmpty = writer.vertexCount == 0
        if (!isEmpty) reused = writer.refill(reused, attributes)
    }

    override fun dispose() {
        reused?.dispose()
        reused = null
        isEmpty = true
    }
}
