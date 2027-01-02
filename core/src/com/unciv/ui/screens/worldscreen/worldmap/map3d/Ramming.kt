package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector2
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModel

/**
 *  How one ship runs another down: bow against the after part of her side, with the ram in the planks and no further.
 *  @property apart between the middles of the two at the blow, along the way of the attacker, in lengths of the models: units are smaller in a close view, and that changes while one looks
 *  @property aside how much further the other lies than the middle of her tile, on the map
 *  @property heading of the one that is struck, across that way
 *  @property flight how far she gets meanwhile, in lengths of the models
 */
class Ramming(private val apart: Float, private val aside: Float, val heading: Float, private val flight: Float) {
    /** How far from the middle of the target's tile the attacker stops */
    fun apart(unitScale: Float) = apart * unitScale - aside
    fun flight(unitScale: Float) = flight * unitScale

    companion object {
        /** How far the clip `attack` takes a ship ahead by the moment of the blow, in lengths of the model */
        const val SURGE = 0.10f
        /** How deep the ram goes in */
        const val DEPTH = 0.03f
        /** Where she is struck, behind her middle, as a share of her length */
        private const val QUARTER = 0.17f

        /** @param towards from the attacker to the other, of length 1. `null` if one of them is no ship. */
        internal fun of(attacker: Figure?, defender: Figure?, towards: Vector2): Ramming? {
            val ship = attacker?.model ?: return null
            val other = defender?.takeIf { it.isAfloat }?.model ?: return null
            // Whichever side takes her less of a turn
            val way = MathUtils.atan2(towards.x, towards.y) * MathUtils.radiansToDegrees
            val side = if ((defender.facing - way).mod(360f) < 180f) 90f else -90f
            return Ramming(apart(ship, other), defender.offsetX * towards.x + defender.offsetZ * towards.y, way + side, QUARTER * other.outline(Vector2()).x)
        }

        /** In lengths of the models */
        private fun apart(ship: UnitModel, other: UnitModel) = apart(ship.bow, other.waterline?.half ?: (0.25f * other.outline(Vector2()).y))
        fun apart(bow: Float, halfBeam: Float) = bow + SURGE - DEPTH + halfBeam
    }
}
