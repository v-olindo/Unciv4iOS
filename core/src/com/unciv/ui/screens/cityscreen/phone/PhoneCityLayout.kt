package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.city.CityFlags
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.translations.tr
import com.unciv.ui.components.feel.Appear
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.components.tilegroups.CityTileState
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.SafeAreaViewport
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.DetailedStatsPopup
import com.unciv.ui.screens.cityscreen.panels.CityCard
import com.unciv.ui.screens.cityscreen.panels.CityInfoPanel
import com.unciv.ui.screens.cityscreen.panels.CityInfoTab
import com.unciv.ui.screens.cityscreen.panels.CityLayout
import com.unciv.ui.screens.cityscreen.panels.ProductionActions
import com.unciv.ui.screens.cityscreen.panels.ProductionTab
import com.unciv.ui.screens.cityscreen.panels.StatusChips
import com.unciv.ui.screens.cityscreen.panels.getTurnsToNextTile
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.dimWithReason
import com.unciv.view.TileView

/**
 *  The city screen of touch devices, see docs/ios-port/City-screen.md: the city fills the screen. Over it lie one line about the city, a card with
 *  what is being built, and the buttons for everything else. Each opens one thing, as large as its content, and only one at a time.
 *
 *  Choosing what to build is all in [BuildDrawer]. Something else could take its place here, such as a row of choices along the foot.
 */
internal class PhoneCityLayout(private val cityScreen: CityScreen) : CityLayout {
    private enum class Drawer { Build, Details }

    companion object {
        // Kept while the player goes from city to city, or a bought tile makes a new screen
        private var drawer: Drawer? = null
        private var mode = TileMode.None

        /** For a city screen opened to choose what to build */
        fun showProduction() {
            drawer = Drawer.Build
            mode = TileMode.None
        }
    }

    private val cityView = cityScreen.cityView
    private val style = PanelStyle(cityScreen.isPortrait())
    private val views = CityViews(cityScreen, style, ::onLandTapped, { cityScreen.page(it) }, ::onBuildingNamed) { listOf(nowCard, buttons, chips) }
    private val summary = SummaryBar(cityScreen, style) { if (drawer != Drawer.Details) openDetails() }
    private val corner = Table().blocksMap()
    private val now = NowBuilding(cityScreen, style)
    private var nowCard = Table()
    private var buttons = Table()
    private var modeBar = Table()
    private var hint = Table()
    override val production = ProductionActions(cityScreen, ::onQueueChanged)
    private val build = BuildDrawer(cityScreen, style, now, production)
    private val details = CityInfoPanel(cityScreen, style, null, hasActions = true)
    private val card = CityCard(cityScreen, style, isDocked = true)
    private val chips = StatusChips(cityScreen, style, isBrief = true)

    val canChangeCity get() = cityScreen.canCityBeChanged()
    /** Spies don't get to see what is being built */
    private val hasProduction = !cityScreen.isSpying
    private val gap = style.gap
    private val safe = Rectangle((cityScreen as BaseScreen).safeAreaBoundsInWorld())
    private val right get() = safe.x + safe.width
    private val top get() = safe.y + safe.height - if (style.isPortrait) 0f else gap
    private val drawerWidth = if (style.isPortrait) safe.width else style.touch * if (style.isPhone) 7f else 7.6f

    override val mapArea = Rectangle(safe)
    override val hasPicture get() = views.hasPicture
    override val tileMode get() = if (cityScreen.pickTileData != null) TileMode.None else mode
    private var isPickingTile = false
    private var isUpToDate = false

    /** Renewed with every change of the city */
    var offers: TileOffers<Tile> = TileOffers(emptyList(), 0)
        private set

    //region Set up
    override fun createMarkers() = PhoneTileMarkers(cityView, cityScreen.nextTileToOwn, this)

    override fun addToStage() {
        if (drawer == Drawer.Build && !hasProduction) drawer = null
        if (drawer == Drawer.Details && details.tab == CityInfoTab.Citizens) mode = TileMode.Citizens
        views.addToStage()
        // Opened for a certain tile, as from a worker
        cityScreen.selectedTile?.let { if (mode == TileMode.None) mode = if (cityView.canBuyTile(it)) TileMode.Buy else TileMode.Citizens }
        // Back first puts away what is open
        corner.keyShortcuts.add(KeyCharAndCode.BACK) { goBack() }
        corner.onClick { goBack() }
        build.onResized = { arrange() }
        details.layoutFor(drawerWidth, safe.height / 2, null)
        for (actor in listOf(summary, corner, chips, build, details, card)) cityScreen.stage.addActor(actor)
        addShortcuts()
        refreshOffers()
        arrange()
    }

    /** For keyboards, as the widgets that have them elsewhere may not be there */
    private fun addShortcuts() {
        val shortcuts = cityScreen.globalShortcuts
        for ((binding, tab) in listOf(
            KeyboardBinding.BuildUnits to ProductionTab.Units, KeyboardBinding.BuildBuildings to ProductionTab.Buildings,
            KeyboardBinding.BuildWonders to ProductionTab.Wonders, KeyboardBinding.BuildNationalWonders to ProductionTab.Wonders,
            KeyboardBinding.BuildOther to ProductionTab.Other, KeyboardBinding.BuildDisabled to ProductionTab.Other
        )) shortcuts.add(binding) { if (hasProduction) openBuild(tab) }
        shortcuts.add(KeyboardBinding.CitizenManagement) { enter(TileMode.Citizens) }
        shortcuts.add(KeyboardBinding.BuildingsDetail) { openDetails(CityInfoTab.Buildings) }
        shortcuts.add(KeyboardBinding.ReligionDetail) { openDetails(CityInfoTab.Religion) }
        shortcuts.add(KeyboardBinding.ShowStats) { DetailedStatsPopup(cityScreen).open() }
    }

    private fun refreshOffers() {
        offers = TileOffers.of(cityView, cityScreen.nextTileToOwn?.let { cityView.getCity().civ.gameInfo.tileMap[it.position()] }, cityView.getTurnsToNextTile())
    }
    //endregion

    //region Moving about
    private fun isSomethingOpen() = drawer != null || mode != TileMode.None || cityScreen.pickTileData != null || hasCard()
    private fun hasCard() = cityScreen.selectedConstruction != null || cityScreen.selectedTile != null

    /** One step: first the card, then the drawer, then the mode, then the city itself */
    private fun goBack() {
        when {
            cityScreen.pickTileData != null -> { cityScreen.stopPickTileForCreatesOneImprovement(); updateSelection() }
            closeCard() -> {}
            drawer != null -> closeDrawer()
            mode != TileMode.None -> enter(TileMode.None)
            else -> cityScreen.exit()
        }
    }

    private fun openBuild(tab: ProductionTab? = null) {
        clearSelection()
        drawer = Drawer.Build
        mode = TileMode.None
        build.onOpened(tab)
        arrange()
        Appear.play(build)
        cityScreen.updateTileGroups()
    }

    private fun openDetails(tab: CityInfoTab? = null) {
        clearSelection()
        drawer = Drawer.Details
        wasInMode = mode == TileMode.Citizens
        // Who works where is part of managing citizens. The other tabs are about the city.
        val wanted = tab ?: details.tab.takeIf { it != CityInfoTab.Citizens || mode == TileMode.Citizens } ?: CityInfoTab.Growth
        details.open(wanted)
        Appear.play(details)
    }

    private fun closeDrawer() {
        // The player came for the city, unless the land had been there before
        if (drawer == Drawer.Details && mode == TileMode.Citizens && !wasInMode) mode = TileMode.None
        drawer = null
        arrange()
        cityScreen.updateTileGroups()
    }
    /** Whether the details were opened from among the citizens */
    private var wasInMode = false

    private fun enter(newMode: TileMode) {
        clearSelection()
        drawer = null
        mode = newMode
        views.nameBuilding(null)
        refreshOffers()
        arrange()
        cityScreen.updateTileGroups()
    }

    private fun clearSelection() {
        production.selectedQueueEntry = -1
        cityScreen.clearSelection()
    }

    private fun onLandTapped() {
        // Beside a drawer, that is the way out of it
        if (drawer != null || hasCard()) {
            clearSelection()
            drawer = null
            arrange()
        } else enter(TileMode.Citizens)
    }

    private fun onBuildingNamed(name: String) {
        cityView.getRuleset().buildings[name]?.let { showConstruction(it) }
    }

    override fun onTileTapped(tileGroup: CityTileGroup): Boolean {
        if (mode == TileMode.None) { // On the flat map, where nothing else takes the tap
            onLandTapped()
            return true
        }
        if (!isManagingCitizens() || tileGroup.tileState != CityTileState.WORKABLE) return false
        // Its card stays while the tile changes hands, and has the lock
        cityScreen.selectTile(tileGroup.tileView.takeIf { drawer == null })
        // Why nobody can be sent there is on the card
        if (cityScreen.getWorkRejection(tileGroup.tileView) == null) cityScreen.tapWorkableTile(tileGroup)
        updateSelection()
        return true
    }

    override fun isManagingCitizens() = mode == TileMode.Citizens && cityScreen.canCityBeChanged() && cityScreen.pickTileData == null

    override fun onInfoTabChanged() {
        if (drawer != Drawer.Details) return
        mode = if (details.tab == CityInfoTab.Citizens) TileMode.Citizens else TileMode.None
        cityScreen.clearSelection()
        arrange()
        cityScreen.updateTileGroups()
    }

    override fun showConstruction(construction: IConstruction) {
        val queue = cityView.constructions.constructionQueue
        // Units stay in the list while queued, so that is about another one
        production.selectedQueueEntry = if (construction is BaseUnit) -1 else queue.indexOf(construction.name)
        cityScreen.selectConstruction(construction)
        mode = TileMode.None
        val isBuilt = construction is Building && cityView.constructions.isBuilt(construction.name)
        if (isBuilt && views.canShow(construction.name)) {
            views.showBuilding(construction.name)
            views.nameBuilding(construction.name)
        } else views.nameBuilding(null)
        updateSelection()
    }

    override fun closeCard(): Boolean {
        if (!hasCard()) return false
        clearSelection()
        updateSelection()
        cityScreen.updateTileGroups()
        return true
    }

    private fun onQueueChanged(added: IConstruction?) {
        if (added != null) {
            build.onAdded(added)
            // Done, if that is what the city makes now. Who fills the queue may want more.
            if (cityView.constructions.constructionQueue.size <= 1) drawer = null
        }
        arrange()
    }

    /** Buying a tile makes a new screen, which has its own card. Buying anything else goes back to the choices. */
    override fun onPurchase() {
        val construction = cityScreen.selectedConstruction ?: return card.onPurchase()
        clearSelection()
        if (drawer == Drawer.Build) build.onBought(construction.name)
    }

    override fun onExit() {
        drawer = null
        mode = TileMode.None
    }
    //endregion

    //region Updates
    override fun update() {
        refreshOffers()
        if (hasProduction) build.refresh()
        if (!isUpToDate) summary.forgetYields() // The ones from before are those of the last turn
        isUpToDate = true
        arrange()
    }

    override fun updateSelection() = arrange()
    override fun updateLand(tileGroups: List<CityTileGroup>) = views.update(tileGroups)
    override fun onResume() = views.onResume()
    override fun isOnPicture(building: String) = views.isOnPicture(building)

    fun isSelected(tile: TileView) = cityScreen.selectedTile == tile
    override fun isRecommended(tileGroup: CityTileGroup) =
        mode == TileMode.Buy && offers.best?.tile?.position == tileGroup.tileView.position()
    //endregion

    //region Placement
    private fun replace(old: Table, new: Table): Table {
        old.remove()
        cityScreen.stage.addActor(new)
        // What has to lie above it
        card.toFront()
        return new
    }

    /** Puts everything where it belongs for what is open now, and the city in the middle of the rest */
    private fun arrange() {
        val isPicking = cityScreen.pickTileData != null
        val isLand = mode != TileMode.None || isPicking
        arrangeHeader()
        val construction = cityScreen.selectedConstruction
        val hasDrawer = drawer != null && !isPicking
        val hasBuildCard = construction != null && !isPicking
        val isIdle = !hasDrawer && !hasBuildCard && !isLand
        val bounds = (cityScreen.stage.viewport as SafeAreaViewport).drawingBounds
        val headerBottom = summary.y
        val foot = safe.y + if (style.isPortrait) 0f else gap
        mapArea.set(safe.x, foot, safe.width, headerBottom - gap - foot)

        // What is being built stays beside the details, if there is room
        nowCard = replace(nowCard, if (hasProduction && !isLand && !(hasDrawer && (drawer == Drawer.Build || style.isPortrait)) && !(hasBuildCard && (style.isPortrait || drawer != Drawer.Details)))
            now.card(if (style.isPortrait) safe.width else safe.width - 3 * (buttonWidth + 6f) - 30f) { openBuild() } else Table())
        buttons = replace(buttons, if (isIdle || !style.isPortrait && (drawer == Drawer.Build || hasBuildCard && drawer != Drawer.Details) && !isLand) getButtons() else Table())
        buttons.setPosition(if (style.isPortrait) safe.x else right, foot, if (style.isPortrait) Align.bottomLeft else Align.bottomRight)
        if (style.isPortrait) {
            if (nowCard.hasChildren()) nowCard.width = safe.width
            nowCard.setPosition(safe.x, foot + buttons.height + 6f, Align.bottomLeft)
        } else nowCard.setPosition(safe.x, foot, Align.bottomLeft)

        arrangeDrawers(hasDrawer, hasBuildCard, foot)
        arrangeMode(isLand && !hasDrawer && !hasBuildCard && !isPicking, foot)

        chips.isVisible = false
        if (isIdle || isPicking) {
            chips.update(if (style.isPortrait) safe.width else safe.width * 0.75f)
            if (isPicking) chips.setPosition(safe.x + safe.width / 2, headerBottom - gap / 2, Align.top)
            else chips.setPosition(safe.x, headerBottom, Align.topLeft)
        }

        // What is left for the city
        val covering = listOf(nowCard, buttons, build, details, card, modeBar, hint).filter { it.isVisible && it.hasChildren() && it.stage != null }
        if (style.isPortrait) {
            val limit = covering.maxOfOrNull { it.y + it.height } ?: foot
            mapArea.height -= limit - mapArea.y
            mapArea.y = limit
            if (isPicking) mapArea.height -= chips.height
        } else {
            if (isLand) { // All the height there is, so that the tiles get as large as possible
                mapArea.height += mapArea.y - bounds.y - 14f
                mapArea.y = bounds.y + 14f
                if (isPicking) mapArea.height -= chips.height
            }
            val left = covering.filter { it.x + it.width / 2 < safe.x + safe.width / 2 && (isLand || it === build || it === card) }.maxOfOrNull { it.x + it.width } ?: safe.x
            val end = covering.filter { it === details || it === card && it.x > safe.x + safe.width / 2 }.minOfOrNull { it.x } ?: right
            mapArea.x = left
            mapArea.width = end - left
        }
        val wasPicking = isPickingTile
        isPickingTile = isPicking
        views.show(isLand, mapArea)
        if (wasPicking != isPicking) cityScreen.updateTileGroups()
    }

    private fun arrangeHeader() {
        corner.clearChildren()
        corner.background = style.chip()
        corner.add(ImageGetter.getImage(if (isSomethingOpen()) "OtherIcons/BackArrow" else "OtherIcons/Close").apply { color = ThemeStyles.headingColor }).size(style.touch * 0.4f)
        corner.touchable = Touchable.enabled
        corner.setSize(style.touch, summary.lineHeight)
        corner.setPosition(right, top, Align.topRight)
        summary.update(if (style.isPortrait) safe.width else safe.width - corner.width - gap, safe.width - corner.width - gap)
        summary.setPosition(safe.x, top, Align.topLeft)
    }

    private fun arrangeDrawers(hasDrawer: Boolean, hasBuildCard: Boolean, foot: Float) {
        val maxHeight = if (style.isPortrait) safe.height * (if (mode == TileMode.None) 0.58f else 0.47f) else summary.y - gap - foot
        build.isVisible = hasDrawer && drawer == Drawer.Build && !hasBuildCard
        if (build.isVisible) {
            build.fitInto(drawerWidth, maxHeight)
            build.setPosition(safe.x, foot, Align.bottomLeft)
        }
        details.isVisible = hasDrawer && drawer == Drawer.Details && !hasBuildCard
        if (details.isVisible) {
            details.fitInto(drawerWidth, maxHeight)
            details.setPosition(right, foot, Align.bottomRight)
        }
        if (hasBuildCard) {
            card.update(drawerWidth, maxHeight)
            if (drawer == Drawer.Details) card.setPosition(right, foot, Align.bottomRight) else card.setPosition(safe.x, foot, Align.bottomLeft)
        } else if (cityScreen.selectedTile == null || cityScreen.pickTileData != null) card.isVisible = false
    }

    /** At the foot: the two ways to look at the land and the way out. Above it what to do, or the tile that was tapped. */
    private fun arrangeMode(isShown: Boolean, foot: Float) {
        modeBar = replace(modeBar, if (isShown) getModeBar() else Table())
        modeBar.setPosition(safe.x, foot, Align.bottomLeft)
        val hasTile = isShown && cityScreen.selectedTile != null
        hint = replace(hint, if (isShown && !hasTile) getHint() else Table())
        val y = foot + modeBar.height + 4f
        hint.setPosition(safe.x, y, Align.bottomLeft)
        if (!hasTile) return
        card.update(modeWidth, if (card.isCompact) card.compactHeight else summary.y - gap - y)
        card.setPosition(safe.x, y, Align.bottomLeft)
    }
    private val modeWidth = if (style.isPortrait) safe.width else style.touch * 5.6f
    //endregion

    //region Widgets
    private val buttonWidth = if (style.isPortrait) (safe.width - 12f) / 3 else style.touch * 1.5f
    private val buttonHeight = style.touch * 1.2f

    private fun getButtons() = Table().apply {
        val idle = if (canChangeCity) cityView.getFreePopulation() else 0
        add(getButton("StatIcons/Population", if (canChangeCity) "Citizens" else "Tiles", if (idle > 0) idle.tr() else null, idle > 0) { enter(TileMode.Citizens) }).size(buttonWidth, buttonHeight)
        if (!cityScreen.isSpying) {
            val price = offers.best?.price?.takeIf { cityView.canAfford(it) }
            val buy = getButton("OtherIcons/HexagonOutline", "Buy tile", price?.let { it.tr() + Fonts.gold }) { enter(TileMode.Buy) }
            getNoLandReason()?.let { reason ->
                buy.dimWithReason(reason, alpha = 1f)
                for (part in buy.children) part.color.a = 0.35f // The plate stays whole, or the land would show through
            }
            add(buy).size(buttonWidth, buttonHeight).padLeft(6f)
        }
        add(getButton("OtherIcons/Cities", "Details") { openDetails() }).size(buttonWidth, buttonHeight).padLeft(6f)
        pack()
    }

    private fun getNoLandReason(): String? = when {
        offers.all.isNotEmpty() -> null
        cityView.isPuppet() -> "You can't buy anything in a puppet. Annex the city first."
        cityView.isBeingRazed() -> "The city is being razed."
        cityView.isInResistance() -> "You can't buy anything while the city resists: [${cityView.getFlag(CityFlags.Resistance)}] more turns"
        else -> "There is no more land this city could buy."
    }

    private fun getButton(icon: String, label: String, badge: String? = null, isCalling: Boolean = false, action: () -> Unit): Button {
        val ink = if (isCalling) BaseScreen.skinStrings.getNamedColor("text-on-brass", Color.BLACK) else Color.WHITE
        val line = Table()
        val image = ImageGetter.getImage(icon).apply { if (icon.startsWith("OtherIcons")) color = if (isCalling) ink else ThemeStyles.headingColor }
        line.add(image).size(style.touch * 0.42f).padBottom(2f)
        if (badge != null) {
            val space = buttonWidth - style.touch * 0.42f - 24f
            line.add(style.fitted(badge, style.small + 1, space, if (isCalling) ink else style.accent)).padLeft(5f)
        }
        val button = Button(Button.ButtonStyle(if (isCalling) now.callingBackground() else style.card(), null, null))
        button.pad(0f)
        button.add(line).row()
        val name = style.text(label, style.small - 1, ink, hideIcons = true)
        if (name.prefWidth > buttonWidth - 16f) name.setFontScale(name.fontScaleX * (buttonWidth - 16f) / name.prefWidth)
        button.add(name)
        button.onClick { action() }
        return button
    }

    private fun getModeBar() = Table().blocksMap().apply {
        background = style.card()
        val inner = modeWidth - padLeft - padRight
        fun fit(label: com.badlogic.gdx.scenes.scene2d.ui.Label, width: Float) {
            if (label.prefWidth > width - 12f) label.setFontScale(label.fontScaleX * (width - 12f) / label.prefWidth)
        }
        val width = inner / 3
        fun addTab(target: TileMode, text: String): Button {
            val label = style.text(text, style.small + 1, hideIcons = true)
            fit(label, width)
            val tab = style.tab(label, mode == target)
            tab.onClick { if (mode != target) enter(target) }
            add(tab).size(width, style.touch - 4f)
            return tab
        }
        addTab(TileMode.Citizens, if (canChangeCity) "Citizens" else "Tiles")
        if (!cityScreen.isSpying) {
            val buy = addTab(TileMode.Buy, "Buy tile")
            if (mode != TileMode.Buy) getNoLandReason()?.let { buy.dimWithReason(it) }
        } else add().width(width)
        val done = style.textButton("Done", isPrimary = true)
        fit(done.label, width)
        done.onClick { enter(TileMode.None) }
        add(done).size(width - 8f, style.touch - 8f).padLeft(8f)
        pack()
    }

    /** As high as the card of a tile, which takes its place, so that the land does not move */
    private fun getHint() = Table().blocksMap().apply {
        background = style.card()
        val inner = modeWidth - padLeft - padRight
        val texts = Table().left()
        val isCitizens = mode == TileMode.Citizens
        val hasFocus = isCitizens && canChangeCity
        val width = inner - 24f - if (hasFocus) style.touch * 1.5f else 0f
        val idle = cityView.getFreePopulation()
        val title = when {
            !isCitizens -> "You have [${cityView.viewingCiv().gold}] gold"
            idle == 1 && canChangeCity -> "1 citizen has nothing to do"
            idle > 0 && canChangeCity -> "[$idle] citizens have nothing to do"
            else -> "[${cityView.getPopulationCount() - idle}] of [${cityView.getPopulationCount()}] citizens at work"
        }
        texts.add(style.shrunk(title, style.body + 2, width, if (isCitizens && idle > 0 && canChangeCity) style.accent else Color.WHITE)).left().row()
        val text = when {
            !isCitizens -> "Tap a tile for its price. The gold one is the best buy."
            canChangeCity -> "Tap a tile to assign or free it. Double tap to lock it."
            else -> "Tap a tile to see more about it."
        }
        val note = style.wrapped(text, style.small, style.muted)
        note.width = width
        while (note.prefHeight > card.compactHeight - 56f && note.fontScaleX > 0.1f) note.setFontScale(note.fontScaleX * 0.93f)
        texts.add(note).width(width).left()
        add(texts).width(width).pad(0f, 12f, 0f, 12f)
        if (hasFocus) {
            val focus = getButton("StatIcons/Specialist", "Focus") {
                openDetails(CityInfoTab.Citizens)
            }
            add(focus).size(style.touch * 1.45f, style.touch * 1.2f)
        }
        setSize(modeWidth, card.compactHeight)
        validate()
    }
    //endregion
}
