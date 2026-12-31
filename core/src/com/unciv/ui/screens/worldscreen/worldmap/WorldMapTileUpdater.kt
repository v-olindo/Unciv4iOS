package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.graphics.Color
import com.unciv.UncivGame
import com.unciv.logic.battle.TargetHelper
import com.unciv.logic.city.City
import com.unciv.logic.lens.LensOverlay
import com.unciv.logic.lens.MapLens
import com.unciv.ui.components.extensions.colorFromRGB
import com.unciv.ui.screens.worldscreen.worldmap.map3d.RangeRings
import com.unciv.view.AttackableTileView
import com.unciv.view.CivView
import com.unciv.view.MapUnitView
import com.unciv.view.SpyView
import com.unciv.view.TileView

object WorldMapTileUpdater {

    private val WorldMapHolder.tileMapView get() = worldScreen.selectedGameView.tileMapView

     fun WorldMapHolder.updateTiles(civView: CivView) {
        val lensOverlay = worldScreen.lensController.overlay
        // General update of all tiles
        for (tileGroup in tileGroups.values) {
            tileGroup.activeLens = lensOverlay.lens
            tileGroup.update(civView)
        }
        tilesWithSelectedFlag.clear()
        groupsWithNames.clear()
        tileGroups.values.filterTo(groupsWithNames) { it.layerCityButton.hasButton() }
        groupsWithIcons.clear()
        tileGroups.values.filterTo(groupsWithIcons) { it.layerMisc.hasWorkedIcon }
        markedFor = civView
        markedForSelected = worldScreen.selectedCiv
        markedWithLens = lensOverlay.lens
        wasSpySelected = worldScreen.bottomUnitTable.selectedSpy != null

        if (map3d == null) veilLayer?.update(civView) // the 3D map has its own fog

        markTiles(lensOverlay, civView)

        map3d?.update(civView)
            ?: worldScreen.gameInfo.attackLog.run { take(civView.getCiv()); takeStrikes(civView.getCiv()) } // only news at the start of a turn

        zoom(scaleX) // zoom to current scale, to set the size of the city buttons after "next turn"
    }

    /** Whether [updateSelection] will do. The 2D map and spies dim what else is on the tiles, and the yields lens shows other icons there. */
    fun WorldMapHolder.canUpdateSelection(civView: CivView): Boolean {
        val lens = worldScreen.lensController.overlay.lens
        return map3d?.canUpdateSelection == true && markedFor === civView && markedForSelected === worldScreen.selectedCiv
            && !wasSpySelected && worldScreen.bottomUnitTable.selectedSpy == null
            && (lens == markedWithLens || lens != MapLens.Yields && markedWithLens != MapLens.Yields)
    }

    /** Does what [updateTiles] does about the selected unit, city and tile, and nothing about the rest: only while [canUpdateSelection] */
    fun WorldMapHolder.updateSelection(civView: CivView) {
        val lensOverlay = worldScreen.lensController.overlay
        for (tileGroup in tileGroups.values) {
            tileGroup.activeLens = lensOverlay.lens
            tileGroup.resetMarks()
        }
        for (tileGroup in groupsWithNames) tileGroup.layerCityButton.banner?.noteSelection()
        for (tileGroup in groupsWithIcons) tileGroup.layerMisc.dimPopulation(false)
        markedWithLens = lensOverlay.lens
        // Selected flags are drawn differently, and selecting a unit may have changed what it is about to do
        val unitTable = worldScreen.bottomUnitTable
        for (unit in unitTable.selectedUnits) tilesWithSelectedFlag.add(unit.getTile())
        for (tileView in tilesWithSelectedFlag) tileGroups[tileView]?.layerUnitFlag?.update(civView)
        tilesWithSelectedFlag.clear()

        markTiles(lensOverlay, civView)
        map3d?.updateSelection()
    }

    /** All that depends on the lens and on what is selected */
    private fun WorldMapHolder.markTiles(lensOverlay: LensOverlay, civView: CivView) {
        // Update the active lens
        lensLayer.update(lensOverlay, civView)
        map3d?.clearRanges()
        for (lensTile in lensOverlay.tiles.values) {
            if (!lensTile.isHighlighted) continue
            val tileView = tileMapView.getTile(lensTile.position) ?: continue
            tileGroups[tileView]?.layerOverlay?.showLensMarker(lensOverlay.lens)
        }

        // Update tiles according to selected unit/city
        val unitTable = worldScreen.bottomUnitTable
        when {
            unitTable.selectedSpy != null -> {
                updateTilesForSelectedSpy(unitTable.selectedSpy!!)
            }
            unitTable.selectedCity != null -> {
                val city = unitTable.selectedCity!!.getCity()
                updateBombardableTilesForSelectedCity(city)
                // We still want to show road paths to the selected city if they are present
                if (unitTable.selectedUnitIsConnectingRoad) {
                    updateTilesForSelectedUnit(unitTable.selectedUnits[0])
                }
            }
            unitTable.selectedUnit != null -> {
                for (unitView in unitTable.selectedUnits) {
                    updateTilesForSelectedUnit(unitView)
                }
            }
            unitActionOverlays.isNotEmpty() -> {
                removeUnitActionOverlay()
            }
        }

        // Same as below - randomly, tileGroups doesn't seem to contain the selected tile, and this doesn't seem reproducible
        // Only one tile is marked: the one the inspection card is about, or else the selected one
        val inspectedTile = worldScreen.tileInspectionCard.tileView
        tileGroups[inspectedTile ?: selectedTile]?.layerOverlay
            ?.showHighlight(Color.WHITE, if (inspectedTile != null) 0.65f else 0.3f)
    }

    private fun WorldMapHolder.updateTilesForSelectedUnit(unitView: MapUnitView) {
        val tileGroup = tileGroups[unitView.getTile()] ?: return

        // Update flags for units which have them
        if (!unitView.isAirUnit()) {
            tileGroup.layerUnitFlag.selectFlag(unitView)
            tilesWithSelectedFlag.add(unitView.getTile())
        }

        // Fade out less relevant images if a military unit is selected
        if (unitView.isMilitary() && map3d != null)
            for (group in groupsWithIcons) group.layerMisc.dimPopulation(true) // It has no other such images
        else if (unitView.isMilitary()) {
            val unit = unitView.getUnit()
            for (group in tileGroups.values) {

                // Fade out population icons
                group.layerMisc.dimPopulation(true)

                val shownImprovementName = group.tileView.getShownImprovement()
                val shownImprovement = unit.civ.gameInfo.ruleset.tileImprovements[shownImprovementName]

                // Fade out improvement icons (but not barb camps or ruins)
                if (shownImprovement != null &&
                    !shownImprovement.isBarbarianCampEquivalent() &&
                    !shownImprovement.isAncientRuinsEquivalent())
                    group.layerImprovement.dimImprovement(true)
            }
        }

        // Z-Layer: 0
        // Highlight suitable tiles in swapping-mode
        if (worldScreen.bottomUnitTable.selectedUnitIsSwapping) {
            val swapUnitsTileOverlayColor = Color.PURPLE
            for (tileView in unitView.getUnitSwappableTiles())  {
                tileGroups[tileView]!!.layerOverlay.showHighlight(swapUnitsTileOverlayColor,
                    if (UncivGame.Current.settings.singleTapMove) 0.7f else 0.3f)
            }
            // In swapping-mode we don't want to show other overlays
            return
        }

        // Z-Layer: 0
        // Highlight suitable tiles in road connecting mode
        if (worldScreen.bottomUnitTable.selectedUnitIsConnectingRoad) {
            if (!unitView.rulesetHasRoadImprovement()) return
            val connectRoadTileOverlayColor = Color.RED
            for (tileView in unitView.getValidRoadConnectionTiles())  {
                tileGroups[tileView]!!.layerOverlay.showHighlight(connectRoadTileOverlayColor, 0.3f)
            }

            if (unitConnectRoadPaths.containsKey(unitView)) {
                for (tileView in unitConnectRoadPaths[unitView]!!) {
                    tileGroups[tileView]!!.layerOverlay.showHighlight(Color.ORANGE, 0.8f)
                }
            }

            // In road connecting mode we don't want to show other overlays
            return
        }

        val isAirUnit = unitView.isAirUnit()
        val moveTileOverlayColor = if (unitView.isPreparingParadrop()) Color.BLUE else Color.WHITE
        val tilesInMoveRange = unitView.getReachableTilesInCurrentTurn()
        // Prepare special Nuke blast radius display
        val nukeBlastRadius = if (unitView.isNuclearWeapon() && selectedTile != null && selectedTile != unitView.getTile())
            unitView.getNukeBlastRadius() else -1

        // Z-Layer: 1
        // Highlight tiles within movement range
        if (lensLayer.usesFills() && tilesInMoveRange.isNotEmpty())
            lensLayer.addToRange(unitView.getTile()) // Or the range would get a hole where the unit is
        for (tileView in tilesInMoveRange) {
            val group = tileGroups[tileView]!!
            if (unitView.hasMovement() && tileView.isExplored() && !(isAirUnit && map3d != null)) lensLayer.addToGrid(tileView)

            // Air-units have additional highlights
            if (isAirUnit && !unitView.isPreparingAirSweep()) {
                val isInBlast = nukeBlastRadius >= 0 && tileView.aerialDistanceTo(selectedTile!!) <= nukeBlastRadius
                if (isInBlast && map3d != null) map3d!!.addRange(tileView, RangeRings.Kind.Blast)
                if (nukeBlastRadius >= 0 && tileView.aerialDistanceTo(selectedTile!!) <= nukeBlastRadius) {
                    // The tile is within the nuke blast radius
                    group.layerMisc.overlayTerrain(Color.FIREBRICK, 0.6f)
                }
                if (map3d != null) {
                    // Lines around them instead of thousands of coloured tiles
                    val distance = tileView.aerialDistanceTo(unitView.getTile())
                    if (distance <= unitView.getRange()) map3d!!.addRange(tileView, RangeRings.Kind.Strike)
                    if (distance <= unitView.getRange() * 2) map3d!!.addRange(tileView, RangeRings.Kind.Rebase)
                } else if (isInBlast) {
                    // Has its colour already
                } else if (tileView.aerialDistanceTo(unitView.getTile()) <= unitView.getRange()) {
                    // The tile is within attack range
                    group.layerMisc.overlayTerrain(Color.RED)
                } else if (unitView.civ().hasExplored(tileView) && tileView.aerialDistanceTo(unitView.getTile()) <= unitView.getRange()*2) {
                    // The tile is within move range
                    group.layerMisc.overlayTerrain(if (unitView.thinksItCanMoveTo(tileView)) Color.WHITE else Color.BLUE)
                }
            }

            // Highlight tile unit can move to
            if (unitView.thinksItCanMoveTo(tileView) ||
                unitView.isUnknownTileWeShouldAssumeToBePassable(tileView) && !isAirUnit
            ) {
                if (map3d != null && isAirUnit) {
                    // Cities and carriers it can move to, as there are few of them
                    if (tileView != unitView.getTile()) group.layerOverlay.showHighlight(moveTileOverlayColor, 0.5f)
                }
                else if (lensLayer.usesFills()) lensLayer.addToRange(tileView)
                else if (UncivGame.Current.settings.useCirclesToIndicateMovableTiles) {
                    val alpha = if (UncivGame.Current.settings.singleTapMove) 0.7f else 0.3f
                    group.layerOverlay.showHighlight(moveTileOverlayColor, alpha)
                }

                else group.layerMisc.overlayTerrain(moveTileOverlayColor, 0.4f)
            }

        }

        // Z-Layer: 2
        // Add back in the red markers for Air Unit Attack range since they can't move, but can still attack
        if (map3d != null && isAirUnit && (unitView.cannotMove() || unitView.isPreparingAirSweep())) {
            map3d!!.addRange(unitView.getTile(), RangeRings.Kind.Strike)
            for (tileView in unitView.getTilesInAttackRange()) map3d!!.addRange(tileView, RangeRings.Kind.Strike)
        } else if (unitView.cannotMove() && isAirUnit && !unitView.isPreparingAirSweep()) {
            for (tileView in unitView.getTilesInAttackRange()) {
                // The tile is within attack range
                tileGroups[tileView]!!.layerOverlay.showHighlight(Color.RED, 0.3f)
            }
        }

        // Z-Layer: 3
        // Movement paths
        if (unitMovementPaths.containsKey(unitView)) {
            for (tileView in unitMovementPaths[unitView]!!) {
                tileGroups[tileView]!!.layerOverlay.showHighlight(Color.SKY, 0.8f)
            }
        }

        // Z-Layer: 4
        // Highlight road path for workers currently connecting roads
        if (unitView.isAutomatingRoadConnection()) {
            val futureTiles = unitView.getFutureAutomatedRoadConnectionTiles() ?: return
            for (tileView in futureTiles) {
                tileGroups[tileView]!!.layerOverlay.showHighlight(Color.ORANGE, if (UncivGame.Current.settings.singleTapMove) 0.7f else 0.3f)
            }
        }

        // Z-Layer: 5
        // Highlight movement destination tile
        if (unitView.isMoving()) {
            tileGroups[unitView.getMovementDestination()]!!.layerOverlay.showHighlight(Color.WHITE, 0.7f)
        }

        // Z-Layer: 6
        // Highlight attackable tiles, unless it has already made its attack
        if (unitView.isMilitary() && unitView.canAttack()) {
            // For nukes, getAttackableEnemies already only returns tiles that are legal to nuke
            // (per Nuke.mayUseNuke) regardless of visible enemies on them; for everything else we still only
            // want to show tiles we can currently see.
            val attackableTiles: List<AttackableTileView> =
                unitView.getAttackableEnemies(unitView.getDistanceToTiles())
                    .filter { unitView.isNuclearWeapon() || it.getTileToAttack().isVisible() }
                    .distinctBy { it.getTileToAttack() }

            // These can be sent to any tile, so the line around their reach says it all. Marked is what is worth it.
            val canGoAnywhere = map3d != null && (unitView.isNuclearWeapon() || unitView.isPreparingAirSweep())
            for (attackableTile in attackableTiles) {
                if (canGoAnywhere && attackableTile.getTileToAttack() != selectedTile && !isWorthStriking(attackableTile.getTileToAttack(), unitView)) continue
                val tileGroupToAttack = tileGroups[attackableTile.getTileToAttack()]!!
                tileGroupToAttack.layerOverlay.showHighlight(colorFromRGB(237, 41, 57))
                tileGroupToAttack.layerOverlay.showCrosshair(
                    // the targets which cannot be attacked without movements shown as orange-ish
                    if (attackableTile.getTileToAttackFrom() != unitView.getTile())
                        0.5f
                    else 1f
                )
                if (attackableTile.getTileToAttack() == selectedTile)
                    tileGroups[attackableTile.getTileToAttackFrom()]!!.layerOverlay.showHighlight(Color.SKY, 0.7f)
            }
        }
    }

    /** Whether there are enemies on a tile, as far as the player can see */
    private fun isWorthStriking(tileView: TileView, unitView: MapUnitView): Boolean {
        val civ = unitView.civ()
        val city = if (tileView.isCityCenter()) tileView.owningCity() else null
        if (city != null) return city.isAtWarWith(civ.getCiv())
        if (unitView.isPreparingAirSweep()) return false // It is after what flies, and that cannot be seen
        return tileView.isVisible() && tileView.getVisibleUnits().any { civ.isAtWarWith(it.civ()) }
    }

    private fun WorldMapHolder.updateTilesForSelectedSpy(spyView: SpyView) {
        for (group in tileGroups.values) {
            group.layerOverlay.reset()
            if (!group.tileView.isCityCenter())
                group.layerImprovement.dimImprovement(true)
            group.layerCityButton.moveDown()
        }
        // Use every explored city, not just those of civs the player has met: a spy can also be
        // moved to an explored city of an unmet civ (see EspionageOverviewScreen's location list
        // and WorldMapHolder.addMovingSpyOverlay), so restricting this to known civs would leave
        // such a destination selectable elsewhere but without its cyan move highlight here.
        for (cityView in worldScreen.selectedGameView.getExploredCities()) {
            if (spyView.canMoveTo(cityView)) {
                tileGroups[cityView.getCenterTile()]!!.layerOverlay.showHighlight(Color.CYAN, .7f)
            }
        }
    }

    private fun WorldMapHolder.updateBombardableTilesForSelectedCity(city: City) {
        if (!city.canBombard()) return
        for (tileView in TargetHelper.getBombardableTiles(city).map { tileMapView.getTile(it) }) {
            val group = tileGroups[tileView]!!
            group.layerOverlay.showHighlight(colorFromRGB(237, 41, 57))
            group.layerOverlay.showCrosshair()
        }
    }
}
