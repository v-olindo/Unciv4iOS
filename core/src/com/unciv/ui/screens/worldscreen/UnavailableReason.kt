package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.unciv.logic.battle.Battle
import com.unciv.logic.battle.CityCombatant
import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.battle.TargetHelper
import com.unciv.logic.city.City
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.models.UpgradeUnitAction
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.popups.ToastPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import yairm210.purity.annotations.Readonly

/** No disabled button without a reason: says why something on the world screen can't be done */
object UnavailableReason {
    /** Looks unavailable, but a tap says why */
    fun Button.explain(reason: String, screen: BaseScreen) {
        color.a = 0.45f
        onActivation { ToastPopup(reason, screen) }
    }

    /** Why [unit] has no attack on [target] */
    @Readonly
    fun forAttack(unit: MapUnit, target: Tile): String {
        if (unit.attacksThisTurn >= unit.maxAttacksPerTurn()) return "Already attacked"
        if (!unit.hasMovement()) return "No movement left"
        val defender = Battle.getMapCombatantOfTile(target) ?: return "Nothing to attack here"
        if (!unit.civ.isAtWarWith(defender.getCivInfo()))
            return "You are not at war with [${defender.getCivInfo().civName}]"
        val attacker = MapUnitCombatant(unit)
        if (unit.isEmbarked() && !attacker.hasUnique(UniqueType.AttackOnSea)
                && (target.isWater || attacker.isRanged()))
            return "Cannot attack while embarked"
        if (attacker.isLandUnit() && attacker.isMelee() && target.isWater
                && !unit.civ.tech.unitsCanEmbark && !unit.cache.canMoveOnWater)
            return "Cannot attack across water"
        if (!TargetHelper.containsAttackableEnemy(target, attacker)) return "This unit cannot attack that target"
        if (unit.hasUnique(UniqueType.MustSetUp) && !unit.isSetUpForSiege() && unit.currentMovement <= 1f)
            return "Needs a turn to set up"
        return "Out of range"
    }

    /** Why [city] can't bombard [target] */
    @Readonly
    fun forBombard(city: City, target: Tile): String {
        if (city.attackedThisTurn) return "Already attacked"
        if (city.isInResistance()) return "The city is in resistance"
        val defender = Battle.getMapCombatantOfTile(target) ?: return "Nothing to attack here"
        if (!city.civ.isAtWarWith(defender.getCivInfo()))
            return "You are not at war with [${defender.getCivInfo().civName}]"
        if (city.getCenterTile().aerialDistanceTo(target) > city.getBombardRange()) return "Out of range"
        if (!TargetHelper.containsAttackableEnemy(target, CityCombatant(city))) return "This city cannot attack that target"
        return "The city cannot see the target"
    }

    /** Why [action] is disabled for [unit], `null` if it can be used */
    @Readonly
    fun forAction(unit: MapUnit, action: UnitAction): String? {
        if (action.type == UnitActionType.ConstructImprovement && unit.hasMovement()
                && (action.action == null || hasNothingToBuild(unit)))
            return "Nothing can be built on this tile yet"
        if (action.action != null) return null
        // Upgrading has other conditions than movement, which decide first
        if (action is UpgradeUnitAction) return when {
            unit.civ.gold < action.goldCostOfUpgrade -> "Not enough gold"
            unit.getTile().getOwner() != unit.civ -> "Only possible inside your own territory"
            !unit.hasMovement() -> "No movement left"
            else -> "Requirements not met"
        }
        if (!unit.hasMovement()) return "No movement left"
        return when (action.type) {
            UnitActionType.FoundCity -> "Cannot found a city here"
            UnitActionType.Fortify, UnitActionType.FortifyUntilHealed -> "Already fortified"
            UnitActionType.Sleep, UnitActionType.SleepUntilHealed -> "Already sleeping"
            UnitActionType.Pillage -> "Nothing to pillage here"
            UnitActionType.SetUp -> "Already set up"
            UnitActionType.HurryBuilding, UnitActionType.HurryWonder -> "Only possible in one of your cities that can use it"
            UnitActionType.ConductTradeMission -> "Only possible in city-state territory, while at peace"
            UnitActionType.CreateImprovement -> "Cannot be built on this tile"
            else -> "Not possible here right now"
        }
    }

    /** The improvement picker would only list things that can't be built here */
    @Readonly
    private fun hasNothingToBuild(unit: MapUnit): Boolean {
        val tile = unit.getTile()
        if (tile.hasImprovementInProgress()) return false
        return tile.ruleset.tileImprovements.values.none {
            tile.improvementFunctions.canBuildImprovement(it, unit.cache.state) && unit.canBuildImprovement(it)
        }
    }
}
