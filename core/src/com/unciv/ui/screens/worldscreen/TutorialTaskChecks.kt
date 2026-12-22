package com.unciv.ui.screens.worldscreen

import com.unciv.logic.civilization.Civilization
import yairm210.purity.annotations.Readonly

object TutorialTaskChecks {
    /** A trade route connects some other city of ours to the capital - the capital itself is always listed as connected */
    @Readonly
    fun hasTradeRoute(civ: Civilization) =
        civ.cache.citiesConnectedToCapitalToMediums.keys.any { it.civ == civ && !it.isCapital() }
}
