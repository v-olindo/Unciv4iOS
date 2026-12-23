package com.unciv.ui.screens.overviewscreen

import com.badlogic.gdx.graphics.Color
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
            content.coerceAtLeast(iconSize) + 2 * cellPad
        }.toMutableList()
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
        for ((index, row) in rows.withIndex()) {
            for ((i, actor) in row.withIndex()) {
                val cell = dataCell(actor, columns[i], items[index])
                if (i == 0) firstColumn.add(cell).size(widths[0], heights[index])
                else body.add(cell).size(widths[i], heights[index])
            }
            firstColumn.row()
            body.row()
        }
        for ((i, actor) in totals.withIndex()) {
            val cell = dataCell(actor, columns[i], null)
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
        val index = if (pinned == null || items.size <= fewRows) -1 else items.indexOf(pinned)
        if (index >= 0) {
            // It stays on screen, so it must stay small: what is taller than that is left to the row below
            pinnedHeight = heights[index].coerceAtMost(rowHeight * 1.5f)
            pinnedRow.clearChildren()
            val first = Table()
            // Actors of their own: an actor can only be in one place
            for ((i, column) in columns.withIndex()) {
                val actor = column.getEntryActor(items[index], iconSize, actionContext)
                    ?.takeIf { heightOf(it) <= pinnedHeight }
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
        val actor = firstColumn.findActor<Actor>(name) ?: return
        validate()
        val position = actor.localToAscendantCoordinates(firstColumn, Vector2(0f, 0f))
        val fromTop = firstColumn.height - position.y - actor.height
        bodyScroll.scrollY = fromTop - (bodyScroll.height - actor.height) / 2
        bodyScroll.updateVisualScroll()
        actor.addAction(Actions.repeat(3, Actions.sequence(Actions.fadeOut(0.17f), Actions.fadeIn(0.17f))))
    }
}
