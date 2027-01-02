package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

/**
 *  Which model of an improvement to show, by name: `works/Culture/what@era` or `works/what@era`, where the number is the first era it is used in, and
 *  without a number it is used from the start. "what@0" is for the first era alone, but for what was still done the same way in the second ([KEPT]) by cultures with Classical models, and "what@=1" for the
 *  second alone. See tools/buildings3d/land.py.
 *
 *  A culture's own model wins over everybody's, the latest one that is not from the future first. But from [MACHINE_AGE] on people build much the same
 *  everywhere, so a model of that time replaces what a culture had before it.
 *
 *  @param isKnown Whether there is a model of this name
 */
class WorkModels(private val isKnown: (String) -> Boolean) {
    private class Found(val name: String?)
    /** By what, culture and era. Asked again for every tile of a chunk, and putting the names together takes longer than looking them up. */
    private val found = HashMap<String, HashMap<String, HashMap<Int, Found>>>()

    fun find(what: String, culture: String, era: Int): String? =
        found.getOrPut(what) { HashMap() }.getOrPut(culture) { HashMap() }.getOrPut(era) { Found(search(what, culture, era)) }.name

    private fun search(what: String, culture: String, era: Int): String? {
        val keeps = era == 0 || era == 1 && what in KEPT && isKnown("works/$culture/post@=1")
        val own = latest("works/$culture/$what", era, keeps)
        val common = latest("works/$what", era, keeps)
        if (own == null || common == null) return (own ?: common)?.first
        return if (common.second >= MACHINE_AGE && own.second < MACHINE_AGE) common.first else own.first
    }

    /** @param keeps Whether what was made for the first era may stand here */
    private fun latest(name: String, era: Int, keeps: Boolean): Pair<String, Int>? {
        if (isKnown("$name@=$era")) return "$name@=$era" to era
        if (keeps && isKnown("$name@0")) return "$name@0" to 0
        for (from in era downTo 1) if (isKnown("$name@$from")) return "$name@$from" to from
        return if (isKnown(name)) name to 0 else null
    }

    companion object {
        /** The Modern era: engines, steel and wire */
        const val MACHINE_AGE = 5
        /** Work of the Ancient era that is done with the same tools in the Classical era, and the buildings of those who have no newer ones */
        private val KEPT = setOf("mine", "diggings", "shaft", "quarry", "lodge", "catch", "logs", "racks", "haystack", "stooks", "threshing", "trough", "wagon", "well", "material", "fold", "byre", "barn")
    }
}
