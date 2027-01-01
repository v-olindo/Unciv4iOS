package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.math.Rectangle
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.GUI
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.lens.MapLens
import com.unciv.view.CivView
import com.unciv.view.ForeignMapUnitView
import com.unciv.utils.Display
import com.unciv.ui.components.tilegroups.citybutton.AirUnitTable
import com.unciv.ui.screens.worldscreen.NotificationColumn
import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.*
import com.unciv.utils.Haptics
import com.unciv.UncivGame
import com.unciv.logic.map.*
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.mapunit.PendingBusyMove
import com.unciv.logic.map.mapunit.movement.UnitMovement
import com.unciv.models.UncivSound
import com.unciv.view.ForeignCityView
import com.unciv.view.GameView
import com.unciv.view.MapUnitView
import com.unciv.view.SpyView
import com.unciv.view.TileView
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.MapArrowType
import com.unciv.ui.components.MiscArrowTypes
import com.unciv.ui.components.extensions.center
import com.unciv.ui.components.extensions.isShiftKeyPressed
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.input.*
import com.unciv.ui.components.tilegroups.TileGroup
import com.unciv.ui.components.tilegroups.TileGroupMap
import com.unciv.ui.components.tilegroups.TileSetStrings
import com.unciv.ui.components.tilegroups.WorldTileGroup
import com.unciv.ui.components.tilegroups.citybutton.CityButton
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.components.widgets.ZoomableScrollPane
import com.unciv.ui.screens.basescreen.UncivStage
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.recordUndoCheckpoint
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.battleAnimationDeferred
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.cancelBattleAnimation
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers.prepareBattleAnimation
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.screens.worldscreen.lens.LensMapLayer
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DView
import com.unciv.ui.theme.PaperVeil
import com.unciv.utils.Concurrency
import com.unciv.utils.Log
import com.unciv.utils.launchOnGLThread
import kotlin.math.max
import kotlin.math.min


class WorldMapHolder(
    internal val worldScreen: WorldScreen,
    internal val tileMap: TileMap
) : ZoomableScrollPane(20f, 20f) {
    internal var selectedTile: TileView? = null
        set(value) {
            field = value
            selectedTileChooser = whoIsSelected()
        }
    /** Who was selected when [selectedTile] was chosen */
    private var selectedTileChooser: Pair<Int?, String?>? = null
    private fun whoIsSelected() = worldScreen.bottomUnitTable.run { selectedUnit?.id to selectedCity?.name }

    /**
     *  [selectedTile] as a target: only for whoever was selected when it was chosen. Picking another unit, from
     *  a list or with the arrows, must not open an attack on a tile somebody else was sent to look at.
     */
    internal val targetTile get() = selectedTile.takeIf { selectedTileChooser == whoIsSelected() }
    val tileGroups = HashMap<TileView, WorldTileGroup>()

    /** Holds buttons created by [OverlayButtonData] implementations */
    internal val unitActionOverlays: ArrayList<Actor> = ArrayList()

    internal val unitMovementPaths: HashMap<MapUnitView, ArrayList<TileView>> = HashMap()

    internal val unitConnectRoadPaths: HashMap<MapUnitView, List<TileView>> = HashMap()

    private lateinit var tileGroupMap: TileGroupMap<WorldTileGroup>

    internal lateinit var lensLayer: LensMapLayer
        private set

    /** Draws unexplored and unseen tiles as paper, if the UI skin has any */
    internal var veilLayer: MapVeilLayer? = null
        private set

    lateinit var currentTileSetStrings: TileSetStrings

    /** Draws the map when the 3D map is enabled, `null` otherwise */
    internal var map3d: Map3DView? = null
        private set

    init {
        if (Gdx.app.type == Application.ApplicationType.Desktop) this.setFlingTime(0f)
        continuousScrollingX = tileMap.mapParameters.worldWrap
        setupZoomPanListeners()
    }

    /**
     * When scrolling or zooming the world map, there are three unnecessary (at least currently) things happening that take a decent amount of time:
     *
     * 1. Checking which [Actor]'s bounds the pointer (mouse/finger) entered+exited and sending appropriate events to these actors
     * 2. Running all [Actor.act] methods of all child [Actor]s
     * 3. Running all [Actor.hit] methods of all child [Actor]s
     *
     * Disabling them while panning/zooming increases the frame rate by approximately 100%.
     */
    private fun setupZoomPanListeners() {

        fun setActHit() {
            val isEnabled = !isZooming() && !isPanning
            (stage as UncivStage).performPointerEnterExitEvents = isEnabled
            tileGroupMap.shouldAct = isEnabled
            tileGroupMap.shouldHit = isEnabled
        }

        onPanStartListener = { setActHit() }
        onPanStartListener = { worldScreen.cancelPendingUnitCycle() }
        onPanStopListener = { setActHit() }
        onZoomStartListener = { setActHit() }
        onZoomStopListener = { setActHit() }
    }


    internal fun addTiles() {
        val tileSetStrings = TileSetStrings(worldScreen.gameInfo.ruleset, worldScreen.game.settings)
        currentTileSetStrings = tileSetStrings
        val tileMapView = worldScreen.selectedGameView.tileMapView
        val is3DWanted = UncivGame.Current.settings.map3d
        val tileGroupsNew = tileMap.values.map { WorldTileGroup(tileMapView.getTile(it), tileSetStrings, isLandDrawnElsewhere = is3DWanted) }
        veilLayer = if (PaperVeil.isAvailable()) MapVeilLayer(tileGroupsNew, continuousScrollingX) else null
        lensLayer = LensMapLayer(tileGroupsNew, tileMap, tileSetStrings)
        tileGroupMap = TileGroupMap(this, tileGroupsNew, continuousScrollingX, terrainOverlayLayer = lensLayer, fogLayer = veilLayer)

        for (tileGroup in tileGroupsNew) tileGroups[tileGroup.tileView] = tileGroup

        actor = tileGroupMap
        val bounds = (worldScreen.stage.viewport as com.unciv.ui.screens.basescreen.SafeAreaViewport).drawingBounds
        setBounds(bounds.x, bounds.y, bounds.width / scaleX, bounds.height / scaleY)
        layout() // Fit the scroll pane to the contents - otherwise, setScroll won't work!

        if (is3DWanted) map3d = Map3DView.createOrNull(this, tileGroupMap)
        else Map3DView.releaseScene()
        // If there will be no 3D map after all, the update still to come fills them
        if (map3d == null) for (tileGroup in tileGroupsNew) tileGroup.isLandDrawnElsewhere = false
        addClickListener()
        Map3DView.takeUntoldFailure()?.let { message ->
            Concurrency.runOnGLThread { ToastPopup(message, worldScreen, 8000) }
        }
    }

    /** Makes the map anew, in 2D. Everything else on the screen stays as it is. */
    internal fun replaceFailed3DMap(failed: Map3DView) {
        // Not while it is being drawn or updated
        Concurrency.runOnGLThread {
            if (map3d !== failed || stage == null) return@runOnGLThread
            map3d = null
            clickListener?.let { removeListener(it) }
            removeUnitActionOverlay()
            val oldScrollX = scrollX
            val oldScrollY = scrollY
            tileGroups.clear()
            addTiles()
            reloadMaxZoom()
            sizeChanged() // It has not, but the new map needs to be fitted in
            validate()
            scrollX = oldScrollX
            scrollY = oldScrollY
            updateVisualScroll()
            updateCulling()
            worldScreen.shouldUpdate = true
        }
    }

    /** What [WorldMapTileUpdater] has last shown: who for, with which lens, and where a unit's flag is drawn as selected */
    internal var markedFor: CivView? = null
    /** Another one than [markedFor] if a spectator sees through the fog of war */
    internal var markedForSelected: Civilization? = null
    internal var markedWithLens = MapLens.None
    internal var wasSpySelected = false
    internal val tilesWithSelectedFlag = HashSet<TileView>()
    /** Those with a city's name, and with the icon of whoever works there, as of the last full update */
    internal val groupsWithNames = ArrayList<WorldTileGroup>()
    internal val groupsWithIcons = ArrayList<WorldTileGroup>()

    private val MOST_BUBBLES = 4

    private var clickListener: UncivActorGestureListener? = null

    /** The offered move of a unit that is busy, and who would go */
    private var pendingBusyMove: Pair<PendingBusyMove, List<MapUnitView>>? = null
    /** When the map was last being dragged, flung or zoomed */
    private var lastMapMotionAt = 0L

    /** What a touch on the map landed on: a tile, or a city's button */
    private class MapTarget(val tileView: TileView, val isCityButton: Boolean, val flagUnit: ForeignMapUnitView? = null)

    /** The same for the 2D and the 3D map, so that both react alike. Coordinates are those of the actor [addClickListener] listens to.
     *  @return `null` for anything else, such as the button to move here */
    private fun findTarget(x: Float, y: Float): MapTarget? {
        val view = map3d
        val hit = if (view == null) hitMap(x, y) ?: return null
            else labelAt(view, x, y) ?: return view.pickTile(x, y)?.let { MapTarget(it, false, view.flagUnitAt(x, y)) }
        // Parts of a city button can be hit on their own - without this such taps would be lost
        for (actor in generateSequence(hit) { it.parent }) {
            // The plane count has its own list to open
            if (actor is AirUnitTable) return null
            if (actor is CityButton) return MapTarget(actor.foreignCityView.getCenterTile(), true)
            if (actor is WorldTileGroup) return MapTarget(actor.tileView, false)
        }
        return null
    }

    private fun addClickListener() {
        // ActivationListener-like listener to allow us to create only one listener for the entire worldmapholder instead of one per tile
        val listener = object : UncivActorGestureListener() {
            private var isStoppingTheMap = false

            override fun touchDown(event: InputEvent?, x: Float, y: Float, pointer: Int, button: Int) {
                isStoppingTheMap = PendingBusyMove.isStoppingTheMap(System.currentTimeMillis(), lastMapMotionAt)
            }

            override fun tap(event: InputEvent?, x: Float, y: Float, count: Int, button: Int) {
                // The finger that catches a moving map means just that
                if (isStoppingTheMap && GUI.isTouchPlatform) return
                // Meant for the replay, not for whatever happens to be under the finger
                if (map3d?.skipReplay() == true) {
                    worldScreen.shouldUpdate = true
                    return
                }
                val target = findTarget(x, y) ?: return
                if (target.isCityButton) { // the city button can be below the tilegroup, since it moves down when first clicked
                    onTileClicked(target.tileView, fromCityButton = true)
                    return
                }
                Concurrency.runOnGLThread("Sound") { SoundPlayer.play(UncivSound.Click) }

                if (button == 0) { // Regular click
                    if (map3d?.isFarCityTap(x, y) == true && openSelectedCity(target.tileView)) return
                    onTileClicked(target.tileView, flagUnit = target.flagUnit)
                    map3d?.nameBuildingAt(x, y)
                }
                else if (button == 1) { // Right button click = move unit to tile
                    val unit = worldScreen.bottomUnitTable.selectedUnit
                    // Without a unit to move, this is the mouse equivalent of a long press
                    if (!UncivGame.Current.settings.longTapMove || unit == null || unit.getTile() == target.tileView)
                        worldScreen.inspectTile(target.tileView)
                    else onTileRightClicked(unit, target.tileView)
                }
            }

            override fun longPress(actor: Actor?, x: Float, y: Float): Boolean {
                if (actor == null) return false
                // See #10050 - when a tap discards its actor or ascendants, Gdx can't cancel the longpress timer
                if (actor.stage == null) return false

                // City buttons have their own long press, see CityButton.setButtonActions
                val target = findTarget(x, y) ?: return false
                if (target.isCityButton) return false
                map3d?.nameBuildingAt(x, y)

                return worldScreen.inspectTile(target.tileView)
            }
        }

        clickListener = listener
        if (map3d == null) tileGroupMap.addListener(listener) else addListener(listener)
    }

    /** Like [TileGroupMap.hit], but without dead zones: the squares tiles use to detect clicks are smaller than
     *  their hexagons, so a touch in between two of them goes to the hexagon it is in. */
    private fun hitMap(x: Float, y: Float): Actor? {
        val hit = tileGroupMap.hit(x, y, true)
        if (hit !== tileGroupMap) return hit
        fun distanceSquared(tileGroup: WorldTileGroup): Float {
            val dx = tileGroup.x + tileGroup.width / 2 - x
            val dy = tileGroup.y + tileGroup.height / 2 - y
            return dx * dx + dy * dy
        }
        return tileGroups.values.minByOrNull(::distanceSquared)
            ?.takeIf { distanceSquared(it) <= TileGroupMap.groupSize * TileGroupMap.groupSize }
    }

    /** Far out the city's name is painted on the map, so the second tap on it arrives here and not at a plate:
     *  it opens the city, as the second tap on a plate does, and does not go on to the garrison. */
    private fun openSelectedCity(tileView: TileView): Boolean {
        if (!GUI.isTouchPlatform) return false
        val unitTable = worldScreen.bottomUnitTable
        val city = unitTable.selectedCity?.takeIf { unitTable.selectedUnit == null && it.getCenterTile() == tileView } ?: return false
        val cityView = city.tryGetCityView() ?: return false
        GUI.pushScreen { CityScreen(cityView) }
        return true
    }

    /** @param flagUnit Whose badge was tapped: of the units sharing a tile, that one is meant */
    fun onTileClicked(tileView: TileView, fromCityButton: Boolean = false, flagUnit: ForeignMapUnitView? = null) {
        if (answerPendingBusyMove(tileView)) return
        removeUnitActionOverlay()
        worldScreen.notificationColumn?.collapseAll()
        val selectionBefore = worldScreen.bottomUnitTable.run { selectedUnit?.id to selectedCity?.name }
        worldScreen.battleTable.forgetFinishedFight()
        selectedTile = tileView
        unitMovementPaths.clear()
        unitConnectRoadPaths.clear()

        val unitTable = worldScreen.bottomUnitTable
        // A tap on a marked city, plate or name or ground: that is where the aircraft is meant to go
        val flying = unitTable.selectedUnit
        if (flagUnit == null && flying != null && GUI.isTouchPlatform && worldScreen.canChangeState && worldScreen.isPlayersTurn
                && isRebaseCity(flying.getUnit(), worldScreen.gameInfo.tileMap[tileView.position()])) {
            askToRebase(flying, tileView)
            return
        }
        val previousSelectedUnitViews = unitTable.selectedUnits.toList() // create copy
        val previousSelectedCity = unitTable.selectedCity
        val previousSelectedUnitIsSwapping = unitTable.selectedUnitIsSwapping
        val previousSelectedUnitIsConnectingRoad = unitTable.selectedUnitIsConnectingRoad
        val movingSpyOnMap = unitTable.selectedSpy != null
        if (!movingSpyOnMap)
            unitTable.tileSelected(tileView, flagUnit?.tryGetMapUnitView(), fromCityButton)
        if (worldScreen.bottomUnitTable.run { selectedUnit?.id to selectedCity?.name } != selectionBefore) Haptics.light()
        val newSelectedUnit = unitTable.selectedUnit

        if (previousSelectedCity != null && tileView != previousSelectedCity.getCenterTile() && !movingSpyOnMap)
            tileGroups[previousSelectedCity.getCenterTile()]!!.layerCityButton.moveUp()

        if (previousSelectedUnitViews.isNotEmpty()) {
            val isTileDifferent = previousSelectedUnitViews.any { it.getTile() != tileView }
            val isPlayerTurn = worldScreen.isPlayersTurn
            val existsUnitNotPreparingAirSweep = previousSelectedUnitViews.any { !it.isPreparingAirSweep() }

            // Todo: valid tiles for actions should be handled internally, not here.
            val canPerformActionsOnTile = if (previousSelectedUnitIsSwapping) {
                previousSelectedUnitViews.first().canSwapTo(tileView)
            } else if(previousSelectedUnitIsConnectingRoad) {
                true
            } else {
                previousSelectedUnitViews.any {
                    it.thinksItCanMoveTo(tileView) ||
                        (it.isUnknownTileWeShouldAssumeToBePassable(tileView) && !it.isAirUnit())
                }
            }

            // A tap on one of our city plates selects the city and nothing else: no move to its tile is offered
            val isPlateSelection = fromCityButton && unitTable.selectedCity != null
            if (!isPlateSelection && isTileDifferent && isPlayerTurn && canPerformActionsOnTile && existsUnitNotPreparingAirSweep) {
                when {
                    previousSelectedUnitIsSwapping -> addTileOverlaysWithUnitSwapping(previousSelectedUnitViews.first(), tileView)
                    previousSelectedUnitIsConnectingRoad -> addTileOverlaysWithUnitRoadConnecting(previousSelectedUnitViews.first(), tileView)
                    else -> {
                        // Did this tap select a unit that was already on the tapped tile?
                        val selectedOther = newSelectedUnit != null && newSelectedUnit.getTile() == tileView
                            && newSelectedUnit !in previousSelectedUnitViews
                        // Long-running task. Keep offering one-turn moves, that's how units are stacked by tapping
                        addTileOverlaysWithUnitMovement(previousSelectedUnitViews, tileView,
                            maxTurns = if (selectedOther) 1 else Int.MAX_VALUE)
                    }
                }
            }
            // Regular "switch unit view to another unit", no special actions
            else addTileOverlays(tileView)
        } else if (movingSpyOnMap) {
            addMovingSpyOverlay(unitTable.selectedSpy!!, tileView)
        } else {
            addTileOverlays(tileView) // no unit movement but display the units in the tile etc.
        }

        if (newSelectedUnit == null || newSelectedUnit.isCivilian()) {
            val unitsInTile = tileView.getVisibleUnits()
            if (previousSelectedCity != null && previousSelectedCity.canBombard()
                    && tileView.getVisibleTilesInDistance(2).contains(previousSelectedCity.getCenterTile())
                    && unitsInTile.any()
                    && unitsInTile.first().civ().isAtWarWith(worldScreen.selectedGameView.civView)) {
                // try to select the closest city to bombard this guy
                unitTable.citySelected(previousSelectedCity)
            }
        }
        worldScreen.onTileTapped(tileView)
        worldScreen.selectionChanged()
    }

    /** A tap while a busy unit's move is on offer: yes, never mind, or something else altogether.
     *  @return `true` if the tap is used up */
    private fun answerPendingBusyMove(tileView: TileView): Boolean {
        val (pending, units) = pendingBusyMove ?: return false
        val selected = worldScreen.bottomUnitTable.selectedUnit
        val position = tileView.position()
        val now = System.currentTimeMillis()
        if (pending.isDestination(position.x, position.y)) {
            if (pending.isConfirmedByTap(selected?.id, position.x, position.y, now)) {
                if (worldScreen.canChangeState) moveUnitToTargetTile(units.filter { it.hasMovement() }, tileView)
                return true
            }
            // The second half of a double tap
            return pending.bySecondTap && pending.isTooSoon(now)
        }
        // Whoever or whatever of ours stands there is what the tap is about
        val isAboutSomethingElse = tileView.getVisibleUnits().any { it.tryGetMapUnitView() != null } || tileView.isCityCenter()
        if (isAboutSomethingElse) return false
        clearMovementOffer()
        selectedTile = null
        worldScreen.shouldUpdate = true
        return true
    }

    private fun onTileRightClicked(unitView: MapUnitView, tileView: TileView) {
        if (unitView.getTile() == tileView) return
        removeUnitActionOverlay()
        selectedTile = tileView
        unitMovementPaths.clear()
        unitConnectRoadPaths.clear()
        if (!worldScreen.canChangeState) return

        // Concurrency might open up a race condition window - if worldScreen.shouldUpdate is on too
        // early, concurrent code might possibly call worldScreen.render() and then our request will be
        // 'consumed' prematurely, and worse, the update might update and show the BattleTable for our
        // right-click attack, and leave it visible after we have resolved the battle here in code -
        // including its onClick closures which will be outdated if the user clicks Attack -> crash!
        var localShouldUpdate = worldScreen.shouldUpdate
        worldScreen.shouldUpdate = false
        // Below, there's 4 outcomes, one of which will have done nothing and will restore the old
        // shouldUpdate - maybe overkill done in a "better safe than sorry" mindset.

        if (worldScreen.bottomUnitTable.selectedUnitIsSwapping) {
            /** ****** Right-click Swap ****** */
            if (unitView.canSwapTo(tileView)) {
                swapMoveUnitToTargetTile(unitView, tileView)
                localShouldUpdate = true
            }
            /** If we are in unit-swapping mode and didn't find a swap partner, we don't want to move or attack */
        } else {
            // This seems inefficient as the tileToAttack is already known - but the method also calculates tileToAttackFrom
            val attackableTile = unitView
                    .getAttackableEnemies(unitView.getDistanceToTiles())
                    .firstOrNull { it.getTileToAttack() == tileView }
            if (unitView.canAttack() && attackableTile != null) {
                /** ****** Right-click Attack ****** */
                val attackerCombatant = unitView.asCombatant()
                worldScreen.prepareBattleAnimation(attackerCombatant, attackableTile.getTileToAttackFrom(), attackableTile.getCombatant())
                if (!unitView.tryMovePreparingAttack(attackableTile)) {
                    worldScreen.cancelBattleAnimation()
                    worldScreen.shouldUpdate = true
                    return
                }
                if (!SoundPlayer.play(UncivSound(attackerCombatant.getCombatantName())))
                    SoundPlayer.play(attackerCombatant.getAttackSound())
                val (damageToDefender, damageToAttacker) = unitView.attackOrNuke(attackableTile)
                val defenderCombatant = attackableTile.getCombatant()
                if (defenderCombatant != null)
                    worldScreen.battleAnimationDeferred(attackerCombatant, damageToAttacker, defenderCombatant, damageToDefender)
                localShouldUpdate = true
            } else if (unitView.canReach(tileView) && needsBusyMoveConfirmation(listOf(unitView))) {
                addTileOverlaysWithUnitMovement(listOf(unitView), tileView, maxTurns = Int.MAX_VALUE)
            } else if (unitView.canReach(tileView)) {
                /** ****** Right-click Move ****** */
                moveUnitToTargetTile(listOf(unitView), tileView)
                localShouldUpdate = true
            }
        }
        worldScreen.shouldUpdate = localShouldUpdate
    }

    private fun markUnitMoveTutorialComplete(unitView: MapUnitView) {
        val key = if (unitView.isAirUnit()) "Move an air unit" else "Move unit"
        UncivGame.Current.settings.addCompletedTutorialTask(key)
    }

    private fun askToRebase(aircraft: MapUnitView, target: TileView) {
        val cityView = worldScreen.selectedGameView.getCityView(worldScreen.gameInfo.tileMap[target.position()].getCity()!!)
        val popup = Popup(worldScreen)
        popup.addGoodSizedLabel("Rebase [${aircraft.getUnit().name}] to [${cityView.name}]?").row()
        popup.addOKButton("Rebase") {
            selectedTile = target
            moveUnitToTargetTile(listOf(aircraft), target)
        }
        popup.addButton("Open city") {
            popup.close()
            worldScreen.game.pushScreen { CityScreen(cityView) }
        }
        popup.addCloseButton("Cancel")
        popup.open()
    }

    internal fun moveUnitToTargetTile(selectedUnits: List<MapUnitView>, targetTileView: TileView) {
        // this can take a long time, because of the unit-to-tile calculation needed, so we put it in a different thread
        // THIS PART IS REALLY ANNOYING
        // So lets say you have 2 units you want to move in the same direction, right
        // But if the first one gets there, and the second one was PLANNING on going there, then now it can't and has to rethink
        // So basically, THE UNIT MOVES HAVE TO BE SEQUENTIAL and not concurrent which is a BITCH
        // So we do this one at a time by getting the list of units to move, MOVING ONE OF THEM with all the yukky threading,
        // and then calling the function again but without the unit that moved.

        worldScreen.collapseLensBar()
        val selectedUnitView = selectedUnits.first()
        markUnitMoveTutorialComplete(selectedUnitView) // not too expensive to have it repeat too often

        Concurrency.run("TileToMoveTo") {
            // these are the heavy parts, finding where we want to go
            // Since this runs in a different thread, even if we check movement.canReach()
            // then it might change until we get to the getTileToMoveTo, so we just try/catch it
            val tileToMoveToView: TileView
            var pathToTileViews: List<TileView>? = null
            try {
                tileToMoveToView = selectedUnitView.getTileToMoveToThisTurn(targetTileView)
                if (!selectedUnitView.isAirUnit() && !selectedUnitView.isPreparingParadrop())
                    pathToTileViews = selectedUnitView.getPathToTile(tileToMoveToView)
            } catch (ex: Exception) {
                when (ex) {
                    is UnitMovement.UnreachableDestinationException -> {
                        // This is normal e.g. when selecting an air unit then right-clicking on an empty tile
                        // Or telling a ship to run onto a coastal land tile.
                        // Do nothing
                    }
                    else -> Log.error("Exception in getTileToMoveToThisTurn", ex)
                }
                return@run // can't move here
            }


            worldScreen.recordUndoCheckpoint()

            launchOnGLThread {
                try {
                    // Because this is darned concurrent (as it MUST be to avoid ANRs),
                    // there are edge cases where the canReach is true,
                    // but until it reaches the headTowards the board has changed and so the headTowards fails.
                    // I can't think of any way to avoid this,
                    // but it's so rare and edge-case-y that ignoring its failure is actually acceptable, hence the empty catch
                    val previousTileView = selectedUnitView.getTile()
                    val gameMap = worldScreen.gameInfo.tileMap
                    val interrupted = InterruptedMove.before(selectedUnitView.getUnit(),
                        (pathToTileViews ?: listOf(tileToMoveToView)).map { gameMap[it.position()] })
                    selectedUnitView.tryMoveToTile(tileToMoveToView)

                    // If you try to send a unit to a tile that it can't even get nearer to, then this is actualy a dud
                    if (previousTileView == selectedUnitView.getTile()){
                        removeUnitActionOverlay() // so the user knows the action 'has been performed'
                        return@launchOnGLThread
                    }

                    if (selectedUnitView.isExploring() || selectedUnitView.isMoving())
                        selectedUnitView.tryResetAction() // remove explore on manual move
                    selectedUnitView.tryStopAutomation()
                    SoundPlayer.play(UncivSound.Whoosh)
                    Haptics.light()
                    interrupted?.tell(worldScreen)
                    if (selectedUnitView.getTile() != targetTileView)
                        selectedUnitView.trySetMoveToAction(targetTileView)
                    if (selectedUnitView.hasMovement()) worldScreen.bottomUnitTable.selectUnit(selectedUnitView)

                    worldScreen.shouldUpdate = true

                    if (pathToTileViews != null) {
                        animateMovement(previousTileView, selectedUnitView, tileToMoveToView, pathToTileViews)
                        if (selectedUnitView.isEscorting()) {
                            animateMovement(previousTileView, selectedUnitView.getOtherEscortUnit()!!, tileToMoveToView, pathToTileViews)
                        }
                    } else if (selectedUnitView.isAirUnit()) map3d?.animateMovement(selectedUnitView, previousTileView, listOf(selectedUnitView.getTile()))

                    if (selectedUnits.size > 1) { // We have more tiles to move
                        moveUnitToTargetTile(selectedUnits.subList(1, selectedUnits.size), targetTileView)
                    } else removeUnitActionOverlay() //we're done here

                    if (UncivGame.Current.settings.autoUnitCycle && !selectedUnitView.hasMovement())
                        switchToNextUnitAfterMove()

                } catch (ex: Exception) {
                    Log.error("Exception in moveUnitToTargetTile", ex)
                }
            }
        }
    }

    /** 2D units on their way, the 3D view keeps track of its own */
    private var movingSprites = 0
    private var pendingUnitCycle: AfterMoveAction? = null

    /** Lets the move be seen before the camera goes to the next unit */
    private fun switchToNextUnitAfterMove() {
        val unitTable = worldScreen.bottomUnitTable
        val selectedId = unitTable.selectedUnit?.id
        removeAction(pendingUnitCycle)
        pendingUnitCycle = AfterMoveAction({ map3d?.isMarching ?: (movingSprites > 0) }) {
            // Unless the player has already gone on to something else
            if (unitTable.selectedUnit?.id == selectedId && unitTable.selectedCity == null)
                worldScreen.cycleUnitWhenSeen()
        }
        addAction(pendingUnitCycle)
    }

    private fun animateMovement(
        previousTileView: TileView,
        selectedUnit: MapUnitView,
        targetTileView: TileView,
        pathToTile: List<TileView>
    ) {
        map3d?.let { return it.animateMovement(selectedUnit, previousTileView, pathToTile) }

        val tileGroup = tileGroups[previousTileView]!!

        // Steal the current sprites to our new group
        val unitSpriteAndIcon = Group().apply { setPosition(tileGroup.x, tileGroup.y) }
        val unitSpriteSlot = tileGroup.layerUnitArt.getSpriteSlot(selectedUnit) ?: return

        for (spriteImage in unitSpriteSlot.spriteGroup.children.toList()) // toList because actors added remove themselves from previous parent
            unitSpriteAndIcon.addActor(spriteImage)
        tileGroupMap.addActor(unitSpriteAndIcon)
        movingSprites++



        unitSpriteAndIcon.addAction(
            Actions.sequence(
                Actions.run {
                    // Disable the final tile, so we won't have one image "merging into" the other
                    // Can only be done after the new group has been updated, to get the spriteGroup
                    val targetTileSpriteSlot = tileGroups[targetTileView]!!.layerUnitArt.getSpriteSlot(selectedUnit)
                    targetTileSpriteSlot?.spriteGroup?.isVisible = false
                },
                *pathToTile.map { tileView ->
                    Actions.moveTo(
                        tileGroups[tileView]!!.x,
                        tileGroups[tileView]!!.y,
                        0.5f / pathToTile.size
                    )
                }.toTypedArray(),
                Actions.run {
                    // Re-enable the final tile
                    val targetTileSpriteSlot = tileGroups[targetTileView]!!.layerUnitArt.getSpriteSlot(selectedUnit)
                    targetTileSpriteSlot?.spriteGroup?.isVisible = true
                    movingSprites--
                    worldScreen.shouldUpdate = true
                },
                Actions.removeActor(),
            )
        )
    }

    internal fun swapMoveUnitToTargetTile(selectedUnitView: MapUnitView, targetTileView: TileView) {
        markUnitMoveTutorialComplete(selectedUnitView)
        selectedUnitView.trySwapMoveToTile(targetTileView, keepEscorting = true)

        if (selectedUnitView.isExploring() || selectedUnitView.isMoving())
            selectedUnitView.tryResetAction() // remove explore on manual swap-move

        // Play something like a swish-swoosh
        SoundPlayer.play(UncivSound.Swap)

        if (selectedUnitView.hasMovement()) worldScreen.bottomUnitTable.selectUnit(selectedUnitView)

        worldScreen.shouldUpdate = true
        removeUnitActionOverlay()
    }

    private fun addTileOverlaysWithUnitMovement(selectedUnits: List<MapUnitView>, tileView: TileView, maxTurns: Int) {
        Concurrency.run("TurnsToGetThere") {
            /** LibGdx sometimes has these weird errors when you try to edit the UI layout from 2 separate threads.
             * And so, all UI editing will be done on the main thread.
             * The only "heavy lifting" that needs to be done is getting the turns to get there,
             * so that and that alone will be relegated to the concurrent thread.
             */

            val unitToTurnsToTile = HashMap<MapUnitView, Int>()
            for (unitView in selectedUnits) {
                val shortestPath = ArrayList<TileView>()
                val turnsToGetThere = if (unitView.isAirUnit()) {
                    if (unitView.canReach(tileView)) 1
                    else 0
                } else if (unitView.isPreparingParadrop()) {
                    if (unitView.canReach(tileView)) 1
                    else 0
                } else {
                    // this is the most time-consuming call
                    shortestPath.addAll(unitView.getShortestPath(tileView))
                    shortestPath.size
                }
                unitMovementPaths[unitView] = shortestPath
                unitToTurnsToTile[unitView] = turnsToGetThere
            }

            launchOnGLThread {
                val unitsWhoCanMoveThere = HashMap(unitToTurnsToTile.filter { it.value in 1..maxTurns })
                if (unitsWhoCanMoveThere.isEmpty()) { // give the regular tile overlays with no unit movement
                    unitMovementPaths.clear()
                    addTileOverlays(tileView)
                    worldScreen.selectionChanged()
                    return@launchOnGLThread
                }

                val turnsToGetThere = unitsWhoCanMoveThere.values.maxOrNull()!!

                val isGuarded = needsBusyMoveConfirmation(unitsWhoCanMoveThere.keys)
                if (UncivGame.Current.settings.singleTapMove && turnsToGetThere == 1 && !isGuarded) {
                    // single turn instant move
                    val selectedUnitView = unitsWhoCanMoveThere.keys.first()
                    for (unitView in unitsWhoCanMoveThere.keys) {
                        unitView.tryHeadTowards(tileView)
                    }
                    worldScreen.bottomUnitTable.selectUnit(selectedUnitView) // keep moved unit selected
                    worldScreen.shouldUpdate = true
                } else {
                    // add "move to" button if there is a path to tileInfo
                    val moveHereButtonDto =
                        if (!isGuarded) MoveHereOverlayButtonData(unitsWhoCanMoveThere, tileView)
                        else ConfirmBusyMoveOverlayButtonData(unitsWhoCanMoveThere, tileView) { pendingBusyMove?.first }
                    addTileOverlays(tileView, moveHereButtonDto)
                    val selected = worldScreen.bottomUnitTable.selectedUnit
                    if (isGuarded && selected != null) {
                        val position = tileView.position()
                        // Where the tap selected someone else who stands there, another tap has that meaning
                        pendingBusyMove = PendingBusyMove(selected.id, position.x, position.y,
                            System.currentTimeMillis(), bySecondTap = maxTurns != 1) to unitsWhoCanMoveThere.keys.toList()
                    }
                    worldScreen.selectionChanged()
                }
            }
        }
    }

    private fun addTileOverlaysWithUnitSwapping(selectedUnitView: MapUnitView, tileView: TileView) {
        if (!selectedUnitView.canSwapTo(tileView)) { // give the regular tile overlays with no unit swapping
            addTileOverlays(tileView)
            worldScreen.shouldUpdate = true
            return
        }
        if (UncivGame.Current.settings.singleTapMove) {
            swapMoveUnitToTargetTile(selectedUnitView, tileView)
        }
        else {
            // Add "swap with" button
            val swapWithButtonDto = SwapWithOverlayButtonData(selectedUnitView, tileView)
            addTileOverlays(tileView, swapWithButtonDto)
        }
        worldScreen.shouldUpdate = true
    }

    private fun addTileOverlaysWithUnitRoadConnecting(selectedUnitView: MapUnitView, tileView: TileView){
        Concurrency.run("ConnectRoad") {
           val validTile = tileView.isLand &&
               !tileView.isImpassible() &&
                selectedUnitView.civ().hasExplored(tileView)

            if (validTile) {
                val roadPath: List<TileView>? = selectedUnitView.getRoadPath(tileView)
                launchOnGLThread {
                    if (roadPath == null) { // give the regular tile overlays with no road connection
                        addTileOverlays(tileView)
                        worldScreen.shouldUpdate = true
                        return@launchOnGLThread
                    }
                    unitConnectRoadPaths[selectedUnitView] = roadPath
                    val connectRoadButtonDto = ConnectRoadOverlayButtonData(selectedUnitView, tileView)
                    addTileOverlays(tileView, connectRoadButtonDto)
                    worldScreen.shouldUpdate = true
                }
            }
        }
    }

    private fun addMovingSpyOverlay(spyView: SpyView, tileView: TileView) {
        val cityView = tileView.owningCity()
        val targetCityView: ForeignCityView? = if (tileView.isCityCenter() && cityView != null && spyView.canMoveTo(cityView)) cityView else null
        addTileOverlays(tileView, MoveSpyOverlayButtonData(spyView, targetCityView))
        worldScreen.shouldUpdate = true
    }

    private fun addTileOverlays(tileView: TileView, buttonDto: OverlayButtonData? = null) {
        var table: Table = HudClearTable(worldScreen).apply { defaults().pad(10f) }
        if (buttonDto != null && worldScreen.canChangeState)
            table.add(buttonDto.createButton(this))

        val unitList = ArrayList<MapUnitView>()
        val visibleOwnedUnits = tileView.getVisibleUnits()
            .mapNotNull { it.tryGetMapUnitView() }
        
        if (tileView.isCityCenter() || visibleOwnedUnits.any { it.isAirUnit() }) {
            unitList.addAll(visibleOwnedUnits)
        }

        // A row that does not fit beside the icon column would end under it, where it cannot be tapped
        var room = worldScreen.safeAreaBoundsInWorld().width - 2 * NotificationColumn.rowHeight
        var pad = 10f
        // Many bubbles around a tile cover the neighbors and their names: they go in a strip above the unit panel
        val isStrip = buttonDto == null && unitList.size > MOST_BUBBLES && Display.isPhoneSized()
        if (isStrip) {
            table = UnitStrip(worldScreen)
            pad = 4f
            table.defaults().pad(pad)
            room = worldScreen.getStripWidth()
        }
        val perRow = (room / (68f + 2 * pad)).toInt().coerceAtLeast(2)
        for (unitView in unitList) {
            if (table.cells.size % perRow == 0 && table.cells.size > 0) table.row()
            val unitIconGroup = UnitIconGroup(unitView, 48f).surroundWithCircle(68f, resizeActor = false)
            unitIconGroup.circle.color = Color.GRAY.cpy().apply { a = 0.5f }
            if (!unitView.hasMovement()) unitIconGroup.color.a = 0.66f
            val clickableCircle = ClickableCircle(68f)
            clickableCircle.onClickSuppressive {
                worldScreen.bottomUnitTable.selectUnit(unitView, Gdx.input.isShiftKeyPressed())
                worldScreen.selectionChanged()
                removeUnitActionOverlay()
            }
            unitIconGroup.addActor(clickableCircle)
            table.add(unitIconGroup)
        }

        if (isStrip) {
            table.pack()
            worldScreen.stage.addActor(table)
            unitActionOverlays.add(table)
            return
        }
        addOverlayOnTileGroup(tileGroups[tileView]!!, table)
        if (UncivGame.Current.settings.unitMovementButtonAnimation) {
            table.color.a = 0f
            table.addAction(Actions.moveBy(0f, 48f, 0.15f, Interpolation.smooth))
            table.addAction(Actions.alpha(1f, 0.15f, Interpolation.smooth))
        }
        else
            table.moveBy(0f, 48f)
    }

    /** The units and buttons offered around a tile, in stage coordinates */
    internal fun getBubbleRects(): List<Rectangle> = unitActionOverlays.filterIsInstance<Table>().flatMap { overlay ->
        overlay.children.map {
            val low = it.localToStageCoordinates(Vector2(0f, 0f))
            val high = it.localToStageCoordinates(Vector2(it.width, it.height))
            Rectangle(low.x, low.y, high.x - low.x, high.y - low.y)
        }
    }

    /** Adds [actor] as a direct child of the TileGroupMap, rendered above all layer groups. */
    fun addActorToTileGroupMap(actor: Actor) = map3d?.attach(actor, tileGroups.values.first()) ?: tileGroupMap.addActor(actor)

    fun addOverlayOnTileGroup(group: TileGroup, actor: Actor) {

        actor.center(group)
        actor.x += group.x
        actor.y += group.y
        if (map3d != null) map3d!!.attach(actor, group as WorldTileGroup)
        else tileGroupMap.addActor(actor) // Add directly to TileGroupMap so toFront() places it above all layer groups
        actor.toFront()

        actor.y += actor.height
        actor.setOrigin(Align.bottom)
        unitActionOverlays.add(actor)
    }

    /** Clear all arrows to be drawn on the next update. */
    fun resetArrows() {
        // Which has them all to itself, see addArrow
        map3d?.let { return it.resetArrows() }
        for (tile in tileGroups.asSequence())
            tile.value.layerMisc.resetArrows()
    }

    /** Add an arrow to draw on the next update. */
    fun addArrow(fromTileView: TileView, toTileView: TileView, arrowType: MapArrowType) {
        if (map3d != null) map3d!!.addArrow(fromTileView, toTileView, arrowType)
        else tileGroups[fromTileView]?.layerMisc?.addArrow(toTileView, arrowType)
    }

    /**
     * Add arrows to show all past and planned movements and attacks, if the options setting to do so is enabled.
     *
     * @param gameView Effective fog-of-war perspective for history visibility and arrow endpoints.
     * @param targetVisibleUnits Sequence of units for which the active movement target can be displayed.
     * */
    internal fun updateMovementOverlay(gameView: GameView, targetVisibleUnits: Sequence<MapUnitView>) {
        val tileMapView = gameView.tileMapView
        val selectedUnit = worldScreen.bottomUnitTable.selectedUnit
        for (unitView in gameView.getUnitsWithVisibleMovementHistory()) {
            val movementMemories = unitView.getMovementMemories()
            if (movementMemories.isEmpty()) continue
            if (selectedUnit != null && selectedUnit != unitView) continue // When selecting a unit, show only arrows of that unit
            val stepIter = movementMemories.iterator()
            var previous = stepIter.next()
            while (stepIter.hasNext()) {
                val next = stepIter.next()
                val fromTileView = tileMapView.getTile(previous.position)
                val toTileView = tileMapView.getTile(next.position)
                if (fromTileView != null && toTileView != null) addArrow(fromTileView, toTileView, next.type)
                previous = next
            }
            val fromTileView = tileMapView.getTile(previous.position)
            val unitTileView = tileMapView.getTile(unitView.getTile().position())
            if (fromTileView != null && unitTileView != null) addArrow(fromTileView, unitTileView, unitView.getMostRecentMoveType())
        }
        for (unitView in targetVisibleUnits) {
            if (!unitView.isMoving())
                continue
            val toTileView = unitView.getMovementDestination()
            val fromTileView = tileMapView.getTile(unitView.getTile().position()) ?: continue
            addArrow(fromTileView, toTileView, MiscArrowTypes.UnitMoving)
        }
        for ((from, to) in gameView.getVisibleAttacks()) {
            if (selectedUnit != null
                && selectedUnit.getTile().position() != from
                && selectedUnit.getTile().position() != to) continue
            val fromTileView = tileMapView.getTile(from) ?: continue
            val toTileView = tileMapView.getTile(to) ?: continue
            addArrow(fromTileView, toTileView, MiscArrowTypes.UnitHasAttacked)
        }
    }


    var blinkAction: Action? = null

    /** Scrolls the world map to specified coordinates.
     * @param vector Position to center on
     * @param immediately Do so without animation
     * @param selectUnit Select a unit at the destination
     * @return `true` if scroll position was changed, `false` otherwise
     */
    /** Centres on [tileView] and pulses it, also when it is in view already and nothing has to move */
    fun pointOut(tileView: TileView) {
        if (!setCenterPosition(tileView.position(), immediately = false, selectUnit = false))
            tileGroups[tileView]?.let { blink(it) }
    }

    private fun blink(tileGroup: WorldTileGroup) {
        removeAction(blinkAction) // so we don't have multiple blinks at once
        blinkAction = Actions.repeat(3, Actions.sequence(
                Actions.run { tileGroup.layerOverlay.hideHighlight()},
                Actions.delay(.3f),
                Actions.run { tileGroup.layerOverlay.showHighlight()},
                Actions.delay(.3f)
        ))
        addAction(blinkAction) // Don't set it on the group because it's an actionless group
        worldScreen.selectionChanged()
    }

    fun setCenterPosition(vector: HexCoord, immediately: Boolean = false, selectUnit: Boolean = true, forceSelectUnit: MapUnit? = null,
                          markTile: Boolean = true): Boolean {
        val tileGroup = tileGroups.values.firstOrNull { it.tileView.position() == vector } ?: return false
        if (markTile) selectedTile = tileGroup.tileView
        if (selectUnit || forceSelectUnit != null)
            worldScreen.bottomUnitTable.tileSelected(selectedTile!!, forceSelectUnit?.let { worldScreen.selectedGameView.getForeignMapUnitView(it).tryGetMapUnitView() })

        // The Y axis of [scrollY] is inverted - when at 0 we're at the top, not bottom - so we invert it back.
        val center = map3d?.mapPosition(tileGroup.tileView)
            ?: Vector2(tileGroup.x + tileGroup.width / 2, tileGroup.y + tileGroup.width / 2)
        if (!scrollTo(center.x, maxY - center.y, immediately))
            return false

        blink(tileGroup)

        worldScreen.selectionChanged()
        return true
    }

    /** The tile in the middle of the screen */
    fun getCenterPosition(): HexCoord? {
        // Inverse of what setCenterPosition does
        val x = scrollX
        val y = maxY - scrollY
        return tileGroups.values.minByOrNull { tileGroup ->
            val center = map3d?.mapPosition(tileGroup.tileView)
                ?: Vector2(tileGroup.x + tileGroup.width / 2, tileGroup.y + tileGroup.width / 2)
            center.dst2(x, y)
        }?.tileView?.position()
    }

    override fun zoom(zoomScale: Float) {
        super.zoom(zoomScale)
        clampCityButtonSize()
    }

    /** We don't want the city buttons becoming too large when zooming out */
    private fun clampCityButtonSize() {
        if (map3d != null) return // it scales all its labels
        // use scaleX instead of zoomScale itself, because zoomScale might have been outside minZoom..maxZoom and thus not applied
        val clampedCityButtonZoom = 1 / scaleX
        if (clampedCityButtonZoom >= 1) {
            for (tileGroup in tileGroups.values) {
                tileGroup.layerCityButton.setButtonTransform(false) // save rendering time at normal zoom
            }
        } else if (clampedCityButtonZoom >= minZoom) {
            for (tileGroup in tileGroups.values) {
                // ONLY set those groups that have active city buttons as transformable!
                // This is massively framerate-improving!
                if (tileGroup.layerCityButton.hasButton())
                    tileGroup.layerCityButton.setButtonTransform(true)
                tileGroup.layerCityButton.setButtonScale(clampedCityButtonZoom)
            }
        }
    }

    /** Removes the "move here" offer and its path - for when the selection they belong to is no longer current */
    fun clearMovementOffer() {
        removeUnitActionOverlay()
        unitMovementPaths.clear()
    }

    /** Scrolls so that [tileView] comes to lie at [target], in stage coordinates, rather than in the middle of the screen.
     *  @return Where the map was, for [restoreScroll] */
    fun frameTile(tileView: TileView, target: Vector2): Vector2 {
        val before = Vector2(scrollX, scrollY)
        val tileGroup = tileGroups[tileView] ?: return before
        val center = map3d?.mapPosition(tileGroup.tileView)
            ?: Vector2(tileGroup.x + tileGroup.width / 2, tileGroup.y + tileGroup.width / 2)
        val bounds = (worldScreen.stage.viewport as com.unciv.ui.screens.basescreen.SafeAreaViewport).drawingBounds
        val x = center.x + (bounds.x + bounds.width / 2 - target.x) / scaleX
        val y = center.y + (bounds.y + bounds.height / 2 - target.y) / scaleY
        scrollTo(x, maxY - y, false)
        return before
    }

    fun restoreScroll(position: Vector2) {
        scrollTo(position.x, position.y, false)
    }

    /** For minimap drags: only scrolls, unlike [setCenterPosition] nothing is selected or highlighted */
    fun panTo(position: HexCoord, immediately: Boolean = true) {
        val tileGroup = tileGroups.values.firstOrNull { it.tileView.position() == position } ?: return
        val center = map3d?.mapPosition(tileGroup.tileView)
            ?: Vector2(tileGroup.x + tileGroup.width / 2, tileGroup.y + tileGroup.width / 2)
        scrollTo(center.x, maxY - center.y, immediately)
    }

    fun removeUnitActionOverlay() {
        pendingBusyMove = null
        for (overlay in unitActionOverlays)
            overlay.remove()
        unitActionOverlays.clear()
    }

    override fun reloadMaxZoom() {
        val maxWorldZoomOut = UncivGame.Current.settings.maxWorldZoomOut
        val mapRadius = tileMap.mapParameters.mapSize.radius

        // Limit max zoom out by the map width
        val enableZoomLimit = (mapRadius < 21 && maxWorldZoomOut < 3f) || (mapRadius > 20 && maxWorldZoomOut < 4f)

        if (enableZoomLimit) {
            // For world-wrap we limit minimal possible zoom to content width + some extra offset
            // to hide one column of tiles so that the player doesn't see it teleporting from side to side
            val pad = if (continuousScrollingX) width / mapRadius * 0.7f else 0f
            minZoom = max(
                (width + pad) * scaleX / maxX,
                1f / maxWorldZoomOut
            )// add some extra padding offset

            // If the window becomes too wide and minZoom > maxZoom, we cannot zoom
            maxZoom = max(2f * minZoom, maxWorldZoomOut)
        }
        else
            super.reloadMaxZoom()
        // Models have more to show up close than tile images
        if (map3d == null) return
        maxZoom = max(maxZoom, Map3DView.MAX_ZOOM)
        // From afar there are names, borders and badges, for which a large map needs more room than the setting gives by default
        if (mapRadius > 20) minZoom = min(minZoom, max(Map3DView.STRATEGIC_ZOOM, (width + (if (continuousScrollingX) width / mapRadius * 0.7f else 0f)) * scaleX / maxX))
        minZoom = max(minZoom, Map3DView.MIN_ZOOM)
    }

    override fun restrictX(deltaX: Float): Float {
        var result = scrollX - (map3d?.correctDragX(deltaX) ?: deltaX)
        if (worldScreen.selectedGameView.spectatorMode) return result

        val exploredRegion = worldScreen.selectedGameView.civView.getCiv().exploredRegion
        if (exploredRegion.shouldRecalculateCoords()) exploredRegion.calculateStageCoords(maxX, maxY)
        if (!exploredRegion.shouldRestrictX()) return result

        val leftX = exploredRegion.getLeftX()
        val rightX = exploredRegion.getRightX()

        if (deltaX < 0 && scrollX <= rightX && result > rightX)
            result = rightX
        else if (deltaX > 0 && scrollX >= leftX && result < leftX)
            result = leftX

        return result
    }

    override fun restrictY(deltaY: Float): Float {
        var result = scrollY + (map3d?.correctDragY(deltaY) ?: deltaY)
        if (worldScreen.selectedGameView.spectatorMode) return result

        val exploredRegion = worldScreen.selectedGameView.civView.getCiv().exploredRegion
        if (exploredRegion.shouldRecalculateCoords()) exploredRegion.calculateStageCoords(maxX, maxY)

        val topY = exploredRegion.getTopY()
        val bottomY = exploredRegion.getBottomY()

        if (result < topY) result = topY
        else if (result > bottomY) result = bottomY

        return result
    }

    // For debugging purposes
    override fun draw(batch: Batch?, parentAlpha: Float) {
        if (batch != null) map3d?.draw(batch)
        super.draw(batch, parentAlpha)
    }

    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? {
        val view = map3d ?: return super.hit(x, y, touchable)
        if (x < 0 || y < 0 || x >= width || y >= height) return null
        return labelAt(view, x, y) ?: this
    }

    /**
     *  The label under a finger on the 3D map. A tap on a city's name plate selects the city. Only where the
     *  selected unit could attack something on the tile behind it this turn, the tap is meant for that tile.
     */
    private fun labelAt(view: Map3DView, x: Float, y: Float): Actor? {
        val label = view.hitLabel(x, y) ?: return null
        val unitTable = worldScreen.bottomUnitTable
        val unit = unitTable.selectedUnit ?: return label
        if (!unit.hasMovement() || generateSequence(label) { it.parent }.any { it is AirUnitTable }) return label
        val plate = generateSequence(label) { it.parent }.filterIsInstance<CityButton>().firstOrNull() ?: return label
        val city = plate.foreignCityView.getCenterTile()
        if (unit.getTile() == city || unitTable.selectedCity == plate.foreignCityView) return label
        val under = view.pickTile(x, y) ?: return label
        if (under == city || under == unit.getTile()) return label
        val tile = worldScreen.gameInfo.tileMap[under.position()]
        return if (isPlateTapMeantForTile(unit.getUnit(), tile)) null else label
    }

    override fun act(delta: Float) {
        super.act(delta)
        if (isFlinging || isPanning || isZooming()) lastMapMotionAt = System.currentTimeMillis()
    }
    override fun clear() = super.clear()
}
