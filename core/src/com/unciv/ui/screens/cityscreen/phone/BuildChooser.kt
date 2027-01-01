package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.BuildOption
import com.unciv.ui.screens.cityscreen.panels.ProductionCatalog
import com.unciv.ui.screens.cityscreen.panels.ProductionTab
import com.unciv.ui.theme.PanelStyle

/** The rows of the choice of what to build. What is in production stands apart at the top, everything below can be added. */
internal class BuildChooser(private val cityScreen: CityScreen, private val style: PanelStyle) {
    private val cityView get() = cityScreen.cityView
    private val now = NowBuilding(cityScreen, style)

    /** What is being made, in a frame of its own, and behind it what comes next, numbered */
    fun head(width: Float): Table {
        val state = ConstructionState(cityView)
        val head = Table()
        if (state.name == null) {
            head.background = now.callingBackground()
            val ink = com.unciv.ui.screens.basescreen.BaseScreen.skinStrings.getNamedColor("text-on-brass", Color.BLACK)
            head.add(style.fitted("Nothing is being built", style.body + 2, width - 40f, ink)).height(style.touch * 0.8f)
            return head
        }
        head.background = style.rowSelected()
        head.add(now.ringIcon(state, 74f)).size(74f).pad(4f, 8f, 4f, 10f)
        val price = getAffordablePrice(state.construction as? INonPerpetualConstruction)
        val textWidth = width - 104f - if (price != null) 100f else 0f
        head.add(now.texts(state, textWidth)).width(textWidth)
        if (price != null) head.add(buyButton(price)).size(92f, style.touch - 8f).padRight(4f)
        return head
    }

    fun next(width: Float): Table? {
        val state = ConstructionState(cityView)
        if (state.waiting.isEmpty()) return null
        return Table().apply {
            background = style.row()
            touchable = Touchable.enabled
            add(style.text("Next", style.small, style.muted)).pad(0f, 12f, 0f, 6f)
            add(now.nextChips(state, ((width - 170f) / 58f).toInt(), 44f)).expandX().left()
            add(style.text("Change", style.small - 1, style.accent)).padRight(12f)
        }
    }

    private fun getAffordablePrice(construction: INonPerpetualConstruction?): Int? {
        if (construction == null || !cityScreen.canCityBeChanged() || !cityView.canBePurchasedWithStat(construction, Stat.Gold)) return null
        return cityView.constructions.getStatBuyCost(construction, Stat.Gold)?.takeIf { cityView.canAfford(it) }
    }

    private fun buyButton(price: Int) = style.textButton("${price.tr()}${Fonts.gold}")

    fun tabs(width: Float, selected: ProductionTab) = Table().apply {
        for (tab in ProductionTab.entries) {
            val label = style.text(tab.label, style.small, hideIcons = true)
            val available = width / 4 - 12f
            if (label.prefWidth > available) label.setFontScale(label.fontScaleX * available / label.prefWidth)
            add(style.tab(label, tab == selected)).width(width / 4).height(style.touch - 8f)
        }
    }

    /** All that can be added. The one in production is not among them. */
    fun getOptions(tab: ProductionTab): List<BuildOption> =
        ProductionCatalog.getSections(ProductionCatalog.getOptions(cityView.getCity()), tab, cityView.getDisabledConstructions())
            .flatMap { it.options }.filter { it.name != cityView.constructions.constructionQueue.firstOrNull() }

    fun row(option: BuildOption, width: Float): Table {
        val row = Table()
        row.background = style.row()
        row.touchable = Touchable.enabled
        val place = cityView.constructions.constructionQueue.indexOf(option.name)
        val icon = if (place > 0) now.numbered(option.name, place + 1, style.icon) else ImageGetter.getConstructionPortrait(option.name, style.icon)
        row.add(icon).size(style.icon + if (place > 0) 6f else 0f).pad(6f, 8f, 6f, 10f)
        val price = getAffordablePrice(option.construction as? INonPerpetualConstruction)
        val textWidth = width - style.icon - 18f - style.touch * 0.8f - if (price != null) 96f else 0f
        val texts = Table().left()
        texts.add(style.fitted(option.name, style.body, textWidth, if (option.rejection == null) Color.WHITE else style.muted)).minWidth(0f).left().row()
        val details = Table()
        if (option.turns != null) details.add(style.text(option.turns.tr() + Fonts.turn, style.small)).padRight(10f)
        if (option.construction is PerpetualConstruction) details.add(style.text(cityView.getProductionTooltip(option.construction).trim(), style.small))
        details.add(style.statChanges(option.change, style.small - 1))
        if (option.rejection != null) details.add(style.ellipsis(option.rejection.errorMessage, style.small - 2, style.bad)).minWidth(0f)
        texts.add(details).left()
        row.add(texts).width(textWidth).left()
        if (price != null) row.add(buyButton(price)).size(90f, style.touch - 14f).padRight(6f)
        row.add(style.infoMark()).width(style.touch * 0.8f)
        return row
    }
}
