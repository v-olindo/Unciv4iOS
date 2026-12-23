package com.unciv.view

import com.unciv.logic.battle.AttackableTile
import com.unciv.logic.battle.CityCombatant
import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.civilization.Civilization
import yairm210.purity.annotations.Readonly

/** View of an [AttackableTile] from the perspective of [viewer] via [gameView]. */
class AttackableTileView(private val attackableTile: AttackableTile, viewer: Civilization, spectatorMode: Boolean = false,
                         gameView: GameView) : GameBasedView<AttackableTile>(attackableTile, viewer, spectatorMode, gameView) {

    @Readonly fun getTileToAttackFrom(): TileView = gameView.getTile(attackableTile.tileToAttackFrom)
    @Readonly fun getTileToAttack(): TileView = gameView.getTile(attackableTile.tileToAttack)
    @Readonly fun getMovementLeftAfterMovingToAttackTile(): Float = attackableTile.movementLeftAfterMovingToAttackTile
    @Readonly fun getCombatant(): CombatantView? = when (val combatant = attackableTile.combatant) {
        null -> null
        is MapUnitCombatant -> gameView.getForeignMapUnitView(combatant.unit).asCombatant()
        is CityCombatant -> gameView.getForeignCityView(combatant.city).asCombatant()
        else -> null
    }

    /** Whether an enemy the viewer knows of is there. Nuclear weapons may be aimed at any tile. */
    @Readonly fun isSeenEnemy(): Boolean {
        val combatant = attackableTile.combatant ?: return false
        if (viewer == null || !combatant.getCivInfo().isAtWarWith(viewer)) return false
        val tile = attackableTile.tileToAttack
        return if (combatant is MapUnitCombatant) tile.isVisible(viewer) && combatant.unit.isVisibleTo(viewer) else tile.isExplored(viewer)
    }
}
