package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MeshWriter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.ShadowCasters
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField

/** Builds single improvements without a screen, for tests and for keeping count of what they cost */
object WorksProbe {
    class Built(val near: Int, val far: Int, val ground: Int, val fingerprint: List<Int>)

    val lands = Works.Land.entries.map { it.name }

    /** A barbarian camp or, with [shore] null, ancient ruins. [before] is built first by the same hands, and not counted. */
    fun buildWild(grid: HexGrid3D, field: TerrainField, tile: Int, land: String, shore: Int?, before: String? = null): Built {
        val site = Site(grid, field).apply { moveTo(tile) }
        val buildings = BuildingBatch(ShadowCasters())
        val ground = GroundBatch(field, grid)
        val works = Works(site, buildings, ground, Countryside(grid, field))
        if (before != null) works.build(before, null, "EastAsia", 5, Tints.PLAIN, isDesert = false, isPillaged = false) { _, _, _, _ -> }
        val (nearBefore, farBefore) = buildings.measure()
        val (groundBefore, _) = ground.measure()
        site.moveTo(tile)
        works.taken.clear()
        var trees = 0
        if (shore != null) works.encampment(Works.Land.valueOf(land), shore)
        else works.ancientRuins(Works.Land.valueOf(land)) { x, y, z, size -> trees = trees * 31 + (x + y * 3 + z * 7 + size).toRawBits() }
        val (near, far, look) = buildings.measure()
        val (triangles, lie) = ground.measure()
        return Built(near - nearBefore, far - farBefore, triangles - groundBefore, listOf(look, lie, trees))
    }

    /** Corners of all moving parts of an improvement at a moment, as they go to the graphics card */
    fun movingParts(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, resource: String?, culture: String, era: Int, isPillaged: Boolean, times: List<Float>, isWorked: Boolean = true): List<Int> {
        // As TileDecorator does
        val buildings = BuildingBatch(ShadowCasters()).apply { if (isPillaged) charring = 0.80f }
        val works = Works(Site(grid, field).apply { moveTo(tile) }, buildings, GroundBatch(field, grid), Countryside(grid, field))
        works.isWorked = isWorked
        works.improvementOf = { improvement }
        works.build(improvement, resource, culture, era, Tints.PLAIN, isDesert = false, isPillaged = isPillaged) { _, _, _, _ -> }
        if (works.movers.isEmpty()) return emptyList()
        val writer = MeshWriter(BuildingBatch.FLOATS_PER_VERTEX)
        return times.map { time ->
            writer.clear()
            for (mover in works.movers) mover.write(writer, time, 0f)
            writer.fingerprint()
        }
    }

    /**
     *  Fields of a tile, as far as the land allows them.
     *  @return Corners of all plots in use, x and z in turn, in world coordinates close to the tile
     */
    fun plots(grid: HexGrid3D, field: TerrainField, tile: Int, improvementOf: (Int) -> String?): List<List<Float>> {
        val country = Countryside(grid, field)
        val ground = GroundBatch(field, grid)
        val works = Works(Site(grid, field).apply { moveTo(tile) }, BuildingBatch(ShadowCasters()), ground, country)
        works.improvementOf = improvementOf
        val fields = Fields(Site(grid, field).apply { moveTo(tile) }, works, ground, country)
        return country.plotsOf(tile).mapNotNull { fields.fitting(it) }.map { plot -> (0 until 8).map { if (it % 2 == 0) plot.x[it / 2] else plot.z[it / 2] } }
    }

    class Canal(val wayOut: Int, val ends: List<List<Float>>)

    /** Canals through all tiles where [isFarm]: the side they lead to, or -1, and x and z of both ends of all parts, relative to the middle of the tile; feeders and ponds are left out */
    fun canals(grid: HexGrid3D, field: TerrainField, isFarm: (Int) -> Boolean): List<Canal> {
        val irrigation = Countryside(grid, field).irrigation!!
        return (0 until grid.size).map { tile ->
            val ditches = irrigation.ditches(tile, isFarm).filter { it.kind == Irrigation.Kind.Canal || it.kind == Irrigation.Kind.Mouth }
            Canal(irrigation.wayOut(tile), ditches.map { listOf(it.x0, it.z0, it.x1, it.z1) })
        }
    }

    /** Carts and trains between cities. @return for each of them x and z at each of [times], or null where it is hidden */
    fun traffic(grid: HexGrid3D, field: TerrainField, cities: Set<Int>, roads: Set<Int>, rails: Set<Int>, era: Int, times: List<Float>): List<List<Pair<Float, Float>?>> {
        val traffic = Traffic(grid, field)
        traffic.update { tile -> if (tile in cities || tile in roads || tile in rails) Traffic.Stop(tile in cities, true, tile in rails, if (tile in cities) "NorthEurope" else "", if (tile in cities) era else 0) else null }
        return traffic.all.map { vehicle -> times.map { time ->
            vehicle.find(vehicle.distance(time))
            if (vehicle.isHidden(time)) null else vehicle.foundX to vehicle.foundZ
        } }
    }

    /** Where the buildings of an improvement stand, from the middle of its tile, x and z in turn; null if there is no model for it */
    fun buildingsOf(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, culture: String, era: Int): List<Pair<Float, Float>>? {
        val works = Works(Site(grid, field).apply { moveTo(tile) }, BuildingBatch(ShadowCasters()), GroundBatch(field, grid), Countryside(grid, field))
        works.improvementOf = { improvement }
        if (!works.build(improvement, null, culture, era, Tints.PLAIN, isDesert = false, isPillaged = false) { _, _, _, _ -> }) return null
        return works.taken.map { it.x to it.z }
    }

    /** @return null if there is no model for it */
    fun build(grid: HexGrid3D, field: TerrainField, tile: Int, improvement: String, resource: String?, culture: String, era: Int, isDesert: Boolean = false, isPillaged: Boolean = false, progress: Float = 1f): Built? {
        val site = Site(grid, field).apply { moveTo(tile) }
        val buildings = BuildingBatch(ShadowCasters())
        val ground = GroundBatch(field, grid)
        val works = Works(site, buildings, ground, Countryside(grid, field))
        works.progress = progress
        works.improvementOf = { improvement }
        var trees = 0
        if (!works.build(improvement, resource, culture, era, Tints.PLAIN, isDesert, isPillaged) { x, y, z, size -> trees = trees * 31 + (x + y * 3 + z * 7 + size).toRawBits() }) return null
        val (near, far, look) = buildings.measure()
        val (triangles, lie) = ground.measure()
        return Built(near, far, triangles, listOf(look, lie, trees))
    }
}
