package com.unciv.logic.civilization.diplomacy

import com.unciv.logic.civilization.Civilization
import yairm210.purity.annotations.Readonly

/**
 *  The "Aggressive World" game option. Without it nothing here changes anything.
 *
 *  Upstream adds to the opinion of a civ for every friend and every defensive pact it has with our allies,
 *  without limit. With many civs everybody ends up everybody's ally and no one wants a war. This limits those
 *  two bonuses, and makes war against another major civ more tempting.
 *  What it was measured to do is in docs/ios-port/AI-aggression.md.
 */
object AggressiveWorld {
    private val limits = mapOf(
        DiplomaticModifiers.DeclaredFriendshipWithOurAllies to 15f,
        DiplomaticModifiers.SignedDefensivePactWithOurAllies to 10f,
    )
    private const val warMotivation = 20f

    /** Call after [modifier] has been added to */
    fun limit(diplomacy: DiplomacyManager, modifier: DiplomaticModifiers) {
        val most = limits[modifier] ?: return
        if (diplomacy.civInfo.gameInfo.gameParameters.aggressiveWorld && diplomacy.getModifier(modifier) > most)
            diplomacy.setModifier(modifier, most)
    }

    @Readonly
    fun warMotivation(target: Civilization): Float =
        if (target.gameInfo.gameParameters.aggressiveWorld && target.isMajorCiv()) warMotivation else 0f
}
