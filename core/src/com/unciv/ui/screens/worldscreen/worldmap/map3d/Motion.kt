package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.MathUtils
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Bearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Gaits
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Pace
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Individual
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Step
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/** Sets the height of the ground, and its slope, under number [i] of a figure */
internal fun interface Footing {
    fun fit(figure: Figure, i: Int)
}

/**
 *  What somebody on the move remembers from one frame to the next, one for each of a group: where they were, how fast they go, which foot is next.
 *
 *  It looks only at how figures change their place, whoever moves them: a march, a charge, a garrison running out. So the feet fit the way in all of these.
 *  It exists from the first step until they stand still again, and is blended with whatever they did before and do next.
 */
class Motion(val size: Int) {
    /** How much of this is seen, 0 to 1. The rest is the clip they stand or fight in. */
    var weight = 0f
        private set
    var isOver = false
        private set
    /** Where each is, apart from the place in the formation */
    val aheadX = FloatArray(size)
    val aheadZ = FloatArray(size)
    private val lastX = FloatArray(size) { Float.NaN }
    private val lastZ = FloatArray(size)
    private val lastY = FloatArray(size)
    private val paces = Array(size) { Pace() }
    private var lastFacing = Float.NaN
    private var turning = 0f
    private var spun = 0f
    private var halted = -1f
    private var time = 0f

    /** Degrees, for aircraft, into a turn */
    var bank = 0f
        private set

    /** Counts up with every foot that comes down */
    fun stepsOf(i: Int) = paces[i].steps
    /** How hard it is for them, 0 to 1 */
    val effort get() = paces[0].strain

    /**
     *  @param rough how heavy the ground is, 0 to 1
     *  @param column 1 where the way is as narrow as a bridge, 0 in the open
     *  @param route and [routeTime] if it is on a march: then stragglers are a little behind on the same way
     */
    internal fun update(figure: Figure, delta: Float, unitScale: Float, leg: Float, bearing: Bearing, rough: Float, route: Route?, routeTime: Float, column: Float, footing: Footing) {
        time += delta
        val isGoing = figure.clip == "walk"
        val facing = figure.facing
        val turned = if (lastFacing.isNaN()) 0f else Route.turnBetween(lastFacing, facing)
        lastFacing = facing
        if (delta > 0f) turning += (turned / delta - turning) * Pace.share(delta * 9f)
        spun += turned * MathUtils.degreesToRadians
        // Crews run from where they wait to where they push, a pace or two
        val isRehearsed = bearing == Bearing.Crew && figure.model?.isRehearsed == true
        val scale = unitScale * figure.size
        val aheadFacingX = MathUtils.sinDeg(facing)
        val aheadFacingZ = MathUtils.cosDeg(facing)

        if (route != null) spreadOut(figure, unitScale, bearing, route, routeTime, delta, column)
        else for (i in 0 until size) { aheadX[i] = 0f; aheadZ[i] = 0f }

                for (i in 0 until min(size, figure.formation.size)) {
            val x = figure.placeX(i, unitScale)
            val z = figure.placeZ(i, unitScale)
            footing.fit(figure, i)
            val y = figure.heights[i]
            if (lastX[i].isNaN() && bearing != Bearing.Drilled) paces[i].phase = figure.people[i].asideZ * 0.5f + 0.5f
            val dx = x - lastX[i]
            val dz = z - lastZ[i]
            val isFirst = lastX[i].isNaN() || abs(dx) + abs(dz) > 1.5f // the other side of a wrapping world
            // Backwards too, as when they fall back facing the enemy
            var way = 0f
            if (!isFirst && isGoing) {
                val forward = dx * aheadFacingX + dz * aheadFacingZ
                val far = sqrt(dx * dx + dz * dz)
                way = if (forward >= 0f) mix(forward, far, 0.5f) else forward
            }
            // Whoever turns on the spot steps round
            val round = if (bearing == Bearing.Ship || bearing == Bearing.Tracked) 0f else abs(turned) * TURN_STEPS * max(0f, 1f - abs(paces[i].speed) / leg) / 360f
            paces[i].advance(delta, way / scale, if (isFirst) 0f else (y - lastY[i]) / scale, figure.grades[i], leg, bearing, rough, round)
            lastX[i] = x
            lastZ[i] = z
            lastY[i] = y
        }

        if (figure.isAircraft) {
            bank += ((-turning * 0.55f).coerceIn(-42f, 42f) * min(1f, weight + 0.2f) - bank) * Pace.share(delta * 5f)
        }
        val isTurningRound = figure.clip == "idle" && bearing.let { it.isOnFoot || it.isRidden || it == Bearing.Crew } && abs(turning) > 60f
        when {
            isGoing || isTurningRound -> {
                halted = -1f
                weight = min(1f, weight + delta / if (isRehearsed) TO_POSTS_SECONDS else BEGIN_SECONDS)
            }
            // A blow cannot wait
            figure.clip != "idle" -> weight -= delta / STRIKE_SECONDS
            else -> {
                if (halted < 0f) halted = 0f
                halted += delta
                if (halted > if (isRehearsed) 0f else settling(bearing)) weight -= delta / END_SECONDS
            }
        }
        if (weight <= 0f) { weight = 0f; isOver = !isGoing }
    }

    private fun weariness(i: Int) = paces[i].weariness

    /** Until they stand still. Those who have had a climb take a moment longer. */
    private fun settling(bearing: Bearing): Float {
        var most = 0f
        if (bearing.isOnFoot || bearing == Bearing.Crew) for (i in 0 until size) most = max(most, weariness(i))
        return when {
            most > Gaits.WEARY -> Gaits.REST_SECONDS
            bearing == Bearing.Tracked -> 0.7f
            bearing.isRidden -> 0.95f
            bearing == Bearing.Ship || bearing == Bearing.Aircraft -> 0.1f
            else -> 0.35f
        }
    }

    /** Not in line like toy soldiers: some set off a moment later, nobody walks quite straight, and at the end all are in their places */
    private fun spreadOut(figure: Figure, unitScale: Float, bearing: Bearing, route: Route, routeTime: Float, delta: Float, column: Float) {
        route.at(routeTime)
        val x = route.atX
        val z = route.atZ
        if (lags[0].isNaN()) setLags(figure, bearing, route.alongX, route.alongZ)
        for (i in 0 until size) {
            val person = figure.people[i]
            route.at(routeTime - lags[i])
            val left = min(route.atProgress, route.lastProgress - route.atProgress)
            val loose = smoothStep(0f, 0.45f, left) * bearing.straggling * unitScale * 0.55f * MathUtils.sin(route.atProgress * 4.3f + person.asideX * 9f)
            // A gun is pushed from heave to heave
            val heave = if (bearing == Bearing.Crew) -0.030f * unitScale * (0.25f + paces[i].strain) * smoothStep(0f, 0.2f, left) * MathUtils.sin(MathUtils.PI2 * 2 * paces[i].phase + 0.4f) else 0f
            // On a road and on a bridge they fall in behind each other
            val slot = figure.formation[i]
            val aside = (slot.x * route.alongZ - slot.z * route.alongX) * unitScale
            files[i] += (column - files[i]) * Pace.share(delta * 5f)
            val narrow = files[i] * smoothStep(0f, 0.5f, left)
            val across = loose * (1f - narrow) - aside * 0.88f * narrow
            // In the order they are in anyway, with room for each
            val behind = narrow * (0.5f * (size - 1) - rankOf(figure, i, route)) * FILE_GAP * unitScale * (if (bearing.isRidden) 1.7f else 1f)
            aheadX[i] = route.atX - x + route.alongZ * across + route.alongX * (heave + behind)
            aheadZ[i] = route.atZ - z - route.alongX * across + route.alongZ * (heave + behind)
        }
        route.at(routeTime)
    }

    /** How far each has fallen in, 0 to 1 */
    private val files = FloatArray(size)

    /** 0 for whoever goes first. The formation keeps its own length, so this only adds what is missing between them. */
    private fun rankOf(figure: Figure, i: Int, route: Route): Float {
        val own = figure.formation[i].x * route.alongX + figure.formation[i].z * route.alongZ
        var rank = 0f
        // Smoothly, as two may change places in a bend
        for (k in 0 until size) if (k != i) rank += smoothStep(-0.15f, 0.15f, figure.formation[k].x * route.alongX + figure.formation[k].z * route.alongZ - own)
        return rank
    }

    /** Seconds each is behind the first */
    private val lags = FloatArray(size) { Float.NaN }

    /** Those at the back set off last, or they would run into the others */
    private fun setLags(figure: Figure, bearing: Bearing, alongX: Float, alongZ: Float) {
        var first = -Float.MAX_VALUE
        var last = Float.MAX_VALUE
        for (i in 0 until size) {
            val ahead = figure.formation[i].x * alongX + figure.formation[i].z * alongZ
            first = max(first, ahead)
            last = min(last, ahead)
        }
        for (i in 0 until size) {
            val ahead = figure.formation[i].x * alongX + figure.formation[i].z * alongZ
            val behind = if (first - last < 0.01f) 0f else (first - ahead) / (first - last)
            lags[i] = bearing.straggling * behind * (0.75f + 0.25f * figure.people[i].asideZ)
        }
    }

    fun write(step: Step, i: Int, person: Individual, bearing: Bearing, leg: Float) {
        step.bearing = bearing
        step.index = i
        step.outfit = person.outfit
        val pace = paces[i]
        step.phase = pace.phase
        step.stride = pace.stride
        step.speed = abs(pace.speed) / leg
        step.grade = pace.grade * if (pace.speed < 0f && !bearing.isLong) -1f else 1f
        step.strain = pace.strain
        step.turning = turning
        step.acceleration = pace.acceleration
        step.travelled = pace.travelled
        step.spun = spun
        step.halted = halted
        step.weariness = weariness(i)
        step.chance = person.asideX * 0.5f + 0.5f
        step.time = time
    }

    companion object {
        private const val BEGIN_SECONDS = 0.14f
        private const val END_SECONDS = 0.30f
        private const val TO_POSTS_SECONDS = 0.45f
        private const val STRIKE_SECONDS = 0.12f
        /** Cycles of the legs for a whole turn on the spot */
        private const val TURN_STEPS = 3.2f
        private const val FILE_GAP = 0.20f
    }
}
