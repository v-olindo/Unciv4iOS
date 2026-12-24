package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

/** For models and all else that is chosen by era */
object Eras {
    /** A nation without any technology has -1 for its era: before the first one. What it builds looks like that of the first. So does what belongs to nobody. */
    fun shown(eraNumber: Int?) = (eraNumber ?: 0).coerceAtLeast(0)
}
