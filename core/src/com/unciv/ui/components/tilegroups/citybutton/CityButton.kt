package com.unciv.ui.components.tilegroups.citybutton

import com.unciv.ui.theme.ThemeStyles
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.extensions.widenTouch
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.atMapSize
import com.unciv.ui.components.extensions.centerX
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.screens.worldscreen.PlateState
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.ui.components.extensions.center
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.components.tilegroups.TileGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityReligionInfoTable
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.view.ForeignCityView
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import yairm210.purity.annotations.Readonly

/**
 *  The city "button" with decorations on the WorldScreen map.
 *  - Manages moving down when selected ([moveButtonDown], [moveButtonUp]).
 *  - Does not include the garrison / air unit list when the city is selected.
 *
 *  Top to bottom:
 *  - [AirUnitTable] (if there are any)
 *  - [DefenceTable]
 *  - [CityTable]
 *  - [InfluenceTable] (city-states only)
 *  - [StatusTable]
 *  Floating:
 *  - Health bar (if damaged and viewable), positioned just inside the upper border of [CityTable]
 *  - Hidden unit markers (as little triangles just below [CityTable])
 */
class CityButton(val foreignCityView: ForeignCityView, private val tileGroup: TileGroup) : Table(BaseScreen.skin) {
    companion object {
        private const val MARK_OUTSET = 6f
        private const val MARK_BADGE = 30f
        private val HEALTH_OUTLINE = Color(1f, 0.96f, 0.86f, 1f)
        val ColorConstruction: Color = Color.valueOf("#C48C3E")
        val ColorGrowth: Color = Color.valueOf("#82E14E")
    }

    init {
        touchable = Touchable.disabled // setButtonActions will override this
    }

    private lateinit var cityTable: CityTable

    private val listOfHiddenUnitMarkers: MutableList<Actor> = mutableListOf()
    private var isButtonMoved = false

    /** On touch devices the button stays put, so that a second tap in the same place opens the city.
     *  [isButtonMoved] then only records that it was tapped once. */
    private val isShiftedDown get() = isButtonMoved && !staysInPlace
    private val staysInPlace get() = GUI.isTouchPlatform || tileGroup.layerCityButton.staysInPlace
    private var isViewable = true

    val viewingPlayer = foreignCityView.getViewingCiv()

    @Readonly private fun belongsToViewingCiv() = foreignCityView.isOwnedByViewer()

    private var lastContent: List<Any?>? = null

    /**
     *  All that [update] and the tables it makes go by. Whatever is added there has to be here too, or it is not seen until something else changes.
     *  Every city's button is updated with everything the player does, and making one anew costs many times as much as finding out that nothing is new.
     *  @return `null` if it has to be made anew in any case
     */
    private fun read(isCityViewable: Boolean): List<Any?>? {
        val city = foreignCityView
        val viewer = city.getViewingCiv()
        val isOwn = city.isOwnedByViewer()
        // Which is told every time, until the player has seen it
        if (isOwn && city.isBlockaded()) return null
        val held = tileGroup.layerCityButton
        val content = ArrayList<Any?>(48)
        with(content) {
            add(isCityViewable)
            add(isShiftedDown)
            add(staysInPlace)
            add(isOwn)
            add(city.owningCiv().civName)
            add(city.isAtWarWith(viewer))
            add(city.isAtWarWith(GUI.getSelectedPlayer()))
            add(city.name)
            add(city.isCapital())
            add(city.getMajorityReligion()?.getIconName())
            add(held.heldStrength ?: city.getDefendingStrength())
            add(held.heldPopulation ?: city.getPopulationCount())
            add(held.heldHealth ?: city.getHealth())
            add(city.getMaxHealth())
            add(isOwn && !city.isCapital() && city.isConnectedToCapital())
            add(city.isInResistance())
            add(city.isPuppet())
            add(city.isBeingRazed())
            add(isOwn && city.isWeLoveTheKingDayActive())
            if (city.isCityState() && city.civKnows(viewer)) city.getDiplomacyManagerWith(viewer)!!.let {
                add(it.getInfluence())
                add(it.relationshipLevel())
            }
            if (isCityViewable) {
                add(tileGroup.tileView.getVisibleUnits().count { it.isAirUnit() })
                // Those that get a mark beside the button
                add(tileGroup.tileView.civilianUnit != null)
                for (neighbor in tileGroup.tileView.getVisibleNeighbors()) {
                    add(neighbor.militaryUnit != null)
                    add(neighbor.civilianUnit != null)
                }
            }
        }
        val detailed = city.tryGetCityView()
        content.add(detailed != null)
        if (detailed != null) with(content) {
            add(detailed.isGrowing())
            add(detailed.isStarving())
            add(detailed.getFoodStored())
            add(detailed.foodForNextTurn())
            add(detailed.getFoodToNextPopulation())
            add(if (detailed.isGrowing()) detailed.getNumTurnsToNewPopulation() else if (detailed.isStarving()) detailed.getNumTurnsToStarvation() else null)
            val constructions = detailed.constructions
            val construction = constructions.getCurrentConstruction()
            add(constructions.currentConstructionName())
            add(construction.name)
            if (construction is INonPerpetualConstruction) {
                add(constructions.turnsToConstruction(construction.name))
                add(constructions.getWorkDone(construction.name))
                add(detailed.getConstructionProductionCost(construction))
                add(detailed.getCurrentCityStats().production)
            }
        }
        return content
    }

    fun update(isCityViewable: Boolean) {
        val selectedPlayer = foreignCityView.getViewingCiv()
        isViewable = isCityViewable

        val content = read(isCityViewable)
        if (content != null && content == lastContent) return noteSelection()
        lastContent = content

        clear()
        setButtonActions()

        // Top-to-bottom layout

        // If any air units in the city - add number indicator
        val visibleAirUnits = tileGroup.tileView.getVisibleUnits().filter { it.isAirUnit() }
        val airUnits = if (isCityViewable && visibleAirUnits.isNotEmpty()) AirUnitTable(foreignCityView, visibleAirUnits.size) else null
        airUnits?.apply {
            touchable = Touchable.enabled
            onClick { listAirUnits() }
            widenTouch()
        }
        val defence = DefenceTable(foreignCityView, selectedPlayer)
        defenceTable = defence
        updateStrength()
        if (airUnits != null && tileGroup.layerCityButton.staysInPlace) {
            // On the 3D map units stand right behind the button, so it should not tower up. The strength stays in the middle.
            val badges = Table()
            badges.add().width(airUnits.prefWidth).padRight(4f)
            badges.add(defence).bottom()
            badges.add(airUnits).padLeft(4f).padBottom(1f)
            add(badges).row()
        } else {
            if (airUnits != null) add(airUnits).padBottom(5f).row()
            // Add City strength table
            add(defence).row()
        }

        // Add City main table: pop, name, religion, construction, nation icon
        cityTable = CityTable(foreignCityView)
        add(cityTable).row()
        updatePopulation()

        // If city state - add influence bar
        if (foreignCityView.isCityState() && foreignCityView.civKnows(selectedPlayer)) {
            val diplomacyManager = foreignCityView.getDiplomacyManagerWith(selectedPlayer)!!
            add(InfluenceTable(diplomacyManager.getInfluence(), diplomacyManager.relationshipLevel())).padTop(1f).row()
        }

        // Add statuses: connection, resistance, puppet, raze, WLTKD
        add(StatusTable(foreignCityView)).padTop(3f)

        pack()

        updateHealthBar()

        setOrigin(Align.center)
        centerX(tileGroup)

        updateHiddenUnitMarkers(isCityViewable)
        addChip()
        showState()
    }

    /** The planes counted on top of the plate: one of one's own is selected from the list */
    private fun listAirUnits() {
        val worldScreen = GUI.getWorldScreen()
        val units = tileGroup.tileView.getVisibleUnits().filter { it.isAirUnit() }.toList()
        val popup = Popup(worldScreen)
        // Sideways there is height for four: more go side by side, or one would be hidden with nothing to show for it
        val columns = if (units.size > 4 && worldScreen.stage.width > worldScreen.stage.height) 2 else 1
        popup.add(foreignCityView.name.toLabel(ThemeStyles.headingColor, 24, hideIcons = true)).colspan(columns).padBottom(10f).row()
        for ((index, unit) in units.withIndex()) {
            val own = unit.tryGetMapUnitView()
            // Its picture, name and how it is: tapping one's own selects it
            val row = Button(BaseScreen.skin)
            row.add(UnitIconGroup(unit, 32f)).padRight(12f)
            row.add(unit.name.toLabel(hideIcons = true)).expandX().left()
            row.add(ImageGetter.getHealthBar(unit.unitHealth.toFloat(), 100f, 70f, 8f)).padLeft(12f)
            row.add(unit.unitHealth.tr().toLabel(fontSize = 16)).width(40f).padLeft(6f)
            if (own == null) row.disable()
            else row.onClick {
                popup.close()
                worldScreen.bottomUnitTable.selectUnit(own)
                worldScreen.selectionChanged()
            }
            popup.add(row).growX().minWidth(360f).minHeight(72f).pad(0f, 2f, 4f, 2f)
            if (index % columns == columns - 1) popup.row()
        }
        popup.addCloseButton()
        popup.open()
    }

    private var defenceTable: DefenceTable? = null
    internal fun updateStrength() {
        defenceTable?.showStrength(tileGroup.layerCityButton.heldStrength ?: foreignCityView.getDefendingStrength())
    }

    internal fun updatePopulation() {
        cityTable.showPopulation(tileGroup.layerCityButton.heldPopulation ?: foreignCityView.getPopulationCount())
    }

    private var healthBar: Actor? = null

    /** If city damaged - add health bar */
    internal fun updateHealthBar() {
        healthBar?.remove()
        healthBar = null
        val health = tileGroup.layerCityButton.heldHealth ?: foreignCityView.getHealth()
        if (!isViewable || health >= foreignCityView.getMaxHealth()) return
        val bar = ImageGetter.getHealthBar(health.toFloat(), foreignCityView.getMaxHealth().toFloat(), 100f, 5f)
        // Its own light outline around the dark track, or red would be lost on the button of a red nation
        val newBar = Table()
        newBar.background = ImageGetter.getWhiteDotDrawable().tint(HEALTH_OUTLINE)
        newBar.add(bar).pad(1f)
        newBar.pack()
        addActor(newBar)
        newBar.center(this)
        newBar.y = cityTable.y + cityTable.height - newBar.height / 2 - 1f // on the rim, clear of the name
        healthBar = newBar
        newBar.isVisible = state == PlateState.Full
    }

    private enum class HiddenUnitMarkerPosition {Left, Center, Right}

    private fun updateHiddenUnitMarkers(isCityViewable: Boolean) {
        // remove obsolete markers
        for (marker in listOfHiddenUnitMarkers)
            cityTable.removeActor(marker)
        listOfHiddenUnitMarkers.clear()

        if (!isCityViewable) return

        // detect civilian in the city center
        if (!isShiftedDown && (tileGroup.tileView.civilianUnit != null))
            insertHiddenUnitMarker(HiddenUnitMarkerPosition.Center)

        for (neighbor in tileGroup.tileView.getVisibleNeighbors()) {
            val direction = tileGroup.tileView.position().minus(neighbor.position())

            if (isShiftedDown) {
                when {
                    // detect civilian left-below the city
                    (neighbor.civilianUnit != null) && direction.x == 0 && direction.eq(0, 1) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Left)
                    // detect military under the city
                    neighbor.militaryUnit != null && direction.eq(1, 1) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Center)
                    // detect civilian right-below the city
                    (neighbor.civilianUnit != null) && direction.eq(1, 0) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Right)
                }
            } else if (neighbor.militaryUnit != null) {
                when {
                    // detect military left from the city
                    direction.eq(0, 1) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Left)
                    // detect military right from the city
                    direction.eq(1, 0) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Right)
                }
            }
        }
    }

    private fun insertHiddenUnitMarker(pos: HiddenUnitMarkerPosition) {
        // center of the city button +/- size of the 1.5 tiles
        val positionX = cityTable.width / 2 + (pos.ordinal - 1) * 60f

        val indicator = ImageGetter.getTriangle().apply {
            color = foreignCityView.getCivInnerColor()
            setSize(12f, 8f)
            setOrigin(Align.center)
            if (!isShiftedDown) {
                rotation = 180f
                setPosition(positionX - width / 2, -height)
            } else
                setPosition(positionX - width / 2, -height) // height compensation because of asymmetrical icon
        }
        cityTable.addActor(indicator)
        listOfHiddenUnitMarkers.add(indicator)
    }

    private fun setButtonActions() {
        val unitTable = GUI.getUnitTable()

        // So you can click anywhere on the button to go to the city
        touchable = Touchable.childrenOnly

        fun enterCityOrInfoPopup() {
            // second tap on the button will go to the city screen
            // if this city belongs to you and you are not iterating though the air units
            val cityView = foreignCityView.tryGetCityView()
            val isIteratingUnits = tileGroup.tileView.getVisibleUnits().none { it == unitTable.selectedUnit }
            if (cityView != null && isIteratingUnits) {
                GUI.pushScreen{ CityScreen(cityView) }
            }
            else if (foreignCityView.isKnownTo(viewingPlayer))
                foreignCityInfoPopup()
        }

        onClick {
            // Touch: our own city opens when tapped while selected. This runs before the map selects it,
            // and the unit picker over the tile gives access to units there.
            if (GUI.isTouchPlatform && belongsToViewingCiv()) {
                val cityView = foreignCityView.tryGetCityView()
                if (unitTable.selectedCity == foreignCityView && cityView != null)
                    GUI.pushScreen{ CityScreen(cityView) }
                else moveButtonDown()
                return@onClick
            }
            // clicking swings the button a little down to allow selection of units there.
            // this also allows to target selected units to move to the city tile from elsewhere.
            if (isButtonMoved) {
                enterCityOrInfoPopup()
            } else {
                moveButtonDown()
                if ((unitTable.selectedUnit == null || !unitTable.selectedUnit!!.hasMovement()) && belongsToViewingCiv())
                    unitTable.citySelected(foreignCityView)
            }
        }
        onRightClick(action = ::enterCityOrInfoPopup)

        noteSelection()
    }

    /** To be called when another unit or city may have been selected */
    internal fun noteSelection() {
        val unitTable = GUI.getUnitTable()
        // when deselected, move city button to its original position
        if (unitTable.selectedCity != foreignCityView && unitTable.selectedUnit?.getTile() != foreignCityView.getCenterTile() && unitTable.selectedSpy == null)
            moveButtonUp()
    }

    /** As the world screen decided, see [com.unciv.ui.screens.worldscreen.arrangePlates] */
    var state = PlateState.Full
        set(value) {
            field = value
            showState()
        }

    /** The compact plate: emblem and name, resting where the name row of the full one does */
    private var chip: Table? = null

    private fun addChip() {
        val civ = foreignCityView.owningCiv()
        val table = Table()
        table.background = BaseScreen.skinStrings.getUiBackground("WorldScreen/CityButton/Chip",
            BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, civ.getOuterColor().cpy())
        table.pad(2f, 6f, 2f, 8f)
        table.add(ImageGetter.getNationPortrait(civ.getNation(), 18f)).padRight(5f)
        table.add(foreignCityView.name.toLabel(civ.getInnerColor().cpy(), 18, hideIcons = true).atMapSize())
        table.pack()
        table.setPosition((width - table.width) / 2, cityTable.y + (cityTable.height - table.height) / 2)
        table.touchable = Touchable.enabled
        addActor(table)
        chip = table
        fullMarks = rebaseMarks(cityTable)
        chipMarks = rebaseMarks(table)
    }

    /** A filled frame behind [plate] and an aircraft on its corner. The highlight of the tile below is out of sight
     *  under the city's buildings on the 3D map */
    private fun rebaseMarks(plate: Actor): List<Actor> {
        fun frame(outset: Float, alpha: Float) = Image(BaseScreen.skinStrings.getUiBackground("WorldScreen/CityButton/RebaseMark",
            BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, ThemeStyles.rebaseColor.cpy().apply { a = alpha })).apply {
            touchable = Touchable.disabled
            setBounds(plate.x - outset, plate.y - outset, plate.width + 2 * outset, plate.height + 2 * outset)
        }
        val inner = frame(MARK_OUTSET, 1f)
        val glow = frame(2 * MARK_OUTSET, 0.45f)
        val badge = ImageGetter.getImage("OtherIcons/Aircraft").apply { color = ImageGetter.CHARCOAL }
            .surroundWithCircle(MARK_BADGE, color = ThemeStyles.rebaseColor)
        badge.touchable = Touchable.disabled
        badge.setPosition(plate.x - MARK_OUTSET, plate.y + plate.height + MARK_OUTSET, Align.center)
        addActor(inner)
        inner.toBack()
        addActor(glow)
        glow.toBack()
        addActor(badge)
        return listOf(glow, inner, badge)
    }

    private var fullMarks = emptyList<Actor>()
    private var chipMarks = emptyList<Actor>()

    /** The selected aircraft can move here */
    var isRebaseTarget = false
        set(value) {
            field = value
            showState()
        }

    private fun showState() {
        for (child in children) child.isVisible = state == PlateState.Full
        chip?.isVisible = state == PlateState.Chip
        for (mark in fullMarks) mark.isVisible = isRebaseTarget && state == PlateState.Full
        for (mark in chipMarks) mark.isVisible = isRebaseTarget && state == PlateState.Chip
    }

    /** The compact plate within this button, in its units */
    val chipBounds: Rectangle get() = chip?.let { Rectangle(it.x, it.y, it.width, it.height) } ?: Rectangle(0f, 0f, width, height)

    /** While the name of one of its buildings is shown, which may lie over it */
    var isDimmed = false
    /** It lies over the unit the player has selected, which is what matters then */
    var isOverSelection = false

    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? =
        if (state == PlateState.Hidden) null else super.hit(x, y, touchable)

    fun moveButtonDown() {
        if (isButtonMoved)
            return
        if (staysInPlace) {
            isButtonMoved = true
            return
        }
        val moveButtonAction = Actions.sequence(
            Actions.moveTo(tileGroup.x, tileGroup.y - height, 0.4f, Interpolation.swingOut),
            Actions.run {
                isButtonMoved = true
                updateHiddenUnitMarkers(isViewable)
            }
        )
        parent.addAction(moveButtonAction) // Move the whole cityButtonLayerGroup down, so the CityButton remains clickable
    }

    fun moveButtonUp() {
        if (!isButtonMoved)
            return
        if (staysInPlace) {
            isButtonMoved = false
            return
        }
        val moveButtonAction = Actions.sequence(
            Actions.moveTo(tileGroup.x, tileGroup.y, 0.4f, Interpolation.sine),
            Actions.run {
                isButtonMoved = false
                updateHiddenUnitMarkers(isViewable)
            }
        )
        parent.addAction(moveButtonAction)
    }

    private fun foreignCityInfoPopup() {
        fun openDiplomacy() = GUI.pushScreen{ 
            DiplomacyScreen(foreignCityView.gameView.civView, foreignCityView.owningCiv())
        }

        val espionageVisible = foreignCityView.isEspionageEnabled()
                && foreignCityView.spyIsSetUpAtCity(viewingPlayer)
        val espionageCityView = if (espionageVisible) foreignCityView.tryGetCityView() else null

        // If there's nothing to display cuz no Religion - skip popup
        if (!foreignCityView.isReligionEnabled() && !espionageVisible) return openDiplomacy()

        val popup = Popup(GUI.getWorldScreen()).apply {
            name = "ForeignCityInfoPopup"
            add(CityTable(foreignCityView, true)).fillX().padBottom(5f).colspan(3).row()
            if (foreignCityView.isReligionEnabled())
                add(CityReligionInfoTable(foreignCityView, true)).colspan(3).row()
            addOKButton("Diplomacy") { openDiplomacy() }
            if (espionageCityView != null) addButton("View") { GUI.pushScreen{
                CityScreen(espionageCityView)
            } }
            add().expandX()
            addCloseButton {
                GUI.getWorldScreen().run { nextTurnButton.update() }
            }
        }
        popup.open()
    }

    override fun draw(batch: Batch?, parentAlpha: Float) {
        if (state != PlateState.Hidden) super.draw(batch, if (isDimmed || isOverSelection) parentAlpha * 0.3f else parentAlpha)
    }

    override fun act(delta: Float) {
        return // actions should only be for the CityButtonLayerGroup
    }
}
