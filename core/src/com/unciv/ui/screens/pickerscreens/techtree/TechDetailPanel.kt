package com.unciv.ui.screens.pickerscreens.techtree

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.UncivSound
import com.unciv.models.ruleset.tech.Technology
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.isEnabled
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import kotlin.math.max

/** Everything about the selected technology, docked beside or below the tree */
class TechDetailPanel(private val model: TechTreeModel, private val actions: Actions) : Table() {
    interface Actions {
        fun research(tech: String)
        fun toggleQueued(tech: String)
        fun takeFree(tech: String)
        fun goTo(tech: String)
        fun openCivilopedia(link: String)
    }

    private val muted = BaseScreen.skinStrings.getNamedColor("text-muted", Color.LIGHT_GRAY)
    private val brass = BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD)
    private val ground = BaseScreen.skinStrings.getNamedColor("ink-850", Color.BLACK)
    private val dot = ImageGetter.getWhiteDotDrawable().region
    private val content = Table().top().left()
    private val scroll = AutoScrollPane(content)
    private var textWidth = 0f
    private var shown: String? = null

    init {
        background = BaseScreen.skinStrings.getUiBackground("TechPickerScreen/DetailPanel",
            BaseScreen.skinStrings.roundedEdgeRectangleShape, Color(0.05f, 0.12f, 0.14f, 1f))
        touchable = Touchable.enabled
        scroll.setOverscroll(false, false)
        scroll.setScrollingDisabled(true, false)
        scroll.setFadeScrollBars(false)
    }

    /** The background lets a little through, which is distracting with techs below */
    override fun drawBackground(batch: Batch, parentAlpha: Float, x: Float, y: Float) {
        batch.setColor(ground.r, ground.g, ground.b, parentAlpha)
        batch.draw(dot, x + 4f, y + 4f, width - 8f, height - 8f)
        super.drawBackground(batch, parentAlpha, x, y)
    }

    /** @param width of this panel, which wrapping text needs to know */
    fun show(techName: String, width: Float) {
        val tech = model.ruleset.technologies[techName] ?: return
        val innerWidth = width - padLeft - padRight - 16f
        textWidth = innerWidth - 12f  // scroll bar

        clearChildren()
        add(header(tech, innerWidth)).growX().pad(4f, 8f, 4f, 8f).row()
        add(ImageGetter.getWhiteDot().apply { color = ThemeStyles.lineColor(Color.WHITE) }).height(1f).growX().pad(2f, 8f, 2f, 8f).row()

        content.clearChildren()
        addUnlocks(tech)
        addNeighbours("Requires", tech.prerequisites.toList())
        addNeighbours("Leads to", model.leadsTo(techName))
        addQuote(tech)
        add(scroll).grow().pad(0f, 8f, 0f, 8f).row()
        add(buttons(tech, innerWidth)).growX().pad(6f, 8f, 6f, 8f)

        if (shown != techName) {
            validate()
            scroll.scrollY = 0f
            scroll.updateVisualScroll()
        }
        shown = techName
    }

    private fun wrapped(text: String, color: Color = Color.WHITE, size: Int = 18): Label =
        Label(text, "".toLabel(color, size).style).apply {
            setFontScale("".toLabel(fontSize = size).fontScaleX)
            wrap = true
        }

    //region Header

    private fun header(tech: Technology, width: Float): Table {
        val table = Table()
        val titles = Table().left()
        val titleWidth = width - 60f - 12f - 72f - 8f
        titles.defaults().left()
        val name = tech.name.tr(hideIcons = true)
        val title = wrapped(name, size = 26)
        // Labels break words that don't fit
        val longest = name.split(' ').maxOf { it.toLabel(fontSize = 26, hideIcons = true).prefWidth }
        if (longest > titleWidth) title.setFontScale(title.fontScaleX * titleWidth / (longest + 1f))
        titles.add(title).width(titleWidth).row()
        titles.add(wrapped(tech.era().tr(hideIcons = true) + " · " + model.stateOf(tech.name).title.tr(), muted, 16)).width(titleWidth)
        table.add(ImageGetter.getTechIconPortrait(tech.name, 58f)).size(60f).padRight(12f)
        table.add(titles).growX()
        val pedia = "?".toTextButton()
        pedia.onClick { actions.openCivilopedia(tech.makeLink()) }
        table.add(pedia).size(72f).padLeft(8f).row()
        if (!model.isDone(tech.name)) table.add(cost(tech.name, width)).colspan(3).growX().padTop(4f)
        return table
    }

    private fun cost(tech: String, width: Float): Table {
        val table = Table()
        val progress = model.progress(tech)
        val cost = model.cost(tech)
        val amount = if (progress > 0) "${progress.tr()}/${cost.tr()}" else cost.tr()
        table.add(wrapped("$amount${Fonts.science}").apply { wrap = false }).left().expandX()
        val path = model.pathTo(tech)
        val turns = if (path.size > 1 && model.orderOf(tech) == null) "[${path.size}] technologies".tr() + ", " + model.turnsFor(path) else model.turnsText(tech)
        table.add(wrapped(turns).apply { wrap = false }).right().row()
        table.add(ImageGetter.ProgressBar(width, 6f, false)
            .setBackground(BaseScreen.skinStrings.getNamedColor("ink-950", Color.BLACK))
            .setProgress(BaseScreen.skinStrings.getNamedColor("brass-400", Color.GOLD), progress / max(1, cost).toFloat()))
            .colspan(2).padTop(4f)
        return table
    }

    //endregion
    //region List

    private fun addTitle(title: String) {
        content.add(title.toLabel(brass, 18)).left().padTop(10f).padBottom(2f).row()
    }

    private fun addRow(icon: Actor, name: String, description: String, action: (() -> Unit)?) {
        val row = Table().left()
        val width = textWidth - 40f - 10f
        val texts = Table()
        texts.defaults().left()
        texts.add(wrapped(name)).width(width).row()
        if (description.isNotBlank()) texts.add(wrapped(description, muted, 15)).width(width)
        row.add(icon).size(40f).top().padRight(10f).padTop(2f)
        row.add(texts).top()
        if (action != null) {
            row.touchable = Touchable.enabled
            row.onClick { action() }
        }
        content.add(row).left().minHeight(72f).padTop(4f).padBottom(2f).row()
    }

    private fun addUnlocks(tech: Technology) {
        for ((kind, unlocks) in model.unlocks[tech.name].groupBy { it.kind }) {
            addTitle(kind.title)
            for (unlock in unlocks)
                addRow(unlock.createIcon(38f), unlock.name.tr(hideIcons = true), unlock.description,
                    if (unlock.link.isEmpty()) null else ({ actions.openCivilopedia(unlock.link) }))
        }
    }

    private fun addNeighbours(title: String, techs: List<String>) {
        if (techs.isEmpty()) return
        addTitle(title)
        for (tech in techs) {
            if (tech !in model.ruleset.technologies) continue
            addRow(ImageGetter.getTechIconPortrait(tech, 38f), tech.tr(hideIcons = true), model.stateOf(tech).title.tr()) { actions.goTo(tech) }
        }
    }

    private fun addQuote(tech: Technology) {
        // Some techs, like Future Tech, only have a text for the Civilopedia
        val texts = tech.civilopediaText.filter { it.text.isNotEmpty() && it.header == 0 }.map { it.text.tr() } +
            listOf(tech.quote).filter { it.isNotBlank() }.map { it.tr() }
        for (text in texts) content.add(wrapped(text, muted, 16)).width(textWidth).left().padTop(14f).padBottom(6f).row()
    }

    //endregion

    private fun buttons(tech: Technology, width: Float): Table {
        val name = tech.name
        val table = Table()
        fun note(text: String) = table.add(wrapped(text, muted, 16).apply { setAlignment(Align.center) })
            .width(width).colspan(2).padBottom(4f).row()

        if (model.isFreePick) {
            if (model.isDone(name)) return table
            val take = "Take free tech".toTextButton()
            ThemeStyles.setPrimary(take, Color.GREEN)
            take.onClick(UncivSound.Paper) { actions.takeFree(name) }
            take.isEnabled = model.canTakeFree(name)
            if (!take.isEnabled && model.canChange) note("Research what it requires first".tr())
            table.add(take).growX()
            return table
        }

        if (model.isDone(name)) return table
        val blocked = model.blockedReason(name)
        if (blocked != null) note(blocked)
        val isPossible = model.canChange && blocked == null && model.pathTo(name).isNotEmpty()

        val order = model.orderOf(name)
        if (model.queue.isNotEmpty()) {
            val queue = (if (order != null) "Remove from queue" else "Add to queue").toTextButton()
            queue.label.wrap = true
            queue.onClick { actions.toggleQueued(name) }
            queue.isEnabled = isPossible || order != null && model.canChange
            table.add(queue).width((width - 8f) * 0.48f).growY().padRight(8f)
        }
        val isCurrent = order == 1
        val research = (if (isCurrent) "Researching" else "Research").toTextButton()
        ThemeStyles.setPrimary(research, Color.GREEN)
        research.onClick(UncivSound.Paper) { actions.research(name) }
        research.isEnabled = isPossible && !isCurrent  // that would only drop the rest of the queue
        table.add(research).grow().minHeight(72f)
        return table
    }
}
