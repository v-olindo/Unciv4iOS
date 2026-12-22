package com.unciv.ui.screens.diplomacyscreen.scene

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.Demand
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.civilization.diplomacy.DiplomacyManager
import com.unciv.logic.civilization.diplomacy.DiplomaticModifiers
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.trade.TradeLogic
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.logic.trade.TradeOffersList
import com.unciv.models.translations.fillPlaceholders
import kotlin.math.abs
import kotlin.math.roundToInt

/** Everything worth knowing about how [viewer] stands with the major civilization [other], without any UI.
 *  Third parties are only named if [viewer] knows them. */
class RelationshipSummary(private val viewer: Civilization, private val other: Civilization) {
    /** Why they like or dislike us. [text] is untranslated. */
    class Reason(val text: String, val value: Int)

    enum class Direction { Mutual, WeGive, TheyGive }

    /** Something with a duration that binds one or both sides */
    class Commitment(val name: String, val turns: Int, val direction: Direction, val isFriendly: Boolean = true, val amount: Int = 1)

    private val ours: DiplomacyManager = viewer.getDiplomacyManager(other)!!
    private val theirs: DiplomacyManager = other.getDiplomacyManager(viewer)!!

    /** Strongest first */
    val reasons: List<Reason> = theirs.diplomaticModifiers.mapNotNull { (name, value) ->
        // Attacked and destroyed city-states do not stack
        if (name == DiplomaticModifiers.AttackedProtectedMinor.name && theirs.hasModifier(DiplomaticModifiers.DestroyedProtectedMinor))
            return@mapNotNull null
        // Unknown ones come from a newer version
        val modifier = DiplomaticModifiers.safeValueOf(name) ?: return@mapNotNull null
        Reason(modifier.text, value.roundToInt())
    }.sortedByDescending { abs(it.value) }

    /** Mutual ones can be both a flag and a trade, while there can be several trades with the same goods */
    val commitments: List<Commitment> = getCommitments().toList().let { all ->
        all.filterIndexed { index, commitment ->
            commitment.direction != Direction.Mutual
                || all.indexOfFirst { it.direction == Direction.Mutual && it.name == commitment.name } == index
        }
    }

    private fun getCommitments() = sequence {
        if (ours.turnsToPeaceTreaty() > 0) yield(Commitment("Peace Treaty", ours.turnsToPeaceTreaty(), Direction.Mutual))
        for ((flag, name) in listOf(
            DiplomacyFlags.DeclarationOfFriendship to "Declaration of Friendship",
            DiplomacyFlags.DefensivePact to "Defensive Pact",
            DiplomacyFlags.ResearchAgreement to "Research Agreement"
        )) if (ours.hasFlag(flag)) yield(Commitment(name, ours.getFlag(flag), Direction.Mutual))
        if (ours.hasFlag(DiplomacyFlags.Denunciation))
            yield(Commitment("Denunciation", ours.getFlag(DiplomacyFlags.Denunciation), Direction.WeGive, false))
        if (theirs.hasFlag(DiplomacyFlags.Denunciation))
            yield(Commitment("Denunciation", theirs.getFlag(DiplomacyFlags.Denunciation), Direction.TheyGive, false))
        for (trade in ours.trades) {
            for (offer in trade.ourOffers) if (offer.duration > 0)
                yield(offer.toCommitment(if (offer.type == TradeOfferType.Treaty) Direction.Mutual else Direction.WeGive))
            for (offer in trade.theirOffers) if (offer.duration > 0 && offer.type != TradeOfferType.Treaty)
                yield(offer.toCommitment(Direction.TheyGive))
        }
    }

    private fun TradeOffer.toCommitment(direction: Direction) = Commitment(name, duration, direction, amount = amount)

    /** Untranslated sentences */
    val promises: List<String> = Demand.entries.flatMap { demand ->
        listOfNotNull(
            if (theirs.hasFlag(demand.agreedToDemand))
                demand.wePromisedText.fillPlaceholders(theirs.getFlag(demand.agreedToDemand).toString()) else null,
            if (ours.hasFlag(demand.agreedToDemand))
                demand.theyPromisedText.fillPlaceholders(ours.getFlag(demand.agreedToDemand).toString()) else null
        )
    }

    private val knownMajors = viewer.getKnownCivs().filter { it.isMajorCiv() && it != other && it != viewer && !it.isDefeated() && it.knows(other) }.toList()
    val commonEnemies: List<Civilization> = knownMajors.filter { it.isAtWarWith(other) && it.isAtWarWith(viewer) }
    val theirOtherEnemies: List<Civilization> = knownMajors.filter { it.isAtWarWith(other) && !it.isAtWarWith(viewer) }
    val theirAllies: List<Civilization> = knownMajors.filter {
        other.getDiplomacyManager(it)?.diplomaticStatus == DiplomaticStatus.DefensivePact
    }

    /** Luxuries we could give that they don't have, and the other way round */
    val theyWant: List<TradeOffer>
    val weWant: List<TradeOffer>

    init {
        val trade = TradeLogic(viewer, other)
        theyWant = missingLuxuries(trade.ourAvailableOffers, trade.theirAvailableOffers)
        weWant = missingLuxuries(trade.theirAvailableOffers, trade.ourAvailableOffers)
    }

    companion object {
        fun missingLuxuries(available: TradeOffersList, owned: TradeOffersList): List<TradeOffer> =
            available.filter { it.type == TradeOfferType.Luxury_Resource && it.isTradable() && isMissing(it, owned) }

        /** Amounts can be negative */
        fun isMissing(offer: TradeOffer, owned: TradeOffersList) =
            owned.none { it.type == offer.type && it.name == offer.name && it.amount >= 0 }
    }
}
