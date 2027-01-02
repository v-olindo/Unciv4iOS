package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Noise3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.round

/**
 *  Railways and roads for those who come close: rails with head, web and foot in their chairs, single sleepers and stones, kerbs, slabs and ruts. All of it is modelled in Blender,
 *  see tools/tracks3d/track.py, and laid here by the rules of [TrackWork] and [RoadFork]. It lies over the flat ways of [Roads], which are seen wherever there is none of it.
 *  Each function is a sequence of steps, as it takes longer than a frame has to spare.
 */
internal class TrackModel(private val out: WayPieces, private val era: Int) {

    /** @param lean Whether the track may still be raised on one side where it crosses the edge of the tile: 0 first, 1 last. Only if the next tile does the same. */
    fun rails(strands: List<Ways.Strand>, mayLean: (Ways.Strand, isLast: Boolean) -> Boolean): Sequence<Unit> = sequence {
        val work = TrackWork(strands)
        val isAlone = strands.size == 1
        val leans = work.routes.map { if (isAlone) leanOf(it, mayLean(it.strand, false), mayLean(it.strand, true)) else LEVEL }
        out.isCrowded = strands.size > MANY
        for ((i, route) in work.routes.withIndex()) bed(work, i, route, leans[i])
        yield(Unit)
        val chair = out.nameOf("track/chair", era)
        for (bed in work.plain) {
            val route = work.routes[bed.route]
            val lean = leans[bed.route]
            for (n in bed.first until bed.first + (bed.size - 1) * TrackWork.PER_SECTION) {
                val at = work.placeOf(bed, n)
                route.goTo(at)
                if (route.isHidden || route.isOnDeck) continue
                val tilt = lean(at)
                sleeper(route.x, route.y, route.z, route.dx, route.dz, 1f, n, tilt)
                for (side in SIDES) out.put(chair, route.x - route.dz * side, route.y + side * tilt, route.z + route.dx * side, route.dx, route.dz, aside = if (side < 0f) -1f else 1f)
                if (n % 16 == 15) yield(Unit)
            }
        }
        for ((n, it) in work.sleepers.withIndex()) {
            val aside = (it.right - it.left) / 2
            sleeper(it.x - it.dz * aside, it.y, it.z + it.dx * aside, it.dx, it.dz, (it.left + it.right) / (2 * TrackWork.HALF_SLEEPER), n, 0f)
            for ((across, dx, dz) in work.railsOn(it)) out.put(chair, it.x - it.dz * across, it.y, it.z + it.dx * across, dx, dz, aside = if (across < 0f) -1f else 1f)
            if (n % 16 == 15) yield(Unit)
        }
        for ((n, rail) in work.rails.withIndex()) {
            rail(work.routes[rail.route], rail, leans[rail.route])
            if (n % 8 == 7) yield(Unit)
        }
        for (frog in work.frogs) if (frog.sine < 0.62f) frog(work, frog)
        out.isCrowded = false
    }

    /** How much higher the right side of a track is, for each unit across: as real ones it lies aslant in curves, the more the sharper they are, and comes up to that little by little */
    private fun leanOf(route: TrackWork.Route, isFreeFirst: Boolean, isFreeLast: Boolean): (Float) -> Float {
        fun direction(at: Float): Float { route.goTo(at); return atan2(route.dz, route.dx) }
        val count = 12
        val samples = FloatArray(count + 1) { n ->
            val at = route.length * n / count
            val a = max(0f, at - 0.05f)
            val b = min(route.length, at + 0.05f)
            var turned = direction(b) - direction(a)
            if (turned > Math.PI) turned -= 2 * Math.PI.toFloat() else if (turned < -Math.PI) turned += 2 * Math.PI.toFloat()
            val fade = (if (isFreeFirst) 1f else smoothStep(0f, 0.3f, at)) * (if (isFreeLast) 1f else smoothStep(0f, 0.3f, route.length - at))
            // Turning to the right, the left rail is the outer one
            -(turned / max(0.01f, b - a) * 0.075f).coerceIn(-MOST_LEAN, MOST_LEAN) * fade
        }
        return { at -> (at / route.length * count).coerceIn(0f, count - 0.001f).let { samples[it.toInt()] + (samples[it.toInt() + 1] - samples[it.toInt()]) * (it - it.toInt()) } }
    }

    private fun sleeper(x: Float, y: Float, z: Float, dx: Float, dz: Float, length: Float, n: Int, tilt: Float) {
        // No two next to each other alike, and every other one turned around
        val kind = (Noise3D.hash(n, (x * 977).toInt(), 411) * 3).toInt().coerceIn(0, 2)
        val name = if (era >= 6) "track/sleeper0@6" else SLEEPERS[kind]
        if (tilt == 0f) return out.put(name, x, y, z, dx, dz, along = if (n % 2 == 0) 1f else -1f, aside = length)
        out.putTilted(name, x, y, z, dx, dz, if (n % 2 == 0) 1f else -1f, tilt)
    }

    /** Broken stone under a route, but only where that of another is not there already */
    private fun bed(work: TrackWork, i: Int, route: TrackWork.Route, lean: (Float) -> Float) {
        val count = max(1, round(route.length / PIECE).toInt())
        val length = route.length / count
        for (n in 0 until count) {
            fun isTaken(at: Float): Boolean {
                route.goTo(at)
                val x = route.x; val z = route.z
                return route.isHidden || route.isOnDeck || (0 until i).any { k -> work.distance(k, x, z) < if (out.isCrowded) 0.034f else 0.012f }
            }
            if (isTaken((n + 0.1f) * length) && isTaken((n + 0.9f) * length)) continue
            val isTurned = n % 3 == 1
            out.bend(if (Noise3D.hash(n, i, 412) < 0.5f) "track/bed0" else "track/bed1", route, if (isTurned) (n + 1) * length else n * length, length / PIECE * if (isTurned) -1f else 1f,
                isFlipped = isTurned, lift = if (i == 0) 0f else -0.0004f, lean = lean)
        }
    }

    private fun rail(route: TrackWork.Route, rail: TrackWork.Rail, lean: (Float) -> Float) {
        val side = rail.side * TrackWork.HALF_GAUGE
        if (rail.isGuard) {
            val count = max(1, round((rail.to - rail.from) / STEP).toInt())
            val length = (rail.to - rail.from) / count
            val inside = side - rail.side * (TrackWork.RAIL + TrackWork.GROOVE)
            for (n in 0 until count) out.bend("track/guard", route, rail.from + n * length, length / STEP, inside, isFlipped = rail.side > 0,
                // Bent away at its ends, to catch the wheels
                shift = { at -> -rail.side * 0.0045f * max(0f, 1f - min(at - rail.from, rail.to - at) / 0.022f) })
            return
        }
        var from = rail.from
        var to = rail.to
        val blade = min(BLADE, (to - from) * if (rail.isBladeFrom && rail.isBladeTo) 0.5f else 1f)
        if (rail.isBladeFrom) { out.bend("track/blade", route, from, blade / BLADE, side); from += blade }
        if (rail.isBladeTo) { out.bend("track/blade", route, to, -blade / BLADE, side, isFlipped = true); to -= blade }
        if (to - from < 0.002f) return
        val count = max(1, round((to - from) / STEP).toInt())
        val length = (to - from) / count
        for (n in 0 until count) out.bend("track/rail", route, from + n * length, length / STEP, side, lean = lean)
        if (era >= 6) return
        // Bolted together every now and then, both rails at the same place
        for (n in 1..(route.length / JOINT).toInt()) (n * JOINT).let { at -> if (at > from + 0.02f && at < to - 0.02f) { route.goTo(at, side); out.put("track/joint", route.x, route.y + side * lean(at), route.z, route.dx, route.dz) } }
    }

    private fun frog(work: TrackWork, frog: TrackWork.Frog) {
        val own = work.routes[frog.route]
        val other = work.routes[frog.other]
        own.goTo(frog.at)
        var dx = own.dx; var dz = own.dz
        other.goTo(frog.otherAt)
        val way = if (dx * other.dx + dz * other.dz < 0f) -1f else 1f
        dx += other.dx * way; dz += other.dz * way
        val y = max(own.y, other.y)
        hypot(dx, dz).coerceAtLeast(1e-5f).let { dx /= it; dz /= it }
        // Towards where the tracks part
        own.goTo(frog.at + 0.05f)
        val after = work.distance(frog.other, own.x, own.z)
        own.goTo(frog.at - 0.05f)
        if (work.distance(frog.other, own.x, own.z) > after) { dx = -dx; dz = -dz }
        // The blunter the nose, the shorter
        out.put("track/frog", frog.x, y, frog.z, dx, dz, along = (0.28f / frog.sine).coerceIn(0.55f, 1.6f))
    }

    /** Rods beside the track, from the stand that moves a switch to the cabin */
    fun rods(strand: Ways.Strand, isFromStart: Boolean) {
        val route = TrackWork.Route(strand)
        for (n in 0 until 3) {
            val from = (n + 0.35f) * PIECE
            val at = if (isFromStart) from else route.length - from
            route.goTo(at)
            if (route.isHidden) return
            out.bend("track/rods", route, at, if (isFromStart) 1f else -1f, if (isFromStart) ROD_SIDE else -ROD_SIDE, isFlipped = !isFromStart)
        }
    }

    //region Roads

    enum class Surface { Dirt, Slabs, Asphalt }

    /** What lies along both sides and on a road that meets no other
     *  @param width 1 for a whole one
     *  @param isFree Whether nothing else lies at a place: no railway, no yard. [isEdgeFree]: the same for its kerbs, which are left out where others join */
    fun road(strand: Ways.Strand, surface: Surface, width: Float, isFree: (Float, Float) -> Boolean, isEdgeFree: (Float, Float) -> Boolean = isFree, hasPosts: Boolean = true): Sequence<Unit> = sequence {
        val route = TrackWork.Route(strand)
        for (side in intArrayOf(-1, 1)) { kerb(route, side * EDGE * width, side < 0, surface, isEdgeFree); yield(Unit) }
        if (surface == Surface.Dirt) earth(route, width, isFree)
        if (surface == Surface.Slabs) for (step in slabs(route, 0f, route.length, isFree, width)) yield(step)
        if (hasPosts) posts(route, surface, isFree)
    }

    /** One where several roads meet */
    fun fork(fork: RoadFork, roads: List<Ways.Strand>, surface: Surface, isFree: (Float, Float) -> Boolean): Sequence<Unit> = sequence {
        for (arm in fork.arms) {
            val route = TrackWork.Route(arm.strand)
            val from = route.lengths[min(arm.first, arm.last)]
            val to = route.lengths[max(arm.first, arm.last)]
            for (side in intArrayOf(-1, 1)) kerb(route, side * EDGE, side < 0, surface, isFree, from, to)
            if (surface == Surface.Slabs) for (step in slabs(route, from, to, isFree)) yield(step)
            yield(Unit)
        }
        // Around the corners
        val kerbs = fork.kerbs
        var n = 0
        while (n < kerbs.size) {
            if (kerbs[n].isMouth) { n++; continue }
            var end = n
            while (end + 1 < kerbs.size && !kerbs[end + 1].isMouth) end++
            if (end > n) line(kerbs.subList(n, end + 1))?.let { kerb(it, 0f, true, surface, isFree) }
            n = end + 1
        }
        if (surface == Surface.Dirt) for ((n, road) in roads.withIndex()) earth(TrackWork.Route(road), 1f, isFree, -0.0007f * n)
        if (surface == Surface.Slabs) middle(fork, isFree)
    }

    private fun line(kerbs: List<RoadFork.Kerb>): TrackWork.Route? {
        val points = FloatArray(kerbs.size * Ways.STRIDE)
        for ((i, kerb) in kerbs.withIndex()) {
            points[i * Ways.STRIDE] = kerb.x; points[i * Ways.STRIDE + 1] = kerb.z
            points[i * Ways.STRIDE + 2] = -kerb.nz; points[i * Ways.STRIDE + 3] = kerb.nx
            points[i * Ways.STRIDE + 4] = kerb.y
        }
        return TrackWork.Route(Ways.Strand(0, -1, -1, false, points)).takeIf { it.length > 0.02f }
    }

    private fun kerb(route: TrackWork.Route, side: Float, isLeft: Boolean, surface: Surface, isFree: (Float, Float) -> Boolean, from: Float = 0f, to: Float = route.length) {
        val name = when (surface) { Surface.Dirt -> "road/verge"; Surface.Slabs -> "road/kerb"; Surface.Asphalt -> "road/edge@5" }
        val count = max(1, round((to - from) / PIECE).toInt())
        val length = (to - from) / count
        for (n in 0 until count) {
            route.goTo(from + (n + 0.5f) * length, side)
            if (route.isHidden || !isFree(route.x, route.z)) continue
            out.bend(name, route, from + n * length, length / PIECE, side, isFlipped = !isLeft, lift = LIFT, begin = if (surface == Surface.Dirt) (from + n * length) * max(1f, round(route.length * EARTH)) / route.length else 0f)
        }
    }

    /** The surface of a road of earth, with the ruts of its wheels. Where several cross, one lies over the other by less than it is uneven: nobody can follow a rut through there. */
    private fun earth(route: TrackWork.Route, width: Float, isFree: (Float, Float) -> Boolean, lift: Float = 0f) {
        val count = max(1, round(route.length / PIECE).toInt())
        val length = route.length / count
        // Whole ones, so that the picture goes on evenly on the next tile
        val repeats = max(1f, round(route.length * EARTH)) / route.length
        for (n in 0 until count) {
            route.goTo((n + 0.5f) * length)
            if (route.isHidden || !isFree(route.x, route.z)) continue
            out.bend("road/earth", route, n * length, length / PIECE, lift = LIFT + lift, width = width, begin = n * length * repeats)
        }
    }

    private fun slab(x: Float, y: Float, z: Float, dx: Float, dz: Float, along: Float, across: Float, seed: Int) {
        val chance = Noise3D.hash(seed, (x * 991).toInt(), (z * 983).toInt())
        val turn = (chance - 0.5f) * 0.10f
        out.put(SLABS[(chance * 3).toInt().coerceIn(0, 2)], x, y + LIFT + (chance * 7 % 1f - 0.5f) * 0.0014f, z, dx - dz * turn, dz + dx * turn, along = (along - 0.0018f) / SLAB, aside = (across - 0.0018f) / SLAB)
    }

    private fun slabs(route: TrackWork.Route, from: Float, to: Float, isFree: (Float, Float) -> Boolean, width: Float = 1f): Sequence<Unit> = sequence {
        val inner = EDGE * width - (EDGE - INNER)
        val rows = max(1, round((to - from) / ROW).toInt())
        val length = (to - from) / rows
        for (row in 0 until rows) {
            val at = from + (row + 0.5f) * length
            route.goTo(at)
            if (route.isHidden) continue
            // Each row begins with another stone than the one before
            val shift = Noise3D.hash(row, (from * 100).toInt(), 413)
            var left = -inner
            var n = 0
            while (left < inner - 0.004f) {
                val right = min(inner, left + STONE * (if (n == 0) 0.45f + 0.8f * shift else 0.85f + 0.35f * Noise3D.hash(row, n, 414)))
                val end = if (inner - right < STONE * 0.4f) inner else right
                route.goTo(at, (left + end) / 2)
                if (isFree(route.x, route.z)) slab(route.x, route.y, route.z, route.dx, route.dz, length, end - left, n)
                left = end
                n++
            }
            if (row % 8 == 7) yield(Unit)
        }
    }

    /** The place between the arms, in rows across the straightest way through it */
    private fun middle(fork: RoadFork, isFree: (Float, Float) -> Boolean) {
        val main = fork.arms[0].strand
        pave(fork.kerbs.map { floatArrayOf(it.x, it.z) }, fork.y, main.dx(main.size / 2), main.dz(main.size / 2), isFree) { fork.kerbs[it].isMouth && !fork.kerbs[(it + 1) % fork.kerbs.size].isMouth && fork.kerbs[it].let { kerb ->
            // From one side of a mouth to the other
            fork.kerbs[(it + 1) % fork.kerbs.size].let { next -> hypot(next.x - kerb.x, next.z - kerb.z) > EDGE } } }
    }

    /** Slabs within an outline, x and z of each corner, in rows across a direction. @param isOpen Whether stones may go on over the line from corner number n to the next */
    fun pave(outline: List<FloatArray>, y: Float, dx: Float, dz: Float, isFree: (Float, Float) -> Boolean, isOpen: (n: Int) -> Boolean) {
        /** From the nearest edge inwards: how far, if it is inside at all */
        fun room(x: Float, z: Float): Float {
            var isInside = false
            var least = 9f
            for (n in outline.indices) {
                val a = outline[n]
                val b = outline[(n + 1) % outline.size]
                if ((a[1] > z) != (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) isInside = !isInside
                val px = b[0] - a[0]; val pz = b[1] - a[1]
                val t = (((x - a[0]) * px + (z - a[1]) * pz) / (px * px + pz * pz).coerceAtLeast(1e-9f)).coerceIn(0f, 1f)
                if (!isOpen(n)) least = min(least, hypot(x - a[0] - px * t, z - a[1] - pz * t))
            }
            return if (isInside) least else -1f
        }
        val middleX = outline.sumOf { it[0].toDouble() }.toFloat() / outline.size
        val middleZ = outline.sumOf { it[1].toDouble() }.toFloat() / outline.size
        val reach = outline.maxOf { hypot(it[0] - middleX, it[1] - middleZ) }
        val rows = (reach / ROW).toInt() + 1
        val columns = (reach / STONE).toInt() + 1
        for (row in -rows..rows) {
            val shift = Noise3D.hash(row, outline.size, 415) * STONE
            for (n in -columns..columns) {
                val along = row * ROW
                val across = n * STONE + shift
                val x = middleX + dx * along - dz * across
                val z = middleZ + dz * along + dx * across
                if (room(x, z) > 0.007f && isFree(x, z)) slab(x, y, z, dx, dz, ROW, STONE, n)
            }
        }
    }

    private fun posts(route: TrackWork.Route, surface: Surface, isFree: (Float, Float) -> Boolean) {
        if (surface == Surface.Dirt || route.length < 0.9f) return
        val name = if (surface == Surface.Slabs) "road/post" else "road/post@5"
        for (n in 0 until if (surface == Surface.Slabs) 1 else 4) for (side in if (surface == Surface.Slabs) RIGHT else BOTH) {
            route.goTo(if (surface == Surface.Slabs) route.length * 0.3f else (n + 0.5f) * route.length / 4, side * (EDGE + 0.024f))
            if (!route.isHidden && !route.isOnDeck && isFree(route.x, route.z)) out.put(name, route.x, route.y + LIFT - 0.002f, route.z, route.dx * side, route.dz * side)
        }
    }

    //endregion

    companion object {
        /** Routes through one junction, beyond which it is a tangle */
        private const val MANY = 3
        private val LEVEL: (Float) -> Float = { 0f }
        /** Lengths of the pieces */
        private const val PIECE = 0.1f
        private const val STEP = 0.05f
        private const val BLADE = 0.15f
        private const val JOINT = 0.2f
        /** Of a track in a curve: 5 degrees */
        private const val MOST_LEAN = 0.085f
        private const val ROD_SIDE = 0.097f
        private val SIDES = floatArrayOf(-TrackWork.HALF_GAUGE, TrackWork.HALF_GAUGE)
        private val SLEEPERS = Array(3) { "track/sleeper$it" }
        private val SLABS = Array(3) { "road/slab$it" }
        private val RIGHT = intArrayOf(1)
        private val BOTH = intArrayOf(-1, 1)
        /** Repeats of the texture of an earth road for each unit, as on the flat one */
        private val EARTH = GroundBatch.repeatsPerUnit(RoadPaths.HALF_WIDTH * 2)
        /** From the middle of a road to its edge, and to the inner side of a kerb */
        private const val EDGE = RoadPaths.HALF_WIDTH * 0.68f
        private const val INNER = EDGE - 0.0035f
        /** Of the slabs as they are modelled, and as they are laid */
        private const val SLAB = 0.030f
        private const val STONE = 0.0250f
        private const val ROW = 0.0220f
        /** Above the way, clear of the ground */
        private const val LIFT = 0.0060f
    }
}
