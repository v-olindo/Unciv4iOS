package com.unciv.ui.screens.diplomacyscreen.scene

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.UncivGame
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PopupAlert
import com.unciv.logic.civilization.diplomacy.Demand
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOffersList
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.extensions.toStringSigned
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.theme.dimWithReason

/** Facts and actions about another major civilization */
internal class MajorCivDesk(private val scene: DiplomacyScene, private val other: Civilization) {
    private val style = scene.style
    private val viewer = scene.viewer
    private val ours = viewer.getDiplomacyManager(other)!!
    private val theirs = other.getDiplomacyManager(viewer)!!

    fun showMain() = scene.setDesk("Relations", getFacts(), scene.getActionGrid(getActions()))

    //region Facts
    private fun getFacts(): Table {
        val summary = RelationshipSummary(viewer, other)
        val table = Table().apply { defaults().growX() }
        fun addSection(title: String) = table.add(style.sectionHeader(title)).padTop(4f).row()

        if (!(other.isHuman() && viewer.isHuman())) for (reason in summary.reasons) {
            val row = Table()
            val color = if (reason.value < 0) style.bad else style.good
            row.add(style.text(reason.value.toStringSigned(), style.body, color)).width(style.touch * 0.8f).padLeft(10f)
            row.add(style.wrapped(reason.text, style.small)).growX().left()
            table.add(row).padTop(3f).padBottom(3f).row()
        }

        if (summary.commitments.isNotEmpty() || summary.promises.isNotEmpty()) {
            addSection("Treaties")
            for (commitment in summary.commitments) table.add(getCommitmentRow(commitment)).padTop(2f).padBottom(2f).row()
            for (promise in summary.promises)
                table.add(style.wrapped(promise, style.small)).pad(3f, 10f, 3f, 10f).row()
        }

        fun addCivs(title: String, civs: List<Civilization>) {
            if (civs.isEmpty()) return
            addSection(title)
            val row = Table()
            // As many as fit: with many civilizations one row would push the whole panel off its edge
            val perRow = ((scene.deskWidth - 16f) / style.touch).toInt().coerceAtLeast(1)
            // One row, as more rows would end up half under the buttons: the rest opens with a tap
            fun fill(shown: Int) {
                row.clearChildren()
                for ((index, civ) in civs.take(shown).withIndex()) {
                    val button = Table()
                    button.touchable = Touchable.enabled
                    button.add(ImageGetter.getNationPortrait(civ.nation, style.icon - 6f))
                    button.onClick { scene.select(civ) }
                    row.add(button).size(style.touch)
                    if ((index + 1) % perRow == 0) row.row()
                }
                if (shown >= civs.size) return
                val more = Table()
                more.touchable = Touchable.enabled
                more.add(style.text("+${(civs.size - shown).tr()}", style.body))
                more.onClick { fill(civs.size) }
                row.add(more).size(style.touch)
            }
            fill(if (civs.size <= perRow) civs.size else perRow - 1)
            table.add(row.left()).row()
        }
        addCivs("Common enemies", summary.commonEnemies)
        addCivs("They are at war with", summary.theirOtherEnemies)
        addCivs("Their allies", summary.theirAllies)

        if (!viewer.isAtWarWith(other)) {
            addResources("They would like", summary.theyWant, table, ::addSection) { it.ourOffers }
            addResources("They could offer us", summary.weWant, table, ::addSection) { it.theirOffers }
        }
        if (!table.hasChildren()) table.add(style.wrapped("Nothing stands between you yet.", style.body, style.muted)).pad(16f)
        return table
    }

    private fun getCommitmentRow(commitment: RelationshipSummary.Commitment): Table {
        val row = Table()
        val who = when (commitment.direction) {
            RelationshipSummary.Direction.Mutual -> ""
            RelationshipSummary.Direction.WeGive -> "From us"
            RelationshipSummary.Direction.TheyGive -> "From them"
        }
        val amount = if (commitment.amount > 1) " (${commitment.amount.tr()})" else ""
        val name = commitment.name.tr() + amount
        row.add(style.text(name, style.small + 1, if (commitment.isFriendly) Color.WHITE else style.bad)).left().padLeft(10f)
        if (who.isNotEmpty()) row.add(style.ellipsis(who, style.small - 1, style.muted)).minWidth(0f).left().padLeft(10f)
        row.add().growX()
        row.add(style.text(commitment.turns.tr() + "\u2009" + Fonts.turn, style.small, style.muted)).padRight(10f)
        return row
    }

    private fun addResources(title: String, offers: List<TradeOffer>, table: Table, addSection: (String) -> Unit, getSide: (Trade) -> TradeOffersList) {
        if (offers.isEmpty()) return
        addSection(title)
        val row = Table()
        val perRow = (scene.deskWidth / (style.touch * 2.4f)).toInt().coerceAtLeast(1)
        for ((index, offer) in offers.withIndex()) {
            val item = Table()
            item.add(ImageGetter.getResourcePortrait(offer.name, style.inline + 4f)).padRight(8f)
            item.add(style.ellipsis(offer.name, style.small)).minWidth(0f).growX().left().padTopDescent()
            // The quickest way to talk about it
            if (scene.canAct) {
                item.touchable = Touchable.enabled
                item.onClick { scene.showTrade(other, Trade().also { getSide(it).add(offer.copy(amount = 1)) }) }
            }
            row.add(item).width(scene.deskWidth / perRow - 16f).height(if (scene.canAct) style.touch else style.touch * 0.75f).padLeft(10f)
            if ((index + 1) % perRow == 0) row.row()
        }
        table.add(row.left()).row()
    }
    //endregion

    //region Actions
    private fun getActions(): List<DeskAction> {
        val actions = ArrayList<DeskAction>()
        val canRelationsChange = !viewer.gameInfo.ruleset.modOptions.hasUnique(UniqueType.DiplomaticRelationshipsCannotChange)
        if (viewer.isAtWarWith(other)) {
            if (canRelationsChange) {
                // Nobody talks right after a declaration of war
                val turnsLeft = theirs.getFlag(DiplomacyFlags.DeclaredWar).takeIf { theirs.hasFlag(DiplomacyFlags.DeclaredWar) }
                actions += DeskAction("Negotiate Peace", "OtherIcons/Diplomacy", if (turnsLeft == null) "" else "In [$turnsLeft] turns",
                    isPossible = turnsLeft == null, isPrimary = true) { scene.showTrade(other, offerPeace = true) }
            }
        } else {
            actions += DeskAction("Trade", "OtherIcons/Swap", isPrimary = true) { scene.showTrade(other) }
            actions += getFriendshipAction()
        }
        actions += DeskAction("Demands", "OtherIcons/Speaker") { showDemands() }
        if (!viewer.isAtWarWith(other)) {
            val isFriend = ours.hasFlag(DiplomacyFlags.DeclarationOfFriendship)
            val denouncedFor = ours.getFlag(DiplomacyFlags.Denunciation)
            actions += DeskAction("Denounce", "OtherIcons/ExclamationMark",
                when {
                    ours.hasFlag(DiplomacyFlags.Denunciation) -> "[$denouncedFor] turns remaining"
                    isFriend -> "You are friends"
                    else -> "For [30] turns"
                }, isPossible = !isFriend && !ours.hasFlag(DiplomacyFlags.Denunciation)) { askToDenounce() }
            if (canRelationsChange) actions += getWarAction(scene, other)
        }
        actions += getMapAction(scene, other)
        return actions
    }

    private fun getFriendshipAction(): DeskAction {
        val isFriend = ours.hasFlag(DiplomacyFlags.DeclarationOfFriendship)
        val isAsked = other.popupAlerts.any { it.type == AlertType.DeclarationOfFriendship && it.value == viewer.civID }
        return DeskAction("Offer friendship", "OtherIcons/DiplomacyW",
            when {
                isFriend -> "[${ours.getFlag(DiplomacyFlags.DeclarationOfFriendship)}] turns remaining"
                isAsked -> "Awaiting their answer"
                else -> "For [30] turns"
            }, isPossible = !isFriend && !isAsked, reason = if (isAsked) "They will answer on their turn" else "You are friends"
        ) {
            other.popupAlerts.add(PopupAlert(AlertType.DeclarationOfFriendship, viewer.civID))
            scene.showMain()
        }
    }

    private fun askToDenounce() {
        ConfirmPopup(scene.screen, "Denounce [${other.civName}]?", "Denounce ([30] turns)") {
            ours.denounce()
            UncivGame.Current.musicController.playVoice("${other.nation.name}.denounced")
            scene.say(other.nation.denounced.ifEmpty { "We will remember this." })
        }.open()
    }

    private fun showDemands() {
        val table = Table()
        for (demand in Demand.entries) {
            if (!demand.show(viewer)) continue
            val isAsked = other.popupAlerts.any { it.type == demand.demandAlert && it.value == viewer.civID }
            val note = when {
                ours.hasFlag(demand.agreedToDemand) -> "They promised this. [${ours.getFlag(demand.agreedToDemand)}] turns remaining"
                isAsked -> "They will answer on their turn"
                else -> ""
            }
            val button = style.actionButton(scene.deskWidth, demand.demandText, "OtherIcons/Speaker", note)
            if (note.isEmpty() && scene.canAct) button.onClick {
                other.popupAlerts.add(PopupAlert(demand.demandAlert, viewer.civID))
                showDemands()
            } else button.dimWithReason(note.ifEmpty { notYourTurn })
            table.add(button).growX().height(style.touch).pad(3f).row()
        }
        scene.setDesk("Demands", table, null, onBack = scene::showMain)
    }
    //endregion

    companion object {
        fun getWarAction(scene: DiplomacyScene, other: Civilization): DeskAction {
            val diplomacy = scene.viewer.getDiplomacyManager(other)!!
            val peaceFor = diplomacy.turnsToPeaceTreaty()
            return DeskAction("Declare war", "OtherIcons/War", if (peaceFor > 0) "Peace for [$peaceFor] turns" else "",
                isPossible = peaceFor == 0, isDangerous = true
            ) {
                ConfirmPopup(scene.screen, scene.screen.getDeclareWarButtonText(other), "Declare war") {
                    diplomacy.declareWar()
                    val music = UncivGame.Current.musicController
                    music.chooseTrack(other.civName, MusicMood.War, MusicTrackChooserFlags.setSpecific)
                    music.playVoice("${other.civName}.attacked")
                    scene.say(other.nation.attacked)
                }.open()
            }
        }

        fun getMapAction(scene: DiplomacyScene, other: Civilization): DeskAction {
            val capital = other.getCapital()
            val isKnown = capital != null && scene.viewer.hasExplored(capital.getCenterTile())
            return DeskAction("Show on map", "OtherIcons/Search", if (isKnown) "" else "Capital not found yet", isPossible = isKnown) {
                val worldScreen = UncivGame.Current.resetToWorldScreen()
                worldScreen.mapHolder.setCenterPosition(capital!!.location.toHexCoord(), selectUnit = false)
            }
        }
    }
}
