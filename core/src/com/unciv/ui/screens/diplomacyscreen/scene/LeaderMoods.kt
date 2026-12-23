package com.unciv.ui.screens.diplomacyscreen.scene

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.civilization.diplomacy.RelationshipLevel
import com.unciv.ui.theme.LeaderMood

/** Which face a leader makes at whom, for [LeaderFigure.mood] */
object LeaderMoods {
    /**
     *  The mood of [civ]'s leader towards [viewer] as things stand: angry at war or after a denunciation from either side,
     *  pleased as a declared friend or an ally, defeated when that is what they are, and calm otherwise.
     */
    fun of(civ: Civilization, viewer: Civilization): LeaderMood {
        if (civ.isDefeated()) return LeaderMood.Defeated
        if (civ == viewer) return LeaderMood.Calm
        val theirs = civ.getDiplomacyManager(viewer) ?: return LeaderMood.Calm
        val ours = viewer.getDiplomacyManager(civ)
        return when {
            theirs.diplomaticStatus == DiplomaticStatus.War -> LeaderMood.Angry
            theirs.hasFlag(DiplomacyFlags.Denunciation) || ours?.hasFlag(DiplomacyFlags.Denunciation) == true -> LeaderMood.Angry
            theirs.hasFlag(DiplomacyFlags.DeclarationOfFriendship) -> LeaderMood.Pleased
            theirs.diplomaticStatus == DiplomaticStatus.DefensivePact -> LeaderMood.Pleased
            theirs.relationshipLevel() == RelationshipLevel.Ally -> LeaderMood.Pleased
            else -> LeaderMood.Calm
        }
    }

    /** For words that are friendly or not depending on what they think of us: angry if [isHostile], or else as things [stand][of] */
    fun unlessHostile(isHostile: Boolean, civ: Civilization, viewer: Civilization) =
        if (isHostile) LeaderMood.Angry else of(civ, viewer)
}
