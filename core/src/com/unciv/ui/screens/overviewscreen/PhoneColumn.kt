package com.unciv.ui.screens.overviewscreen

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.ISortableGridContentProvider
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.widgets.SortableGrid

/**
 *  A column of a [PhoneSortableTable] for the tabs whose columns depend on the game, so that they
 *  cannot be listed in an enum as for cities and units.
 *
 *  @param sortKey What the column is sorted by, numbers and texts alike
 *  @param content What a row shows in this column
 */
class PhoneColumn<IT>(
    private val caption: String,
    private val sortKey: (IT) -> Comparable<*>,
    override val align: Int = Align.center,
    private val content: (IT) -> Actor?
) : ISortableGridContentProvider<IT, Unit> {
    override val headerTip = caption
    override val fillX = false
    override val expandX = false
    override val equalizeHeight = false
    // Names from A, amounts from the most
    override val defaultSort = if (align == Align.left) SortableGrid.SortDirection.Ascending
        else SortableGrid.SortDirection.Descending

    @Suppress("UNCHECKED_CAST") // One column, one type of key
    override fun getComparator() = Comparator<IT> { first, second ->
        val a = sortKey(first) as Comparable<Any>
        val b = sortKey(second)
        if (a is String && b is String) ISortableGridContentProvider.collator.compare(a, b) else a.compareTo(b)
    }

    override fun getHeaderActor(iconSize: Float) = if (caption.isEmpty()) null else caption.toLabel()
    override fun getEntryValue(item: IT) = 0 // Cells and order are given above
    override fun getEntryActor(item: IT, iconSize: Float, actionContext: Unit) = content(item)
    override fun getTotalsActor(items: Iterable<IT>): Actor? = null

    /** The order chosen in one visit of the screen. [sortedBy] starts as the first column, unsorted. */
    class SortState<IT>(first: PhoneColumn<IT>) : SortableGrid.ISortState<PhoneColumn<IT>> {
        override var sortedBy = first
        override var direction = SortableGrid.SortDirection.None
    }
}
