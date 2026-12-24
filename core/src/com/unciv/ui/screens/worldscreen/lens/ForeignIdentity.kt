package com.unciv.ui.screens.worldscreen.lens

import com.unciv.logic.civilization.Civilization
import com.unciv.view.ForeignCivView
import com.unciv.view.TileView

/**
 *  Who stands on a tile and is not the player's: what a tap on a foreign city or unit has to answer.
 *  Only what the viewer can see anyway.
 */
class ForeignIdentity(
    val name: String,
    val owner: ForeignCivView,
    /** 0 for civilians */
    val strength: Int,
    val rangedStrength: Int,
    val health: Int,
    val maxHealth: Int,
    val isCity: Boolean
) {
    companion object {
        /** Under the name: what a city-state is and whose friend, or a nation and how it stands with [viewer].
         *  @return text to be translated */
        fun describe(owner: Civilization, viewer: Civilization): String {
            if (owner.isBarbarian) return "{${owner.civName}}"
            if (!owner.isCityState)
                return "{${owner.civName}}" + when {
                    !viewer.knows(owner) -> ""
                    viewer.isAtWarWith(owner) -> " ({At war})"
                    else -> " ({Peace})"
                }
            val ally = owner.allyCiv?.takeIf { it == viewer || viewer.knows(it) }
            return "{City-State} ({${owner.cityStateType.name}})" +
                (if (ally == null) "" else ", {Ally}: {${ally.civName}}") +
                (if (viewer.knows(owner) && viewer.isAtWarWith(owner)) ", {At war}" else "")
        }

        fun of(tile: TileView): List<ForeignIdentity> {
            if (!tile.isExplored() && !tile.isForceVisible()) return emptyList()
            val city = if (tile.isCityCenter()) tile.owningCity()?.takeIf { !it.isOwnedByViewer() } else null
            val units = listOfNotNull(tile.militaryUnit, tile.civilianUnit).filter { !it.isOwnedByViewer() }
            return listOfNotNull(city?.let {
                ForeignIdentity(it.name, it.owningCiv(), it.getDefendingStrength(), 0, it.getHealth(), it.getMaxHealth(), true)
            }) + units.map {
                ForeignIdentity(it.name, it.civ(), it.getBaseUnit().strength, it.getBaseUnit().rangedStrength, it.unitHealth, 100, false)
            }
        }
    }
}
