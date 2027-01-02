package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField

/** Quays, and tracks from who works the land, without a screen, for tests */
object CoastsProbe {
    /** [points]: x, z, outwards as x and z, and the width of the pavement */
    class Quay(val points: List<List<Float>>, val isRiver: Boolean, val isHarbour: List<Boolean>, val level: Float)
    class Front(val quays: List<Quay>, val heightAt: (x: Float, z: Float) -> Float)

    const val PITCH = Waterfront.PITCH

    /** @param water "Sea", "River" or nothing at a place */
    fun front(town: (angle: Float) -> Float, water: (x: Float, z: Float) -> String?, isCrossed: (x: Float, z: Float) -> Boolean, harbours: List<Float>, isOpen: Boolean): Front {
        val front = Waterfront(town, { x, z -> water(x, z)?.let { Waterfront.Water.valueOf(it) } ?: Waterfront.Water.None }, isCrossed, harbours, isOpen)
        return Front(front.quays.map { quay -> Quay((0 until quay.size).map { listOf(quay.x(it), quay.z(it), quay.outX(it), quay.outZ(it), quay.depth(it)) }, quay.isRiver, quay.isHarbour.toList(), quay.level) }, front::heightAt)
    }

    /** What a piece of tools/ways3d is called for a culture and an era, if there is one */
    fun model(name: String, culture: String, era: Int) = Works.MODELS.find(name, culture, era)?.takeIf { Prefabs[it] != null }
    fun names() = Prefabs.names()

    /** Ends of the tracks from each tile somebody works, from its middle, and whether a way passes it or a tile beside it. [kinds]: by tile "Road", "Rail", "City" or nothing */
    fun tracks(grid: HexGrid3D, field: TerrainField, kinds: List<String?>, isWorked: (Int) -> Boolean): Map<Int, Pair<Boolean, List<List<Float>>>> {
        val ways = Ways(grid, field, { false }) { when (kinds[it]) { "City" -> WayKind.City; "Rail" -> WayKind.Rail; "Road" -> WayKind.Road; else -> WayKind.None } }
        field.groundworks = Earthworks(grid).apply { update(ways, field) {} }
        val tracks = Tracks(grid, field, ways, isWorked)
        return (0 until grid.size).filter(isWorked).associateWith { tile -> tracks.isServed(tile) to tracks.from(tile, 0f, 0.12f).map { it.last().toList() } }
    }
}
