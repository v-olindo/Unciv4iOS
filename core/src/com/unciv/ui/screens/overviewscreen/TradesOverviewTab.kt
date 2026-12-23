package com.unciv.ui.screens.overviewscreen

import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.models.translations.tr
import com.unciv.utils.Display
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeOffersList
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.view.CivView

class TradesOverviewTab(
    viewingPlayer: CivView,
    overviewScreen: EmpireOverviewScreen
) : EmpireOverviewTab(viewingPlayer, overviewScreen) {
    val game = overviewScreen.game

    /** A line of the phone table */
    private class Deal(val otherCiv: Civilization, val trade: Trade, val isPending: Boolean) {
        val turnsLeft = (trade.ourOffers + trade.theirOffers).maxOfOrNull { it.duration } ?: 0
    }

    init {
        if (Display.isPhoneSized()) createPhoneTable()
        else createLayout()
    }

    private fun createPhoneTable() {
        val us = viewingPlayer.getCiv()
        val pending = us.diplomacy.values.flatMap { diplomacy ->
            diplomacy.otherCiv.tradeRequests.filter { it.requestingCiv == us.civID }
                .map { Deal(diplomacy.otherCiv, it.trade.reverse(), isPending = true) }
        }
        val current = us.diplomacy.values.flatMap { diplomacy -> diplomacy.trades.map { Deal(diplomacy.otherCiv, it, isPending = false) } }
            .sortedBy { it.turnsLeft }
        fun offers(list: TradeOffersList) = list.joinToString("\n") { it.getOfferText().replace("\n", " ") }.ifEmpty { "-" }
        fun text(value: String) = Label(value, BaseScreen.skin).apply { setAlignment(Align.center) }

        val name = PhoneColumn<Deal>("Civilization", { it.otherCiv.civName.tr(hideIcons = true) }, Align.left) { deal ->
            Table().apply {
                add(ImageGetter.getNationPortrait(deal.otherCiv.nation, 40f)).padRight(8f)
                add(deal.otherCiv.civName.toLabel(hideIcons = true))
            }
        }
        val columns = listOf(name,
            PhoneColumn("We give", { offers(it.trade.ourOffers) }) { text(offers(it.trade.ourOffers)) },
            PhoneColumn("They give", { offers(it.trade.theirOffers) }) { text(offers(it.trade.theirOffers)) },
            PhoneColumn("Turns", { it.turnsLeft }) { it.turnsLeft.toString().toLabel() },
            PhoneColumn("Status", { if (it.isPending) 1 else 0 }) { (if (it.isPending) "Pending" else "Current").toLabel() })
        add(PhoneSortableTable(columns, pending + current, Unit, PhoneColumn.SortState(name), viewingPlayer, 40f,
            overviewScreen.stage.width - 8f, overviewScreen.centerAreaHeight - 20f
        ) { deal ->
            if (!deal.otherCiv.isDefeated() && !viewingPlayer.isSpectator())
                game.pushScreen { DiplomacyScreen(viewingPlayer, viewingPlayer.gameView.getForeignCivView(deal.otherCiv)) }
        })
    }

    private fun createLayout() {
        defaults().pad(10f)
        val diplomaciesWithPendingTrade = viewingPlayer.getCiv().diplomacy.values.filter { it.otherCiv.tradeRequests.any { it.requestingCiv == viewingPlayer.getCiv().civID } }
        if (diplomaciesWithPendingTrade.isNotEmpty())
            add("Pending trades".toLabel(fontSize = Constants.headingFontSize)).padTop(10f).row()
        for (diplomacy in diplomaciesWithPendingTrade) {
            for (tradeRequest in diplomacy.otherCiv.tradeRequests.filter { it.requestingCiv == viewingPlayer.getCiv().civID })
                add(createTradeTable(tradeRequest.trade.reverse(), diplomacy.otherCiv)).row()
        }

        val diplomaciesWithExistingTrade = viewingPlayer.getCiv().diplomacy.values.filter { it.trades.isNotEmpty() }
            .sortedWith { diplomacyManager1, diplomacyManager2 ->
                val d1OffersFromFirstTrade = diplomacyManager1.trades.first().ourOffers
                val d2OffersFromFirstTrade = diplomacyManager2.trades.first().ourOffers
                val d1MaxDuration = if (d1OffersFromFirstTrade.isEmpty()) 0 else d1OffersFromFirstTrade.maxByOrNull { it.duration }!!.duration
                val d2MaxDuration = if (d2OffersFromFirstTrade.isEmpty()) 0 else d2OffersFromFirstTrade.maxByOrNull { it.duration }!!.duration
                when {
                    d1MaxDuration > d2MaxDuration -> 1
                    d1MaxDuration == d2MaxDuration -> 0
                    else -> -1
                }
            }
        if (diplomaciesWithExistingTrade.isNotEmpty())
            add("Current trades".toLabel(fontSize = Constants.headingFontSize)).padTop(10f).row()
        for (diplomacy in diplomaciesWithExistingTrade) {
            for (trade in diplomacy.trades)
                add(createTradeTable(trade, diplomacy.otherCiv)).row()
        }
    }

    private fun createTradeTable(trade: Trade, otherCiv: Civilization) = Table().apply {
        add(createOffersTable(viewingPlayer.getCiv(), trade.ourOffers, trade.theirOffers.size)).minWidth(overviewScreen.stage.width/4).fillY()
        add(createOffersTable(otherCiv, trade.theirOffers, trade.ourOffers.size)).minWidth(overviewScreen.stage.width/4).fillY()
    }

    private fun createOffersTable(civ: Civilization, offersList: TradeOffersList, numberOfOtherSidesOffers: Int): Table {
        val table = Table()
        table.defaults().pad(10f)
        table.background = BaseScreen.skinStrings.getUiBackground(
            "OverviewScreen/TradesOverviewTab/OffersTable",
            tintColor = civ.nation.getOuterColor()
        )
        val titleTable = Table()
        titleTable.add(ImageGetter.getNationPortrait(civ.nation, 30f)).padRight(5f)
        titleTable.add(civ.civName.toLabel(civ.nation.getInnerColor(), hideIcons = true))
        table.add(titleTable).row()
        table.addSeparator()
        for (offer in offersList) {
            var offerText = offer.getOfferText()
            if (!offerText.contains("\n")) offerText += "\n"
            table.add(offerText.toLabel(civ.nation.getInnerColor(), alignment = Align.center)).row()
        }
        repeat(numberOfOtherSidesOffers - offersList.size) {
            table.add("\n".toLabel())
                .row() // we want both sides of the general table to have the same number of rows
        }
        return table
    }
}
