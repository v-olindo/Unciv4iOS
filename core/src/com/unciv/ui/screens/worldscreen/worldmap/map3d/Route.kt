package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sqrt

/**
 *  The way of a unit over the land, and when it is where.
 *
 *  It leads through the middles of all tiles, with rounded corners. Whoever goes along it starts and stops gently, and is slower uphill and in rough country, as [ease] says.
 *  Pure and made once per move: afterwards only a table is read.
 *
 *  @param xs,zs the middles of the tiles, with where it starts and ends moved to where the unit really stands
 *  @param rampWay how far it takes to get going, in world units
 *  @param seconds for the whole way on easy ground
 *  @param land what lies on the way, `null` if nobody sees it
 *  @param uphill,downhill how much slopes hold it back
 */
class Route(xs: FloatArray, zs: FloatArray, rampWay: Float, seconds: Float, longest: Float, land: Land? = null, uphill: Float = 0f, downhill: Float = 0f,
            /** Whether it goes straight on into something else at the end, such as a charge */
            goesOn: Boolean = false) {
    interface Land {
        fun height(x: Float, z: Float): Float
        /** How fast one can go there compared with a meadow, slopes aside. [progress]: steps along the tiles. */
        fun going(progress: Float): Float
    }

    private val count: Int
    private val x: FloatArray
    private val z: FloatArray
    /** Steps along the tiles, as in [tileOnWay] */
    private val progress: FloatArray
    private val times: FloatArray
    val length: Float
    val seconds: Float

    // Found by [at]
    var atX = 0f
        private set
    var atZ = 0f
        private set
    var atProgress = 0f
        private set
    var alongX = 0f
        private set
    var alongZ = 1f
        private set

    init {
        val legs = xs.size - 1
        val perLeg = (MOST_POINTS / legs).coerceIn(2, POINTS_PER_TILE)
        count = legs * perLeg + 1
        x = FloatArray(count)
        z = FloatArray(count)
        progress = FloatArray(count) { it / perLeg.toFloat() }
        for (i in 0 until count) place(xs, zs, i / perLeg, (i % perLeg) / perLeg.toFloat(), i)
        val ways = FloatArray(count)
        for (i in 1 until count) ways[i] = ways[i - 1] + sqrt((x[i] - x[i - 1]) * (x[i] - x[i - 1]) + (z[i] - z[i - 1]) * (z[i] - z[i - 1]))
        length = ways.last()

        // How easy it is, evened out: nobody changes their pace from one step to the next
        val heights = if (land == null) null else FloatArray(count) { land.height(x[it], z[it]) }
        val raw = FloatArray(count) { i ->
            if (land == null || heights == null) return@FloatArray 1f
            val a = max(0, i - 1)
            val b = min(count - 1, i + 1)
            val grade = (heights[b] - heights[a]) / (ways[b] - ways[a]).coerceAtLeast(1e-4f)
            (land.going(progress[i]) / (1 + if (grade > 0f) uphill * grade else -downhill * grade)).coerceIn(SLOWEST, FASTEST)
        }
        val ramp = min(rampWay, length * 0.42f).coerceAtLeast(1e-3f)
        times = FloatArray(count)
        var slowness = 0f
        for (i in 1 until count) {
            var sum = 0f
            var parts = 0
            for (k in -SMOOTHED..SMOOTHED) if (i + k in 0 until count) { sum += raw[i + k]; parts++ }
            val middle = (ways[i] + ways[i - 1]) / 2
            // The speed of something that is pushed evenly grows with the root of its way
            val gently = min(1f, min(sqrt((middle + 0.02f * ramp) / ramp), max(if (goesOn) 0.8f else 0f, sqrt((length - middle + 0.02f * ramp) / ramp))))
            val way = ways[i] - ways[i - 1]
            times[i] = times[i - 1] + way / (gently * sum / parts)
            slowness += way * parts / sum
        }
        // As a whole it takes as long as it should, a little more where the going is hard
        val hardship = if (length > 0f) (slowness / length).coerceIn(LEAST_HARDSHIP, MOST_HARDSHIP) else 1f
        this.seconds = min(seconds * hardship, longest)
        val scale = if (times.last() > 0f) this.seconds / times.last() else 0f
        for (i in times.indices) times[i] *= scale
    }

    /** Straight from middle to middle, but for a curve around each corner */
    private fun place(xs: FloatArray, zs: FloatArray, leg: Int, t: Float, i: Int) {
        if (leg >= xs.size - 1) { x[i] = xs.last(); z[i] = zs.last(); return }
        val corner = if (t < 0.5f) leg else leg + 1
        val away = if (t < 0.5f) t else 1 - t
        if (corner == 0 || corner == xs.size - 1 || away >= CORNER) {
            x[i] = mix(xs[leg], xs[leg + 1], t)
            z[i] = mix(zs[leg], zs[leg + 1], t)
            return
        }
        val u = if (t < 0.5f) 0.5f + 0.5f * away / CORNER else 0.5f - 0.5f * away / CORNER
        x[i] = curve(xs[corner - 1], xs[corner], xs[corner + 1], u)
        z[i] = curve(zs[corner - 1], zs[corner], zs[corner + 1], u)
    }

    private fun curve(before: Float, corner: Float, after: Float, u: Float): Float {
        val from = mix(corner, before, CORNER)
        val to = mix(corner, after, CORNER)
        return (1 - u) * (1 - u) * from + 2 * u * (1 - u) * corner + u * u * to
    }

    val lastProgress get() = progress[count - 1]

    private var last = 1

    /** Finds where it is after so many seconds: [atX], [atZ], [atProgress] and the direction [alongX], [alongZ] */
    fun at(time: Float) {
        // Mostly the same stretch as last time, or the next one
        var i = last
        while (i < count - 1 && times[i] < time) i++
        while (i > 1 && times[i - 1] > time) i--
        last = i
        val span = times[i] - times[i - 1]
        val t = if (span > 0f) ((time - times[i - 1]) / span).coerceIn(0f, 1f) else 1f
        atX = mix(x[i - 1], x[i], t)
        atZ = mix(z[i - 1], z[i], t)
        atProgress = mix(progress[i - 1], progress[i], t)
        // Direction as a curve too, or it would turn in jerks
        val a = max(0, i - 2)
        val b = min(count - 1, i + 1)
        val dx = mix(x[i] - x[a], x[b] - x[i - 1], t)
        val dz = mix(z[i] - z[a], z[b] - z[i - 1], t)
        val far = sqrt(dx * dx + dz * dz)
        if (far > 1e-5f) { alongX = dx / far; alongZ = dz / far }
    }

    companion object {
        private const val POINTS_PER_TILE = 14
        private const val MOST_POINTS = 160
        /** Where a corner begins, as a share of the way to the next tile */
        private const val CORNER = 0.36f
        private const val SMOOTHED = 3
        const val SLOWEST = 0.38f
        private const val FASTEST = 1.3f
        private const val LEAST_HARDSHIP = 0.85f
        const val MOST_HARDSHIP = 1.35f
        /** Never more than this at the usual zoom, however far it goes */
        const val LONGEST = 2.0f

        /**
         *  Seconds for so many tiles: the further, the faster.
         *  @param unitScale 0.8 at the usual zoom. Closer up people are drawn smaller against the land and have more steps to take, so they get more time, within limits.
         */
        fun secondsFor(tiles: Int, perTile: Float, unitScale: Float) = min(perTile * tiles.toFloat().pow(0.62f) * closeness(unitScale), longestFor(unitScale))
        fun longestFor(unitScale: Float) = LONGEST * closeness(unitScale)
        private fun closeness(unitScale: Float) = (0.8f / max(unitScale, 0.1f)).pow(0.5f).coerceIn(1f, 1.35f)

        /** Seconds for which the map stays with a unit that has been sent off, before it goes on to the next one: as long as moves used to take. The end of a longer one is seen on the way out, or not. */
        fun watchedFor(tiles: Int) = min(0.5f * tiles, 1.6f)

        /** Degrees from one direction to another, the short way round */
        fun turnBetween(from: Float, to: Float): Float {
            var turn = (to - from) % 360f
            if (turn > 180f) turn -= 360f else if (turn < -180f) turn += 360f
            return turn
        }

        /** Seconds to stand and turn before setting off, so that nobody walks sideways for long */
        fun delayFor(turn: Float, degreesPerSecond: Float) = ((abs(turn) - 50f) / degreesPerSecond).coerceIn(0f, 0.35f)
    }
}
