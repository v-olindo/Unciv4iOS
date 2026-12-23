package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Cell
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton.TextButtonStyle
import com.unciv.GUI
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.NotificationCategory
import com.unciv.logic.civilization.NotificationIcon
import com.unciv.logic.trade.TradeLogic
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.pad
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.widgets.AutoScrollPane as ScrollPane
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.ui.screens.diplomacyscreen.LeaderIntroTable
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderMoods
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderStrip
import com.unciv.ui.screens.diplomacyscreen.scene.TradeDesk
import com.unciv.ui.theme.LeaderMood
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.ThemeStyles
import kotlin.math.max
import kotlin.math.min
import yairm210.purity.annotations.Readonly

/* TODO:
    different Notification wording for peace treaties?
    Let Notification jump to Diplomacy.trade with empty offers (accepted)
        or a clone of the rejected offer (denied) ...?
*/

/**
 * [Popup] communicating trade offers of others to the player.
 *
 * Called in [WorldScreen].update, which checks if there are any in viewingCiv.tradeRequests.
 *
 * @param worldScreen The parent screen
 */
class TradePopup(private val worldScreen: WorldScreen, index: Int = 0) : Popup(worldScreen) {
    val viewingCiv = worldScreen.selectedGameView.civView.getCiv()
    val tradeRequest = viewingCiv.tradeRequests[index]

    init {
        val requestingCiv = worldScreen.gameInfo.getCivilization(tradeRequest.requestingCiv)
        val nation = requestingCiv.nation
        val trade = tradeRequest.trade


        if (viewingCiv.tradeRequests.size > 1) addPager(index)

        val strip = LeaderStrip.create(worldScreen, requestingCiv, maxWidth = 860f, mood = LeaderMoods.of(requestingCiv, viewingCiv))
        if (strip == null) addClassicContent(requestingCiv)
        else {
            strip.say(nation.tradeRequest)
            add(strip).width(strip.stripWidth).padBottom(8f).row()
            if (tradeRequest.counterofferTo != null)
                addGoodSizedLabel("Counteroffer: they ask for more").apply { actor.color = Color.ORANGE }.row()
            addOffers(requestingCiv, strip.stripWidth)
        }
        bottomTable.defaults().minHeight(PanelStyle.minTouchSize).growX()
        // Next to each other if there is room, which leaves more height for the offers
        val isOneRow = strip != null && !worldScreen.isPortrait()
        fun Cell<*>.endButton() { if (!isOneRow) row() }

        // Starting playback here assumes the TradePopup is shown immediately
        UncivGame.Current.musicController.playVoice("${requestingCiv.civName}.tradeRequest")

        addButton("Sounds good!", 'y', if (strip == null) null else BaseScreen.skin.get("positive", TextButtonStyle::class.java)) {
            val tradeLogic = TradeLogic(viewingCiv, requestingCiv)
            tradeLogic.currentTrade.set(trade)
            tradeLogic.acceptTrade()
            close()
            // On touch a passing word of thanks, so answering takes one tap
            if (GUI.isTouchPlatform) {
                AlertToast.show(worldScreen, listOf("{${requestingCiv.civName}}: {Excellent!}"))
                worldScreen.shouldUpdate = true // there may be another offer
            } else TradeThanksPopup(requestingCiv, worldScreen)
            requestingCiv.addNotification("[${viewingCiv.civName}] has accepted your trade request", NotificationCategory.Trade, viewingCiv.civName, NotificationIcon.Trade)
        }.endButton()

        addButton("Not this time.", 'n') {
            tradeRequest.decline(viewingCiv)
            close()
            requestingCiv.addNotification("[${viewingCiv.civName}] has denied your trade request", NotificationCategory.Trade, viewingCiv.civName, NotificationIcon.Trade)
            worldScreen.shouldUpdate = true
        }.endButton()

        addButton("How about something else...", 'e') {
            // This answers the offer as well: without a cool-down it would be back within a turn or two
            tradeRequest.decline(viewingCiv)
            close()
            worldScreen.game.pushScreen {
                DiplomacyScreen(
                    worldScreen.selectedGameView.civView,
                    worldScreen.selectedGameView.getForeignCivView(requestingCiv),
                    trade
                )
            }
            worldScreen.shouldUpdate = true
        }.endButton()
    }

    /** Several offers can be looked through before any of them is answered */
    private fun addPager(index: Int) {
        val count = viewingCiv.tradeRequests.size
        fun arrow(step: Int): Table {
            val image = ImageGetter.getImage("OtherIcons/BackArrow")
            image.setSize(28f, 28f)
            image.setOrigin(Align.center)
            if (step > 0) image.rotation = 180f
            val button = Table()
            button.add(image).size(28f)
            button.touchable = Touchable.enabled
            button.onClick {
                super.close() // not close(), that would drop the offer
                TradePopup(worldScreen, (index + step + count) % count).open()
            }
            return button
        }
        val pager = Table()
        pager.add(arrow(-1)).size(PanelStyle.minTouchSize)
        pager.add("Offer [${index + 1}] of [$count]".toLabel()).pad(0f, 16f, 0f, 16f)
        pager.add(arrow(1)).size(PanelStyle.minTouchSize)
        add(pager).row()
    }

    private fun getResourceNote(offer: TradeOffer): String {
        if (offer.type != TradeOfferType.Luxury_Resource && offer.type != TradeOfferType.Strategic_Resource) return ""
        return "Owned by you: [${viewingCiv.getCivResourcesByName()[offer.name]}]".tr()
    }

    /** On a counteroffer, what is different from what we proposed; `null` if nothing is */
    @Readonly private fun getCounterofferNote(offer: TradeOffer, isOurs: Boolean): String? {
        if (tradeRequest.counterofferTo == null) return null
        val proposed = tradeRequest.proposedAmount(offer, isOurs)
        if (proposed == offer.amount) return null
        return if (proposed == 0) "Added".tr() else "Was [$proposed]".tr()
    }

    /** Two columns with the same rows as on the trade table */
    private fun addOffers(requestingCiv: Civilization, width: Float) {
        val style = PanelStyle(stageToShowOn.width < stageToShowOn.height)
        val columns = Table()
        fun addColumn(title: String, offers: List<TradeOffer>, isOurs: Boolean) {
            val column = Table()
            column.add(style.text(title, style.small, ThemeStyles.headingColor, hideIcons = true)).padTop(6f).padBottom(4f).row()
            for (offer in offers) {
                val lines = offer.getOfferText().split("\n") + getResourceNote(offer)
                val change = getCounterofferNote(offer, isOurs)
                val details = (listOfNotNull(change) + lines.drop(1).filter { it.isNotEmpty() }).joinToString("  ")
                val color = if (change == null) style.muted else style.accent
                column.add(TradeDesk.getOfferRow(offer, style, width / 2 - 8f, change != null, lines.first(), details, color))
                    .growX().minHeight(style.touch * 0.85f).row()
            }
            columns.add(column).width(width / 2 - 8f).pad(0f, 4f, 0f, 4f).top()
        }
        addColumn("[${requestingCiv.civName}]'s trade offer", tradeRequest.trade.theirOffers, false)
        addColumn("Our trade offer", tradeRequest.trade.ourOffers, true)
        columns.pack()
        add(style.scroll(columns)).width(width).height(min(columns.height, stageToShowOn.height * 0.4f)).padBottom(8f).row()
    }

    private fun addClassicContent(requestingCiv: Civilization) {
        val nation = requestingCiv.nation
        val trade = tradeRequest.trade
        val ourResources = viewingCiv.getCivResourcesByName()

        add(LeaderIntroTable(requestingCiv))
        addSeparator()
        if (tradeRequest.counterofferTo != null) addGoodSizedLabel("Counteroffer: they ask for more").row()

        val tradeOffersTable = Table().apply { defaults().pad(10f) }
        tradeOffersTable.add("[${nation.name}]'s trade offer".toLabel())
        // empty column to separate offers columns better
        tradeOffersTable.add().pad(0f, 15f)
        tradeOffersTable.add("Our trade offer".toLabel())
        tradeOffersTable.row()

        
        @Readonly
        fun getOfferText(offer:TradeOffer): String {
            var tradeText = offer.getOfferText()
            getCounterofferNote(offer, offer in trade.ourOffers)?.let { tradeText += "\n" + it }
            if (offer.type == TradeOfferType.Luxury_Resource || offer.type == TradeOfferType.Strategic_Resource)
                tradeText += "\n" + "Owned by you: [${ourResources[offer.name]}]".tr()
            return tradeText
        }

        for (i in 0..max(trade.theirOffers.lastIndex, trade.ourOffers.lastIndex)) {
            if (trade.theirOffers.lastIndex < i) tradeOffersTable.add()
            else tradeOffersTable.add(getOfferText(trade.theirOffers[i]).toLabel())
            tradeOffersTable.add()
            if (trade.ourOffers.lastIndex < i) tradeOffersTable.add()
            else tradeOffersTable.add(getOfferText(trade.ourOffers[i]).toLabel())
            tradeOffersTable.row()
        }
        tradeOffersTable.pack()

        val scrollHeight = min(tradeOffersTable.height, stageToShowOn.height/2)
        add(ScrollPane(tradeOffersTable)).height(scrollHeight).row()

        addSeparator(Color.DARK_GRAY, height = 1f)

        addGoodSizedLabel(nation.tradeRequest).pad(15f).row()
    }

    override fun close() {
        viewingCiv.tradeRequests.remove(tradeRequest)
        super.close()
    }

    class TradeThanksPopup(civ: Civilization, worldScreen: WorldScreen) : Popup(worldScreen) {
        init {
            val strip = LeaderStrip.create(worldScreen, civ, mood = LeaderMood.Pleased)
            if (strip != null) {
                strip.say("Excellent!")
                add(strip).width(strip.stripWidth).padBottom(8f).row()
            } else {
                add(LeaderIntroTable(civ))
                addSeparator().padBottom(15f)
                addGoodSizedLabel("Excellent!").row()
            }
            bottomTable.defaults().minHeight(PanelStyle.minTouchSize)
            addCloseButton("Farewell.", KeyCharAndCode.SPACE) {
                worldScreen.shouldUpdate = true
                // in all cases, worldScreen.shouldUpdate should be set to true when we remove the last of the popups
                // in order for the next trade to appear immediately
            }
            open()
        }
    }
}
