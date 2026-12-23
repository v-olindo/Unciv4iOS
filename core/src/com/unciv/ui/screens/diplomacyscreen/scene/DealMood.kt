package com.unciv.ui.screens.diplomacyscreen.scene

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeEvaluation
import kotlin.math.max

/** What a computer player thinks of a deal */
enum class DealOpinion(val text: String, val isAccepted: Boolean) {
    NoDeal("", false),
    Impossible("This deal is not possible.", false),
    Refuses("They would refuse this.", false),
    AlmostThere("They want a little more.", false),
    /** Enough by the reckoning of now, which is made again on their turn, with their income of then */
    BarelyAccepts("Only just enough. They may ask for more.", true),
    Accepts("They would accept this.", true),
    Delighted("They would gladly accept this.", true)
}

/**
 *  @param balance From 0, all in our favor, to 1, all in theirs. They accept from 0.5.
 */
class DealMood private constructor(val opinion: DealOpinion, val balance: Float) {
    companion object {
        /** A shortfall of this share of the deal's value is "a little" */
        private const val closeShare = 0.25f
        private const val delightedShare = 0.3f
        /** In gold and as a share of the deal: a surplus below this can be gone by their turn. What isn't gold is
         *  valued by their income and rounded down, so it moves by a gold piece as the income does. */
        private const val fragileGold = 2
        private const val fragileShare = 0.01f
        /** In gold. Below this everything is small change. */
        private const val minimumValue = 100f

        /**
         *  Asks the same evaluation that decides on their turn, so it is right unless something changes before that.
         *  Their income does, which is why a deal without any surplus is only [DealOpinion.BarelyAccepts].
         *  @param trade As seen by [us]
         */
        fun get(trade: Trade, us: Civilization, them: Civilization): DealMood {
            if (trade.ourOffers.isEmpty() && trade.theirOffers.isEmpty()) return DealMood(DealOpinion.NoDeal, 0.5f)
            val seenByThem = trade.reverse()
            val evaluation = TradeEvaluation()
            if (!evaluation.isTradeValid(seenByThem, them, us)) return DealMood(DealOpinion.Impossible, 0f)
            val surplus = evaluation.getTradeAcceptability(seenByThem, them, us, true)
            if (surplus == Int.MIN_VALUE) return DealMood(DealOpinion.Impossible, 0f)

            val onlyOurGifts = Trade().apply { set(seenByThem); ourOffers.clear() }
            val gain = evaluation.getTradeAcceptability(onlyOurGifts, them, us, true)
            return rate(surplus, gain)
        }

        /** @param surplus gain minus cost, for them
         *  @param gain What they get is worth to them */
        fun rate(surplus: Int, gain: Int): DealMood {
            val cost = gain.toFloat() - surplus
            val scale = max(minimumValue, max(gain.toFloat(), cost))
            val share = surplus / scale
            val opinion = when {
                share >= delightedShare -> DealOpinion.Delighted
                surplus >= max(fragileGold, (scale * fragileShare).toInt()) -> DealOpinion.Accepts
                surplus >= 0 -> DealOpinion.BarelyAccepts
                share >= -closeShare -> DealOpinion.AlmostThere
                else -> DealOpinion.Refuses
            }
            return DealMood(opinion, (0.5f + share / 2).coerceIn(0f, 1f))
        }
    }
}
