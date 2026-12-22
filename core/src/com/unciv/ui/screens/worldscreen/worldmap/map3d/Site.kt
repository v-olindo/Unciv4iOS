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
        latitude = abs(grid.z[tile] - (grid.minZ + grid.maxZ) / 2) / ((grid.maxZ - grid.minZ) / 2)
    }

    /** Ground height at a place relative to the tile's centre */
    fun ground(localX: Float, localZ: Float) = field.surfaceHeight(tile, x + localX, z + localZ, sample)

    /** Calls [action] with a position relative to the tile's centre and its world position, for places dry enough to stand on */
    inline fun at(localX: Float, localZ: Float, action: (x: Float, y: Float, z: Float) -> Unit) {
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
}
