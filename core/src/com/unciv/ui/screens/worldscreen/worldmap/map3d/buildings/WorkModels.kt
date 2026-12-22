package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

/**
 *  Which model of an improvement to show, by name: `works/Culture/what@era` or `works/what@era`, where the number is the first era it is used in, and
 *  without a number it is used from the start. See tools/buildings3d/land.py.
 *
 *  A culture's own model wins over everybody's, the latest one that is not from the future first. But from [MACHINE_AGE] on people build much the same
 *  everywhere, so a model of that time replaces what a culture had before it.
 *
 *  @param isKnown Whether there is a model of this name
 */
internal class WorkModels(private val isKnown: (String) -> Boolean) {
    fun find(what: String, culture: String, era: Int): String? {
        val own = latest("works/$culture/$what", era)
        val common = latest("works/$what", era)
        if (own == null || common == null) return (own ?: common)?.first
        return if (common.second >= MACHINE_AGE && own.second < MACHINE_AGE) common.first else own.first
    }

    private fun latest(name: String, era: Int): Pair<String, Int>? {
        for (from in era downTo 1) if (isKnown("$name@$from")) return "$name@$from" to from
        return if (isKnown(name)) name to 0 else null
    }

    companion object {
        /** The Modern era: engines, steel and wire */
        const val MACHINE_AGE = 5
    }
}
