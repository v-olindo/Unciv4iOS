package com.unciv.ui.screens.pickerscreens.techtree

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.tech.Technology
import com.unciv.models.translations.tr
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onChange
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.components.widgets.UncivTextField
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.basescreen.RecreateOnResize
import com.unciv.ui.screens.basescreen.UncivStage
import com.unciv.ui.screens.pickerscreens.TechPickerScreen
import com.unciv.ui.theme.ThemeStyles
import kotlin.math.max
import kotlin.math.min

/** The technology tree with a docked detail panel. See docs/ios-port/Tech-tree.md. */
class TechTreeScreen private constructor(
    private val civ: Civilization,
    centerOnTech: Technology?,
    restore: Restore? = null
) : BaseScreen(), RecreateOnResize, TechDetailPanel.Actions {

    companion object {
        /** The tech tree the player chose in the options */
        fun create(civ: Civilization, centerOnTech: Technology? = null): BaseScreen =
            if (UncivGame.Current.settings.classicPickerScreens) TechPickerScreen(civ, centerOnTech)
            else TechTreeScreen(civ, centerOnTech)

        private const val maxPanelWidth = 372f
        private const val barHeight = 72f
        private const val resultHeight = 64f
    }

    /** What survives turning the device */
    private class Restore(val selected: String?, val zoom: Float, val center: Vector2, val isQueueing: Boolean)

    private class SearchHit(val name: String, val replaces: String?, val icon: () -> com.badlogic.gdx.scenes.scene2d.Actor)

    private val model = TechTreeModel(civ)
    private val layout = TechTreeLayout(model.techs.map {
        TechTreeLayout.Tech(it.name, it.column!!.columnNumber, it.row, it.era(), it.prerequisites)
    })
    private val canvas = TechTreeCanvas(model, layout)
    private val treeView = TechTreeView(canvas)
    private val header = TechEraHeader(model, canvas, treeView)
    private val panel = TechDetailPanel(model, this)
    private val search by lazy(LazyThreadSafetyMode.NONE, ::buildSearch)

    private val root = Table()
    private val banner = Table()
    private val searchField = UncivTextField("Find a tech or what it unlocks")
    private val searchResults = Table()
    private val queueButton = "Queue".toTextButton()
    private val overviewButton = "Overview".toTextButton()

    private val isBesideTree = !isPortrait()
    private val panelWidth = min(maxPanelWidth, stage.width * 0.42f)
    /** On a 4:3 screen the buttons need more width than the tree gets beside the panel */
    private val isToolbarAcross = isBesideTree && stage.width - panelWidth < 640f
    private var isQueueing = restore?.isQueueing ?: false
    private var queueChanged = false
    private var selected: String? = null

    private val closeButton = Constants.close.toTextButton().apply {
        onActivation { leave() }
        keyShortcuts.add(KeyCharAndCode.BACK)
    }
    private val currentButton = "Current".toTextButton().apply {
        onClick { jumpToCurrent() }
    }

    init {
        root.setFillParent(true)
        stage.addActor(root)
        searchResults.touchable = Touchable.enabled
        searchResults.isVisible = false
        stage.addActor(searchResults)

        queueButton.onClick {
            isQueueing = !isQueueing
            updateBar()
            updateBanner()
            root.validate()
        }
        overviewButton.onClick {
            if (treeView.zoom < TechTreeCanvas.overviewZoom) treeView.animateZoomTo(1f, selected)
            else treeView.animateZoomTo(treeView.overviewZoom)
        }
        searchField.onChange { updateSearch() }

        treeView.onTap = ::tapped
        treeView.onLongPress = { tech ->
            SoundPlayer.play(UncivSound.Click)
            if (!model.isFreePick) queue(tech)
            select(tech)
        }
        keyShortcutsForCivilopedia()

        val initial = restore?.selected ?: (if (restore == null) centerOnTech ?: model.current else null)?.name
        arrange(initial)
        if (restore != null) {
            canvas.zoom = restore.zoom
            treeView.center = restore.center
        } else {
            val target = initial ?: model.techs.filter { model.stateOf(it.name) == TechTreeModel.State.Available }
                .minByOrNull { it.column!!.columnNumber }?.name
            if (target != null) treeView.show(target, center = true, immediately = true)
        }
        updateBar()
    }

    override fun getCivilopediaRuleset() = model.ruleset

    override fun recreate() = TechTreeScreen(civ, null, Restore(selected, canvas.zoom, treeView.center, isQueueing)).also {
        it.queueChanged = queueChanged
    }

    private fun keyShortcutsForCivilopedia() = globalShortcuts.add(KeyboardBinding.Civilopedia) {
        selected?.let { openCivilopedia(model.ruleset.technologies[it]!!.makeLink()) }
    }

    //region Building

    private fun arrange(newSelection: String?) {
        val hadPanel = selected != null
        val isFirst = !root.hasChildren()
        selected = newSelection
        canvas.selected = newSelection
        if (isFirst || hadPanel != (newSelection != null)) {
            root.clearChildren()
            val tree = Table()
            if (isToolbarAcross) root.add(toolbar()).growX().height(barHeight).colspan(if (newSelection == null) 1 else 2).row()
            else tree.add(toolbar()).growX().height(barHeight).row()
            tree.add(banner).growX().row()
            tree.add(header).growX().row()
            tree.add(treeView).grow()
            root.add(tree).grow()
            if (newSelection != null) {
                if (isBesideTree) root.add(panel).width(panelWidth).growY()
                else {
                    root.row()
                    root.add(panel).growX().height(stage.height * 0.44f)
                }
            }
        }
        updateBanner()
        if (newSelection != null) panel.show(newSelection, if (isBesideTree) panelWidth else stage.width)
        root.validate()
    }

    private fun toolbar(): Table {
        val bar = Table()
        bar.defaults().height(barHeight - 4f).pad(2f)
        bar.add(closeButton)
        bar.add(searchField).growX().minWidth(80f)
        if (!model.isFreePick && model.canChange) bar.add(queueButton)
        bar.add(overviewButton)
        bar.add(currentButton)
        return bar
    }

    private fun updateBar() {
        // A pressed look is what tells a switch from a button
        val style = TextButton.TextButtonStyle(skin.get(TextButton.TextButtonStyle::class.java))
        if (isQueueing) {
            style.up = style.down
            style.fontColor = ThemeStyles.headingColor
        }
        queueButton.style = style
        queueButton.setText((if (isQueueing) "Queueing" else "Queue").tr())
    }

    private fun updateBanner() {
        val text = when {
            !model.canChange -> null
            model.isFreePick -> "Choose a free technology"
            isQueueing -> "Tap technologies to add them to the queue"
            model.queue.isEmpty() && model.techs.any { model.stateOf(it.name) == TechTreeModel.State.Available } -> "Choose what to research"
            else -> null
        }
        banner.clearChildren()
        banner.background = null
        if (text == null) return
        banner.background = skinStrings.getUiBackground("TechPickerScreen/Banner", skinStrings.roundedEdgeRectangleSmallShape, Color.WHITE)
        banner.add(text.toLabel(ThemeStyles.textColorOn("TechPickerScreen/Banner", Color.BLACK), 20, Align.center)).pad(0f, 8f, 0f, 8f)
    }

    //endregion
    //region Tree

    private fun tapped(tech: String?, count: Int) {
        if (closeSearch()) return
        if (tech == null) {
            if (selected != null) arrange(null)
            return
        }
        SoundPlayer.play(UncivSound.Click)
        if (civ.gameInfo.gameParameters.godMode && model.canChange && !model.isFreePick && tech == selected && !model.isDone(tech)) {
            model.grant(tech)
            changed()
            return
        }
        if (count == 2 && tech == selected && !isQueueing) {
            if (model.isFreePick) takeFree(tech) else research(tech)
            return
        }
        if (isQueueing) queue(tech)
        select(tech)
    }

    private fun select(tech: String, center: Boolean = false) {
        arrange(tech)
        treeView.show(tech, center)
    }

    /** The queue or the known techs are different now */
    private fun changed() {
        canvas.update()
        updateBanner()
        selected?.let { panel.show(it, if (isBesideTree) panelWidth else stage.width) }
        root.validate()
    }

    private fun queue(tech: String) {
        if (!model.addToQueue(tech)) return
        queueChanged = true
        changed()
    }

    private fun jumpToCurrent() {
        closeSearch()
        val tech = model.current?.name
            ?: model.techs.firstOrNull { model.stateOf(it.name) == TechTreeModel.State.Available }?.name ?: return
        if (treeView.zoom < TechTreeCanvas.overviewZoom) treeView.zoomTo(1f)
        select(tech, center = true)
    }

    //endregion
    //region Actions of the panel

    override fun research(tech: String) {
        if (!model.canChange) return
        if (model.orderOf(tech) != 1 && model.research(tech)) queueChanged = true
        leave()
    }

    override fun toggleQueued(tech: String) {
        if (model.orderOf(tech) == null) queue(tech)
        else if (model.removeFromQueue(tech)) {
            queueChanged = true
            changed()
        }
    }

    override fun takeFree(tech: String) {
        if (!model.takeFree(tech)) return
        queueChanged = true
        leave()
    }

    override fun goTo(tech: String) = select(tech, center = true)

    private fun leave() {
        if (queueChanged) {
            model.applyOverflow()
            game.settings.addCompletedTutorialTask("Pick technology")
        }
        Gdx.input.setOnscreenKeyboardVisible(false)
        game.popScreen()
    }

    //endregion
    //region Search

    private fun buildSearch(): TechSearch<SearchHit> {
        fun terms(names: List<String>) = names + names.map { it.tr(hideIcons = true) }
        val entries = ArrayList<TechSearch.Entry<SearchHit>>()
        for (tech in model.techs) {
            entries += TechSearch.Entry(SearchHit(tech.name, null) { ImageGetter.getTechIconPortrait(tech.name, 44f) },
                tech.name, true, terms(listOf(tech.name)))
            for (unlock in model.unlocks[tech.name]) if (unlock.kind != TechUnlock.Kind.Obsolete)
                entries += TechSearch.Entry(SearchHit(unlock.name, unlock.aliases.firstOrNull()) { unlock.createIcon(44f) },
                    tech.name, false, terms(listOf(unlock.name) + unlock.aliases))
        }
        return TechSearch(entries)
    }

    private fun updateSearch() {
        val hits = search.find(searchField.text)
        canvas.matches = if (searchField.text.isBlank()) null else hits.mapTo(HashSet()) { it.tech }
        searchResults.clearChildren()
        searchResults.isVisible = searchField.text.isNotBlank()
        if (!searchResults.isVisible) return

        val list = Table()
        val width = max(searchField.width, min(420f, stage.width - 16f))
        if (hits.isEmpty()) list.add("Nothing found".toLabel()).pad(20f)
        for (hit in hits.take(30)) {
            val row = Table().left()
            row.background = skinStrings.getUiBackground("CivilopediaScreen/EntryButton", tintColor = Color(0.1f, 0.2f, 0.22f, 1f))
            row.touchable = Touchable.enabled
            row.add(hit.item.icon()).size(46f).pad(4f, 8f, 4f, 10f)
            val names = Table().left()
            names.defaults().left()
            names.add(hit.item.name.toLabel(fontSize = 20, hideIcons = true).apply { setEllipsis(true) }).width(width - 90f).row()
            val note = "{${hit.tech}}" + if (hit.item.replaces == null) "" else " · {Replaces [${hit.item.replaces}]}"
            if (!hit.isTech) names.add(note.toLabel(skinStrings.getNamedColor("text-muted", Color.LIGHT_GRAY), 16, hideIcons = true))
            row.add(names).growX()
            row.onClick {
                closeSearch()
                if (treeView.zoom < TechTreeCanvas.overviewZoom) treeView.zoomTo(1f)
                select(hit.tech, center = true)
            }
            list.add(row).width(width - 12f).height(resultHeight).row()
        }
        val scroll = AutoScrollPane(list.top())
        scroll.setOverscroll(false, false)
        scroll.setScrollingDisabled(true, false)
        searchResults.background = skinStrings.getUiBackground("General/List", tintColor = Color(0.05f, 0.1f, 0.12f, 1f))
        searchResults.add(scroll).grow()

        // Below the field, above the on-screen keyboard
        val corner = searchField.localToStageCoordinates(Vector2(0f, 0f))
        val bottom = (stage as UncivStage).lastKnownVisibleArea.y
        val wanted = max(1, min(30, hits.size)) * resultHeight + 16f
        val height = min(wanted, max(corner.y - bottom - 8f, 2 * resultHeight))
        searchResults.setBounds(min(corner.x, stage.width - width - 8f), corner.y - height - 2f, width, height)
        searchResults.toFront()
    }

    /** @return whether there was something to close */
    private fun closeSearch(): Boolean {
        val wasOpen = searchResults.isVisible
        searchResults.isVisible = false
        canvas.matches = null
        if (searchField.text.isNotEmpty()) searchField.text = ""
        if (stage.keyboardFocus === searchField) stage.keyboardFocus = null
        Gdx.input.setOnscreenKeyboardVisible(false)
        return wasOpen
    }

    //endregion
}
