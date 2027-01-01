package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.SafeAreaViewport
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.CityLand
import com.unciv.ui.screens.cityscreen.panels.ProductionTab
import com.unciv.ui.screens.cityscreen.panels.getExpansionText
import com.unciv.ui.screens.cityscreen.panels.getGrowthText
import com.unciv.ui.screens.worldscreen.worldmap.map3d.StillView
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.theme.ThemeStyles

/**
 *  Three ways to lay out the city screen on a phone, with the real city but without working buttons, to choose between.
 *  Nothing in the game leads here: [shown] has to be set from a debugger. See docs/ios-port/City-screen.md. Goes away once the chosen one is built.
 */
internal class CityLayoutMockups(private val cityScreen: CityScreen) {
    companion object {
        /** "A", "B" or "C", then what is open, such as "A build" */
        @JvmField var shown: String? = null
    }

    private val cityView = cityScreen.cityView
    private val stage = cityScreen.stage
    private val style = PanelStyle(cityScreen.isPortrait())
    private val safe = (cityScreen as BaseScreen).safeAreaBoundsInWorld()
    private val now = NowBuilding(cityScreen, style)
    private val chooser = BuildChooser(cityScreen, style)
    private val layout = shown!!.substringBefore(' ')
    private val open = shown!!.substringAfter(' ', "")
    private val gap = style.gap
    private val free = Rectangle(safe.x, safe.y, safe.width, safe.height)
    private var view: StillView? = null
    private var land: CityLand? = null

    fun addToStage() {
        val isLand = open == "citizens" || open == "buy" || open == "tile"
        cityScreen.tileMode = if (open == "citizens") TileMode.Citizens else if (isLand) TileMode.Buy else TileMode.None
        val city = cityView.getCity()
        view = StillView.createOrNull(city.civ.gameInfo, city.getCenterTile(), looksDown = isLand)
        val bounds = (stage.viewport as SafeAreaViewport).drawingBounds
        view?.let {
            cityScreen.showMap(false)
            it.setBounds(bounds.x, bounds.y, bounds.width, bounds.height)
            stage.addActor(it)
            if (isLand) land = CityLand(cityScreen, it) {}.also { land -> land.setBounds(bounds.x, bounds.y, bounds.width, bounds.height); stage.addActor(land) }
        }
        when (layout) { "A" -> layoutA(); "B" -> layoutB(); else -> layoutC() }
        if (isLand) view?.centerIn(free, land!!.getRelevantTiles().map { it.zeroBasedIndex }) else view?.centerIn(free)
    }

    fun updateLand(groups: List<CityTileGroup>) { land?.update(groups) }

    private fun place(actor: Actor, x: Float, y: Float, align: Int) { actor.setPosition(x, y, align); stage.addActor(actor) }
    private val right get() = safe.x + safe.width
    private val top get() = safe.y + safe.height - gap

    private fun corner(isBack: Boolean): Table = Table().blocksMap().apply {
        background = style.chip()
        add(ImageGetter.getImage(if (isBack) "OtherIcons/BackArrow" else "OtherIcons/Close").apply { color = ThemeStyles.headingColor }).size(28f)
        onClick { cityScreen.exit() }
        setSize(72f, if (style.isPortrait) 60f else 58f)
    }

    private fun header(isBack: Boolean, width: Float = safe.width): SummaryBar {
        val corner = corner(isBack)
        place(corner, right, top, Align.topRight)
        val bar = SummaryBar(cityScreen, style) {}
        bar.update(if (style.isPortrait) safe.width else width - corner.width - gap)
        place(bar, safe.x, top, Align.topLeft)
        free.height = bar.y - gap - free.y
        return bar
    }

    private fun modeButton(icon: String, label: String, badge: String? = null, isCalling: Boolean = false, isOn: Boolean = false, width: Float = 104f): Button {
        val face = Table()
        val ink = if (isCalling) BaseScreen.skinStrings.getNamedColor("text-on-brass", Color.BLACK) else Color.WHITE
        val image = ImageGetter.getImage(icon)
        if (icon.startsWith("OtherIcons")) image.color = if (isCalling) ink else ThemeStyles.headingColor
        val line = Table()
        line.add(image).size(28f).padBottom(3f)
        if (badge != null) line.add(style.text(badge, style.small, if (isCalling) ink else style.accent)).padLeft(5f)
        face.add(line).row()
        face.add(style.fitted(label, style.small - 2, width - 14f, ink)).minWidth(0f)
        val button = style.tab(face, isOn)
        if (!isOn) button.style = Button.ButtonStyle(if (isCalling) now.callingBackground() else style.card(), null, null)
        button.setSize(width, 84f)
        return button
    }

    private fun modeButtons(width: Float) = Table().apply {
        val idle = cityView.getFreePopulation()
        add(modeButton("StatIcons/Population", "Citizens", if (idle > 0) idle.tr() else null, idle > 0, width = width)).size(width, 84f)
        val price = cityView.getCheapestTilePrice()
        add(modeButton("OtherIcons/HexagonOutline", "Buy tile", price?.takeIf { cityView.canAfford(it) }?.let { it.tr() + Fonts.gold }, width = width)).size(width, 84f).padLeft(6f)
        add(modeButton("OtherIcons/Cities", "Details", width = width)).size(width, 84f).padLeft(6f)
        pack()
    }

    private fun list(tab: ProductionTab, width: Float, height: Float, hasHead: Boolean = true): Table {
        val table = Table().blocksMap()
        table.background = style.panel()
        val inner = width - table.padLeft - table.padRight
        if (hasHead) {
            table.add(chooser.head(inner)).width(inner).row()
            chooser.next(inner)?.let { table.add(it).width(inner).height(62f).padTop(3f).row() }
            table.add(style.sectionHeader("Add to the queue")).width(inner).padTop(6f).row()
        }
        table.add(chooser.tabs(inner, tab)).width(inner).padTop(3f).row()
        val rows = Table()
        for (option in chooser.getOptions(tab)) rows.add(chooser.row(option, inner)).width(inner).padBottom(2f).row()
        val used = table.prefHeight
        rows.pack()
        table.add(style.scroll(rows)).width(inner).height(rows.height.coerceAtMost(height - used)).padTop(3f)
        table.pack()
        return table
    }

    private fun bar(vararg parts: Actor) = Table().blocksMap().apply {
        background = style.card()
        for (part in parts) add(part).pad(4f, 8f, 4f, 8f)
    }

    /** The one place for what a mode is about: a hint first, then the tile that was tapped */
    private fun modeBar(): Table {
        val width = if (style.isPortrait) safe.width else 760f
        val texts = Table().left()
        val hasTile = open == "tile"
        val tile = cityScreen.nextTileToOwn
        val isCitizens = open == "citizens"
        val title = when {
            hasTile && tile != null -> tile.improvement ?: tile.terrainFeatures.lastOrNull() ?: tile.baseTerrain
            isCitizens -> "${cityView.getPopulationCount() - cityView.getFreePopulation()} of ${cityView.getPopulationCount()} citizens at work"
            else -> "Buy a tile"
        }
        val line = Table()
        line.add(style.text(title, style.body + 2, hideIcons = true)).padRight(14f)
        if (hasTile && tile != null) line.add(style.statChanges(tile.getTileStats(cityView.viewingCiv(), cityView), style.body, isSigned = false))
        texts.add(line).left().row()
        val hint = when {
            hasTile -> cityView.getExpansionText()
            isCitizens -> "Tap a tile to assign or free it. Double tap locks it."
            else -> "You have ${cityView.viewingCiv().gold.tr()} ${Fonts.gold}. Tap a price."
        }
        texts.add(style.text(hint, style.small, style.muted)).left()
        val buttons = ArrayList<Actor>()
        if (hasTile && tile != null) {
            buttons += style.iconButton(style.infoMark(), 34f)
            buttons += style.textButton("Buy ${cityView.getGoldCostOfTile(tile).tr()}${Fonts.gold}", isPrimary = true)
        }
        if (isCitizens) buttons += style.textButton("Focus")
        buttons += style.textButton("Done", isPrimary = !hasTile)
        val bar = Table().blocksMap()
        bar.background = style.card()
        bar.add(texts).growX().minWidth(0f).pad(6f, 12f, 6f, 12f)
        if (style.isPortrait) bar.row()
        val line2 = Table()
        for (button in buttons) line2.add(button).height(style.touch - 6f).minWidth(style.touch).growX().pad(3f)
        bar.add(line2).also { if (style.isPortrait) it.growX() }
        bar.pack()
        bar.setSize(width, bar.prefHeight)
        return bar
    }

    private fun details(width: Float) = Table().blocksMap().apply {
        background = style.panel()
        val inner = width - padLeft - padRight
        val tabs = Table()
        for ((i, name) in listOf("City", "Citizens", "Buildings", "Religion").withIndex())
            tabs.add(style.tab(style.fitted(name, style.small - 1, inner / 4 - 10f), i == 0)).size(inner / 4, style.touch - 8f)
        add(tabs).row()
        fun progress(icon: String, text: String, stored: Int, needed: Int, color: Color) {
            val row = Table()
            row.add(ImageGetter.getImage(icon)).size(28f).pad(4f, 8f, 4f, 12f)
            val texts = Table()
            texts.add(style.fitted(text, style.body, inner - 60f)).left().row()
            val line = Table()
            line.add(style.bar(inner - 150f, 11f, stored / needed.coerceAtLeast(1).toFloat(), color)).size(inner - 150f, 11f).padRight(8f)
            line.add(style.text("${stored.tr()}/${needed.tr()}", style.small, style.muted))
            texts.add(line).left()
            row.add(texts)
            add(row).left().padTop(8f).row()
        }
        progress("StatIcons/Food", cityView.getGrowthText(), cityView.getFoodStored(), cityView.getFoodToNextPopulation(), SummaryBar.GROWTH)
        progress("StatIcons/Culture", cityView.getExpansionText(), cityView.getCultureStored(), cityView.getCultureToNextTile(), SummaryBar.BORDERS)
        val actions = Table()
        for (name in listOf("Stats", "Rename", "Raze city")) actions.add(style.textButton(name, styleName = if (name.startsWith("Raze")) "negative" else null)).height(style.touch - 10f).growX().uniformX().pad(3f)
        add(actions).width(inner).padTop(10f)
        pack()
    }

    //region A: the city fills the screen, one drawer at a time
    private fun layoutA() {
        header(isBack = open.isNotEmpty() && open != "nothing")
        val bottom = safe.y + if (style.isPortrait) 0f else gap
        val isMode = open == "citizens" || open == "buy" || open == "tile"
        if (isMode) {
            val bar = modeBar()
            place(bar, safe.x + safe.width / 2, bottom, Align.bottom)
            free.y = bar.y + bar.height
        } else if (style.isPortrait) {
            val buttons = modeButtons((safe.width - 12f) / 3)
            place(buttons, safe.x, bottom, Align.bottomLeft)
            val card = now.card(safe.width) {}
            card.setSize(safe.width, card.prefHeight)
            if (open != "build") place(card, safe.x, buttons.y + buttons.height + 6f, Align.bottomLeft)
            if (open == "build") {
                buttons.remove()
                val list = list(ProductionTab.Buildings, safe.width, safe.height * 0.55f)
                place(list, safe.x, bottom, Align.bottomLeft)
                free.y = list.y + list.height
            } else if (open == "details") {
                buttons.remove()
                card.remove()
                val details = details(safe.width)
                place(details, safe.x, bottom, Align.bottomLeft)
                free.y = details.y + details.height
            } else free.y = card.y + card.height
        } else {
            if (open != "build") place(now.card(560f) {}, safe.x, bottom, Align.bottomLeft)
            if (open == "build") {
                val width = 470f
                val list = list(ProductionTab.Buildings, width, free.height - gap)
                place(list, safe.x, bottom, Align.bottomLeft)
                free.x += width
                free.width -= width
            }
            if (open == "details") {
                val details = details(450f)
                place(details, right, bottom, Align.bottomRight)
                free.width -= 450f
            } else place(modeButtons(104f), right, bottom, Align.bottomRight)
        }
        free.height = top - 70f - free.y
        if (style.isPortrait) free.height -= 50f
    }
    //endregion

    //region B: a rail of choices along the bottom, always there
    private fun layoutB() {
        header(isBack = false)
        val rail = Table().blocksMap()
        rail.background = style.panel()
        val state = ConstructionState(cityView)
        val railWidth = safe.width
        val head = Table()
        if (state.name != null) {
            head.background = style.rowSelected()
            head.add(now.ringIcon(state, 84f)).size(84f).pad(4f, 6f, 4f, 10f)
            head.add(now.texts(state, 210f)).width(210f).padRight(10f)
        } else head.add(now.card(340f) {})
        val choices = Table()
        for (tab in listOf(ProductionTab.Buildings, ProductionTab.Units, ProductionTab.Wonders)) for (option in chooser.getOptions(tab)) {
            val cell = Table()
            cell.background = style.row()
            cell.add(ImageGetter.getConstructionPortrait(option.name, 50f)).size(50f).padTop(6f).row()
            cell.add(style.fitted(option.name, style.small - 3, 104f)).minWidth(0f).maxWidth(108f).row()
            cell.add(style.text((option.turns?.tr() ?: "–") + Fonts.turn, style.small - 2, style.muted)).padBottom(4f)
            choices.add(cell).size(112f, 108f).padRight(4f)
        }
        val pane = com.unciv.ui.components.widgets.AutoScrollPane(choices)
        if (style.isPortrait) {
            rail.add(head).growX().row()
            rail.add(pane).width(railWidth - 24f).height(112f).padTop(4f)
        } else {
            rail.add(head).height(108f)
            rail.add(pane).height(112f).padLeft(8f).growX()
        }
        rail.setSize(railWidth, rail.prefHeight)
        place(rail, safe.x, safe.y, Align.bottomLeft)
        val buttons = modeButtons(100f)
        place(buttons, right, rail.y + rail.height + 6f, Align.bottomRight)
        free.y = rail.y + rail.height
        free.height = top - 70f - free.y - if (style.isPortrait) 50f else 0f
    }
    //endregion

    //region C: one column at the side for everything
    private fun layoutC() {
        if (style.isPortrait) {
            header(false)
            val height = safe.height * 0.42f
            val panel = list(ProductionTab.Buildings, safe.width, height - 84f)
            val tabs = iconTabs(safe.width / 4)
            place(tabs, safe.x, safe.y, Align.bottomLeft)
            place(panel, safe.x, safe.y + 84f, Align.bottomLeft)
            free.y = panel.y + panel.height
            free.height = top - 120f - free.y
            return
        }
        val width = 400f
        header(false)
        val tabs = iconTabs(width / 4)
        val list = list(ProductionTab.Buildings, width, free.height - 90f)
        list.setSize(width, free.height - 84f - gap)
        list.top()
        place(tabs, right, free.y + free.height, Align.topRight)
        place(list, right, tabs.y, Align.topRight)
        free.width -= width
    }

    private fun iconTabs(width: Float) = Table().apply {
        for ((i, name) in listOf("Build", "Citizens", "Buy tile", "Details").withIndex())
            add(modeButton(listOf("StatIcons/Production", "StatIcons/Population", "OtherIcons/Hexagon", "OtherIcons/Cities")[i], name, isOn = i == 0, width = width)).size(width, 84f)
        pack()
    }
    //endregion
}
