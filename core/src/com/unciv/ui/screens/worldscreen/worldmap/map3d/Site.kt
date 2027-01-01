package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.random.Random

/** The tile being decorated: finds places on it, always the same ones for the same tile */
internal class Site(val grid: HexGrid3D, val field: TerrainField) {
    val sample = TerrainField.Sample()
    var tile = 0
        private set
    var random = Random(0)
        private set
    val x get() = grid.x[tile]
    val z get() = grid.z[tile]
    /** 0 at the equator, 1 at the poles */
    var latitude = 0f
        private set

    fun moveTo(tile: Int) {
        this.tile = tile
        random = Random(tile)
        ways = emptyList()
        latitude = abs(grid.z[tile] - (grid.minZ + grid.maxZ) / 2) / ((grid.maxZ - grid.minZ) / 2)
    }

    /** Ground height at a place relative to the tile's centre */
    fun ground(localX: Float, localZ: Float) = field.surfaceHeight(tile, x + localX, z + localZ, sample)

    /** Places on the roads and tracks through the tile, relative to its middle: nothing wild grows there */
    var ways: List<FloatArray> = emptyList()
    fun isOnWay(localX: Float, localZ: Float) = ways.any { val dx = it[0] - localX; val dz = it[1] - localZ; dx * dx + dz * dz < WAY * WAY }

    /** Whether a place lies on what [Landmarks] lay over the edge of a neighbour's tile: it brings plants of its own */
    fun isOnLandmark(localX: Float, localZ: Float): Boolean {
        for (k in 0 until 6) {
            val beside = grid.neighbors[tile * 6 + k]
            if (beside < 0 || grid.tileMap.tileList[beside].naturalWonder?.let { Landmark.of(it) } == null) continue
            val dx = localX - HexGrid3D.NEIGHBOR_X[k]
            val dz = localZ - HexGrid3D.NEIGHBOR_Z[k]
            if (dx * dx + dz * dz < LANDMARK * LANDMARK) return true
        }
        return false
    }

    /** Whether a place lies where a city next door has its world wonders, whose ground reaches to the edge of its tile */
    fun isBesideWonder(localX: Float, localZ: Float): Boolean {
        for (k in 0 until 6) {
            val beside = grid.neighbors[tile * 6 + k]
            if (beside < 0 || !grid.tileMap.tileList[beside].isCityCenter()) continue
            val dx = localX - HexGrid3D.NEIGHBOR_X[k]
            val dz = localZ - HexGrid3D.NEIGHBOR_Z[k]
            if (CityBuilder.WONDER_X.indices.any { abs(dx - CityBuilder.WONDER_X[it]) < WONDER && abs(dz - CityBuilder.WONDER_Z[it]) < WONDER }) return true
        }
        return false
    }

    /** Calls [action] with a position relative to the tile's centre and its world position, for places dry enough to stand on */
    inline fun at(localX: Float, localZ: Float, action: (x: Float, y: Float, z: Float) -> Unit) {
        if (isOnWay(localX, localZ) || !grid.tileMap.tileList[tile].isCityCenter() && localX * localX + localZ * localZ > 0.25f && isBesideWonder(localX, localZ)) return
        val atX = x + localX
        val atZ = z + localZ
        field.sample(tile, atX, atZ, sample, heightOnly = true)
        if (sample.height > 0.02f && sample.river > 0.55f) action(atX, sample.height, atZ)
    }

    fun angle() = random.nextFloat() * 2 * PI.toFloat()
    fun between(from: Float, to: Float) = from + random.nextFloat() * (to - from)
    fun chance(probability: Float) = random.nextFloat() < probability

    /** Evenly spread but irregular spots across the tile */
    inline fun scatter(count: Int, innerRadius: Float, outerRadius: Float = 0.92f, action: (localX: Float, localZ: Float) -> Unit) {
        val start = angle()
        for (i in 0 until count) {
            // Golden angle spiral, shaken
            val radius = mix(innerRadius, outerRadius, sqrt((i + random.nextFloat()) / count))
            val direction = start + i * 2.39996f + (random.nextFloat() - 0.5f) * 0.5f
            action(cos(direction) * radius, sin(direction) * radius)
        }
    }

    private companion object {
        /** From the middle of a road to the nearest trunk */
        const val WAY = 0.115f
        /** From the middle of a landmark to the nearest that grows wild. Trees in the way of it would be larger than they are. */
        const val LANDMARK = 1.16f
        /** The same from the middle of a world wonder in a city, to either side */
        const val WONDER = 0.34f
    }
}
