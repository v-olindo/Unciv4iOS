package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import kotlin.math.min

/** The models of a culture at some time. "name@4" is used from era 4 on, "name@0" only in era 0, "name@=1" only in era 1. What it does not have, everybody or the Mediterranean has. */
internal class CulturalModels(val culture: String, val era: Int) {
    /** Only if this culture has one of its own */
    fun own(name: String): Prefab? {
        Prefabs["$culture/$name@=$era"]?.let { return it }
        // Those for one era alone only if there is nothing else, the latest first
        for (from in era downTo min(era, 1)) Prefabs["$culture/$name@$from"]?.let { return it }
        return Prefabs["$culture/$name"] ?: (if (era > 0) Prefabs["$culture/$name@=1"] else null) ?: Prefabs["$culture/$name@0"]
    }

    operator fun get(name: String): Prefab? {
        Prefabs["$culture/$name@=$era"]?.let { return it }
        for (from in era downTo min(era, 1)) (Prefabs["$culture/$name@$from"] ?: Prefabs["common/$name@$from"])?.let { return it }
        return Prefabs["$culture/$name"] ?: Prefabs["common/$name"] ?: Prefabs["Mediterranean/$name"]
    }

    companion object {
        /** Whether a culture has been given Classical towns. Without, its second era looks like the ones after it. */
        fun hasClassical(culture: String) = Prefabs["$culture/palace@=1"] != null

        /** Made for one era alone: straw in place of tiles takes its colour from the culture, not from what its roofs look like later */
        fun isOfOneEra(model: Prefab) = model.name.endsWith("@0") || "@=" in model.name
    }
}
