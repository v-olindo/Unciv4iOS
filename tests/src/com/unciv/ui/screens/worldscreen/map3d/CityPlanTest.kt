package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.RoadPaths
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.hypot
import kotlin.random.Random

class CityPlanTest {
    private val sizes = listOf(0.15f to 0.11f, 0.17f to 0.13f, 0.25f to 0.20f, 0.20f to 0.15f, 0.24f to 0.13f, 0.19f to 0.15f)

    private fun plan(seed: Int, population: Int, isWalled: Boolean = true, isLand: (Float, Float) -> Boolean) = CityPlan(
        Random(seed), population, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, seed * 0.01f - 0.2f, isWalled, isLand = isLand
    ).also { it.settle() }

    private fun houses(seed: Int, population: Int, isWalled: Boolean = true, isLand: (Float, Float) -> Boolean) = plan(seed, population, isWalled, isLand).lots.map { it.x to it.z }

    private fun housesOutsideWalls(seed: Int, population: Int): Int {
        val plan = plan(seed, population) { _, _ -> true }
        val corners = plan.wallCorners()
        return plan.lots.count { lot ->
            // Inside a convex outline, every side has it on the same hand
            val hands = corners.indices.map { i ->
                val a = corners[i]
                val b = corners[(i + 1) % corners.size]
                (b[0] - a[0]) * (lot.z - a[1]) - (b[1] - a[1]) * (lot.x - a[0]) > 0
            }
            hands.any { it != hands[0] }
        }
    }

    @Test
    fun `cities grow with their people and stay on their tile`() {
        for (seed in 1..40) {
            var before = 0
            for (population in intArrayOf(1, 5, 12, 25, 40)) {
                val houses = houses(seed, population) { _, _ -> true }
                // Once the tile is full, larger houses leave less room for small ones in the gaps
                assertTrue("seed $seed, $population people: ${houses.size} houses after $before", houses.size >= before - 2 && houses.size >= 5)
                assertTrue(houses.all { hypot(it.first, it.second) < 0.95f })
                before = houses.size
            }
        }
    }

    @Test
    fun `nothing is built in the sea`() {
        for (seed in 1..40) assertTrue(houses(seed, 15) { x, _ -> x < 0.3f }.all { it.first < 0.3f })
    }

    @Test
    fun `the same city always looks the same`() = assertEquals(houses(7, 12) { _, _ -> true }, houses(7, 12) { _, _ -> true })

    @Test
    fun `walls enclose every house`() {
        for (seed in 1..40) for (population in intArrayOf(3, 12, 30)) assertEquals("seed $seed, $population people", 0, housesOutsideWalls(seed, population))
    }

    @Test
    fun `a town without walls frays at its edge but keeps its lanes and gardens clear`() {
        for (seed in 1..40) for (population in intArrayOf(2, 7, 14)) {
            val plan = plan(seed, population, isWalled = false) { _, _ -> true }
            assertTrue(plan.lanes.isNotEmpty())
            for (lot in plan.lots) {
                assertTrue("seed $seed: off the tile", CityPlan.isOnTile(lot.x, lot.z))
                assertTrue("seed $seed: a house in a garden", plan.gardens.none { it.touches(lot.x, lot.z, 0f) })
            }
        }
    }

    @Test
    fun `unwalled towns stay out of the water too`() {
        for (seed in 1..40) {
            val plan = plan(seed, 12, isWalled = false) { x, _ -> x < 0.3f }
            assertTrue(plan.lots.all { it.x < 0.3f } && plan.gardens.all { it.x < 0.3f } && plan.lanes.all { lane -> lane.all { it[0] < 0.3f } })
        }
    }

    @Test
    fun `nobody lives where nobody wants to`() {
        for (seed in 1..20) {
            val plan = CityPlan(Random(seed), 15, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, 0f, isWalled = false, cost = { x, _ -> if (x < -0.35f) CityPlan.NOWHERE else 0f }) { _, _ -> true }
            plan.settle()
            assertTrue(plan.lots.filter { it.rank < 0.9f }.all { it.x >= -0.35f })
        }
    }

    @Test
    fun `roads run through a town without walls up to its square`() {
        for (seed in 1..40) for (sides in listOf(listOf(0), listOf(1, 4), listOf(0, 2, 3, 5))) {
            val plan = CityPlan(Random(seed), 14, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, 0f, isWalled = false, roadSides = sides) { _, _ -> true }
            plan.settle()
            for (road in RoadPaths.paths(sides, plan::squareEdge)) for (lot in plan.lots)
                assertTrue("seed $seed, sides $sides: a house on the road", CityPlan.laneDistance(road, lot.x, lot.z) > RoadPaths.HALF_WIDTH * 0.8f)
        }
    }

    private fun wonderSites(count: Int, isLand: (Float, Float) -> Boolean) = CityPlan(
        Random(3), 12, CityPlan.Size("centre", 0.5f, 0.48f), -0.02f, sizes.map { CityPlan.Size("house", it.first, it.second) }, 0.05f, 0f, false, isLand = isLand
    ).wonderSites(count)

    @Test
    fun `wonders stay on dry land where there is any`() {
        val usual = wonderSites(4) { _, _ -> true }
        // The first one would stand right in it
        val isLand = { x: Float, _: Float -> x < 0.6f }
        for (site in wonderSites(4, isLand)) assertTrue("${site.toList()}", isLand(site[0] + 0.1f, site[1]))
        val moved = wonderSites(4, isLand)
        for (i in 0 until 4) if (usual[i][0] < 0f) assertEquals(usual[i].toList().take(2), moved[i].toList().take(2))
    }

    @Test
    fun `a wonder does not move when more are built`() {
        val isLand = { x: Float, z: Float -> x < 0.55f || z < 0f }
        val all = wonderSites(4, isLand).map { it[0] to it[1] }
        for (count in 1..3) assertEquals(all.take(count), wonderSites(count, isLand).map { it[0] to it[1] })
    }

    @Test
    fun `on an island too small for them wonders keep their usual places`() =
        assertEquals(wonderSites(4) { _, _ -> true }.map { it[0] }, wonderSites(4) { x, z -> hypot(x, z) < 0.2f }.map { it[0] })
}
