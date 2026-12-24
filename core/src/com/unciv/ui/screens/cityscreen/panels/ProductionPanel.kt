package com.unciv.ui.screens.cityscreen.panels

import com.unciv.ui.theme.PanelStyle
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.utils.Concurrency
import com.unciv.utils.launchOnGLThread

/**
 *  What the city builds now, its queue, and everything it could build.
 *
 *  The upper part never changes height. The list below shows either the choices or, after a tap on the queue strip,
 *  the queue with its controls.
 */
class ProductionPanel(private val cityScreen: CityScreen, private val style: PanelStyle) : Table() {
    private companion object {
        /** Remembered for the duration of one app run, so going through all cities stays on the same tab */
        var lastTab = ProductionTab.Buildings
    }

    private val cityView get() = cityScreen.cityView

    private val currentTable = Table()
    private val queueStrip = Table()
    private val tabsTable = Table()
    private val list = Table()
    private val listPane = style.scroll(list)

    private var tab = lastTab
    private var isShowingQueue = false
    private var options: List<BuildOption>? = null
    /** Guards against an older calculation finishing last */
    private var optionsRequest = 0
    private var contentWidth = 0f

    /** Position in the queue of the construction shown on the card, -1 if it isn't from the queue */
    var selectedQueueEntry = -1

    init {
        blocksMap()
        background = style.panel()
        touchable = Touchable.enabled
    }

    fun layoutFor(width: Float, height: Float) {
        clearChildren()
        setSize(width, height)
        contentWidth = width - padLeft - padRight
        val headHeight = style.touch + 8f
        if (style.isPortrait) {
            val head = Table()
            head.add(currentTable).width(contentWidth / 2).height(headHeight)
            head.add(queueStrip).width(contentWidth / 2).height(headHeight)
            add(head).row()
        } else {
            add(currentTable).width(contentWidth).height(headHeight).row()
            add(queueStrip).width(contentWidth).height(style.touch).row()
        }
        add(tabsTable).width(contentWidth).height(style.touch).padTop(4f).row()
        add(listPane).width(contentWidth).grow()
        validate()
    }

    fun update() {
        val queue = cityView.constructions.constructionQueue
        if (selectedQueueEntry > queue.lastIndex) selectedQueueEntry = -1
        updateCurrent(queue)
        updateQueueStrip(queue)
        updateTabs()
        if (isShowingQueue) fillQueue(queue)
        else if (options != null) fillChoices() // The marks for the selection. New numbers follow.
        else {
            list.clear()
            list.add(style.text(Constants.loading)).pad(16f)
        }
        requestOptions()
    }

    private fun requestOptions() {
        val request = ++optionsRequest
        Concurrency.run("City production - ${cityView.name}") {
            val getOptions = { ProductionCatalog.getOptions(cityView.getCity()) }
            // Uniques can change while they are read here. Rare and short, so a second run will do.
            val newOptions = try { getOptions() } catch (_: Exception) { getOptions() }
            launchOnGLThread {
                if (request != optionsRequest || stage == null) return@launchOnGLThread
                val isFirst = options == null
                options = newOptions
                if (isFirst) chooseTabWithContent(newOptions)
                updateTabs()
                if (!isShowingQueue) fillChoices()
            }
        }
    }

    private fun chooseTabWithContent(options: List<BuildOption>) {
        val disabled = cityView.getDisabledConstructions()
        if (ProductionCatalog.getSections(options, tab, disabled).isNotEmpty()) return
        tab = ProductionTab.entries.firstOrNull { ProductionCatalog.getSections(options, it, disabled).isNotEmpty() } ?: tab
    }

    //region Head
    private fun updateCurrent(queue: List<String>) {
        currentTable.clear()
        currentTable.clearListeners()
        currentTable.touchable = Touchable.enabled
        val name = queue.firstOrNull()?.takeIf { it.isNotEmpty() }
        currentTable.background = if (name != null && selectedQueueEntry == 0) style.rowSelected() else null
        if (name == null) {
            currentTable.add(style.wrapped("Pick a construction", color = style.accent)).growX().pad(style.gap)
            return
        }
        val construction = cityView.constructions.getConstruction(name)
        currentTable.add(ImageGetter.getConstructionPortrait(name, style.icon + 8f)).size(style.icon + 8f).pad(4f, 6f, 4f, 10f)
        val texts = Table()
        texts.add(style.ellipsis(name)).minWidth(0f).growX().left().row()
        if (construction is INonPerpetualConstruction) {
            val cost = cityView.getConstructionProductionCost(construction)
            val share = cityView.constructions.getWorkDone(name) / cost.coerceAtLeast(1).toFloat()
            val columnWidth = (if (style.isPortrait) contentWidth / 2 else contentWidth) - style.icon - 32f
            val barWidth = columnWidth - 74f
            val line = Table()
            line.add(style.bar(barWidth, 10f, share, style.accent)).size(barWidth, 10f).padRight(8f)
            line.add(style.text(getTurnsText(cityView.constructions.turnsToConstruction(name)))).expandX().left()
            texts.add(line).growX().left()
        } else texts.add(style.text(Fonts.infinity.toString(), color = style.muted)).left()
        currentTable.add(texts).growX().minWidth(0f)
        currentTable.onClick { selectQueueEntry(0) }
    }

    private fun getTurnsText(turns: Int) = turns.tr() + "\u2009" + Fonts.turn

    private fun updateQueueStrip(queue: List<String>) {
        queueStrip.clear()
        queueStrip.clearListeners()
        queueStrip.touchable = Touchable.enabled
        queueStrip.background = if (isShowingQueue) style.rowSelected() else style.row()
        val waiting = queue.drop(1)
        if (waiting.isEmpty())
            queueStrip.add(style.text(
                if (isShowingQueue) "Queue" else if (queue.isEmpty()) "Queue empty" else "Nothing queued after it",
                color = style.muted)).expandX().left().padLeft(12f)
        else {
            val iconSize = style.icon - 6f
            val width = if (style.isPortrait) contentWidth / 2 else contentWidth
            val fitting = ((width - 90f) / (iconSize + 6f)).toInt().coerceAtLeast(1)
            queueStrip.add().width(6f)
            for (name in waiting.take(fitting))
                queueStrip.add(ImageGetter.getConstructionPortrait(name, iconSize)).size(iconSize).pad(3f)
            if (waiting.size > fitting)
                queueStrip.add(style.text("+" + (waiting.size - fitting).tr(), color = style.muted)).padLeft(4f)
            queueStrip.add().growX()
        }
        queueStrip.add(style.arrow(if (isShowingQueue) Align.top else Align.bottom, 20f)).padRight(14f)
        queueStrip.onClick {
            isShowingQueue = !isShowingQueue
            listPane.scrollY = 0f
            refreshList()
        }
    }

    private fun refreshList() {
        updateQueueStrip(cityView.constructions.constructionQueue)
        updateTabs()
        if (isShowingQueue) fillQueue(cityView.constructions.constructionQueue) else fillChoices()
    }

    private fun updateTabs() {
        tabsTable.clear()
        val width = contentWidth / ProductionTab.entries.size
        for (entry in ProductionTab.entries) {
            val label = style.text(entry.label, style.small + 1, hideIcons = true)
            // Long translations shrink rather than push the other tabs
            val available = width - 12f
            if (label.prefWidth > available) label.setFontScale(label.fontScaleX * available / label.prefWidth)
            val button = style.tab(label, entry == tab && !isShowingQueue)
            val select = {
                tab = entry
                lastTab = entry
                isShowingQueue = false
                listPane.scrollY = 0f
                refreshList()
            }
            button.onActivation(binding = when (entry) {
                ProductionTab.Units -> KeyboardBinding.BuildUnits
                ProductionTab.Buildings -> KeyboardBinding.BuildBuildings
                ProductionTab.Wonders -> KeyboardBinding.BuildWonders
                ProductionTab.Other -> KeyboardBinding.BuildOther
            }) { select() }
            if (entry == ProductionTab.Wonders) button.keyShortcuts.add(KeyboardBinding.BuildNationalWonders)
            if (entry == ProductionTab.Other) button.keyShortcuts.add(KeyboardBinding.BuildDisabled)
            tabsTable.add(button).width(width).height(style.touch - 6f)
        }
    }
    //endregion

    //region Choices
    private fun fillChoices() {
        val options = options ?: return
        val scrollY = listPane.scrollY
        list.clear()
        val sections = ProductionCatalog.getSections(options, tab, cityView.getDisabledConstructions())
        for (section in sections) {
            if (sections.size > 1) list.add(style.sectionHeader(section.title)).growX().row()
            for (option in section.options) list.add(getChoice(option)).growX().padBottom(2f).row()
        }
        if (sections.isEmpty()) list.add(style.text("None", color = style.muted)).pad(16f)
        restoreScroll(scrollY)
    }

    private fun restoreScroll(scrollY: Float) {
        list.invalidateHierarchy()
        listPane.validate()
        listPane.scrollY = scrollY
        listPane.updateVisualScroll()
    }

    private fun getChoice(option: BuildOption): Table {
        val construction = option.construction
        val isSelected = cityScreen.selectedConstruction == construction
        val canAdd = canAddToQueue(construction)
        val row = Table()
        row.background = if (isSelected) style.rowSelected() else style.row()

        val icon = ImageGetter.getConstructionPortrait(option.name, style.icon)
        if (option.rejection != null) icon.color.a = 0.5f
        val main = Table()
        main.touchable = Touchable.enabled
        main.add(icon).size(style.icon).pad(5f, 8f, 5f, 10f)

        val texts = Table()
        val title = Table()
        val name = if (construction is PerpetualConstruction && construction != PerpetualConstruction.Idle)
            "Produce [${option.name}]" else option.name
        title.add(style.ellipsis(name, color = if (option.rejection == null) Color.WHITE else style.muted)).minWidth(0f).left()
        if (option.timesQueued > 0) title.add(getQueuedMark(option)).padLeft(8f)
        title.add().growX()
        texts.add(title).growX().left().row()

        val details = Table()
        if (option.isBlocked)
            details.add(style.wrapped(option.rejection!!.errorMessage, style.small, style.bad)).growX().left()
        else {
            if (option.turns != null) details.add(style.text(getTurnsText(option.turns), style.small)).padRight(12f)
            if (construction is PerpetualConstruction)
                details.add(style.text(cityView.getProductionTooltip(construction).trim(), style.small)).left()
            if (option.turns == null && construction is INonPerpetualConstruction)
                details.add(style.text(getPurchaseText(construction), style.small)).left()
            details.add(style.statChanges(option.change)).left()
            details.add(style.resourceCosts(option.resources, option.rejection != null)).left()
            details.add().growX()
        }
        texts.add(details).growX().left().row()
        // What it would cost and do is still worth knowing when only resources are missing
        if (option.rejection != null && !option.isBlocked)
            texts.add(style.wrapped(option.rejection.errorMessage, style.small, style.bad)).growX().left()
        main.add(texts).growX().minWidth(0f)
        row.add(main).grow().minWidth(0f)

        val info = Table()
        info.touchable = Touchable.enabled
        info.add(style.infoMark())
        row.add(info).width(style.touch).growY().minHeight(style.touch)

        val showInfo = { cityScreen.panels!!.showConstruction(construction) }
        info.onClick { showInfo() }
        main.onRightClick { showInfo() }
        main.onClick(if (canAdd) UncivSound.Silent else UncivSound.Click) {
            if (canAdd) addToQueue(construction) else showInfo()
        }
        return row
    }
    //endregion

    private fun getQueuedMark(option: BuildOption): Actor {
        if (option.timesQueued > 1) return style.text("\u00D7" + option.timesQueued.tr(), style.small, style.accent)
        return ImageGetter.getImage("OtherIcons/Checkmark").apply { color = style.accent; setSize(style.small.toFloat(), style.small.toFloat()) }
    }

    private fun getPurchaseText(construction: INonPerpetualConstruction) =
        Stat.statsUsableToBuy.filter { cityView.canBePurchasedWithStat(construction, it) }
            .joinToString(" / ") { "${cityView.constructions.getStatBuyCost(construction, it)?.tr()}${it.character}" }

    //region Queue
    private fun fillQueue(queue: List<String>) {
        val scrollY = listPane.scrollY
        list.clear()
        if (queue.isEmpty() || queue.first().isEmpty())
            list.add(style.text("Queue empty", color = style.muted)).pad(16f)
        else for ((index, name) in queue.withIndex())
            list.add(getQueueRow(index, name, queue.lastIndex)).growX().padBottom(2f).row()
        restoreScroll(scrollY)
    }

    private fun getQueueRow(index: Int, name: String, lastIndex: Int): Table {
        val constructions = cityView.constructions
        val construction = constructions.getConstruction(name)
        val row = Table()
        row.background = if (selectedQueueEntry == index) style.rowSelected() else style.row()

        val main = Table()
        main.touchable = Touchable.enabled
        main.add(ImageGetter.getConstructionPortrait(name, style.icon)).size(style.icon).pad(5f, 8f, 5f, 10f)
        val texts = Table()
        texts.add(style.ellipsis(name)).minWidth(0f).growX().left().row()
        val turns = if (construction is PerpetualConstruction) Fonts.infinity.toString()
            else getTurnsText(constructions.turnsToConstruction(name, constructions.isFirstConstructionOfItsKind(index, name)))
        texts.add(style.text(turns, style.small)).left()
        main.add(texts).growX().minWidth(0f)
        main.onClick { selectQueueEntry(index) }
        main.onRightClick { selectQueueEntry(index) }
        row.add(main).grow().minWidth(0f)

        if (!cityScreen.canCityBeChanged()) return row
        // The first entry can only go down, all others go up: with one button per row every order can be made
        // The card has both.
        if (lastIndex > 0) {
            val move = Table()
            if (canMove(index, isUp = index > 0)) {
                move.touchable = Touchable.enabled
                move.add(style.iconButton(style.arrow(if (index == 0) Align.bottom else Align.top, style.touch * 0.32f), style.touch * 0.32f)).grow().pad(4f)
                move.onActivation(binding = if (selectedQueueEntry != index) KeyboardBinding.None
                    else if (index == 0) KeyboardBinding.LowerPriority else KeyboardBinding.RaisePriority
                ) { moveQueueEntry(index, isUp = index > 0) }
            }
            row.add(move).size(style.touch)
        }
        val remove = Table()
        remove.touchable = Touchable.enabled
        remove.add(style.iconButton("OtherIcons/Close")).grow().pad(4f)
        remove.onClick { removeFromQueue(index) }
        row.add(remove).size(style.touch)
        return row
    }

    fun canMove(index: Int, isUp: Boolean): Boolean {
        val constructions = cityView.constructions
        val queue = constructions.constructionQueue
        val other = if (isUp) index - 1 else index + 1
        // "Produce gold" and the like stay at the end
        return index in queue.indices && other in queue.indices
            && constructions.getConstruction(queue[maxOf(index, other)]) !is PerpetualConstruction
    }

    fun moveQueueEntry(index: Int, isUp: Boolean) {
        val newIndex = (if (isUp) cityView.tryRaisePriority(index) else cityView.tryLowerPriority(index)) ?: return
        // The card keeps showing the same construction
        selectedQueueEntry = QueueSelection.afterSwap(selectedQueueEntry, index, newIndex)
        afterQueueChange()
    }

    fun removeFromQueue(index: Int) {
        if (!cityView.tryRemoveFromQueue(index, false)) return
        if (selectedQueueEntry == index) cityScreen.clearSelection()
        selectedQueueEntry = QueueSelection.afterRemoval(selectedQueueEntry, index)
        afterQueueChange()
    }

    /** What can be hurried or built may influence where citizens should work */
    private fun afterQueueChange() {
        cityView.tryReassignPopulation()
        update()
        cityScreen.updateAsync()
    }

    private fun selectQueueEntry(index: Int) {
        if (selectedQueueEntry == index) {
            selectedQueueEntry = -1
            cityScreen.clearSelection()
        } else {
            cityScreen.selectConstructionFromQueue(index)
            selectedQueueEntry = index
        }
        cityScreen.panels!!.updateSelection()
    }
    //endregion

    fun canAddToQueue(construction: IConstruction): Boolean {
        val constructions = cityView.constructions
        return cityScreen.canCityBeChanged()
            && !constructions.isQueueFull()
            && constructions.isBuildable(construction)
            && !(construction is PerpetualConstruction && constructions.isBeingConstructedOrEnqueued(construction.name))
            && !(construction is Building && constructions.isBeingConstructedOrEnqueued(construction.name))
    }

    /** Why something that could be built can't be added, or `null` if that is obvious or said elsewhere */
    fun getAddRejection(construction: IConstruction): String? = when {
        !cityView.constructions.isBuildable(construction) -> null
        cityView.isPuppet() -> "Puppets decide themselves what they build. Annex the city first."
        cityView.constructions.isQueueFull() -> "The queue is full."
        else -> null
    }

    fun addToQueue(construction: IConstruction) {
        // The list may be older than the state
        if (!canAddToQueue(construction)) return
        if (construction is Building && construction.hasCreateOneImprovementUnique()) {
            cityScreen.startPickTileForCreatesOneImprovement(construction, Stat.Gold, false)
            return
        }
        cityScreen.stopPickTileForCreatesOneImprovement()
        SoundPlayer.play(getSound(construction))
        cityView.tryAddToQueue(construction.name)
        if (cityView.constructions.constructionQueue.first() == construction.name) cityView.tryReassignPopulation()
        cityScreen.game.settings.addCompletedTutorialTask("Pick construction")
        options = options?.map { if (it.construction == construction) it.queuedOnceMore() else it }
        update()
        cityScreen.updateAsync()
    }

    private fun getSound(construction: IConstruction) = when (construction) {
        is Building -> UncivSound.Construction
        is BaseUnit -> UncivSound.Promote
        PerpetualConstruction.Gold -> UncivSound.Coin
        PerpetualConstruction.Science -> UncivSound.Paper
        PerpetualConstruction.Culture -> UncivSound.Policy
        PerpetualConstruction.Faith -> UncivSound.Choir
        else -> UncivSound.Click
    }

    /** Shows the selection without recalculating anything */
    fun updateMarks() {
        updateCurrent(cityView.constructions.constructionQueue)
        refreshList()
    }
}
