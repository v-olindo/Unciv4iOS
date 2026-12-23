package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowCasters
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField

/** Builds single improvements without a screen, for tests and for keeping count of what they cost */
object WorksProbe {
    class Built(val near: Int, val far: Int, val ground: Int, val fingerprint: List<Int>)

    /** @return null if there is no model for it */
    fun build(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, resource: String?, culture: String, era: Int, isDesert: Boolean = false, isPillaged: Boolean = false): Built? {
        val site = Site(grid, field).apply { moveTo(tile) }
        val buildings = BuildingBatch(ShadowCasters())
        val ground = GroundBatch(field, grid)
        val works = Works(site, buildings, ground, Countryside(grid))
        works.improvementOf = { improvement }
        var trees = 0
        if (!works.build(improvement, resource, culture, era, Tints.PLAIN, isDesert, isPillaged) { x, y, z, size -> trees = trees * 31 + (x + y * 3 + z * 7 + size).toRawBits() }) return null
        val (near, far, look) = buildings.measure()
        val (triangles, lie) = ground.measure()
        return Built(near, far, triangles, listOf(look, lie, trees))
    }
}
