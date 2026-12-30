package com.unciv.ui.screens.worldscreen

import com.unciv.logic.map.HexCoord
import com.unciv.ui.screens.worldscreen.lens.TileInspectionCard

/**
 *  What the player had picked on the world screen, for the one made anew after the device was turned.
 *  Holds no views and no reference to the old screen, so that one can be collected.
 */
internal class TurnedScreenState(old: WorldScreen) {
    private val unitIds = old.bottomUnitTable.selectedUnits.map { it.getUnit().id }
    private val cityPosition = old.bottomUnitTable.selectedCity?.location
    private val tilePosition: HexCoord? = old.mapHolder.selectedTile?.position()
    private val card = old.tileInspectionCard.takeIf { it.isVisible }?.run { tileView?.position()?.let { it to isShowingFull } }
    private val lenses = old.lensController.selection

    fun applyTo(screen: WorldScreen) {
        screen.lensController.selection = lenses
        val gameView = screen.selectedGameView.civView.gameView
        var isFirst = true
        for (unit in screen.gameInfo.civilizations.asSequence().flatMap { it.units.getCivUnits() }) {
            if (unit.id !in unitIds) continue
            val view = screen.selectedGameView.getForeignMapUnitView(unit).tryGetMapUnitView() ?: continue
            screen.bottomUnitTable.selectUnit(view, append = !isFirst)
            isFirst = false
        }
        val city = cityPosition?.let { position -> screen.gameInfo.getCities().firstOrNull { it.location == position } }
        if (city != null) screen.bottomUnitTable.citySelected(screen.selectedGameView.getForeignCityView(city))
        // After the unit or city: the tile remembers who was selected when it was
        if (tilePosition != null)
            screen.mapHolder.selectedTile = gameView.getTile(screen.gameInfo.tileMap[tilePosition])
        if (card != null) {
            val (position, isFull) = card
            val tile = gameView.getTile(screen.gameInfo.tileMap[position])
            val inspection: TileInspectionCard = screen.tileInspectionCard
            if (isFull) inspection.showFull(tile) else inspection.showLens(tile)
        }
        screen.shouldUpdate = true
    }
}
