package com.unciv.ui.screens.worldscreen.unit

import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.ui.Cell
import com.badlogic.gdx.Gdx
import com.unciv.ui.components.extensions.fitName
import com.unciv.GUI
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.map.HexCoord
import com.unciv.ui.components.extensions.addRoundCloseButton
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.center
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.isShiftKeyPressed
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.status.TurnCluster
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.unit.presenter.CityPresenter
import com.unciv.ui.screens.worldscreen.unit.presenter.SpyPresenter
import com.unciv.ui.screens.worldscreen.unit.presenter.SummaryPresenter
import com.unciv.ui.screens.worldscreen.unit.presenter.UnitPresenter
import com.unciv.view.ForeignCityView
import com.unciv.view.ForeignMapUnitView
import com.unciv.view.MapUnitView
import com.unciv.view.SpyView
import com.unciv.view.TileView

class UnitTable(val worldScreen: WorldScreen) : Table() {
    /** Arrows, then icon and name between them */
    private val headerCells = ArrayList<Cell<*>>()
    /** The name, the promotions and two rows of stats */
    private val touchHeight = 160f
    private val arrowWidth = 72f // 44pt on a landscape phone
    private val headerHeight = 68f
    private val prevIdleUnitButton =
        IdleUnitButton(this, worldScreen.mapHolder, true, KeyboardBinding.PrevIdleButton)
    private val nextIdleUnitButton =
        IdleUnitButton(this, worldScreen.mapHolder, false, KeyboardBinding.NextIdleButton)
    internal val unitIconHolder = Table()
    internal val unitNameLabel = "".toLabel(fontSize = 24).apply { setAlignment(Align.center) }
    /** The portrait leads to the Civilopedia and the name to renaming: both take a finger that misses the low row */
    internal val unitIconNameGroup: Table = object : Table() {
        override fun hit(x: Float, y: Float, touchable: Boolean): Actor? {
            super.hit(x, y, touchable)?.let { return it }
            val extra = maxOf(0f, 72f - height) / 2
            if (!GUI.isTouchPlatform || !isVisible || y < -extra || y >= height + extra || x < -20f || x >= width) return null
            return if (x < unitNameLabel.x) unitIconHolder else unitNameLabel
        }
    }
    internal val promotionsTable = Table().apply { defaults().padRight(5f) }
    internal val descriptionTable = Table(BaseScreen.skin)
    internal val closeButton: Actor
    internal val separator: Actor

    /**
     * The unit table shows infos of selected units, cities, spies, and a summary if none of these
     * are selected. Each one of them have their own presenters to show their data.
     */
    private var presenter: Presenter

    /** Touch devices: one row that hugs what it says, instead of the framed panel built below */
    private val card: SelectionCard?
    internal val isCompact get() = card != null

    private val unitPresenter = UnitPresenter(this, worldScreen)
    private val cityPresenter = CityPresenter(this, unitPresenter)
    private val spyPresenter = SpyPresenter(this)
    private val summaryPresenter = SummaryPresenter(this)


    // This is so that not on every update(), we will update the unit table.
    // Most of the time it's the same unit with the same stats so why waste precious time?
    var shouldUpdate = false

    private var bg = Image(
        // Drawn over the background of the table itself. A skin whose image is complete can replace this second layer.
        if (BaseScreen.skinStrings.hasOwnImage("WorldScreen/UnitTable/Inner")) BaseScreen.skinStrings.getUiBackground("WorldScreen/UnitTable/Inner")
        else BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/UnitTable",
            BaseScreen.skinStrings.roundedEdgeRectangleMidShape,
            BaseScreen.skinStrings.skinConfig.baseColor.darken(0.5f)
        )
    )

    val selectedUnit: MapUnitView?
        get() = (presenter as? UnitPresenter)?.selectedUnit
    val selectedCity: ForeignCityView?
        get() = (presenter as? CityPresenter)?.selectedCity

    val selectedSpy: SpyView?
        get() = (presenter as? SpyPresenter)?.selectedSpy

    val selectedUnits: List<MapUnitView> by unitPresenter::selectedUnits

    var selectedUnitIsSwapping by unitPresenter::selectedUnitIsSwapping

    var selectedUnitIsConnectingRoad by unitPresenter::selectedUnitIsConnectingRoad

    var nameLabelText: String
        get() = unitNameLabel.text.toString()
        set(value) {
            if (nameLabelText != value) {
                unitNameLabel.setText(value)
                // We need to reload the health bar of the unit in the icon - happens e.g. when picking the Heal Instantly promotion
                shouldUpdate = true
            }
        }

    init {
        presenter = summaryPresenter

        card = if (GUI.isTouchPlatform && worldScreen.game.settings.compactSelectionPanel) SelectionCard(this) else null

        pad(5f)
        touchable = Touchable.enabled
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/UnitTable", BaseScreen.skinStrings.roundedEdgeRectangleMidShape
        )
        addActor(bg)

        promotionsTable.touchable = Touchable.enabled

        closeButton = addRoundCloseButton(this) {
            worldScreen.mapHolder.clearMovementOffer()
            selectUnit()
            worldScreen.selectionChanged()
        }
        closeButton.keyShortcuts.clear() // This is the only place we don't want the BACK keyshortcut getCloseButton assigns

        add(Table().apply {
            val moveBetweenUnitsTable = Table().apply {
                headerCells.add(add(prevIdleUnitButton))
                unitIconNameGroup.add(unitIconHolder)
                unitIconNameGroup.add(unitNameLabel).padTopDescent()
                unitIconHolder.touchable = Touchable.enabled
                unitNameLabel.touchable = Touchable.enabled
                headerCells.add(add(unitIconNameGroup))
                headerCells.add(add(nextIdleUnitButton))
            }
            add(moveBetweenUnitsTable).fill().row()

            separator = addSeparator().padBottom(5f).actor!!
            add(promotionsTable).row()
            add(descriptionTable)
            touchable = Touchable.enabled
            onClick { centerOnSelection() }
        }).expand().also {
            // Hung from the top on touch devices, so the header and its arrows never move with what is under them
            if (GUI.isTouchPlatform) it.top()
        }

        // The panel's own parts stay built but unused: the presenters write into them
        if (card != null) {
            clearChildren()
            pad(0f)
            background = null
            touchable = Touchable.childrenOnly
            add(card)
            closeButton.isVisible = false
        }
    }

    internal fun centerOnSelection() {
        presenter.position?.let {
            worldScreen.mapHolder.setCenterPosition(it.toHexCoord(), immediately = false, selectUnit = false)
        }
    }

    /** The height the rows above are placed by. The card has one height whatever is selected, except that large text makes it taller. */
    internal val reservedHeight get() = if (card != null) maxOf(SelectionCard.rowHeight, height) else maxOf(height, prefHeight)


    /** Sending no unit clears the selected units entirely */
    fun selectUnit(unitView: MapUnitView? = null, append: Boolean = false) {
        presenter = if (unitView != null) unitPresenter else summaryPresenter
        unitPresenter.selectUnit(unitView, append)
        resetUnitTable()
    }

    fun selectSpy(spyView: SpyView?) {
        presenter = spyPresenter
        spyPresenter.selectSpy(spyView)
        resetUnitTable()
    }

    fun citySelected(city: ForeignCityView): Boolean {
        presenter = cityPresenter
        return cityPresenter.selectCity(city).also {
            resetUnitTable()
            worldScreen.selectionChanged()
        }
    }


    /** Fills the panel anew though the selection is the same: what it is to tell has changed */
    fun refresh() {
        shouldUpdate = true
        update()
    }

    fun update() {
        closeButton.isVisible = true

        if (!presenter.shouldBeShown()) {
            // Whoever could have moved there is gone
            if (presenter == unitPresenter) worldScreen.mapHolder.clearMovementOffer()
            presenter = summaryPresenter
        }
        presenter.update()

        if (card != null) {
            isVisible = true
            closeButton.isVisible = false
            card.update()
            pack()
            shouldUpdate = false
            return
        }

        // The summary counts idle and skipping units. With none of either it would be an empty card.
        isVisible = presenter != summaryPresenter || worldScreen.selectedGameView.civView.hasIdleUnits()

        // more efficient to do this check once for both
        if (worldScreen.selectedGameView.civView.hasIdleUnits()) {
            prevIdleUnitButton.enable()
            nextIdleUnitButton.enable()
        } else {
            prevIdleUnitButton.disable()
            nextIdleUnitButton.disable()
        }
        
        if (!shouldUpdate) return

        resetUnitTable()

        presenter.updateWhenNeeded()
        
        layoutHeader()
        pack()
        closeButton.setPosition(
            width - closeButton.width * 3 / 4,
            height - closeButton.height * 3 / 4
        )
        closeButton.toFront()
        bg.setSize(width - 3f, height - 3f)
        bg.center(this)
        shouldUpdate = false
    }

    private fun nameWidth(): Float {
        val stage = worldScreen.stage
        val room = if (stage.height > stage.width)
            // The turn button is on the same row, and the close button sticks out on the right.
            // From its width, which is fixed: it may not have been placed yet.
            worldScreen.safeAreaBoundsInWorld().width - TurnCluster.width - 36f
        else stage.width * 0.3f
        return (room - 2 * arrowWidth).coerceIn(120f, if (stage.height > stage.width) 240f else 180f)
    }

    /** As wide as the header above it, so the stats never widen the panel */
    internal fun statsWidth() = nameWidth() + 2 * arrowWidth

    /**
     *  On touch devices the arrows stay where they are whatever is selected: a second tap must not hit something else.
     *  The name gets a fixed width between them and is cut off where it is longer.
     */
    private fun layoutHeader() {
        if (!GUI.isTouchPlatform) return
        val nameWidth = nameWidth()
        headerCells[0].width(arrowWidth)
        headerCells[1].width(nameWidth)
        headerCells[2].width(arrowWidth)
        for (cell in headerCells) cell.height(headerHeight)
        val space = nameWidth - 34f
        unitNameLabel.fitName(space)
        unitIconNameGroup.getCell(unitNameLabel).width(space).minWidth(0f)
        unitIconNameGroup.invalidateHierarchy()
    }

    private fun resetUnitTable() {
        unitIconHolder.clear()
        promotionsTable.clear()
        descriptionTable.clearListeners()
        // ImageWithCustomSize remembers width and returns if when Table asks for prefWidth
        separator.width = 0f
        shouldUpdate = true
    }

    /**
     * React to a tap on a tile. Tapping the tile of the current selection again cycles through everything
     * on it: city, military unit, civilian unit, air units.
     *
     * @param fromCityButton The tap was on the city banner: that always means "select the city"
     */
    fun tileSelected(selectedTileView: TileView, forceSelectUnitView: MapUnitView? = null, fromCityButton: Boolean = false) {
        if (!selectedTileView.isExplored()) return // We don't know anything that exists here!

        val previouslySelectedUnit = selectedUnit
        val previousNumberOfSelectedUnits = selectedUnits.size
        val curUnit = selectedUnit

        // Do not select a different unit or city center if we click on it to swap our current unit to it
        if (selectedUnitIsSwapping && curUnit != null && curUnit.canSwapTo(selectedTileView)) return
        // Do no select a different unit while in Air Sweep mode
        if (curUnit != null && curUnit.isPreparingAirSweep()) return

        val civView = worldScreen.selectedGameView.civView

        // Cache the city once - the underlying tile is live, shared state that can be mutated by
        // the next-turn thread (e.g. city razed) between the isCityCenter() check and its use
        val selectedTileCity = selectedTileView.owningCity()?.takeIf {
            selectedTileView.isCityCenter()
                && (it.isOwnedByViewer() || civView.isSpectator())
                && !selectedUnitIsConnectingRoad
        }

        // Everything selectable on this tile, in selection order. Civ 5 has GPs and Settlers before military units,
        // but a Discord poll clearly showed people prefer the military unit to come first.
        val units = listOfNotNull(selectedTileView.militaryUnit, selectedTileView.civilianUnit)
            .plus(selectedTileView.getVisibleUnits())
            .distinct()
            .filter { it.isOwnedByViewer() || civView.isSpectator() }
        val stack: List<Any> = listOfNotNull(selectedTileCity) + units

        when {
            forceSelectUnitView != null -> selectUnit(forceSelectUnitView)
            fromCityButton && selectedTileCity != null -> citySelected(selectedTileCity)
            // Shift-click adds further units to the selection
            Gdx.input.isShiftKeyPressed() && curUnit != null && selectedTileCity == null ->
                units.firstOrNull { it !in selectedUnits }
                    ?.let { selectUnit(it.tryGetMapUnitView()!!, true) }
            stack.isNotEmpty() -> {
                val current: Any? = selectedCity?.takeIf { it.getCenterTile() == selectedTileView }
                    ?: curUnit?.takeIf { it.getTile() == selectedTileView }
                when (val next = StackSelection.next(stack, current)) {
                    is ForeignCityView -> citySelected(next)
                    is ForeignMapUnitView -> selectUnit(next.tryGetMapUnitView()!!)
                    else -> { // toggle selection if a lone unit is clicked again by player
                        selectUnit()
                        shouldUpdate = true
                    }
                }
            }
        }

        if (selectedUnit != previouslySelectedUnit || selectedUnits.size != previousNumberOfSelectedUnits)
            shouldUpdate = true
    }

    interface Presenter {
        /** map position of the selected entity */
        val position: HexCoord?
        /** called every time [WorldScreen] is updated */
        fun update() {}
        /** only called when [UnitTable.shouldUpdate] is true */
        fun updateWhenNeeded() {}
        fun shouldBeShown(): Boolean { return true}
    }

    /** On touch devices the action bar and the arrows sit on this panel: one height for everything it shows,
     *  so that they stay where the finger expects them */
    override fun getPrefHeight(): Float =
        if (GUI.isTouchPlatform && card == null) maxOf(super.getPrefHeight(), touchHeight) else super.getPrefHeight()

    override fun act(delta: Float) = super.act(delta)
    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? {
        val hit = super.hit(x, y, touchable) ?: return null
        // The close button on the corner takes taps around it: not those on a city's name lying there
        val isOnPanel = x >= 0f && x < width && y >= 0f && y < height
        val isOnButton = x >= closeButton.x && x < closeButton.x + closeButton.width
            && y >= closeButton.y && y < closeButton.y + closeButton.height
        if (!isOnPanel && !isOnButton && worldScreen.isOnCityName(localToStageCoordinates(Vector2(x, y)))) return null
        return hit
    }
}
