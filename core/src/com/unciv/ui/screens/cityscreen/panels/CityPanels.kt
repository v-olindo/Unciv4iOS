package com.unciv.ui.screens.cityscreen.panels

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.ui.components.input.onClick
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.CityStyle.Companion.blocksMap

/**
 *  The widgets of the city screen and where they are, see docs/ios-port/City-screen.md.
 *
 *  - Landscape: production on the left, the city on the right, its name above the map between them.
 *  - Portrait: name and yields on top, below the map one sheet that shows either production or the city.
 *
 *  Sizes only depend on the screen, never on the content. The [card] is the exception, it lies on top of the map.
 */
class CityPanels(private val cityScreen: CityScreen) {
    private companion object {
        /** Portrait: which side of the sheet was open. Remembered for the duration of one app run. */
        var isShowingCity = false
    }

    private val style = CityStyle(cityScreen.isPortrait())
    private val header = CityHeader(cityScreen, style)
    private val headerPlate = Table().blocksMap().apply { background = style.panel() }
    private val corner = CityCornerButtons(cityScreen, style)
    private val yields = YieldsBar(cityScreen, style)
    private val chips = StatusChips(cityScreen, style)
    private val sheetTabs = Table()
    private val card = CityCard(cityScreen, style)
    val production = ProductionPanel(cityScreen, style)
    private val info = CityInfoPanel(cityScreen, style, yields.takeUnless { style.isPortrait })

    /** Spies don't get to see what is being built */
    private val hasProduction = !cityScreen.isSpying

    /** The part of the stage that no panel covers */
    val mapArea = Rectangle()
    private var headerWidth = 0f

    fun addToStage() {
        val stage = cityScreen.stage
        layout()
        stage.addActor(headerPlate)
        if (hasProduction) stage.addActor(production)
        stage.addActor(info)
        if (style.isPortrait && hasProduction) stage.addActor(sheetTabs)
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

        if (hasProduction) {
            production.layoutFor(productionWidth, height)
            production.setPosition(safe.x + gap, top, Align.topLeft)
        }
        info.layoutFor(infoWidth, height, corner)
        info.setPosition(safe.x + safe.width - gap, top, Align.topRight)

        val left = safe.x + gap + if (hasProduction) productionWidth + gap else 0f
        val right = info.x - gap
        val plateWidth = (right - left).coerceAtMost(520f)
        headerWidth = plateWidth - headerPlate.padLeft - headerPlate.padRight
        headerPlate.add(header)
        headerPlate.setSize(plateWidth, style.touch + 8f)
        headerPlate.setPosition((left + right) / 2, top, Align.top)
        mapArea.set(left, safe.y + gap, right - left, headerPlate.y - safe.y - 2 * gap)
    }

    private fun layoutPortrait(safe: Rectangle) {
        val gap = style.gap
        val padding = headerPlate.padLeft + headerPlate.padRight
        val line = Table()
        headerWidth = safe.width - padding - 2 * style.touch
        line.add(header).width(headerWidth)
        line.add(corner)
        headerPlate.add(line).row()
        headerPlate.add(yields)
        headerPlate.setSize(safe.width, 2 * style.touch + 10f)
        headerPlate.setPosition(safe.x, safe.y + safe.height, Align.topLeft)

        val tabsHeight = if (hasProduction) style.touch else 0f
        val sheetHeight = (safe.height * 0.52f - tabsHeight).coerceIn(300f, 760f)
        production.layoutFor(safe.width, sheetHeight)
        production.setPosition(safe.x, safe.y)
        info.layoutFor(safe.width, sheetHeight, null)
        info.setPosition(safe.x, safe.y)
        sheetTabs.setSize(safe.width, tabsHeight)
        sheetTabs.setPosition(safe.x, safe.y + sheetHeight)

        val bottom = safe.y + sheetHeight + tabsHeight + gap
        mapArea.set(safe.x + gap, bottom, safe.width - 2 * gap, headerPlate.y - bottom - gap)
    }

    private fun updateSheetTabs() {
        if (!style.isPortrait) return
        if (!hasProduction) isShowingCity = true
        production.isVisible = !isShowingCity
        info.isVisible = isShowingCity
        sheetTabs.clear()
        for (city in listOf(false, true)) {
            val button = style.tab(style.text(if (city) "City" else "Production", 24, hideIcons = true), city == isShowingCity)
            button.onClick {
                isShowingCity = city
                updateSheetTabs()
                onInfoTabChanged()
            }
            sheetTabs.add(button).grow().uniform()
        }
        sheetTabs.validate()
    }

    fun update() {
        header.update(headerWidth)
        if (style.isPortrait) yields.update(headerPlate.width - headerPlate.padLeft - headerPlate.padRight, 7)
        if (hasProduction) production.update()
        info.update()
        updateSheetTabs()
        updateCard()
        headerPlate.validate()
    }

    /** For changes of what is selected, when the city itself is as before */
    fun updateSelection() {
        if (hasProduction) production.updateMarks()
        info.update()
        updateCard()
    }

    private fun updateCard() {
        chips.update(mapArea.width)
        chips.setPosition(mapArea.x + mapArea.width / 2, mapArea.y + mapArea.height, Align.top)
        // Leave the chips and some of the map visible
        val chipsHeight = if (chips.isVisible) chips.height else 0f
        card.update(mapArea.width.coerceAtMost(560f), mapArea.height - chipsHeight)
        card.setPosition(mapArea.x + mapArea.width / 2, mapArea.y, Align.bottom)
    }

    fun showConstruction(construction: IConstruction) {
        val constructions = cityScreen.cityView.constructions
        // There is only ever one of these in the queue, so it is that one
        production.selectedQueueEntry =
            if (construction is BaseUnit) -1
            else constructions.constructionQueue.indexOf(construction.name)
        cityScreen.selectConstruction(construction)
        updateSelection()
    }

    /** @return `false` if there was none */
    fun closeCard(): Boolean {
        if (cityScreen.selectedConstruction == null && cityScreen.selectedTile == null) return false
        production.selectedQueueEntry = -1
        cityScreen.clearSelection()
        updateSelection()
        return true
    }

    /** While citizens are being managed, the whole tile is the button */
    fun isManagingCitizens() = info.tab == CityInfoTab.Citizens && info.isVisible && cityScreen.canCityBeChanged()

    fun onInfoTabChanged() {
        if (!isManagingCitizens() || cityScreen.selectedTile == null) return
        cityScreen.clearSelection()
        updateSelection()
    }
}
