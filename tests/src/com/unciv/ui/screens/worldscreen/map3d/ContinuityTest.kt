package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.ContinuityProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.random.Random

/** What meets on the 3D map meets as it would in the world: railways at switches, roads at gates, and nothing lies under a wall */
class ContinuityTest {
    /** Every way in which two to six of a tile's sides can be joined */
    private val junctions = (0 until 64).map { bits -> (0 until 6).filter { bits and (1 shl it) != 0 } }.filter { it.size >= 2 }
    private val sizes = listOf(0.15f to 0.11f, 0.17f to 0.13f, 0.25f to 0.20f, 0.20f to 0.15f, 0.24f to 0.13f, 0.19f to 0.15f)

    private fun town(seed: Int, population: Int, sides: List<Int>, rails: List<Int> = emptyList()) = CityPlan(
        Random(seed), population, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, (seed % 9) * 0.1f - 0.4f,
        isWalled = true, roadSides = sides, railSides = rails
    ) { _, _ -> true }.also { it.settle() }

    private fun eachTown(action: (name: String, plan: CityPlan, sides: List<Int>, rails: List<Int>) -> Unit) {
        for (seed in 1..24) for (population in intArrayOf(2, 9, 25)) for (sides in listOf(emptyList(), listOf(4), listOf(0, 3), listOf(1, 3, 5), listOf(0, 1, 2, 3, 4, 5))) for (rails in listOf(emptyList(), sides.take(1)))
            action("seed $seed, $population people, roads $sides, rails $rails", town(seed, population, sides, rails), sides, rails)
    }

    @Test
    fun `a train can go from every arm of a junction to every other, along a curve`() {
        for (sides in junctions) {
            val curves = ContinuityProbe.railways(sides)
            for (a in sides) for (b in sides) if (a < b) {
                val curve = curves.singleOrNull { it.from == a && it.to == b || it.from == b && it.to == a }
                assertTrue("$sides: nothing leads from $a to $b", curve != null)
                val points = curve!!.points
                val (first, last) = points.first() to points.last()
                fun isAt(point: FloatArray, side: Int) = hypot(point[0] - HexGrid3D.NEIGHBOR_X[side] / 2, point[1] - HexGrid3D.NEIGHBOR_Z[side] / 2) < 0.002f
                assertTrue("$sides: $a to $b does not reach both edges", isAt(first, curve.from) && isAt(last, curve.to))
                for ((p, q) in points.zipWithNext()) assertTrue("$sides: a bend between $a and $b", p[2] * q[2] + p[3] * q[3] > 0.97f)
            }
            assertEquals("$sides", sides.size * (sides.size - 1) / 2, curves.size)
        }
    }

    @Test
    fun `no curve is tighter than a train could take`() {
        // Real ones in yards have some 90 times the gauge. Here it is 1:7 where three sides next to each other are joined, as all of it has to fit on a tile.
        for (sides in junctions) for (curve in ContinuityProbe.railways(sides)) for ((p, q) in curve.points.zipWithNext()) {
            val turned = kotlin.math.acos((p[2] * q[2] + p[3] * q[3]).coerceIn(-1f, 1f))
            if (turned > 0.01f) assertTrue("$sides", hypot(q[0] - p[0], q[1] - p[1]) / turned > 7f * ContinuityProbe.GAUGE)
        }
    }

    @Test
    fun `a railway goes on over the edge of a tile without a bend, and bends less where the next tile has room`() {
        for (first in 0..5) for (turns in listOf(listOf(0, 2, 0), listOf(0, -2, 0), listOf(0, 1, 0), listOf(1, -1, 0), listOf(2, -2, 0), listOf(1, 1, 1), listOf(2, 2, 0))) {
            val sides = turns.runningFold(first) { side, turn -> (side + turn).mod(6) }
            val line = ContinuityProbe.chain(sides).map { it.points }
            var tightest = 9f
            for ((a, b) in line.zipWithNext()) {
                assertEquals("$sides place", 0f, hypot(a.last()[0] - b.first()[0], a.last()[1] - b.first()[1]), 0.001f)
                assertEquals("$sides direction", 1f, a.last()[2] * b.first()[2] + a.last()[3] * b.first()[3], 0.0005f)
            }
            for (part in line) for ((a, b) in part.zipWithNext()) tightest = minOf(tightest, hypot(a[0] - b[0], a[1] - b[1]) / kotlin.math.acos((a[2] * b[2] + a[3] * b[3]).coerceIn(-1f, 1f)).coerceAtLeast(1e-4f))
            val gauges = tightest / ContinuityProbe.GAUGE
            println("$turns $gauges")
            val least = if (turns == listOf(0, 2, 0) || turns == listOf(0, -2, 0)) 13f else if (turns == listOf(0, 1, 0)) 28f else if (turns.any { abs(it) == 2 }) 7.4f else 20f
            assertTrue("$sides has a radius of $gauges gauges", gauges > least)
        }
    }

    @Test
    fun `no rail ends in the middle of nowhere`() {
        for (sides in junctions) {
            val rails = ContinuityProbe.rails(sides)
            val carrying = rails.filter { !it.isGuard }
            for (rail in carrying) for (end in listOf(rail.points.first(), rail.points.last())) {
                val isAtEdge = sides.any { side -> hypot(end[0] - HexGrid3D.NEIGHBOR_X[side] / 2, end[1] - HexGrid3D.NEIGHBOR_Z[side] / 2) < 0.05f }
                // Else it lies against another one, as a blade does, or there is only the groove for the wheels between it and the next piece
                val toNext = carrying.filter { it !== rail }.minOfOrNull { other -> ContinuityProbe.distance(other, end[0], end[1]) } ?: 9f
                assertTrue("$sides: a rail ends ${end.take(2)}, $toNext from the next one", isAtEdge || toNext < 0.030f)
            }
        }
    }

    @Test
    fun `where rails cross there is a groove for the wheels`() {
        for (sides in junctions.filter { it.size > 2 }) {
            val rails = ContinuityProbe.rails(sides).filter { !it.isGuard }
            for (i in rails.indices) for (k in 0 until i) assertTrue("$sides: two rails run through each other", !ContinuityProbe.areCrossing(rails[i], rails[k]))
        }
    }

    @Test
    fun `sleepers do not lie on each other, and both rails of each track lie on some`() {
        for (sides in junctions) {
            val sleepers = ContinuityProbe.sleepers(sides)
            for (i in sleepers.indices) for (k in 0 until i) assertTrue("$sides: two sleepers cross", !ContinuityProbe.areCrossing(sleepers[i], sleepers[k]))
            // On plain track there are some 18 on each half of a tile
            assertTrue("$sides: only ${sleepers.size} sleepers", sleepers.size + ContinuityProbe.plainSleepers(sides) > 17 * sides.size)
        }
    }

    @Test
    fun `all arms of a fork open into one surface`() {
        for (sides in junctions.filter { it.size > 2 }) {
            val kerbs = ContinuityProbe.fork(sides)
            assertEquals("$sides", sides.size, kerbs.count { it[2] == 1f })
            // Seen from the middle it goes around once, always the same way
            var turned = 0.0
            for (i in kerbs.indices) {
                val a = kerbs[i]
                val b = kerbs[(i + 1) % kerbs.size]
                val step = kotlin.math.atan2((a[0] * b[1] - a[1] * b[0]).toDouble(), (a[0] * b[0] + a[1] * b[1]).toDouble())
                assertTrue("$sides: its edge turns back by $step at $i: ${kerbs.map { it.toList() }}", step > -0.02)
                turned += step
            }
            assertEquals("$sides", 2 * Math.PI, turned, 0.01)
        }
    }

    @Test
    fun `every road into a walled town arrives at a gate`() = eachTown { name, plan, sides, _ ->
        val gates = ContinuityProbe.gates(plan)
        for (side in sides) {
            val gate = gates.firstOrNull { it.side == side }
            assertTrue("$name: no gate for the road from side $side", gate != null)
            val length = hypot(gate!!.x, gate.z)
            val dx = HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.SQRT3
            val dz = HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.SQRT3
            assertTrue("$name: the road misses the gate by ${abs(gate.x * dz - gate.z * dx)}", abs(gate.x * dz - gate.z * dx) < 0.05f && length > 0.3f)
            assertTrue("$name: the gate looks elsewhere, ${gate.dx * dx + gate.dz * dz}", gate.dx * dx + gate.dz * dz > 0.82f)
        }
        assertEquals("$name: one main gate", 1, gates.count { it.isMain })
        for (a in gates) for (b in gates) if (a !== b) assertTrue("$name: two gates in one place", hypot(a.x - b.x, a.z - b.z) > 0.26f)
    }

    @Test
    fun `houses leave the streets from the gates free`() = eachTown { name, plan, sides, rails ->
        for (side in sides) for (step in 0..8) {
            val at = 0.45f + step * 0.045f
            val x = HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.SQRT3 * at
            val z = HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.SQRT3 * at
            assertTrue("$name: a house in the street to side $side", plan.lots.none { it.box.touches(x, z, if (side in rails) 0.06f else 0.03f) })
        }
    }

    @Test
    fun `nothing grows or is ploughed under a wall, whichever tile it is on`() = eachTown { name, plan, _, _ ->
        for (side in 0 until 6) {
            val land = ContinuityProbe.besideTown(plan, side)
            for (place in land.wild) assertTrue("$name: something wild ${place.toList()} on side $side", land.fromWalls(place[0], place[1]) > 0.10f)
            for (field in land.fields) for (i in 0..8) for (k in 0..8) {
                val s = i / 8f
                val t = k / 8f
                fun at(c: Int) = (field[c] * (1 - s) + field[2 + c] * s) * (1 - t) + (field[6 + c] * (1 - s) + field[4 + c] * s) * t
                assertTrue("$name: a field under the wall on side $side", land.fromWalls(at(0), at(1)) > 0.10f)
            }
        }
    }

    @Test
    fun `no field lies on a road or a railway`() {
        for (sides in junctions) for (isRail in listOf(false, true)) {
            val (fields, ways) = ContinuityProbe.fieldsBeside(sides, isRail)
            for (field in fields) for (way in ways) assertTrue("$sides, rail $isRail: a field on the way", !ContinuityProbe.isInside(field, way[0], way[1]))
        }
    }

    @Test
    fun `every railway into a town ends at a station or runs through one, and no platform is in its way`() {
        for (isWalled in listOf(false, true)) for (sides in (1 until 64).map { bits -> (0 until 6).filter { bits and (1 shl it) != 0 } }) {
            val arrival = ContinuityProbe.arrival(sides, isWalled)
            assertEquals("$sides", sides.size, arrival.ends.size + 2 * arrival.through.size)
            assertEquals("$sides", arrival.ends.size + arrival.through.size, arrival.stations.size)
            if (isWalled) assertTrue(arrival.through.isEmpty()) else if (arrival.ends.any { (it + 1) % 6 in arrival.ends }) error("$sides: two ends side by side")
            val tracks = arrival.through + arrival.ends.map { side -> ContinuityProbe.Line(listOf(0.56f, HexGrid3D.HALF_ROW).map { floatArrayOf(HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.SQRT3 * it, HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.SQRT3 * it) }, false) }
            for ((x, z, turn) in arrival.stations) {
                // Its platform reaches 0.17 to both sides, and to 0.11 in front of its middle
                for (along in listOf(-0.16f, -0.08f, 0f, 0.08f, 0.16f)) {
                    val px = x + kotlin.math.cos(turn) * along - kotlin.math.sin(turn) * 0.111f
                    val pz = z - kotlin.math.sin(turn) * along - kotlin.math.cos(turn) * 0.111f
                    assertTrue("$sides, walled $isWalled: a platform on the track", tracks.minOf { ContinuityProbe.distance(it, px, pz) } > 0.036f)
                }
            }
            for ((x, z, dx, dz) in arrival.platforms) for (along in listOf(-0.04f, 0.04f)) for (across in listOf(-0.032f, 0.032f))
                assertTrue("$sides: a platform on the track", tracks.minOf { ContinuityProbe.distance(it, x + dx * along - dz * across, z + dz * along + dx * across) } > 0.036f)
        }
    }

    @Test
    fun `no street and no lane runs over a railway or through a station`() {
        var cut = 0
        for (seed in 1..24) for (population in intArrayOf(4, 14)) for (rails in listOf(listOf(4), listOf(3, 4), listOf(4, 5), listOf(0, 1), listOf(1, 2, 4), listOf(0, 1, 3, 4))) {
            val plan = CityPlan(Random(seed), population, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, (seed % 9) * 0.1f - 0.4f,
                isWalled = false, roadSides = rails, railSides = rails) { _, _ -> true }.also { it.settle() }
            val name = "seed $seed, $population people, rails $rails"
            val tracks = ContinuityProbe.townTracks(rails)
            // The first is the avenue, those out into the country are lanes. Others are made to lead to a station.
            for ((n, street) in plan.streetLines.withIndex()) if (n == 0 || street.isLane) {
                for ((a, b) in street.points.zipWithNext()) for (i in 0..10) {
                    val x = a[0] + (b[0] - a[0]) * i / 10
                    val z = a[1] + (b[1] - a[1]) * i / 10
                    assertTrue("$name: street $n on the rails at $x $z", tracks.minOf { ContinuityProbe.distance(it, x, z) } > 0.06f)
                }
                if (hypot(street.points.last()[0], street.points.last()[1]) < 0.6f) cut++
            }
        }
        assertTrue("No street had to stop", cut > 20)
    }

    @Test
    fun `no wonder is built over a railway while there is room elsewhere`() {
        var overlapping = 0
        for (sides in (1 until 64).map { bits -> (0 until 6).filter { bits and (1 shl it) != 0 } }.filter { it.size < 4 }) for (seed in 1..3) {
            val plan = CityPlan(Random(seed), 12, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, 0f, isWalled = false, roadSides = sides, railSides = sides) { _, _ -> true }
            val arrival = ContinuityProbe.arrival(sides, false)
            for ((x, z, _) in arrival.stations) plan.reserve(x, z, 0f, 0.2f, 0.2f)
            for ((x, z, size) in plan.wonderSites(2)) for (line in arrival.through) if (line.points.any { abs(it[0] - x) < 0.18f * size && abs(it[1] - z) < 0.17f * size }) overlapping++
        }
        assertEquals(0, overlapping)
    }

    @Test
    fun `roads go around the ground of a wonder to its door`() {
        for ((radius, off) in listOf(0.42f to 0.10f, 0.55f to 0.05f, 0.60f to 0f)) for (turn in 0 until 12) for (side in 0..5) {
            val door = turn * kotlin.math.PI.toFloat() / 6
            val road = ContinuityProbe.roadAround(off, -off, radius, door, side).points
            val name = "radius $radius, door $turn, side $side"
            for (point in road) assertTrue("$name: ${hypot(point[0] - off, point[1] + off) - radius}", hypot(point[0] - off, point[1] + off) > radius + 0.05f)
            for ((a, b) in road.zipWithNext()) assertTrue("$name: a bend", a[2] * b[2] + a[3] * b[3] > 0.80f)
            assertEquals(name, 0f, hypot(road[0][0] - HexGrid3D.NEIGHBOR_X[side] / 2, road[0][1] - HexGrid3D.NEIGHBOR_Z[side] / 2), 0.001f)
            assertEquals(name, 0f, hypot(road.last()[0] - off - kotlin.math.cos(door) * (radius + 0.10f), road.last()[1] + off - kotlin.math.sin(door) * (radius + 0.10f)), 0.002f)
        }
    }
}
