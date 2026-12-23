package com.unciv.logic.battle

import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.unique.GameContext
import com.unciv.models.ruleset.unique.UniqueType
import yairm210.purity.annotations.Readonly

/**
 *  What the battle forecast says about interception. Changes nothing.
 *
 *  Picks the interceptor and reckons the damage as [AirInterception.tryInterceptAirAttack] does,
 *  keep the two alike. Kept apart from it so that the forecast never touches the fight.
 */
object InterceptionForecast {

    /** The most an interception can cost [attacker] on a strike at [attackedTile], by the interceptors
     *  its owner can see. Others are not given away. 0 if there is none to expect. */
    @Readonly
    fun getPossibleDamage(attacker: MapUnitCombatant, attackedTile: Tile, defender: ICombatant): Int {
        if (!attacker.unit.baseUnit.isAirUnit()) return 0
        val attackContext = GameContext(attacker, defender, attackedTile, CombatAction.Intercept)
        if (attacker.unit.hasUnique(UniqueType.CannotBeIntercepted, attackContext)) return 0

        val civ = attacker.getCivInfo()
        val interceptingCiv = defender.getCivInfo()
        val interceptor = interceptingCiv.units.getCivUnits()
            .filter { it.canIntercept(attackedTile) && it.isVisibleTo(civ) }
            .sortedByDescending { it.interceptChance() }
            .firstOrNull { unit ->
                val conditionalState = GameContext(interceptingCiv, ourCombatant = MapUnitCombatant(unit), theirCombatant = attacker, combatAction = CombatAction.Intercept, attackedTile = attackedTile)
                unit.getMatchingUniques(UniqueType.CannotInterceptUnits, conditionalState)
                    .none { attacker.matchesFilter(it.params[0]) }
                    && unit != (defender as? MapUnitCombatant)?.unit
            } ?: return 0
        if (interceptor.interceptChance() <= 0) return 0

        val damage = BattleDamage.calculateDamageToDefender(
            MapUnitCombatant(interceptor), attacker, randomnessFactor = 1f)
        var damageFactor = 1f + interceptor.interceptDamagePercentBonus().toFloat() / 100f
        damageFactor *= attacker.unit.receivedInterceptDamageFactor()
        return (damage.toFloat() * damageFactor).toInt().coerceAtMost(attacker.unit.health)
    }
}
