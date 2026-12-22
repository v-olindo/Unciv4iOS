package com.unciv.ui.screens.worldscreen.unit

import yairm210.purity.annotations.Readonly

/** Which of several things stacked on one tile a tap selects */
object StackSelection {
    /**
     * @param stack Everything selectable on the tapped tile, in order of priority, not empty
     * @param current What is selected on that tile right now, if anything
     * @return What to select, or `null` to deselect (tapping a lone unit again). A lone city stays selected.
     */
    @Readonly
    fun <T : Any> next(stack: List<T>, current: T?): T? {
        val index = if (current == null) -1 else stack.indexOf(current)
        if (index < 0) return stack.first()
        if (stack.size == 1) return stack.first().takeIf { it is com.unciv.view.ForeignCityView }
        return stack[(index + 1) % stack.size]
    }
}
