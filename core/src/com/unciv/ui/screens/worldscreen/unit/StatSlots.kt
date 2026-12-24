package com.unciv.ui.screens.worldscreen.unit

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align

/**
 *  The stats of the selected unit in slots of one width, wrapped into as many rows as they need.
 *  Nothing can be wider than [width]: the panel sits between the screen edge and the turn button.
 */
internal class StatSlots(private val table: Table, width: Float) {
    val columns = ((width - margin) / slotWidth).toInt().coerceAtLeast(2)
    private var used = 0

    init {
        // The table is shared with the city panel, whose padding would widen the rows past the card
        table.defaults().pad(0f).space(0f)
        // An empty row that sets every column: libGDX otherwise shares a wide entry's width out unevenly
        // over columns nothing else has sized, and the rows grow past the card
        if (width < Float.MAX_VALUE) {
            repeat(columns) { table.add().width(slotWidth).height(0f) }
            table.row()
        }
    }

    /** @param span Number of slots, for the wider entries */
    fun add(actor: Actor, span: Int = 1) {
        if (used + span > columns) {
            table.row()
            used = 0
        }
        val entry = Table()
        entry.add(actor)
        table.add(entry).colspan(span).width(span * slotWidth).height(rowHeight).align(Align.left)
        used += span
    }

    companion object {
        const val slotWidth = 60f
        const val rowHeight = 24f
        /** Kept free of the card's frame */
        private const val margin = 16f
    }
}
