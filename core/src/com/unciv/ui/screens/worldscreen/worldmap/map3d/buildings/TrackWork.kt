package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round

/**
 *  Track where several railways share a tile, piece by piece as it is laid: sleepers, rails, blades, frogs and check rails. Knows nothing of drawing.
 *
 *  Nothing here is made for one kind of junction. All routes lie on top of each other, and three rules make switches, triangles and diamond crossings of them:
 *  1. A rail that runs where there is one already is the same rail. Where it leaves the other one it does so as the blade of a switch.
 *  2. Where a rail crosses the groove along another one, in which the flanges of the wheels run, it has a gap. That makes the frogs.
 *  3. Opposite of each frog a second rail beside the outer one holds the wheels, and the sleepers under a switch are as long as both tracks are wide.
 */
internal class TrackWork(strands: List<Ways.Strand>) {
    /** A way with its length. Straight ones come first: curves branch off them, not the other way round. */
    class Route internal constructor(val strand: Ways.Strand) {
        internal val lengths = FloatArray(strand.size).also { for (i in 1 until it.size) it[i] = it[i - 1] + hypot(strand.x(i) - strand.x(i - 1), strand.z(i) - strand.z(i - 1)) }
        val length get() = lengths[lengths.size - 1]
        /** 1 if it is straight, less the more it turns */
        internal val straightness = strand.dx(0) * strand.dx(strand.size - 1) + strand.dz(0) * strand.dz(strand.size - 1)
        var x = 0f; private set
        var z = 0f; private set
        var y = 0f; private set
        var dx = 0f; private set
        var dz = 0f; private set
        /** Nothing is laid on a bridge of boards or girders, which has a deck of its own, nor where nobody sees it */
        var isHidden = false; private set
        /** On one of masonry or ballast: stones and rails go on over it, but the sleepers are in its ballast */
        var isOnDeck = false; private set
        /** How far along the first bridge reaches and where the last one begins */
        private val firstDeck = (1 until strand.size).firstOrNull { !strand.isOnBridge(it - 1) || !strand.isOnBridge(it) }?.let { lengths[it - 1] } ?: length
        private val lastDeck = (strand.size - 2 downTo 0).firstOrNull { !strand.isOnBridge(it) || !strand.isOnBridge(it + 1) }?.let { lengths[it + 1] } ?: 0f

        /** The surface of a deck is higher above the way than that of the ground. The ends of the deck dip under the road, which comes up to it there. Rails are as high as everywhere, for the sake of the trains. */
        private fun rise(at: Float): Float {
            if (strand.isRail) return 0f
            val first = if (strand.isFirstDeckFirm && firstDeck > 0f) 1f - (at - firstDeck - DECK_END) / DECK_RAMP else 0f
            val last = if (strand.isLastDeckFirm && lastDeck < length) 1f - (lastDeck - at - DECK_END) / DECK_RAMP else 0f
            return DECK_RISE * max(first, last).coerceIn(0f, 1f)
        }

        /** Goes to a place along it, and [aside] from its middle, to the right if that is more than 0 */
        fun goTo(at: Float, aside: Float = 0f) {
            var i = 1
            while (i < lengths.size - 1 && lengths[i] < at) i++
            val t = (at - lengths[i - 1]) / max(1e-6f, lengths[i] - lengths[i - 1])
            dx = mix(strand.dx(i - 1), strand.dx(i), t)
            dz = mix(strand.dz(i - 1), strand.dz(i), t)
            hypot(dx, dz).coerceAtLeast(1e-6f).let { dx /= it; dz /= it }
            // Between two points it is as round as everywhere else
            val pace = lengths[i] - lengths[i - 1]
            val a = (1 + 2 * t) * (1 - t) * (1 - t)
            val b = t * (1 - t) * (1 - t) * pace
            val c = t * t * (t - 1) * pace
            val isRound = t in 0f..1f
            x = (if (isRound) a * strand.x(i - 1) + b * strand.dx(i - 1) + (1 - a) * strand.x(i) + c * strand.dx(i) else mix(strand.x(i - 1), strand.x(i), t)) - dz * aside
            z = (if (isRound) a * strand.z(i - 1) + b * strand.dz(i - 1) + (1 - a) * strand.z(i) + c * strand.dz(i) else mix(strand.z(i - 1), strand.z(i), t)) + dx * aside
            y = mix(strand.y(i - 1), strand.y(i), t) + rise(at)
            val isOnBridge = strand.isOnBridge(i - 1) && strand.isOnBridge(i)
            isOnDeck = isOnBridge && if (at <= length / 2) strand.isFirstDeckFirm else strand.isLastDeckFirm
            isHidden = isOnBridge && !isOnDeck || strand.isInTunnel(i - 1) && strand.isInTunnel(i)
        }
    }

    /** Where a place lies beside a route: how far along, how far to the right, and the direction there */
    private class Beside {
        var at = 0f
        var aside = 0f
        var dx = 0f
        var dz = 0f
        var y = 0f
        var isWithin = false
        var distance = 0f

        fun find(route: Route, x: Float, z: Float) {
            val strand = route.strand
            var least = Float.MAX_VALUE
            isWithin = false
            for (i in 1 until strand.size) {
                val ax = strand.x(i - 1); val az = strand.z(i - 1)
                val bx = strand.x(i) - ax; val bz = strand.z(i) - az
                val whole = bx * bx + bz * bz
                if (whole < 1e-9f) continue
                val open = ((x - ax) * bx + (z - az) * bz) / whole
                val t = open.coerceIn(0f, 1f)
                val offX = x - ax - bx * t; val offZ = z - az - bz * t
                val away = offX * offX + offZ * offZ
                if (away >= least) continue
                least = away
                at = mix(route.lengths[i - 1], route.lengths[i], t)
                dx = mix(strand.dx(i - 1), strand.dx(i), t)
                dz = mix(strand.dz(i - 1), strand.dz(i), t)
                hypot(dx, dz).coerceAtLeast(1e-6f).let { dx /= it; dz /= it }
                y = mix(strand.y(i - 1), strand.y(i), t)
                // Against the normal, which turns evenly, while the pieces are straight
                aside = -offX * dz + offZ * dx
                // Not beyond its ends
                isWithin = !(i == 1 && open < -0.02f || i == strand.size - 1 && open > 1.02f)
            }
            distance = kotlin.math.sqrt(least)
        }
    }

    /** A piece of rail: x, z and height of its points, and how wide it is there as a share of a whole rail. [route], [side]: -1 left, 1 right; [isGuard] holds wheels instead of carrying them. */
    class Rail internal constructor(val points: FloatArray, val route: Int, val side: Int, val isGuard: Boolean, val from: Float, val to: Float,
        /** On [plain] track */
        val isPlain: Boolean = false,
        /** Whether it begins or ends against another rail, as the blade of a switch */
        val isBladeFrom: Boolean = false, val isBladeTo: Boolean = false) {
        val size get() = points.size / 4
    }

    /** [x], [z]: on the line of the track. [left], [right]: how far it reaches to the sides of that. */
    class Sleeper internal constructor(val x: Float, val z: Float, val y: Float, val dx: Float, val dz: Float, val left: Float, val right: Float)

    /**
     *  Even rows of sleepers, seven numbers for each of its [size] cross sections: x and z on the line of the track, the direction there, height, and how far it reaches to the left and right.
     *  @param first Number of the sleeper it begins with; there are [PER_SECTION] from one section to the next
     */
    class Bed internal constructor(val sections: FloatArray, val first: Int, internal val route: Int = 0) {
        val size get() = sections.size / 7
    }

    /** Where a rail meets one of another route: the two rails, and where along their routes */
    class Frog internal constructor(val x: Float, val z: Float, val route: Int, val side: Int, val at: Float, val other: Int, val otherSide: Int, val otherAt: Float, val sine: Float)

    val routes = strands.map { Route(it) }.sortedWith(compareBy({ round(it.straightness * 50f) }, { it.strand.from * 7 + it.strand.to }))
    val rails = ArrayList<Rail>()
    /** All but those of [plain] track. Most are in one of the [beds]. */
    val sleepers = ArrayList<Sleeper>()
    val beds = ArrayList<Bed>()
    /** Stretches where a route has no other near it, so that it looks like any other track: number of the route, its first section there and how many */
    val plain = ArrayList<Bed>()
    val frogs = ArrayList<Frog>()
    private val beside = Beside()
    /** By route, stretches where the sleepers of one before it reach under it */
    private val covered = List(routes.size) { ArrayList<FloatArray>() }
    private val shared = ArrayList<FloatArray>()
    private val isAlone = routes.map { BooleanArray(sleepersOf(it)) }
    private val inRows = HashSet<Sleeper>()

    init {
        for (i in routes.indices) findPlain(i)
        for (i in routes.indices) for (side in intArrayOf(-1, 1)) layRail(i, side)
        for (frog in frogs) guard(frog)
        for (i in routes.indices) laySleepers(i)
    }

    private fun sleepersOf(route: Route) = max(1, round(route.length / PITCH).toInt())

    private fun findPlain(i: Int) {
        val route = routes[i]
        val count = isAlone[i].size
        for (n in 0 until count) {
            route.goTo((n + FIRST) * route.length / count)
            val x = route.x; val z = route.z
            isAlone[i][n] = !route.isHidden && routes.indices.all { k -> k == i || beside.run { find(routes[k], x, z); distance } > APART }
        }
        // In whole sections, or not at all
        var n = 0
        while (n < count) {
            if (!isAlone[i][n]) { n++; continue }
            var end = n
            while (end < count && isAlone[i][end]) end++
            val sections = (end - n) / PER_SECTION
            if (sections < 2) { isAlone[i].fill(false, n, end); n = end; continue }
            isAlone[i].fill(false, n + sections * PER_SECTION, end)
            plain.add(bedOf(route, count, n, sections) { HALF_SLEEPER to HALF_SLEEPER })
            for (side in intArrayOf(-1, 1)) {
                val points = ArrayList<Float>()
                for (k in 0..sections) { route.goTo((n + k * PER_SECTION) * route.length / count, side * HALF_GAUGE); addPoint(points, route, 1f) }
                rails.add(Rail(points.toFloatArray(), i, side, false, n * route.length / count, (n + sections * PER_SECTION) * route.length / count, isPlain = true))
            }
            n = end
        }
    }

    private inline fun bedOf(route: Route, count: Int, first: Int, sections: Int, widthAt: (sleeper: Int) -> Pair<Float, Float>): Bed {
        val numbers = FloatArray((sections + 1) * 7)
        for (k in 0..sections) {
            val n = first + k * PER_SECTION
            route.goTo(n * route.length / count)
            val (left, right) = widthAt(n)
            numbers[k * 7] = route.x; numbers[k * 7 + 1] = route.z; numbers[k * 7 + 2] = route.dx; numbers[k * 7 + 3] = route.dz; numbers[k * 7 + 4] = route.y
            numbers[k * 7 + 5] = left; numbers[k * 7 + 6] = right
        }
        return Bed(numbers, first, routes.indexOf(route))
    }

    /** What is so near to rail [side] of a route at a place: 0 nothing, 1 the same rail, laid before, 2 a groove that has to stay open */
    private fun meets(i: Int, side: Int, at: Float): Int {
        val route = routes[i]
        route.goTo(at, side * HALF_GAUGE)
        val x = route.x; val z = route.z; val dx = route.dx; val dz = route.dz
        var found = 0
        for (k in routes.indices) if (k != i) {
            beside.find(routes[k], x, z)
            if (!beside.isWithin) continue
            val along = dx * beside.dx + dz * beside.dz
            val sine = abs(dx * beside.dz - dz * beside.dx)
            for (rail in intArrayOf(-1, 1)) {
                // Towards the middle of the other track
                val inwards = HALF_GAUGE - rail * beside.aside
                val isSameRail = rail == (if (along > 0f) side else -side)
                if (isSameRail && abs(inwards) < SAME && sine < 0.5f && k < i) return 1
                // The blade of a switch may lie in the groove: it is moved away. So may a rail that has only just left the other one.
                if (isSameRail && sine < BLADE_SINE) continue
                // Two that cross meet in the nose of a frog, where the one laid later begins
                if (sine > FLATTEST && inwards > (if (k < i) 0f else RAIL / 2) - 0.0005f && inwards < RAIL / 2 + GROOVE) found = 2
            }
        }
        return found
    }

    private fun layRail(i: Int, side: Int) {
        val route = routes[i]
        val steps = max(2, (route.length / STEP + 0.5f).toInt())
        val points = ArrayList<Float>()
        var from = 0f
        var isBlade = false
        fun close(to: Float, isAtRail: Boolean = false) {
            if (points.size >= 8) rails.add(Rail(points.toFloatArray(), i, side, false, from, to, isBladeFrom = isBlade, isBladeTo = isAtRail))
            points.clear()
        }
        var before = 0
        var sinceKept = 0
        for (n in 0..steps) {
            val at = route.length * n / steps
            val isDone = isAlone[i][min(isAlone[i].size - 1, (at / route.length * isAlone[i].size).toInt())]
            val met = if (isDone) 2 else meets(i, side, at)
            route.goTo(at, side * HALF_GAUGE)
            // At its own pace, as the curve has fewer points than are needed to find the gaps
            val isGap = met != 0 || route.isHidden
            if (isGap) {
                if (before == 0) { addPoint(points, route, 1f); close(at, met == 1) }
            } else {
                // The point of a blade lies against the other rail and is thin
                if (points.isEmpty()) { from = at; isBlade = before == 1; sinceKept = 0; addPoint(points, route, if (before == 1) 0.35f else 1f) }
                else if (++sinceKept % KEEP == 0 || n == steps || sinceKept == 1) addPoint(points, route, 1f)
            }
            before = if (route.isHidden) 2 else met
        }
        close(route.length)
        findFrogs(i, side, steps)
    }

    private fun addPoint(points: ArrayList<Float>, route: Route, width: Float) { points.add(route.x); points.add(route.z); points.add(route.y); points.add(width) }

    /** Where this rail crosses one of a route before it */
    private fun findFrogs(i: Int, side: Int, steps: Int) {
        val route = routes[i]
        for (k in 0 until i) {
            val last = floatArrayOf(Float.NaN, Float.NaN)
            for (n in 0..steps) {
                val at = route.length * n / steps
                route.goTo(at, side * HALF_GAUGE)
                beside.find(routes[k], route.x, route.z)
                val sine = abs(route.dx * beside.dz - route.dz * beside.dx)
                for (r in 0..1) {
                    val off = if (beside.isWithin) beside.aside - (r * 2 - 1) * HALF_GAUGE else Float.NaN
                    if (!route.isHidden && off * last[r] < 0f && abs(off) < 0.02f && sine > FLATTEST) frogs.add(Frog(route.x, route.z, i, side, at, k, r * 2 - 1, beside.at, sine))
                    if (off != 0f) last[r] = off
                }
            }
        }
    }

    /** Check rails beside the outer rails of both tracks, and the wing rails on both sides of the nose. Flat crossings only: where tracks cross steeply, a wheel finds its way. */
    private fun guard(frog: Frog) {
        if (frog.sine > STEEP) return
        addGuard(frog.route, -frog.side, frog.at, CHECK / 2)
        addGuard(frog.other, -frog.otherSide, frog.otherAt, CHECK / 2)
        addGuard(frog.route, frog.side, frog.at, WING / 2)
        addGuard(frog.other, frog.otherSide, frog.otherAt, WING / 2)
    }

    private fun addGuard(i: Int, side: Int, at: Float, half: Float) {
        val route = routes[i]
        // One for two frogs close to each other
        if (rails.any { it.isGuard && it.route == i && it.side == side && at > it.from - half && at < it.to + half }) return
        val points = ArrayList<Float>()
        val from = max(0f, at - half)
        val to = min(route.length, at + half)
        for (n in 0..3) {
            val isEnd = n == 0 || n == 3
            // Bent away at its ends, to catch the wheel
            route.goTo(mix(from, to, n / 3f).let { if (n == 1) from + 0.016f else if (n == 2) to - 0.016f else it }, side * (HALF_GAUGE - RAIL - GROOVE - if (isEnd) 0.004f else 0f))
            if (route.isHidden) return
            addPoint(points, route, 0.8f)
            // No room between the blades of several switches
            val x = route.x; val z = route.z
            for (k in routes.indices) if (k != i) {
                beside.find(routes[k], x, z)
                if (beside.isWithin && abs(abs(beside.aside) - HALF_GAUGE) < RAIL) return
            }
        }
        rails.add(Rail(points.toFloatArray(), i, side, true, from, to))
    }

    private fun laySleepers(i: Int) {
        val route = routes[i]
        // As many as the texture of plain track has, so that they go on evenly on the next tile
        val count = sleepersOf(route)
        val laid = arrayOfNulls<Sleeper>(count)
        for (n in 0 until count) {
            if (isAlone[i][n]) continue
            val at = (n + FIRST) * route.length / count
            route.goTo(at)
            val x = route.x; val z = route.z; val dx = route.dx; val dz = route.dz; var y = route.y
            if (route.isHidden || route.isOnDeck || covered[i].any { at > it[0] && at < it[1] }) continue
            var left = HALF_SLEEPER
            var right = HALF_SLEEPER
            var isTaken = false
            shared.clear()
            for (k in routes.indices) if (k != i) {
                beside.find(routes[k], x, z)
                if (!beside.isWithin) continue
                val along = dx * beside.dx + dz * beside.dz
                // Seen from here, the other track lies to the right of this one if this one lies to the left of it
                val aside = -beside.aside * (if (along > 0f) 1f else -1f)
                if (k < i) {
                    // Those of the track laid before lie here already
                    if (abs(aside) < HALF_SLEEPER * 1.35f && abs(along) < 0.9f) isTaken = true
                } else if (abs(along) > ALONG && abs(aside) < SHARED) {
                    if (aside > 0f) right = max(right, aside + HALF_SLEEPER) else left = max(left, HALF_SLEEPER - aside)
                    y = max(y, beside.y)
                    shared.add(floatArrayOf(k.toFloat(), beside.at, aside))
                }
            }
            if (isTaken) continue
            // Where two tracks part, the first of its own are cut short before those that reach under both
            for (half in SHORTER) {
                if (isRoom(x, z, dx, dz, min(left, half), right)) left = min(left, half)
                else if (isRoom(x, z, dx, dz, left, min(right, half))) right = min(right, half)
                else if (isRoom(x, z, dx, dz, min(left, half), min(right, half))) { left = min(left, half); right = min(right, half) }
                else continue
                laid[n] = Sleeper(x, z, y, dx, dz, left, right)
                sleepers.add(laid[n]!!)
                // Those of the other track are needed again where this one does not hold both of its rails
                for ((k, at, aside) in shared) if (aside + HALF_GAUGE < right && aside - HALF_GAUGE > -left) covered[k.toInt()].add(floatArrayOf(at - PITCH * 0.75f, at + PITCH * 0.75f))
                break
            }
        }
        // Where the rows of two tracks do not meet evenly, one more that is moved a little
        for (n in 0 until count) if (laid[n] == null && !isAlone[i][n]) for (shift in MOVED) {
            route.goTo(((n + FIRST + shift) * route.length / count).coerceIn(0f, route.length))
            if (route.isHidden || route.isOnDeck) continue
            val half = MOVED_HALVES.firstOrNull { isRoom(route.x, route.z, route.dx, route.dz, it, it) } ?: continue
            sleepers.add(Sleeper(route.x, route.z, route.y, route.dx, route.dz, half, half))
            break
        }
        // Those that lie in even rows
        fun isEven(n: Int) = n in 0 until count && laid[n].let { it != null && it.left >= HALF_SLEEPER && it.right >= HALF_SLEEPER }
        var n = 0
        while (n < count) {
            if (!isEven(n)) { n++; continue }
            var end = n
            while (isEven(end)) end++
            val sections = (end - n) / PER_SECTION
            if (sections > 0) {
                beds.add(bedOf(route, count, n, sections) { k -> laid[k.coerceIn(n, end - 1)]!!.let { a -> laid[(k - 1).coerceIn(n, end - 1)]!!.let { b -> (a.left + b.left) / 2 to (a.right + b.right) / 2 } } })
                for (k in n until n + sections * PER_SECTION) inRows.add(laid[k]!!)
            }
            n = end
        }
    }

    internal fun distance(route: Int, x: Float, z: Float): Float { beside.find(routes[route], x, z); return beside.distance }

    /** Where sleeper number [n] of a row lies along its route */
    internal fun placeOf(bed: Bed, n: Int) = routes[bed.route].let { (n + FIRST) * it.length / sleepersOf(it) }

    /** Where rails lie on a sleeper: how far to the right of its middle, and the direction there, three numbers each */
    internal fun railsOn(sleeper: Sleeper): List<FloatArray> {
        val found = ArrayList<FloatArray>()
        for (rail in rails) if (!rail.isGuard) for (i in 1 until rail.size) {
            val ax = rail.points[i * 4 - 4] - sleeper.x; val az = rail.points[i * 4 - 3] - sleeper.z
            val bx = rail.points[i * 4] - sleeper.x; val bz = rail.points[i * 4 + 1] - sleeper.z
            // Along the track, before and behind the sleeper
            val a = ax * sleeper.dx + az * sleeper.dz
            val b = bx * sleeper.dx + bz * sleeper.dz
            if (a * b > 0f || a == b) continue
            val t = a / (a - b)
            val aside = mix(-ax * sleeper.dz + az * sleeper.dx, -bx * sleeper.dz + bz * sleeper.dx, t)
            if (aside < -sleeper.left || aside > sleeper.right || found.any { abs(it[0] - aside) < CHAIR }) continue
            val length = hypot(bx - ax, bz - az).coerceAtLeast(1e-6f)
            found.add(floatArrayOf(aside, (bx - ax) / length, (bz - az) / length))
        }
        return found
    }

    /** Those of the [sleepers] that are in none of the [beds] */
    fun single() = sleepers.filter { it !in inRows }

    /** Whether a sleeper would lie clear of all others */
    private fun isRoom(x: Float, z: Float, dx: Float, dz: Float, left: Float, right: Float): Boolean {
        for (other in sleepers) {
            if (abs(other.x - x) + abs(other.z - z) > 0.4f) continue
            // Both ways, as the end of one may touch the side of the other
            if (isCrossing(x, z, dx, dz, left, right, other.x, other.z, other.dx, other.dz, other.left, other.right) ||
                isCrossing(other.x, other.z, other.dx, other.dz, other.left, other.right, x, z, dx, dz, left, right)) return false
        }
        return true
    }

    private fun isCrossing(x: Float, z: Float, dx: Float, dz: Float, left: Float, right: Float, otherX: Float, otherZ: Float, otherDx: Float, otherDz: Float, otherLeft: Float, otherRight: Float): Boolean {
        var before = 0f
        for (n in 0..4) {
            val aside = mix(-left, right, n / 4f)
            val offX = x - dz * aside - otherX
            val offZ = z + dx * aside - otherZ
            val along = offX * otherDx + offZ * otherDz
            val across = -offX * otherDz + offZ * otherDx
            val isBeside = across > -otherLeft - 0.004f && across < otherRight + 0.004f
            if (isBeside && (abs(along) < PITCH * 0.60f || n > 0 && along * before < 0f)) return true
            before = if (isBeside) along else 0f
        }
        return false
    }

    companion object {
        /** How much higher a stone deck lies than a road on the ground does, and how far from the bridge the road begins to rise to it, as the deck goes on a little beyond the last point that is on the bridge */
        private const val DECK_RISE = 0.0095f
        private const val DECK_END = 0.055f
        private const val DECK_RAMP = 0.05f
        /** From the middle of the track to the middle of a rail */
        const val HALF_GAUGE = 0.0300f
        /** How wide a rail is, and the groove beside it. Both larger than life, or they would not be seen. */
        const val RAIL = 0.0078f
        const val GROOVE = 0.0060f
        const val HALF_SLEEPER = 0.0580f
        /** To one side: whole, or as much as still holds both rails */
        private val SHORTER = floatArrayOf(1f, HALF_SLEEPER, 0.050f, 0.043f, 0.036f)
        private val MOVED_HALVES = floatArrayOf(HALF_SLEEPER, 0.050f, 0.043f)
        private val MOVED = floatArrayOf(0f, 0.25f, -0.25f, 0.45f, -0.45f)
        /** From one sleeper to the next, and where the first one lies, as a share of that */
        const val PITCH = 0.0250f
        private const val FIRST = 0.4375f
        /** Sleepers from one cross section of a row to the next */
        const val PER_SECTION = 4
        /** From the middle of one track to that of another that has nothing to do with it */
        private const val APART = 0.155f
        /** Closer than this two rails are one */
        private const val SAME = 0.0045f
        private const val BLADE_SINE = 0.42f
        /** Of the angle between two rails that are taken to cross and not to run along each other */
        private const val FLATTEST = 0.05f
        /** From here on a crossing needs no check rails */
        private const val STEEP = 0.72f
        private const val STEP = 0.0040f
        /** Of so many steps one is a corner of what is drawn */
        private const val KEEP = 9
        private const val CHECK = 0.15f
        private const val WING = 0.10f
        /** Two rails closer than this stand in one chair */
        private const val CHAIR = 0.013f
        /** Cosine of the angle up to which two tracks lie on the same sleepers, and how far apart they may be */
        private const val ALONG = 0.80f
        private const val SHARED = 0.1080f
    }
}
