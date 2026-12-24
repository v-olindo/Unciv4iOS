package com.unciv.ui.screens.overviewscreen

import com.unciv.ui.components.extensions.widenTouch
import com.badlogic.gdx.graphics.Color
import com.unciv.ui.popups.Popup
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.translations.tr
import com.unciv.ui.components.ISortableGridContentProvider
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.setFontSize
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.SortableGrid
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.view.CivView
import java.util.Collections
import com.unciv.ui.components.widgets.AutoScrollPane as ScrollPane

/**
 *  A phone version of [SortableGrid] for the same column providers: the header row and the first column
 *  stay in place while the rest scrolls, rows are 44pt high, and a tap on a row opens its item.
 *
 *  Upright, and wherever the columns do not fit side by side, each row is a card across the screen
 *  instead: nothing to scroll sideways, and the height is used.
 *
 *  It has a fixed size and scrolls inside it, so the pager around it does not have to.
 */
class PhoneSortableTable<IT, ACT, CT : ISortableGridContentProvider<IT, ACT>>(
    columns: Iterable<CT>,
    private var data: Iterable<IT>,
    private val actionContext: ACT,
    private val sortState: SortableGrid.ISortState<CT>,
    viewingPlayer: CivView,
    private val iconSize: Float,
    private val tableWidth: Float,
    private val tableHeight: Float,
    /** The row that also stays on top while the others scroll: the player's own, among many */
    private val pinned: IT? = null,
    private val onRowTap: (IT) -> Unit
) : Table(BaseScreen.skin) {
    private companion object {
        const val rowHeight = 72f
        const val fewRows = 6
        const val cellPad = 8f
        const val captionSize = 15
        const val maxCaptionWidth = 96f
        /** Between the rows, so that each reads as a card of its own */
        const val rowGap = 4f
        /** A card this wide or narrower stands alone in its row */
        const val widestSingleCard = 800f
        const val fieldsPerCardRow = 3
    }

    private val columns = columns.filter { it.isVisible(viewingPlayer) }

    private val header = Table()
    private val firstColumn = Table()
    private val body = Table()
    private val headerWindow = Window(header)
    private val pinnedRow = Table()
    private val pinnedWindow = Window(pinnedRow)
    private val firstColumnWindow = Window(firstColumn)
    private val bodyScroll = ScrollPane(body)

    /** Clips [content], which is moved along with the body */
    private class Window(val content: Table) : Table() {
        init {
            clip = true
            addActor(content)
        }
    }

    init {
        // Short tables stay at the top instead of being centered by the scroll pane
        body.top().left()
        firstColumn.top().left()
        header.top().left()
        pinnedRow.top().left()
        bodyScroll.setOverscroll(false, false)
        rebuild()
    }

    fun update(newData: Iterable<IT>? = null) {
        if (newData != null) data = newData
        rebuild()
    }

    private fun sortedData(): List<IT> {
        val comparator = sortState.sortedBy.getComparator()
        return when (sortState.direction) {
            SortableGrid.SortDirection.None -> data.toList()
            SortableGrid.SortDirection.Ascending -> data.sortedWith(comparator)
            SortableGrid.SortDirection.Descending -> data.sortedWith(Collections.reverseOrder(comparator))
        }
    }

    private fun rebuild() {
        val items = sortedData()
        val headers = columns.map { headerCell(it) }
        val rows = items.map { item -> columns.map { it.getEntryActor(item, iconSize, actionContext) } }
        val totals = columns.map { it.getTotalsActor(data) }

        fun widthOf(actor: Actor?) = when (actor) {
            null -> 0f
            is com.badlogic.gdx.scenes.scene2d.utils.Layout -> actor.prefWidth
            else -> actor.width
        }
        fun heightOf(actor: Actor?) = when (actor) {
            null -> 0f
            is com.badlogic.gdx.scenes.scene2d.utils.Layout -> actor.prefHeight
            else -> actor.height
        }
        val widths = columns.indices.map { column ->
            val content = (rows.map { widthOf(it[column]) } + widthOf(headers[column]) + widthOf(totals[column])).max()
            (content.coerceAtLeast(iconSize) + 2 * cellPad).coerceAtLeast(rowHeight)
        }.toMutableList()
        if (tableWidth < tableHeight || widths.sum() > tableWidth) {
            rebuildCards(items, rows, totals)
            return
        }
        // Spread any room left over, so the table always reaches across
        val slack = (tableWidth - widths.sum()) / (widths.size - 1).coerceAtLeast(1)
        if (slack > 0f) for (i in 1 until widths.size) widths[i] += slack
        val headerHeight = headers.maxOf { heightOf(it) }.coerceAtLeast(rowHeight)
        val heights = rows.map { row -> row.maxOf { heightOf(it) }.plus(cellPad).coerceAtLeast(rowHeight) }

        header.clearChildren()
        firstColumn.clearChildren()
        body.clearChildren()
        val corner = Table()
        for ((i, cell) in headers.withIndex()) {
            if (i == 0) corner.add(cell).size(widths[0], headerHeight)
            else header.add(cell).size(widths[i], headerHeight)
        }
        val pinnedIndex = if (pinned == null || items.size <= fewRows) -1 else items.indexOf(pinned)
        for ((index, row) in rows.withIndex()) {
            if (index == pinnedIndex) continue // it is on top already
            for ((i, actor) in row.withIndex()) {
                val cell = dataCell(actor, columns[i], items[index])
                cell.background = rowBackground()
                if (i == 0) firstColumn.add(cell).size(widths[0], heights[index]).padBottom(rowGap)
                else body.add(cell).size(widths[i], heights[index]).padBottom(rowGap)
            }
            firstColumn.row()
            body.row()
        }
        for ((i, actor) in totals.withIndex()) {
            val cell = dataCell(actor, columns[i], null)
            if (totals.any { it != null }) cell.background = rowBackground()
            if (i == 0) firstColumn.add(cell).size(widths[0], rowHeight)
            else body.add(cell).size(widths[i], rowHeight)
        }
        header.pack()
        firstColumn.pack()
        body.pack()

        val scrollX = bodyScroll.scrollX
        val scrollY = bodyScroll.scrollY
        clearChildren()
        val bodyWidth = tableWidth - widths[0]
        add(corner).size(widths[0], headerHeight)
        add(headerWindow).size(bodyWidth, headerHeight).row()
        addSeparator(BaseScreen.skinStrings.getNamedColor("brass-600", Color.GRAY))
        var pinnedHeight = 0f
        // Not where it is on top anyway, or where everything fits
        val index = pinnedIndex
        if (index >= 0) {
            // It stays on screen, so it must stay small
            pinnedHeight = heights[index].coerceAtMost(rowHeight * 2.5f)
            pinnedRow.clearChildren()
            val first = Table()
            // Actors of their own: an actor can only be in one place
            for ((i, column) in columns.withIndex()) {
                val actor = column.getEntryActor(items[index], iconSize, actionContext)
                val cell = dataCell(actor, column, items[index])
                if (i == 0) first.add(cell).size(widths[0], pinnedHeight)
                else pinnedRow.add(cell).size(widths[i], pinnedHeight)
            }
            pinnedRow.pack()
            add(first).size(widths[0], pinnedHeight)
            add(pinnedWindow).size(bodyWidth, pinnedHeight).row()
            addSeparator(BaseScreen.skinStrings.getNamedColor("brass-600", Color.GRAY))
        }
        val height = (tableHeight - headerHeight - pinnedHeight - 4f).coerceAtLeast(rowHeight)
        add(firstColumnWindow).size(widths[0], height)
        add(bodyScroll).size(bodyWidth, height).top().left()
        validate()
        bodyScroll.validate()
        bodyScroll.scrollX = scrollX
        bodyScroll.scrollY = scrollY
        bodyScroll.updateVisualScroll()
        follow()
    }

    /** What the cards are made of, upright and across */
    private fun cardColor() = BaseScreen.skinStrings.skinConfig.baseColor.cpy().mul(0.75f, 0.75f, 0.75f, 1f)
    private fun rowBackground() = ImageGetter.getWhiteDotDrawable().tint(cardColor())

    private fun captionOf(column: CT): String {
        // A column with no header is nameless: a picture that belongs to its neighbour
        val header = column.getHeaderActor(iconSize) ?: return ""
        val tip = column.headerTip.substringBefore('\n')
        if (tip.isNotEmpty()) return tip.tr(hideIcons = true, hideStats = true)
        return (header as? Label)?.text?.toString() ?: ""
    }

    private fun rebuildCards(items: List<IT>, rows: List<List<Actor?>>, totals: List<Actor?>) {
        val scrollY = bodyScroll.scrollY
        val perRow = if (tableWidth <= widestSingleCard) 1 else 2
        val cardWidth = tableWidth / perRow - 2 * cellPad
        clearChildren()
        body.clearChildren()
        add(sortButton()).left().pad(0f, cellPad, cellPad, cellPad).minHeight(rowHeight).row()

        // The player's own row first, among many
        val order = items.indices.sortedBy { if (items.size > fewRows && items[it] == pinned) 0 else 1 }
        var inRow = 0
        fun addCard(card: Table) {
            body.add(card).width(cardWidth).pad(cellPad / 2, cellPad, cellPad / 2, cellPad).top()
            if (++inRow % perRow == 0) body.row()
        }
        for (index in order) addCard(card(rows[index], items[index], cardWidth))
        if (totals.drop(1).any { it != null }) addCard(card(totals, null, cardWidth))

        body.pack()
        val height = (tableHeight - rowHeight - cellPad).coerceAtLeast(rowHeight)
        add(bodyScroll).size(tableWidth, height).top().left()
        validate()
        bodyScroll.validate()
        bodyScroll.scrollY = scrollY
        bodyScroll.updateVisualScroll()
    }

    private fun card(actors: List<Actor?>, item: IT?, width: Float): Table {
        val card = Table()
        card.background = BaseScreen.skinStrings.getUiBackground("OverviewScreen/PhoneCard",
            BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, cardColor())
        card.pad(10f)
        val inner = width - 20f

        // The name, and beside it what has no caption of its own: pictures and buttons
        val title = Table()
        // A bare count does not say that it is the sum of all cards
        if (item == null && (actors[0] as? Label)?.text?.toString()?.toIntOrNull() != null)
            title.add("Total".toLabel()).padRight(cellPad)
        actors[0]?.let { title.add(it).left() }
        title.add().growX()
        val fields = ArrayList<Pair<String, Actor>>()
        for (i in 1 until columns.size) {
            val actor = actors[i] ?: continue
            if (showsNothing(actor)) continue
            val caption = captionOf(columns[i])
            if (caption.isEmpty()) title.add(actor).padLeft(cellPad)
            else fields.add(caption to actor)
        }
        card.add(title).width(inner).minHeight(rowHeight - 20f).row()

        val fieldWidth = inner / fieldsPerCardRow
        var line = Table()
        var used = 0
        for ((caption, actor) in fields) {
            val wanted = (actor as? com.badlogic.gdx.scenes.scene2d.utils.Layout)?.prefWidth ?: actor.width
            // Long texts take the room they need, and wrap at the width of the card
            val span = kotlin.math.ceil(wanted / fieldWidth).toInt().coerceIn(1, fieldsPerCardRow)
            if (used + span > fieldsPerCardRow) {
                card.add(line).width(inner).left().padTop(cellPad).row()
                line = Table()
                used = 0
            }
            // Small pictures that do something of their own get a finger's room
            if (actor is Group && actor.listeners.size > 0) actor.widenTouch()
            val field = Table()
            field.top().left()
            val name = Label(caption, BaseScreen.skin)
            name.setFontSize(captionSize)
            name.color = Color.LIGHT_GRAY
            name.wrap = true
            field.add(name).width(fieldWidth * span - 4f).left().row()
            if (actor is Label && wanted > fieldWidth * span) {
                actor.wrap = true
                field.add(actor).width(fieldWidth * span - 4f).left()
            } else field.add(actor).left()
            line.add(field).width(fieldWidth * span).top().left()
            used += span
        }
        if (used > 0) {
            line.add().growX()
            card.add(line).width(inner).left().padTop(cellPad).row()
        }

        if (item != null) {
            card.touchable = Touchable.enabled
            card.addListener(object : ClickListener() {
                override fun clicked(event: InputEvent, x: Float, y: Float) {
                    // What has its own action inside the card keeps it
                    var actor: Actor? = event.target
                    while (actor != null && actor !== card) {
                        if (actor.listeners.size > 0) return
                        actor = actor.parent
                    }
                    onRowTap(item)
                }
            })
        }
        return card
    }

    private fun showsNothing(actor: Actor): Boolean = when (actor) {
        is Label -> actor.text.isBlank()
        is Group -> actor.children.all { showsNothing(it) }
        else -> false
    }

    private fun sortButton(): TextButton {
        val name = captionOf(sortState.sortedBy)
        val arrow = when (sortState.direction) {
            SortableGrid.SortDirection.Descending -> " ${Fonts.sortDownArrow}"
            SortableGrid.SortDirection.Ascending -> " ${Fonts.sortUpArrow}"
            SortableGrid.SortDirection.None -> ""
        }
        val button = TextButton("Sort by".tr() + ": " + name + arrow, BaseScreen.skin)
        button.pad(0f, 20f, 0f, 20f)
        button.onClick {
            val popup = Popup(stage)
            for (column in columns) {
                val caption = captionOf(column)
                if (caption.isEmpty() || column.defaultSort == SortableGrid.SortDirection.None) continue
                val choice = TextButton(caption, BaseScreen.skin)
                // The same again turns the order around
                choice.onClick {
                    popup.close()
                    toggleSort(column)
                }
                popup.add(choice).growX().minHeight(rowHeight).row()
            }
            popup.addCloseButton()
            popup.open(force = true)
        }
        return button
    }

    private fun headerCell(column: CT): Table {
        val cell = Table()
        val isSorted = sortState.sortedBy == column && sortState.direction != SortableGrid.SortDirection.None
        val accent = BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD)
        val actor = column.getHeaderActor(iconSize)
        val isText = actor is Label
        if (actor != null) cell.add(actor).apply { if (actor !is Label) size(iconSize) }.row()
        // Icons and symbols alone do not say what a column is
        val tip = column.headerTip.substringBefore('\n')
        val isSymbol = isText && (actor as Label).text.length <= 1
        if (actor != null && tip.isNotEmpty() && (!isText || isSymbol)) {
            // Not toLabel: it translates again and puts the stat symbol back next to the icon
            val label = Label(tip.tr(hideIcons = true, hideStats = true), BaseScreen.skin).apply {
                setFontSize(captionSize)
                setAlignment(Align.center)
                color = if (isSorted) accent else Color.LIGHT_GRAY
            }
            if (label.prefWidth > maxCaptionWidth) {
                label.wrap = true
                label.width = maxCaptionWidth  // or the header height is measured for a single line
                cell.add(label).width(maxCaptionWidth).row()
            } else cell.add(label).row()
        }
        if (isSorted) {
            val arrow = if (sortState.direction == SortableGrid.SortDirection.Descending) Fonts.sortDownArrow
                else Fonts.sortUpArrow
            cell.add(arrow.toString().toLabel(accent)).row()
            cell.background = ImageGetter.getWhiteDotDrawable().tint(Color(accent.r, accent.g, accent.b, 0.18f))
        }
        if (column.defaultSort != SortableGrid.SortDirection.None) {
            cell.touchable = Touchable.enabled
            cell.onClick { toggleSort(column) }
        }
        cell.pad(4f)
        return cell
    }

    private fun toggleSort(column: CT) {
        val current = if (sortState.sortedBy == column) sortState.direction else SortableGrid.SortDirection.None
        sortState.direction = when (current) {
            SortableGrid.SortDirection.Ascending -> SortableGrid.SortDirection.Descending
            SortableGrid.SortDirection.Descending -> SortableGrid.SortDirection.Ascending
            SortableGrid.SortDirection.None -> column.defaultSort
        }
        sortState.sortedBy = column
        rebuild()
    }

    private fun dataCell(actor: Actor?, column: CT, item: IT?): Table {
        val cell = Table()
        cell.pad(0f, cellPad, 0f, cellPad)
        if (actor != null) cell.add(actor).align(column.align).fillX().apply { if (!column.fillX) fill(false) }
        else cell.add()
        cell.align(column.align)
        // Cells with their own action keep it, everything else opens the row's item
        if (item != null && (actor == null || !reactsToTaps(actor))) {
            cell.touchable = Touchable.enabled
            cell.onClick { onRowTap(item) }
        }
        return cell
    }

    private fun reactsToTaps(actor: Actor): Boolean =
        actor.listeners.size > 0 || actor is Group && actor.children.any { reactsToTaps(it) }

    override fun act(delta: Float) {
        super.act(delta)
        follow()
    }

    private fun follow() {
        body.validate()
        header.setPosition(-bodyScroll.visualScrollX, headerWindow.height - header.height)
        pinnedRow.setPosition(-bodyScroll.visualScrollX, pinnedWindow.height - pinnedRow.height)
        firstColumn.setPosition(0f, firstColumnWindow.height - firstColumn.height + bodyScroll.visualScrollY)
    }

    /** Scroll to the row whose first column holds an actor named [name], and make it blink */
    fun select(name: String) {
        val asCards = firstColumn.parent?.parent !== this
        val inside = if (asCards) body else firstColumn
        val actor = inside.findActor<Actor>(name) ?: return
        validate()
        val position = actor.localToAscendantCoordinates(inside, Vector2(0f, 0f))
        val fromTop = inside.height - position.y - actor.height
        bodyScroll.scrollY = fromTop - (bodyScroll.height - actor.height) / 2
        bodyScroll.updateVisualScroll()
        actor.addAction(Actions.repeat(3, Actions.sequence(Actions.fadeOut(0.17f), Actions.fadeIn(0.17f))))
    }
}
