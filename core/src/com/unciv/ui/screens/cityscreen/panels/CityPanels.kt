package com.unciv.ui.screens.cityscreen.panels

import com.unciv.logic.map.tile.Tile
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.SafeAreaViewport
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildingTag
import com.unciv.ui.screens.worldscreen.worldmap.map3d.StillView
import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.theme.ThemeStyles

/**
 *  The widgets of the city screen and where they are, see docs/ios-port/City-screen.md.
 *
 *  - Landscape: production on the left, the city on the right, its name above the map between them.
 *  - Portrait: name and yields on top, below the map one sheet that shows either production or the city.
 *
 *  Sizes only depend on the screen, never on the content. The [card] is the exception, it lies on top of the map.
 */
internal class CityPanels(private val cityScreen: CityScreen) : CityLayout {
    companion object {
        /** Portrait: which side of the sheet was open. Remembered for the duration of one app run. */
        var isShowingCity = false
        /** Panels the player has put away, also for the duration of one app run */
        var isProductionCollapsed = false
        var isInfoCollapsed = false
        var isSheetCollapsed = false
        /** In 3D mode: the player asked for the flat map with its tiles instead of the picture. Until they leave the cities. */
        var isShowingTiles = false

        /** For a city screen opened to choose what to build */
        fun showProduction() {
            isShowingCity = false
            isSheetCollapsed = false
            isProductionCollapsed = false
        }
    }

    private val style = PanelStyle(cityScreen.isPortrait())
    private val header = CityHeader(cityScreen, style)
    private val headerPlate = Table().blocksMap().apply { background = style.panel() }
    private val corner = CityCornerButtons(cityScreen, style)
    private val yields = YieldsBar(cityScreen, style)
    private val chips = StatusChips(cityScreen, style)
    private val sheetTabs = Table()
    /** Landscape: put the panel beside them away, or bring it back */
    private val productionHandle = Table()
    private val infoHandle = Table()
    /** Holds the [corner] buttons while the city panel is away */
    private val cornerPlate = Table().blocksMap().apply { background = style.panel() }
    private val card = CityCard(cityScreen, style)
    private val productionPanel = ProductionPanel(cityScreen, style)
    override val production get() = productionPanel.actions
    private val info = CityInfoPanel(cityScreen, style, yields.takeUnless { style.isPortrait })

    /** The city as it looks in the 3D world, in place of the map while no tiles are to be chosen */
    private val picture = StillView.createOrNull(cityScreen.cityView.getCity().civ.gameInfo, cityScreen.cityView.getCity().getCenterTile())
    /** The land its citizens can work, seen from above. Both pictures share one place in memory, so only one can be shown. */
    private val landPicture = picture?.let { StillView.createOrNull(cityScreen.cityView.getCity().civ.gameInfo, cityScreen.cityView.getCity().getCenterTile(), looksDown = true) }
    private val land = landPicture?.let { CityLand(cityScreen, it, ::removeOldPicture) }
    private val pictureSwitch = Table()
    private var needsTiles = false

    /** Spies don't get to see what is being built */
    private val hasProduction = !cityScreen.isSpying

    /** The part of the stage that no panel covers */
    override val mapArea = Rectangle()
    private var headerWidth = 0f

    override fun createMarkers() = CityTileMarkers(cityScreen.cityView, cityScreen.nextTileToOwn, showPrices = !cityScreen.isSpying, ::isManagingCitizens)

    override fun onExit() { isShowingTiles = false }

    override fun addToStage() {
        val stage = cityScreen.stage
        layout()
        if (picture != null) {
            val bounds = (stage.viewport as SafeAreaViewport).drawingBounds
            picture.setBounds(bounds.x, bounds.y, bounds.width, bounds.height)
            picture.onFailure = { updatePicture() }
            picture.addListener(object : ClickListener() {
                override fun clicked(event: InputEvent?, x: Float, y: Float) = onPictureTapped(x, y)
            })
            picture.isVisible = false
            stage.addActor(picture)
            if (landPicture != null && land != null) {
                landPicture.setBounds(picture.x, picture.y, picture.width, picture.height)
                land.setBounds(picture.x, picture.y, picture.width, picture.height)
                landPicture.onFailure = { updatePicture() }
                landPicture.isVisible = false
                stage.addActor(landPicture)
                stage.addActor(land)
            }
            stage.addActor(tagHolder)
            stage.addActor(pictureSwitch)
        }
        stage.addActor(headerPlate)
        if (hasProduction) stage.addActor(productionPanel)
        stage.addActor(info)
        if (style.isPortrait && hasProduction) stage.addActor(sheetTabs)
        if (!style.isPortrait) {
            if (hasProduction) stage.addActor(productionHandle)
            stage.addActor(infoHandle)
            stage.addActor(cornerPlate)
        }
        stage.addActor(chips)
        stage.addActor(card)
    }

    private fun layout() {
        val safe = (cityScreen as BaseScreen).safeAreaBoundsInWorld()
        if (style.isPortrait) layoutPortrait(safe) else layoutLandscape(safe)
    }

    private fun layoutLandscape(safe: Rectangle) {
        val gap = style.gap
        val top = safe.y + safe.height - gap
        val height = safe.height - 2 * gap
        val productionWidth = if (!hasProduction) 0f
            else (safe.width * 0.34f).coerceIn(if (style.isPhone) 300f else 270f, if (style.isPhone) 400f else 380f)
        val infoWidth = (safe.width * 0.29f).coerceIn(if (style.isPhone) 290f else 250f, 345f)

        val showProduction = hasProduction && !isProductionCollapsed
        productionPanel.isVisible = showProduction
        info.isVisible = !isInfoCollapsed
        cornerPlate.isVisible = isInfoCollapsed
        if (hasProduction) {
            productionPanel.layoutFor(productionWidth, height)
            productionPanel.setPosition(safe.x + gap, top, Align.topLeft)
        }
        info.layoutFor(infoWidth, height, corner.takeUnless { isInfoCollapsed })
        info.setPosition(safe.x + safe.width - gap, top, Align.topRight)

        val left = safe.x + gap + if (showProduction) productionWidth + gap else 0f
        var right = if (isInfoCollapsed) safe.x + safe.width - gap else info.x - gap
        val mapRight = right
        cornerPlate.clearChildren()
        if (isInfoCollapsed) {
            cornerPlate.add(corner)
            cornerPlate.setSize(cornerPlate.prefWidth, style.touch + 8f)
            cornerPlate.setPosition(right, top, Align.topRight)
            right = cornerPlate.x - gap
        }
        val plateWidth = (right - left).coerceAtMost(520f)
        headerWidth = plateWidth - headerPlate.padLeft - headerPlate.padRight
        headerPlate.clearChildren()
        headerPlate.add(header)
        headerPlate.setSize(plateWidth, style.touch + 8f)
        headerPlate.setPosition((left + right) / 2, top, Align.top)
        mapArea.set(left, safe.y + gap, mapRight - left, headerPlate.y - safe.y - 2 * gap)

        fun setUpHandle(handle: Table, isCollapsed: Boolean, isLeft: Boolean, toggle: () -> Unit) {
            handle.clear()
            handle.touchable = Touchable.enabled
            // Narrower than the area that can be tapped, to hide less of the map
            val visible = Table().apply { background = style.chip() }
            // A panel's edge and where it goes, so that it doesn't look like the arrows to the next city
            val edge = ImageGetter.getDot(ThemeStyles.headingColor)
            val arrow = style.arrow(if (isLeft == isCollapsed) Align.right else Align.left, style.touch * 0.26f)
            if (isLeft) visible.add(edge).size(4f, style.touch * 0.42f).padRight(5f)
            visible.add(arrow)
            if (!isLeft) visible.add(edge).size(4f, style.touch * 0.42f).padLeft(5f)
            handle.add(visible).size(style.touch * 0.7f, style.touch).expandX().align(if (isLeft) Align.left else Align.right)
            handle.setSize(style.touch, style.touch)
            handle.setPosition(if (isLeft) mapArea.x else mapArea.x + mapArea.width, mapArea.y, if (isLeft) Align.bottomLeft else Align.bottomRight)
            handle.onClick {
                toggle()
                layout()
                update()
                cityScreen.updateTileGroups()
                cityScreen.centerMapIn(mapArea)
            }
        }
        setUpHandle(productionHandle, isProductionCollapsed, true) { isProductionCollapsed = !isProductionCollapsed }
        setUpHandle(infoHandle, isInfoCollapsed, false) { isInfoCollapsed = !isInfoCollapsed }
    }

    private fun layoutPortrait(safe: Rectangle) {
        val gap = style.gap
        val padding = headerPlate.padLeft + headerPlate.padRight
        val line = Table()
        headerWidth = safe.width - padding - 2 * style.touch
        line.add(header).width(headerWidth)
        line.add(corner)
        headerPlate.clearChildren()
        headerPlate.add(line).row()
        headerPlate.add(yields)
        headerPlate.setSize(safe.width, 2 * style.touch + 10f)
        headerPlate.setPosition(safe.x, safe.y + safe.height, Align.topLeft)

        val tabsHeight = if (hasProduction) style.touch else 0f
        val sheetHeight = (safe.height * (if (style.isPhone) 0.52f else 0.46f) - tabsHeight).coerceIn(300f, 760f)
        productionPanel.layoutFor(safe.width, sheetHeight)
        productionPanel.setPosition(safe.x, safe.y)
        info.layoutFor(safe.width, sheetHeight, null)
        info.setPosition(safe.x, safe.y)
        sheetTabs.setSize(safe.width, tabsHeight)
        val visibleHeight = if (isSheetCollapsed && hasProduction) 0f else sheetHeight
        sheetTabs.setPosition(safe.x, safe.y + visibleHeight)

        val bottom = safe.y + visibleHeight + tabsHeight + gap
        mapArea.set(safe.x + gap, bottom, safe.width - 2 * gap, headerPlate.y - bottom - gap)
    }

    private fun updateSheetTabs() {
        if (!style.isPortrait) return
        if (!hasProduction) isShowingCity = true
        val isCollapsed = isSheetCollapsed && hasProduction
        productionPanel.isVisible = !isShowingCity && !isCollapsed
        info.isVisible = isShowingCity && !isCollapsed
        sheetTabs.clear()
        for (city in listOf(false, true)) {
            val isOpen = city == isShowingCity && !isCollapsed
            val face = Table()
            face.add(style.text(if (city) "City" else "Production", 24, hideIcons = true))
            // The open one puts the sheet away
            if (isOpen || isCollapsed) face.add(style.arrow(if (isOpen) Align.bottom else Align.top, 18f)).padLeft(12f)
            val button = style.tab(face, isOpen)
            button.onClick {
                // A card about something on the other side would look like it belongs to this one
                if (city != isShowingCity) {
                    closeCard()
                    tagHolder.show(null)
                }
                val wasCollapsed = isSheetCollapsed
                isSheetCollapsed = isOpen
                isShowingCity = city
                if (wasCollapsed != isSheetCollapsed) {
                    layout()
                    update()
                    cityScreen.centerMapIn(mapArea)
                } else updateSheetTabs()
                onInfoTabChanged()
            }
            sheetTabs.add(button).grow().uniform()
        }
        sheetTabs.validate()
    }

    /** Whether a building of the city is one of those on the [picture]. Not known until that is there. */
    override fun isOnPicture(building: String) = picture?.shows(building) == true
    override val hasPicture get() = picture != null && !picture.hasFailed

    /** The name of a building, over it on the [picture] */
    private val tagHolder = TagHolder()
    private inner class TagHolder : Group() {
        var building: String? = null
        private val roof = Vector2()
        private val seen = Rectangle()
        private val taken = List(4) { Rectangle() }

        /** The picture may only be there after some frames */
        override fun act(delta: Float) {
            super.act(delta)
            val name = building
            val isWanted = name != null && picture?.isVisible == true && !needsTiles
            if (!isWanted || !picture!!.findBuilding(name!!, seen, roof)) return clearChildren()
            if (!hasChildren()) {
                val tag = BuildingTag(picture.namesBeside(name), style.small)
                tag.touchable = Touchable.enabled
                tag.onClick { cityScreen.cityView.getCity().getRuleset().buildings[name]?.let { showConstruction(it) } }
                addActor(tag)
            }
            val tag = children.first() as BuildingTag
            seen.setPosition(seen.x + picture.x, seen.y + picture.y)
            for ((i, actor) in arrayOf(chips, pictureSwitch, productionHandle, infoHandle).withIndex()) if (actor.isVisible && actor.stage != null) taken[i].set(actor.x, actor.y, actor.width, actor.height) else taken[i].set(0f, 0f, 0f, 0f)
            tag.findRoom(seen, picture.x + roof.x, picture.y + roof.y, taken, picture.buildingsAround(name).onEach { it.setPosition(it.x + picture.x, it.y + picture.y) }, mapArea, 1f, roof)
            tag.setPosition(roof.x, roof.y)
        }

        fun show(name: String?) {
            building = name
            clearChildren()
            Gdx.graphics.requestRendering()
        }
    }

    /** A wonder, a palace or a public building tells its name. Anywhere else it is about the land. */
    private fun onPictureTapped(x: Float, y: Float) {
        val name = picture?.buildingsAt(x, y)?.firstOrNull()
        if (name != null) return tagHolder.show(name)
        tagHolder.show(null)
        switchToTiles(true)
    }

    private fun switchToTiles(isOn: Boolean) {
        isShowingTiles = isOn
        if (!isOn) {
            closeCard()
            // Citizens can only be managed on the map
            info.leaveCitizens()
        }
        updatePicture()
        cityScreen.updateTileGroups()
    }

    /** Called whenever something changes that may need the tiles */
    private fun updatePicture() {
        if (picture == null) return
        if (cityScreen.selectedTile != null) isShowingTiles = true // And stay with them for the next one
        needsTiles = isShowingTiles || isManagingCitizens() || cityScreen.pickTileData != null
        if (!needsTiles) picture.centerIn(mapArea)
        showPicture()
        // They would lie on tiles, and what they say is in the city panel as well
        if (needsTiles && landPicture?.hasFailed == false && cityScreen.pickTileData == null) chips.isVisible = false
        cityScreen.showMap(!picture.isVisible && landPicture?.isVisible != true)

        pictureSwitch.clear()
        pictureSwitch.isVisible = !picture.hasFailed && (!card.isVisible || card.isCompact) && cityScreen.pickTileData == null
        val visible = Table().apply { background = style.chip() }
        visible.add(ImageGetter.getImage(if (needsTiles) "OtherIcons/Cities" else "OtherIcons/Hexagon").apply { color = ThemeStyles.headingColor })
            .size(style.inline).pad(8f, 12f, 8f, 8f)
        visible.add(style.text(if (needsTiles) "City view" else "Tiles", style.small, hideIcons = true)).padRight(14f)
        pictureSwitch.add(visible)
        pictureSwitch.touchable = Touchable.enabled
        pictureSwitch.setSize(visible.prefWidth.coerceAtLeast(style.touch), style.touch)
        pictureSwitch.setPosition(mapArea.x + mapArea.width / 2, mapArea.y, Align.bottom)
        if (needsTiles) {
            aimAtLand()
            land?.place()
        }
        pictureSwitch.onClick { switchToTiles(!needsTiles) }
    }

    private var aimedFor: Triple<Rectangle, Float, List<Tile>>? = null
    private var switchX = 0f
    /** The switch has found no place beside the tiles */
    private var hasStrip = false
    private var isShifted = false

    /** Makes the tiles as large as fits. The switch goes to one side if no tile is there, otherwise it gets a strip below them. */
    private fun aimAtLand() {
        if (landPicture == null || land == null) return
        val tiles = land.getRelevantTiles()
        var margin = 22f // Markers reach above the hindmost tiles
        // How far the card for a tile reaches into the map
        val cardOverlap = if (style.isPortrait) 0f
            else (mapArea.y + mapArea.height - (headerPlate.y + headerPlate.height - card.compactHeight)).coerceAtLeast(0f)
        val isCardOpen = cardOverlap > 0f && card.isVisible && card.isCompact
        if (cityScreen.pickTileData != null) margin += chips.height // The hint what to pick a tile for
        fun placeSwitch(x: Float) {
            switchX = x
            pictureSwitch.setPosition(x, mapArea.y)
        }
        val isSame = aimedFor == Triple(mapArea, margin, tiles)
        if (isSame && (!hasStrip || isShifted == isCardOpen)) {
            pictureSwitch.isVisible = pictureSwitch.isVisible && !isShifted
            return placeSwitch(switchX)
        }
        isShifted = false
        if (isSame) return aimAboveStrip(tiles, margin, if (isCardOpen) cardOverlap else 0f)
        hasStrip = false
        val indices = tiles.map { it.zeroBasedIndex }
        aimedFor = Triple(Rectangle(mapArea), margin, tiles)
        landPicture.centerIn(Rectangle(mapArea.x, mapArea.y, mapArea.width, mapArea.height - margin - cardOverlap), indices)
        fun isFree(actor: Table) = land.isFree(Rectangle(actor.x, actor.y, actor.width, actor.height), tiles)
        val handles = if (style.isPortrait) emptyList() else listOf(productionHandle, infoHandle).filter { it.stage != null }
        if (handles.all { isFree(it) }) {
            val inset = if (style.isPortrait) 0f else style.touch
            for (x in listOf(mapArea.x + mapArea.width - inset - pictureSwitch.width, mapArea.x + inset)) {
                placeSwitch(x)
                if (isFree(pictureSwitch)) return
            }
        }
        hasStrip = true
        placeSwitch(mapArea.x + (mapArea.width - pictureSwitch.width) / 2)
        aimAboveStrip(tiles, margin, if (isCardOpen) cardOverlap else 0f)
    }

    /** While a tile's card is open, the land moves down over the strip and the switch goes away. That keeps it as large as before. */
    private fun aimAboveStrip(tiles: List<Tile>, margin: Float, shift: Float) {
        val indices = tiles.map { it.zeroBasedIndex }
        isShifted = shift > 0f
        pictureSwitch.isVisible = pictureSwitch.isVisible && !isShifted
        if (!isShifted) pictureSwitch.setPosition(switchX, mapArea.y)
        landPicture!!.centerIn(Rectangle(mapArea.x, mapArea.y + style.touch - shift, mapArea.width, mapArea.height - style.touch - margin), indices)
    }

    /** While the wanted picture is being made, the other one is still in the memory they share, and stays */
    private fun showPicture() {
        val wanted = if (needsTiles) landPicture else picture
        val other = if (needsTiles) picture else landPicture
        if (wanted != null && !wanted.hasFailed && !wanted.isVisible) {
            wanted.invalidate()
            wanted.isVisible = true
        }
        if (wanted == null || wanted.hasFailed) {
            wanted?.isVisible = false
            other?.isVisible = false
        }
        removeOldPicture()
    }

    /** Has to be called in every frame, as nothing tells when a picture is ready */
    private fun removeOldPicture() {
        val wanted = if (needsTiles) landPicture else picture
        val other = if (needsTiles) picture else landPicture
        if (wanted?.isReady == true) other?.isVisible = false
        if (wanted?.isReady == false && wanted.isVisible) Gdx.graphics.requestRendering() // To look again
        // When only the aim has changed, the new picture is there in the same frame
        land?.isVisible = needsTiles && landPicture?.hasFailed == false && (landPicture.isReady || land.isVisible)
    }

    /** Call when the state of tiles has changed */
    override fun updateLand(tileGroups: List<CityTileGroup>) { land?.update(tileGroups) }

    /** The place in memory of the pictures is only borrowed */
    override fun onResume() {
        picture?.invalidate()
        landPicture?.invalidate()
    }

    override fun update() {
        header.update(headerWidth)
        if (style.isPortrait) yields.update(headerPlate.width - headerPlate.padLeft - headerPlate.padRight, 7)
        if (hasProduction) productionPanel.update()
        info.update()
        updateSheetTabs()
        updateCard()
        headerPlate.validate()
    }

    /** For changes of what is selected, when the city itself is as before */
    override fun updateSelection() {
        if (hasProduction) productionPanel.updateMarks()
        info.update()
        updateCard()
    }

    /** @see CityCard.onPurchase */
    override fun onPurchase() = card.onPurchase()

    private fun updateCard() {
        chips.update(mapArea.width)
        chips.setPosition(mapArea.x + mapArea.width / 2, mapArea.y + mapArea.height, Align.top)
        // Leave the chips and some of the map visible, unless that would leave the card with two lines of text
        val chipsHeight = if (chips.isVisible && mapArea.height > style.touch * 7) chips.height else 0f
        when {
            !card.isCompact -> {
                card.update(mapArea.width.coerceAtMost(560f), mapArea.height - chipsHeight)
                card.setPosition(mapArea.x + mapArea.width / 2, mapArea.y, Align.bottom)
            }
            // Out of the way of the tiles, so that one can be tapped after the other: at the foot of the screen,
            // below the tabs of the sheet, or over the city's name
            style.isPortrait -> {
                card.update(mapArea.width, card.compactHeight)
                val isSheetAway = isSheetCollapsed && hasProduction
                val foot = if (isSheetAway) sheetTabs.y + sheetTabs.height else productionPanel.y
                card.setPosition(mapArea.x, foot + style.gap / 2, Align.bottomLeft)
            }
            else -> {
                card.update(headerPlate.width, card.compactHeight)
                card.setPosition(headerPlate.x, headerPlate.y + headerPlate.height, Align.topLeft)
            }
        }
        updatePicture()
    }

    override fun showConstruction(construction: IConstruction) {
        val constructions = cityScreen.cityView.constructions
        // There is only ever one of these in the queue, so it is that one
        production.selectedQueueEntry =
            if (construction is BaseUnit) -1
            else constructions.constructionQueue.indexOf(construction.name)
        cityScreen.selectConstruction(construction)
        val isToBeSeen = hasPicture && construction is Building && constructions.isBuilt(construction.name) && picture!!.canShow(construction.name)
        if (isToBeSeen && isShowingTiles && !isManagingCitizens() && cityScreen.pickTileData == null) {
            isShowingTiles = false
            cityScreen.updateTileGroups()
        }
        updateSelection()
        // Where it is on the picture, if it has been built
        if (isToBeSeen && !needsTiles) picture!!.show(construction.name)
        tagHolder.show(construction.name)
    }

    /** @return `false` if there was none */
    override fun closeCard(): Boolean {
        if (cityScreen.selectedConstruction == null && cityScreen.selectedTile == null) return false
        production.selectedQueueEntry = -1
        cityScreen.clearSelection()
        updateSelection()
        return true
    }

    /** While citizens are being managed, the whole tile is the button */
    override fun isManagingCitizens() = info.tab == CityInfoTab.Citizens && info.isVisible && cityScreen.canCityBeChanged()

    override fun onInfoTabChanged() {
        // The card would cover the tiles that are now to be tapped
        if (isManagingCitizens()) closeCard()
        updatePicture()
        cityScreen.updateTileGroups() // They show more while citizens are managed
    }
}
