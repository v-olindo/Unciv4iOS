package com.unciv.view

import com.unciv.logic.battle.CityBefore
import com.unciv.logic.civilization.Civilization
import yairm210.purity.annotations.Readonly

/** A city that has been conquered or wiped out, as it was before, for as long as the player has not seen that happen */
internal class FormerCityView(private val before: CityBefore, viewer: Civilization, spectatorMode: Boolean, gameView: GameView) :
    ForeignCityView(before.city, viewer, spectatorMode, gameView) {
    @Readonly override fun owner(): Civilization = before.owner
    /** What goes on inside is no longer known */
    @Readonly override fun tryGetCityView(): CityView? = null
    @Readonly override fun getDefendingStrength(): Int = before.defendingStrength
    @Readonly override fun getAttackingStrength(): Int = before.attackingStrength
    @Readonly override fun getPopulationCount(): Int = before.population
    @Readonly override fun isCapital(): Boolean = before.isCapital
    @Readonly override fun isPuppet(): Boolean = false
    @Readonly override fun isBeingRazed(): Boolean = false
    @Readonly override fun isInResistance(): Boolean = false
}
