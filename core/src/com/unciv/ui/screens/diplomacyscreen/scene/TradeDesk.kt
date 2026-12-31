package com.unciv.ui.screens.diplomacyscreen.scene

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.logic.trade.TradeOffersList
import com.unciv.models.ruleset.tile.ResourceSupplyList
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.popups.AskNumberPopup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.diplomacyscreen.StableOfferOrder
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.dimWithReason
import com.unciv.ui.theme.disableWithReason
import com.unciv.view.ForeignCivView
import kotlin.math.min

/**
 *  Two columns, ours and theirs. What is on the table is on top of each, everything else below it. Tapping moves it.
 *  The footer shows what they think of the deal.
 */
class TradeDesk(private val scene: DiplomacyScene, private val other: Civilization, stagedTrade: Trade?, offerPeace: Boolean) {
    private val style = scene.style
    private val viewer = scene.viewer
    private val ourView = scene.screen.viewingCivView
    private val theirView = ourView.gameView.getForeignCivView(other)
    private val trade = ourView.getTradeView(theirView)

    private val ourList = Table()
    private val theirList = Table()
    private val ourPane = style.scroll(ourList)
    private val theirPane = style.scroll(theirList)
    private val footer = Table()
    private val markWidth = style.inline * 0.75f + 18f
    private val columnWidth = (scene.deskWidth - 10f) / 2

    /** Rows stay where they were first listed: a second tap in the same place must mean the same thing again */
    private class Column {
        val order = StableOfferOrder()
        /** What was offered already when the desk opened, listed above the rest */
        var onTopKeys: Set<Pair<TradeOfferType, String>>? = null
    }
    private val ourColumn = Column()
    private val theirColumn = Column()

    init {
        if (stagedTrade != null) trade.setStagedTrade(stagedTrade)
        else if (offerPeace) {
            val treaty = TradeOffer(Constants.peaceTreaty, TradeOfferType.Treaty, speed = viewer.gameInfo.speed)
            trade.ourStagedOffers().add(treaty)
            trade.theirStagedOffers().add(treaty.copy())
        } else trade.tryLoadOurPendingOffer()
    }

    fun show() {
        val body = Table()
        body.add(style.text(viewer.civName, style.body, ThemeStyles.headingColor, hideIcons = true)).padBottom(4f)
        body.add()
        body.add(style.text(other.civName, style.body, ThemeStyles.headingColor, hideIcons = true)).padBottom(4f).row()
        body.add(ourPane).width(columnWidth).grow()
        body.add(ImageGetter.getDot(style.accent.cpy().apply { a = 0.5f })).width(2f).growY().pad(0f, 4f, 0f, 4f)
        body.add(theirPane).width(columnWidth).grow()
        update()
        scene.setDesk("Trade", body, footer, isScrolling = false, onBack = scene::showMain)
    }

    private fun update() {
        val ourScroll = ourPane.scrollY
        val theirScroll = theirPane.scrollY
        fill(ourList, ourColumn, trade.ourStagedOffers(), trade.theirStagedOffers(), trade.ourAvailableOffers(), trade.theirAvailableOffers(), ourView)
        fill(theirList, theirColumn, trade.theirStagedOffers(), trade.ourStagedOffers(), trade.theirAvailableOffers(), trade.ourAvailableOffers(), theirView)
        for ((pane, scroll) in listOf(ourPane to ourScroll, theirPane to theirScroll)) {
            pane.validate()
            pane.scrollY = scroll
            pane.updateVisualScroll()
        }
        updateFooter()
    }

    //region Lists
    private fun fill(
        list: Table, column: Column, staged: TradeOffersList, counterpart: TradeOffersList,
        available: TradeOffersList, otherSideHas: TradeOffersList, owner: ForeignCivView
    ) {
        list.clear()
        fun TradeOffer.key() = type to name
        val stagedByKey = staged.associateBy { it.key() }
        val sorted = available.sortedWith(compareBy<TradeOffer>(
            { if (UncivGame.Current.settings.orderTradeOffersByAmount) -it.amount else 0 },
            { if (it.type == TradeOfferType.City) it.getOfferText() else it.name.tr() }
        ))
        val availableKeys = sorted.mapTo(HashSet()) { it.key() }
        val rows = column.order.arrange(sorted + staged.filter { it.key() !in availableKeys }, emptyList()).map { it.offer }
        val onTopKeys = column.onTopKeys ?: stagedByKey.keys.also { column.onTopKeys = it.toSet() }

        val untradable: ResourceSupplyList = owner.getPerTurnResourcesWithOriginsForTrade().removeAll(Constants.tradable)
        fun addRow(offer: TradeOffer) {
            val row = stagedByKey[offer.key()]?.let { getStagedRow(owner, offer, it, staged, counterpart, untradable.sumBy(offer.name)) }
                ?: getAvailableRow(owner, offer, staged, counterpart, otherSideHas, untradable.sumBy(offer.name))
            list.add(row).growX().minHeight(style.touch).padBottom(2f).row()
        }
        for (offer in rows) if (offer.key() in onTopKeys) addRow(offer)
        for (type in TradeOfferType.entries) {
            val offers = rows.filter { it.type == type && it.key() !in onTopKeys }
            if (offers.isEmpty()) continue
            val title = getTitle(type)
            if (title.isNotEmpty()) list.add(style.sectionHeader(title)).growX().padTop(4f).row()
            for (offer in offers) addRow(offer)
        }
    }

    /** Something that is not on the table. Tapping puts it there, one at a time. */
    private fun getAvailableRow(
        owner: ForeignCivView, offer: TradeOffer, staged: TradeOffersList, counterpart: TradeOffersList,
        otherSideHas: TradeOffersList, untradable: Int
    ): Table {
        val type = offer.type
        val isPossible = isPossible(offer) && scene.canAct
        val isWanted = (type == TradeOfferType.Luxury_Resource || type == TradeOfferType.Strategic_Resource)
            && isPossible && RelationshipSummary.isMissing(offer, otherSideHas)
        val lines = offer.getOfferText(untradable).split("\n")
        val details = lines.drop(1).joinToString("  ")
        val row = if (isWanted) getOfferRow(offer, style, columnWidth - markWidth, false, lines.first(),
                (if (owner == ourView) "New for them" else "New for us").tr() + "  " + details, style.good)
            else getOfferRow(offer, style, columnWidth - markWidth, false, lines.first(), details)
        val mark = ImageGetter.getImage("OtherIcons/New")
        mark.color = style.accent
        mark.isVisible = isPossible
        row.add(mark).size(markWidth - 18f).pad(0f, 6f, 0f, 12f)
        if (isPossible) {
            row.touchable = Touchable.enabled
            row.onClick {
                if (type.numberType == TradeOfferType.TradeTypeNumberType.Gold) askForGold(offer, staged, owner)
                else {
                    val amount = if (type == TradeOfferType.Treaty) offer.amount else min(1, offer.amount)
                    add(offer.copy(amount = amount), staged, counterpart)
                }
            }
        } else row.dimWithReason(when {
            !scene.canAct -> notYourTurn
            offer.name == Constants.researchAgreement && offer.isTradable() -> "Together you don't have enough gold for this."
            else -> "There is none left to trade."
        }, 0.45f)
        return row
    }

    /** Something on the table. Tapping adds another one of what there is several of, the X takes it back. */
    private fun getStagedRow(
        owner: ForeignCivView, offer: TradeOffer, onTable: TradeOffer, staged: TradeOffersList,
        counterpart: TradeOffersList, untradable: Int
    ): Table {
        val isGold = onTable.type.numberType == TradeOfferType.TradeTypeNumberType.Gold
        val isCounted = onTable.type == TradeOfferType.Luxury_Resource || onTable.type == TradeOfferType.Strategic_Resource
            || onTable.type == TradeOfferType.Stockpiled_Resource
        val left = if (isCounted) offer.amount - onTable.amount else 0
        val lines = onTable.getOfferText(untradable).split("\n")
        val details = (lines.drop(1) + listOfNotNull("[$left] more".tr().takeIf { left > 0 })).joinToString("  ")
        val content = getOfferRow(onTable, style, columnWidth - markWidth, true, lines.first(), details)
        content.background = null
        val row = Table()
        row.background = style.rowSelected()
        row.add(content).growX().fillY().minWidth(0f)

        val canRemove = scene.canAct && onTable.name != Constants.peaceTreaty
        fun remove() {
            if (isGold) {
                staged.removeAll { it.type == onTable.type }
                onChange()
            } else add(onTable.copy(amount = -onTable.amount), staged, counterpart)
        }
        val mark = Table()
        mark.add(ImageGetter.getImage("OtherIcons/Close")).size(markWidth - 18f)
        mark.isVisible = canRemove
        row.add(mark).width(markWidth).fillY()
        if (canRemove) {
            mark.touchable = Touchable.enabled
            mark.onClick { remove() }
            // Where there is only the one, a second tap on the same row takes it back
            if (isGold || left > 0 || !isCounted || offer.amount == 1) {
                content.touchable = Touchable.enabled
                content.onClick {
                    when {
                        isGold -> askForGold(offer, staged, owner)
                        left > 0 -> add(onTable.copy(amount = 1), staged, counterpart)
                        else -> remove()
                    }
                }
            }
        }
        return row
    }

    private fun getTitle(type: TradeOfferType) = when (type) {
        TradeOfferType.Luxury_Resource -> "Luxury resources"
        TradeOfferType.Strategic_Resource -> "Strategic resources"
        TradeOfferType.Stockpiled_Resource -> "Stockpiled resources"
        TradeOfferType.Technology -> "Technologies"
        TradeOfferType.WarDeclaration -> "Declarations of war"
        TradeOfferType.PeaceProposal -> "Peace Proposals"
        TradeOfferType.City -> "Cities"
        else -> ""
    }

    private fun isPossible(offer: TradeOffer): Boolean {
        if (!offer.isTradable() || offer.name == Constants.peaceTreaty) return false // Without a peace treaty there is nothing to talk about
        // One can give the other the gold for it
        return offer.name != Constants.researchAgreement
            || ourView.gold + theirView.gold > ourView.getResearchAgreementCost(theirView) * 2
    }

    //endregion

    //region Changes
    /** A negative amount takes it back */
    private fun add(offer: TradeOffer, staged: TradeOffersList, counterpart: TradeOffersList) {
        staged.add(offer.copy())
        if (offer.type == TradeOfferType.Treaty) counterpart.add(offer.copy())
        onChange()
    }

    private fun askForGold(offer: TradeOffer, staged: TradeOffersList, owner: ForeignCivView) {
        val existing = staged.firstOrNull { it.type == offer.type }
        val isPerTurn = offer.type == TradeOfferType.Gold_Per_Turn
        val most = if (isPerTurn) owner.getGoldPerTurn() else owner.gold
        AskNumberPopup(scene.screen,
            label = "Enter the amount of gold",
            icon = ImageGetter.getStatIcon("Gold").surroundWithCircle(80f, color = BaseScreen.skinStrings.getNamedColor("ink-950", ImageGetter.CHARCOAL)),
            defaultValue = existing?.amount ?: min(if (isPerTurn) 1 else 50, most),
            amountButtons = if (isPerTurn) listOf(5, 15) else listOf(50, 500),
            bounds = IntRange(0, most.coerceAtLeast(0)),
            actionOnOk = { amount ->
                staged.removeAll { it.type == offer.type }
                if (amount > 0) staged.add(offer.copy(amount = amount))
                onChange()
            }
        ).open()
    }

    private fun onChange() {
        trade.tryRetractOffer() // They should not answer to something that is no longer meant
        update()
    }

    private fun send() {
        payForResearch()
        trade.tryProposeStagedTrade()
        update()
    }

    /** Both have to be able to pay for a research agreement, else the other one gives the missing gold */
    private fun payForResearch() {
        if (trade.ourStagedOffers().none { it.name == Constants.researchAgreement }) return
        val cost = ourView.getResearchAgreementCost(theirView)
        fun goldIn(offers: TradeOffersList) = offers.firstOrNull { it.type == TradeOfferType.Gold }?.amount ?: 0
        val oursAfter = ourView.gold + goldIn(trade.theirStagedOffers()) - cost
        val theirsAfter = theirView.gold + goldIn(trade.ourStagedOffers()) - cost
        if (oursAfter < 0) trade.theirStagedOffers().add(
            trade.theirAvailableOffers().first { it.type == TradeOfferType.Gold }.copy(amount = -oursAfter))
        if (theirsAfter < 0) trade.ourStagedOffers().add(
            trade.ourAvailableOffers().first { it.type == TradeOfferType.Gold }.copy(amount = -theirsAfter))
    }
    //endregion

    private fun updateFooter() {
        footer.clear()
        val isPending = trade.hasPendingOfferFromUs()
        val isEmpty = trade.ourStagedOffers().isEmpty() && trade.theirStagedOffers().isEmpty()
        val button = style.textButton(if (isPending) "Retract offer" else "Offer trade", isPrimary = !isPending)
        val buttonWidth = button.prefWidth.coerceIn(style.touch * 2.6f, scene.deskWidth * 0.45f)
        val textWidth = scene.deskWidth - buttonWidth - 30f
        val status = Table()
        if (isPending) status.add(style.wrapped("Offer sent. They'll decide on their turn.", style.small, style.accent)).width(textWidth)
        else if (isEmpty) status.add(style.wrapped("Tap what you want to give or get.", style.small, style.muted)).width(textWidth)
        else if (other.isHuman()) status.add(style.wrapped("They'll decide on their turn", style.small, style.muted)).width(textWidth)
        else {
            val staged = Trade()
            staged.ourOffers += trade.ourStagedOffers()
            staged.theirOffers += trade.theirStagedOffers()
            status.add(getMoodTable(DealMood.get(staged, viewer, other), style, textWidth))
        }
        footer.add(status).width(textWidth).padLeft(8f).padRight(12f)

        button.onClick { if (isPending) onChange() else send() }
        if (!scene.canAct) button.disableWithReason(notYourTurn)
        else if (isEmpty) button.disableWithReason("Tap what you want to give or get.")
        footer.add(button).width(buttonWidth).height(style.touch - 4f).pad(2f)
    }

    companion object {
        /** One thing to give or get. The texts are already translated.
         *  @param width Of the row, without whatever is added to it. Longer texts wrap, so the row needs a cell that can grow. */
        fun getOfferRow(offer: TradeOffer, style: PanelStyle, width: Float, isStaged: Boolean, title: String, details: String, detailsColor: Color = style.muted): Table {
            val row = Table()
            row.background = if (isStaged) style.rowSelected() else style.row()
            val icon = getOfferIcon(offer, style)
            if (icon != null) row.add(icon).size(style.inline + 6f).pad(0f, 8f, 0f, 8f)
            else row.add().width(10f)
            val texts = Table()
            // The cost of an agreement would be the first thing to be cut off
            val isResearch = offer.name == Constants.researchAgreement
            val name = when {
                offer.type == TradeOfferType.Gold -> "Gold".tr(hideIcons = true, hideStats = true) + " (${offer.amount.tr()})"
                isResearch -> offer.name.tr(hideIcons = true)
                else -> title
            }
            val note = if (isResearch) "-${offer.amount.tr()}${Fonts.gold}  $details" else details
            // "Declare war on The Netherlands" does not fit into one line, and must not lose its end
            val textWidth = width - (if (icon != null) style.inline + 22f else 10f) - row.padLeft - row.padRight
            fun addWrapped(text: String, size: Int, color: Color) {
                val label = style.wrapped("", size, color).apply { setText(text) }
                // A little smaller is better than a second line, and than a break within a long word
                val share = textWidth / style.text("", size).apply { setText(text) }.prefWidth
                val smallest = if (' ' in label.text.toString()) 0.8f else 0.65f // One word has no good place to break
                if (share in smallest..1f) label.setFontScale(label.fontScaleX * share * 0.99f)
                label.width = textWidth // The height depends on it
                texts.add(label).width(textWidth).left().row()
            }
            addWrapped(name, style.small + 1, Color.WHITE)
            // Not translated again, which would leave out the hourglass
            if (note.isNotEmpty()) addWrapped(note, style.small - 3, detailsColor)
            row.add(texts).growX().minWidth(0f)
            return row
        }

        fun getOfferIcon(offer: TradeOffer, style: PanelStyle): Actor? {
            fun image(name: String) = StatArt.paintedOr(name, style.accent)
            return when (offer.type) {
                TradeOfferType.Embassy -> image("OtherIcons/Star")
                TradeOfferType.Gold, TradeOfferType.Gold_Per_Turn -> ImageGetter.getStatIcon("Gold")
                TradeOfferType.Luxury_Resource, TradeOfferType.Strategic_Resource, TradeOfferType.Stockpiled_Resource ->
                    ImageGetter.getResourcePortrait(offer.name, style.inline + 6f)
                TradeOfferType.WarDeclaration, TradeOfferType.PeaceProposal, TradeOfferType.Introduction -> {
                    val nation = UncivGame.Current.gameInfo!!.civilizations.firstOrNull { it.civID == offer.name }?.nation ?: return null
                    ImageGetter.getNationPortrait(nation, style.inline + 6f)
                }
                TradeOfferType.Technology -> ImageGetter.getTechIconPortrait(offer.name, style.inline + 6f)
                TradeOfferType.City -> image("OtherIcons/Cities")
                TradeOfferType.Treaty, TradeOfferType.Agreement -> image("OtherIcons/DiplomacyW")
            }
        }

        /** A bar with the point from which they agree in its middle, and the same in words */
        fun getMoodTable(mood: DealMood, style: PanelStyle, width: Float): Table {
            val color = when {
                mood.opinion == DealOpinion.AlmostThere || mood.opinion == DealOpinion.BarelyAccepts -> style.accent
                mood.opinion.isAccepted -> style.good
                else -> style.bad
            }
            val table = Table()
            table.add(style.wrapped(mood.opinion.text, style.small, color)).width(width).left().row()
            val bar = style.bar(width, 12f, mood.balance, color)
            val middle = ImageGetter.getDot(Color.WHITE)
            middle.setSize(3f, 18f)
            middle.setPosition(width / 2 - 1.5f, -3f)
            bar.addActor(middle)
            table.add(bar).size(width, 12f).left()
            return table
        }
    }
}
