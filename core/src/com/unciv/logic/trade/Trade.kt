package com.unciv.logic.trade

import com.unciv.Constants
import com.unciv.logic.IsPartOfGameInfoSerialization
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.models.ruleset.nation.PersonalityValue
import yairm210.purity.annotations.Readonly

class Trade : IsPartOfGameInfoSerialization {

    val theirOffers = TradeOffersList()
    val ourOffers = TradeOffersList()

    fun reverse(): Trade {
        val newTrade = Trade()
        newTrade.theirOffers += ourOffers.map { it.copy() }
        newTrade.ourOffers += theirOffers.map { it.copy() }
        return newTrade
    }

    @Readonly
    fun equalTrade(trade: Trade): Boolean {
        if (trade.ourOffers.size != ourOffers.size
            || trade.theirOffers.size != theirOffers.size
        ) return false

        for (offer in trade.ourOffers)
            if (ourOffers.none { it.equals(offer) })
                return false
        for (offer in trade.theirOffers)
            if (theirOffers.none { it.equals(offer) })
                return false
        return true
    }

    fun clone(): Trade {
        val toReturn = Trade()
        toReturn.theirOffers.addAll(theirOffers)
        toReturn.ourOffers.addAll(ourOffers)
        return toReturn
    }

    fun set(trade: Trade) {
        ourOffers.clear()
        ourOffers.addAll(trade.ourOffers)
        theirOffers.clear()
        theirOffers.addAll(trade.theirOffers)
    }

    @Readonly fun isPeaceTreaty() = ourOffers.any { it.type == TradeOfferType.Treaty && it.name == Constants.peaceTreaty }
}


class TradeRequest : IsPartOfGameInfoSerialization {
    fun decline(decliningCiv: Civilization) {
        val requestingCivInfo = decliningCiv.gameInfo.getCivilization(requestingCiv)
        val requestingCivDiploManager = requestingCivInfo.getDiplomacyManager(decliningCiv)!!
        // the numbers of the flags (20,5) are the amount of turns to wait until offering again
        if (trade.ourOffers.all { it.type == TradeOfferType.Luxury_Resource }
            && trade.theirOffers.all { it.type == TradeOfferType.Luxury_Resource })
        {
            // A player who says no is left alone as long as for embassies and open borders
            val turns = 5 - (requestingCivInfo.getPersonality()[PersonalityValue.Commerce] / 2).toInt()
            requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedLuxExchange, if (decliningCiv.isAI()) turns else 10)
        }
        if (trade.ourOffers.any { it.name == Constants.researchAgreement })
            requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedResearchAgreement,15 - requestingCivInfo.getPersonality()[PersonalityValue.Science].toInt())
        if (trade.ourOffers.any { it.name == Constants.defensivePact })
            requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedDefensivePact,10)
        if (trade.ourOffers.any { it.name == Constants.openBorders })
            requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedOpenBorders, if (decliningCiv.isAI()) 5 else 10)
        if (trade.ourOffers.any { it.name == Constants.acceptEmbassy }
            || trade.theirOffers.any { it.name == Constants.acceptEmbassy })
            requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedEmbassy, if (decliningCiv.isAI()) 5 else 10)
        if (trade.theirOffers.any { it.type == TradeOfferType.WarDeclaration })
            requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedJoinWarOffer, if (decliningCiv.isAI()) 5 else 10)
        if (trade.ourOffers.any { it.type == TradeOfferType.WarDeclaration })
            requestingCivDiploManager.otherCivDiplomacy().setFlag(DiplomacyFlags.DeclinedJoinWarOffer, if (decliningCiv.isAI()) 5 else 10)

        if (trade.isPeaceTreaty()) requestingCivDiploManager.setFlag(DiplomacyFlags.DeclinedPeace, 3)
    }
    
    lateinit var requestingCiv: String

    /** Their offers are what they offer us, and our offers are what they want in return */
    lateinit var trade: Trade

    /** Set on a counteroffer: what had been proposed, seen from the same side as [trade] */
    var counterofferTo: Trade? = null

    /** On a counteroffer, how much of [offer] had been proposed on its side; 0 if it is new. */
    @Readonly
    fun proposedAmount(offer: TradeOffer, isOurs: Boolean): Int {
        val proposed = counterofferTo ?: return 0
        val side = if (isOurs) proposed.ourOffers else proposed.theirOffers
        return side.firstOrNull { it.type == offer.type && it.name == offer.name }?.amount ?: 0
    }

    constructor()  // for json serialization

    constructor(requestingCiv: String, trade: Trade) {
        this.requestingCiv = requestingCiv
        this.trade = trade
    }
}
