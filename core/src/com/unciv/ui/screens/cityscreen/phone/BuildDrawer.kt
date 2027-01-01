package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.BuyButtonFactory
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.BuildOption
import com.unciv.ui.screens.cityscreen.panels.ProductionActions
import com.unciv.ui.screens.cityscreen.panels.ProductionCatalog
import com.unciv.ui.screens.cityscreen.panels.ProductionTab
import com.unciv.ui.screens.cityscreen.panels.isOnlyForPurchase
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.utils.Concurrency
import com.unciv.utils.launchOnGLThread

/**
 *  Chooses what to build. What is in production stands apart at the top, behind it what comes next, and everything below can be added.
 *  Only as high as its content. Knows nothing of where it is, so another way to choose could take its place in [PhoneCityLayout].
 */
internal class BuildDrawer(private val cityScreen: CityScreen, private val style: PanelStyle, private val now: NowBuilding,
                           private val actions: ProductionActions) : Table() {
    private companion object {
        /** Remembered for the duration of one app run, so going through all cities stays on the same tab */
        var lastTab = ProductionTab.Buildings
        const val guardSeconds = 0.7f
    }

    private val cityView get() = cityScreen.cityView
    private val buyer = BuyButtonFactory(cityScreen)
    private val list = Table()
    private val pane = style.scroll(list)
    private var tab = lastTab
    private var isShowingQueue = false
    private var options: List<BuildOption>? = null
    /** Guards against an older calculation finishing last */
    private var request = 0
    private var maxWidth = 0f
    private var maxHeight = 0f
    private var inner = 0f
    private var bought: String? = null
    /** Called when its size has changed by itself */
    var onResized: () -> Unit = {}

    init {
        blocksMap()
        background = style.panel()
    }

    fun fitInto(width: Float, height: Float) {
        maxWidth = width
        maxHeight = height
        inner = width - padLeft - padRight
        build()
    }

    /** To be called for every change of the city, also while closed, so that it can open at once */
    fun refresh() {
        val current = ++request
        Concurrency.run("City production - ${cityView.name}") {
            val getOptions = { ProductionCatalog.getOptions(cityView.getCity()) }
            // Uniques can change while they are read here. Rare and short, so a second run will do.
            val newOptions = try { getOptions() } catch (_: Exception) { getOptions() }
            launchOnGLThread {
                if (current != request) return@launchOnGLThread
                val isFirst = options == null
                options = newOptions
                if (isFirst && getSections(tab).isEmpty()) tab = ProductionTab.entries.firstOrNull { getSections(it).isNotEmpty() } ?: tab
                if (stage != null && isVisible && maxWidth > 0f) {
                    build()
                    onResized()
                }
            }
        }
    }

    fun onAdded(construction: IConstruction) {
        bought = null
        options = options?.map { if (it.construction == construction) it.queuedOnceMore() else it }
    }

    /** Says so in place of the heading, and for a moment ignores a second tap meant for "Purchase" */
    fun onBought(name: String) {
        bought = name
        clearActions()
        touchable = Touchable.disabled
        addAction(Actions.sequence(Actions.delay(guardSeconds), Actions.touchable(Touchable.enabled)))
    }

    fun onOpened(tab: ProductionTab? = null) {
        bought = null
        isShowingQueue = false
        pane.scrollY = 0f
        if (tab != null) select(tab)
    }

    private fun select(entry: ProductionTab) {
        tab = entry
        lastTab = entry
        isShowingQueue = false
        pane.scrollY = 0f
        rebuild()
    }

    private fun rebuild() {
        if (maxWidth <= 0f) return
        build()
        onResized()
    }

    private fun build() {
        val scrollY = pane.scrollY
        clearChildren()
        val state = ConstructionState(cityView)
        val canChoose = cityScreen.canCityBeChanged()
        if (state.waiting.isEmpty()) isShowingQueue = false
        add(getHead(state)).width(inner).row()
        if (state.waiting.isNotEmpty()) add(getNext(state)).width(inner).height(style.touch).padTop(3f).row()
        list.clear()
        if (isShowingQueue) fillQueue()
        else {
            val just = bought
            if (just != null) add(getHeading("Bought [$just]".tr(hideIcons = true), style.good)).width(inner).padTop(3f).row()
            fillChoices()
            list.width = inner
            list.validate()
            val tabs = getTabs()
            if (just == null && canChoose && state.name != null) {
                val heading = getHeading("Add to the queue".tr())
                // Where rows are short of room, one more of them is worth more than this
                if (prefHeight + heading.prefHeight + tabs.prefHeight + list.prefHeight + 9f <= maxHeight || state.waiting.isEmpty())
                    add(heading).width(inner).padTop(3f).row()
            }
            add(tabs).width(inner).padTop(3f).row()
        }
        list.width = inner
        list.validate()
        list.invalidate()
        val used = prefHeight
        add(pane).width(inner).height(list.prefHeight.coerceAtMost(maxHeight - used - 3f).coerceAtLeast(style.touch)).padTop(3f)
        setSize(maxWidth, prefHeight)
        validate()
        pane.scrollY = scrollY
        pane.updateVisualScroll()
    }

    private fun getHeading(text: String, color: Color? = null): Table {
        val header = style.sectionHeader(text)
        if (color != null) header.children.first().color = color
        return header
    }

    private fun getHead(state: ConstructionState): Table {
        val head = Table()
        if (state.name == null) {
            val isCalling = cityScreen.canCityBeChanged()
            val ink = if (isCalling) BaseScreen.skinStrings.getNamedColor("text-on-brass", Color.BLACK) else Color.WHITE
            head.background = if (isCalling) now.callingBackground() else style.section()
            head.add(ImageGetter.getImage("OtherIcons/ExclamationMark").apply { color = ink }).size(style.touch * 0.5f).pad(8f, 10f, 8f, 10f)
            head.add(style.fitted(if (isCalling) "Choose what to build" else "Nothing is being built", style.body + 3, inner - 90f, ink)).minWidth(0f).expandX().left()
            return head
        }
        head.background = style.rowSelected()
        head.touchable = Touchable.enabled
        head.onClick { actions.selectQueueEntry(0) }
        val ring = now.ringSize - 8f
        val price = getPrice(state.construction)
        val turns = now.turnsLeft(state)
        val priceWidth = if (price != null) getPriceWidth(price) + 6f else 0f
        val width = inner - ring - 18f - priceWidth - if (turns != null) now.turnsWidth else 0f
        head.add(now.ringIcon(state, ring)).size(ring).pad(5f, 6f, 5f, 10f)
        head.add(now.texts(state, width)).width(width)
        if (turns != null) head.add(turns).width(now.turnsWidth)
        if (price != null) head.add(getPriceButton(state.construction!!, price, 0)).size(priceWidth - 6f, style.touch - 8f).padRight(6f)
        return head
    }

    /** Opens the queue, in which it can be changed */
    private fun getNext(state: ConstructionState) = Table().apply {
        background = if (isShowingQueue) style.rowSelected() else style.row()
        touchable = Touchable.enabled
        val change = style.text(if (isShowingQueue) "Back" else "Change", style.small, style.accent)
        val next = style.text("Next", style.small, style.muted)
        val size = style.touch * 0.62f
        add(next).pad(0f, 12f, 0f, 6f)
        val space = inner - next.prefWidth - change.prefWidth - 90f
        add(now.nextChips(state, (space / (size + 10f)).toInt().coerceAtLeast(1), size)).expandX().left()
        if (cityScreen.canCityBeChanged()) add(change).padRight(12f)
        onClick {
            isShowingQueue = !isShowingQueue
            bought = null
            pane.scrollY = 0f
            rebuild()
        }
    }

    private fun getTabs() = Table().apply {
        val width = inner / ProductionTab.entries.size
        for (entry in ProductionTab.entries) {
            val label = style.text(entry.label, style.small + 1, hideIcons = true)
            if (label.prefWidth > width - 12f) label.setFontScale(label.fontScaleX * (width - 12f) / label.prefWidth)
            val button = style.tab(label, entry == tab)
            button.onClick { select(entry) }
            add(button).width(width).height(style.touch - 4f)
        }
    }

    private fun getSections(tab: ProductionTab) =
        ProductionCatalog.getSections(options.orEmpty(), tab, cityView.getDisabledConstructions())

    //region Choices
    private fun fillChoices() {
        if (options == null) {
            list.add(style.text(Constants.loading)).pad(16f)
            return
        }
        val current = cityView.constructions.constructionQueue.firstOrNull()
        // A building in production can't be added again, and stands at the top. A unit can.
        val sections = getSections(tab).map { section -> section.title to section.options.filterNot { it.name == current && !actions.canAddToQueue(it.construction) } }
            .filter { it.second.isNotEmpty() }
        for ((title, options) in sections) {
            if (sections.size > 1) list.add(style.sectionHeader(title)).growX().row()
            for (option in options) list.add(getChoice(option)).width(inner).padBottom(2f).row()
        }
        if (sections.isEmpty()) list.add(style.wrapped("Nothing to choose here", color = style.muted)).width(inner - 32f).pad(16f)
    }

    private fun getChoice(option: BuildOption): Table {
        val construction = option.construction
        val canAdd = actions.canAddToQueue(construction)
        val place = cityView.constructions.constructionQueue.indexOf(option.name)
        val row = Table()
        row.background = style.row()
        val main = Table()
        main.touchable = Touchable.enabled
        val icon = if (place > 0) now.numbered(option.name, place + 1, style.icon) else ImageGetter.getConstructionPortrait(option.name, style.icon)
        if (option.rejection != null) icon.color.a = 0.5f
        main.add(icon).size(style.icon + if (place > 0) 6f else 0f).pad(6f, 8f, 6f, if (place > 0) 6f else 12f)

        val price = getPrice(construction)
        val infoWidth = style.touch * 0.85f
        val turnsWidth = style.touch * 0.95f
        val priceWidth = if (price != null) getPriceWidth(price) + 6f else 0f
        val width = inner - style.icon - 20f - infoWidth - priceWidth - if (option.turns != null) turnsWidth else 0f
        val texts = Table().left()
        val name = if (construction is PerpetualConstruction && construction != PerpetualConstruction.Idle) "Produce [${option.name}]" else option.name
        texts.add(style.fitted(name, style.body, width, if (option.rejection == null) Color.WHITE else style.muted)).minWidth(0f).maxWidth(width).left().row()
        val details = Table()
        when {
            construction is PerpetualConstruction -> details.add(style.text(cityView.getProductionTooltip(construction).trim(), style.small))
            option.isBlocked -> {}
            option.turns == null && construction is INonPerpetualConstruction -> details.add(style.text(getPurchaseText(construction), style.small))
            else -> {
                details.add(style.statChanges(option.change))
                details.add(style.resourceCosts(option.resources, option.rejection != null))
            }
        }
        // All of it or smaller, as a number that is cut off says something wrong
        details.pack()
        if (details.width > width) {
            details.isTransform = true
            details.setScale(width / details.width)
            val holder = com.badlogic.gdx.scenes.scene2d.Group()
            holder.setSize(width, details.height * width / details.width)
            holder.addActor(details)
            texts.add(com.badlogic.gdx.scenes.scene2d.ui.Container(holder).size(holder.width, holder.height)).left().row()
        } else if (details.width > 0f) texts.add(details).left().row()
        if (option.rejection != null)
            texts.add(style.wrapped(option.rejection.errorMessage, style.small, style.bad)).width(width).left()
        main.add(texts).width(width).left()
        if (option.turns != null) main.add(now.turnsBlock(option.turns, if (option.turns == 1) "turn" else "turns", turnsWidth - 4f, 30)).width(turnsWidth)
        row.add(main).growY().expandX().left()
        if (price != null) row.add(getPriceButton(construction, price, -1)).size(priceWidth - 6f, style.touch - 10f).padRight(6f)

        val info = Table()
        info.touchable = Touchable.enabled
        info.add(style.infoMark())
        row.add(info).width(infoWidth).growY().minHeight(style.touch)
        val showInfo = { cityScreen.panels!!.showConstruction(construction) }
        info.onClick { showInfo() }
        main.onRightClick { showInfo() }
        main.onClick(if (canAdd) UncivSound.Silent else UncivSound.Click) { if (canAdd) actions.addToQueue(construction) else showInfo() }
        return row
    }

    private fun getPurchaseText(construction: INonPerpetualConstruction) =
        Stat.statsUsableToBuy.filter { cityView.canBePurchasedWithStat(construction, it) }
            .joinToString(" / ") { "${cityView.constructions.getStatBuyCost(construction, it)?.tr()}${it.character}" }

    /** What a thing costs in gold, if it can be bought right now. What can't is explained on its card. */
    private fun getPrice(construction: IConstruction?): Int? {
        if (construction !is INonPerpetualConstruction || !cityScreen.canChangeState || cityView.isOnlyForPurchase(construction)) return null
        if (!cityView.canBePurchasedWithStat(construction, Stat.Gold)) return null
        val cost = cityView.constructions.getStatBuyCost(construction, Stat.Gold) ?: return null
        return cost.takeIf { cityView.constructions.isConstructionPurchaseAllowed(construction, Stat.Gold, it) }
    }

    private fun getPriceText(price: Int) = "${price.tr()}${Fonts.gold}"
    private fun getPriceWidth(price: Int) = (style.text(getPriceText(price)).prefWidth + 16f).coerceIn(style.touch * 1.1f, style.touch * 1.7f)

    private fun getPriceButton(construction: IConstruction, price: Int, queueIndex: Int): Actor {
        val button = style.textButton(getPriceText(price))
        val space = getPriceWidth(price) - 14f
        if (button.label.prefWidth > space) button.label.setFontScale(button.label.fontScaleX * space / button.label.prefWidth)
        button.labelCell.pad(0f)
        button.onClick {
            actions.selectedQueueEntry = queueIndex
            buyer.buyButtonOnClick(construction as INonPerpetualConstruction, Stat.Gold)
        }
        return button
    }
    //endregion

    //region Queue
    private fun fillQueue() {
        val queue = cityView.constructions.constructionQueue
        for ((index, name) in queue.withIndex()) list.add(getQueueRow(index, name, queue.lastIndex)).width(inner).padBottom(2f).row()
    }

    private fun getQueueRow(index: Int, name: String, lastIndex: Int): Table {
        val constructions = cityView.constructions
        val construction = constructions.getConstruction(name)
        val canChange = cityScreen.canCityBeChanged()
        val turnsWidth = style.touch * 0.95f
        val width = inner - style.icon - 26f - turnsWidth - if (!canChange) 0f else if (lastIndex > 0) 2 * style.touch else style.touch
        val row = Table()
        row.background = if (index == 0) style.rowSelected() else style.row()
        val main = Table()
        main.touchable = Touchable.enabled
        main.add(now.numbered(name, index + 1, style.icon)).size(style.icon + 6f).pad(6f, 8f, 6f, 8f)
        main.add(style.fitted(name, style.body, width)).minWidth(0f).width(width).left()
        if (construction is PerpetualConstruction) main.add(style.text(Fonts.infinity.toString(), color = style.muted)).width(turnsWidth).getActor().setAlignment(Align.center)
        else {
            val turns = constructions.turnsToConstruction(name, constructions.isFirstConstructionOfItsKind(index, name))
            main.add(now.turnsBlock(turns, if (turns == 1) "turn" else "turns", turnsWidth - 4f, 30)).width(turnsWidth)
        }
        main.onClick { actions.selectQueueEntry(index) }
        main.onRightClick { actions.selectQueueEntry(index) }
        row.add(main).growY().expandX().left()
        if (!canChange) return row
        // The first entry can only go down, all others go up: with one button per row every order can be made. The card has both.
        if (lastIndex > 0) {
            val move = Table()
            if (actions.canMove(index, isUp = index > 0)) {
                move.touchable = Touchable.enabled
                move.add(style.iconButton(style.arrow(if (index == 0) Align.bottom else Align.top, style.touch * 0.32f), style.touch * 0.32f)).grow().pad(4f)
                move.onClick { actions.moveQueueEntry(index, isUp = index > 0) }
            }
            row.add(move).size(style.touch)
        }
        val remove = Table()
        remove.touchable = Touchable.enabled
        remove.add(style.iconButton("OtherIcons/Close")).grow().pad(4f)
        remove.onClick { actions.removeFromQueue(index) }
        row.add(remove).size(style.touch)
        return row
    }
    //endregion
}
