package com.unciv.ui.screens.cityscreen.panels

import com.badlogic.gdx.math.Rectangle
import com.unciv.models.ruleset.IConstruction
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.screens.cityscreen.phone.TileMode

/** What the city screen, and the cards on it, need of whatever arranges its widgets: [CityPanels], or
 *  [PhoneCityLayout][com.unciv.ui.screens.cityscreen.phone.PhoneCityLayout] on touch devices. */
internal interface CityLayout {
    val production: ProductionActions
    /** The part of the stage that nothing covers */
    val mapArea: Rectangle
    /** Whether the city is shown in 3D */
    val hasPicture: Boolean
    /** What the tiles are shown for, `null` if for everything at once */
    val tileMode: TileMode? get() = null

    fun addToStage()
    fun createMarkers(): CityTileMarkers
    /** The city has changed */
    fun update()
    /** Only what is selected has */
    fun updateSelection()
    fun updateLand(tileGroups: List<CityTileGroup>)

    fun isManagingCitizens(): Boolean
    /** @return whether that was all the tap should do */
    fun onTileTapped(tileGroup: CityTileGroup): Boolean = false
    fun isRecommended(tileGroup: CityTileGroup): Boolean = false

    fun showConstruction(construction: IConstruction)
    /** @return `false` if there was none */
    fun closeCard(): Boolean
    /** Call this after a purchase and before the update */
    fun onPurchase()
    fun isOnPicture(building: String): Boolean
    fun onInfoTabChanged()
    fun onResume()
    /** The player leaves the cities */
    fun onExit()
}
