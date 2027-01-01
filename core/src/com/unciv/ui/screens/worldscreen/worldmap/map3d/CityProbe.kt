package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CulturalModels
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.GroundBatch
import com.unciv.view.ForeignCityView

/** Builds single cities without a screen, for tests */
object CityProbe {
    /** Name of the model that is the palace of a culture in an era */
    fun palace(culture: String, era: Int): String? = CulturalModels(culture, era).own("palace")?.name

    /** @param places Of its buildings that have a model, see [CityLife.places] */
    class Built(val near: Int, val far: Int, val fingerprint: Int, val places: Map<String, BuildingPlace>, val everything: BuildingPlace)

    /** @param wish See [Map3DScene.wish] */
    fun build(grid: HexGrid3D, field: TerrainField, tile: Int, city: ForeignCityView, wish: String? = null): Built {
        val site = Site(grid, field).apply { moveTo(tile) }
        val shadows = ShadowCasters()
        val buildings = BuildingBatch(shadows)
        val life = CityLife(tile)
        val builder = CityBuilder(site, PropBuilder(shadows), buildings, GroundBatch(field, grid), life, wish = wish)
        val steps = iterator<ChunkScenery?> { with(builder) {
            val town = layOut(city, emptyList(), emptyList())
            site.moveTo(tile)
            build(city, town)
        } }
        while (steps.hasNext()) steps.next()
        val (near, far, look) = buildings.measure()
        return Built(near, far, look, life.places, life.everything)
    }
}
