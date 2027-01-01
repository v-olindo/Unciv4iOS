package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import kotlin.math.min

/** The models of a culture at some time. "name@4" is used from era 4 on, "name@0" only in era 0. What it does not have, everybody or the Mediterranean has. */
internal class CulturalModels(val culture: String, val era: Int) {
    /** Only if this culture has one of its own */
    fun own(name: String): Prefab? {
        // What is there for the first era alone comes last: later ones have it only for want of anything else
        for (from in era downTo min(era, 1)) Prefabs["$culture/$name@$from"]?.let { return it }
        return Prefabs["$culture/$name"] ?: Prefabs["$culture/$name@0"]
    }

    operator fun get(name: String): Prefab? {
        for (from in era downTo min(era, 1)) (Prefabs["$culture/$name@$from"] ?: Prefabs["common/$name@$from"])?.let { return it }
        return Prefabs["$culture/$name"] ?: Prefabs["common/$name"] ?: Prefabs["Mediterranean/$name"]
    }
}
