package com.unciv.ui.screens.diplomacyscreen.scene

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PopupAlert
import com.unciv.logic.civilization.diplomacy.CityStateFunctions
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.civilization.diplomacy.RelationshipLevel
import com.unciv.logic.map.tile.Tile
import com.unciv.logic.trade.TradeLogic
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.models.ruleset.tile.ResourceType
import com.unciv.models.ruleset.tile.TileImprovement
import com.unciv.models.ruleset.unique.GameContext
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toStringSigned
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.theme.dimWithReason
import kotlin.math.roundToInt

/** Quests, benefits and actions of a city-state */
internal class CityStateDesk(private val scene: DiplomacyScene, private val cityState: Civilization) {
    private val style = scene.style
    private val viewer = scene.viewer
    private val functions = cityState.cityStateFunctions
    /** Influence is kept on their side */
    private val theirs = cityState.getDiplomacyManager(viewer)!!
    private val isAtWar get() = viewer.isAtWarWith(cityState)

    fun showMain() {
        functions.updateAllyCivForCityState()
        scene.setDesk("City-State", getFacts(), scene.getActionGrid(getActions()))
    }

    //region Facts
    private fun getFacts(): Table {
        val table = Table().apply { defaults().growX() }
        fun addSection(title: String) = table.add(style.sectionHeader(title)).padTop(4f).row()
        fun addText(text: String, color: Color = Color.WHITE) =
            table.add(style.wrapped(text, style.small, color)).pad(3f, 10f, 3f, 10f).row()

        addNextLevel(::addText)
        // Then the quests: they are what one can do about it
        for (quest in cityState.questManager.getAssignedQuestsFor(viewer)) {
            val influence = quest.quest.influence.toInt()
            val card = getCard(scene.getQuestMark(style.inline + 6f), quest.quest.name, if (influence > 0) influence.toStringSigned() + " {Influence}" else "")
            card.add(style.wrapped(quest.getDescription(), style.small)).colspan(3).growX().pad(0f, 10f, 4f, 10f).row()
            val details = listOfNotNull(
                if (quest.quest.duration > 0) "[${quest.getRemainingTurns()}] turns remaining".tr() else null,
                if (quest.quest.isGlobal()) quest.assignerCiv.questManager.getScoreStringForGlobalQuest(quest).tr().ifEmpty { null } else null
            ).joinToString("\n")
            if (details.isNotEmpty())
                card.add(style.wrapped(details, style.small - 1, style.muted)).colspan(3).growX().pad(0f, 10f, 6f, 10f)
            card.touchable = Touchable.enabled
            card.onClick { quest.onClickAction() }
            table.add(card).padBottom(4f).row()
        }
        for (target in cityState.getKnownCivs().filter { cityState.questManager.isWarWithMajorActive(it) && viewer != it }) {
            val card = getCard(ImageGetter.getImage("OtherIcons/War").apply { color = style.bad }, "War against [${target.civName}]", "")
            card.add(style.wrapped("We need you to help us defend against [${target.civName}]. Killing [${cityState.questManager.unitsToKill(target)}] of their military units would slow their offensive.", style.small))
                .colspan(3).growX().pad(0f, 10f, 4f, 10f).row()
            val progress = if (viewer.knows(target)) "Currently you have killed [${cityState.questManager.unitsKilledSoFar(target, viewer)}] of their military units."
                else "You need to find them first!"
            card.add(style.wrapped(progress, style.small - 1, style.muted)).colspan(3).growX().pad(0f, 10f, 6f, 10f)
            table.add(card).padBottom(4f).row()
        }

        addSection("Influence")
        addInfluence(::addText)
        addResources(table)

        val level = theirs.relationshipIgnoreAfraid()
        addBonuses("When Friends:", RelationshipLevel.Friend, level, table, ::addSection)
        addBonuses("When Allies:", RelationshipLevel.Ally, level, table, ::addSection)
        cityState.cityStateUniqueUnit?.let { unitName ->
            val techs = viewer.gameInfo.ruleset.units[unitName]!!.requiredTechs()
            val verb = if (techs.count() == 1) "is" else "are"
            addText("[${cityState.civName}] is able to provide [$unitName] once [${techs.joinToString(" and ")}] [$verb] researched.", style.muted)
        }
        return table
    }

    private fun getCard(icon: Actor, title: String, reward: String): Table {
        val card = Table()
        card.background = style.row()
        card.add(icon).size(style.inline + 6f).pad(6f, 10f, 4f, 10f)
        card.add(style.text(title, style.body, hideIcons = true)).expandX().left()
        card.add(style.text(reward, style.small, style.good)).padRight(10f).row()
        return card
    }

    private fun addNextLevel(addText: (String, Color) -> Unit) {
        val influence = theirs.getInfluence()
        val ally = cityState.allyCiv
        val isAlly = ally == viewer
        val allyInfluence = ally?.takeIf { it != viewer }?.let { cityState.getDiplomacyManager(it)!!.getInfluence() }
        if (!isAtWar) RelationScale.toNextLevel(influence, allyInfluence, isAlly)?.let { (amount, level) ->
            addText("[$amount] more influence makes you their [$level].", Color.WHITE)
        }
        if (ally != null && !isAlly) {
            val name = if (viewer.knows(ally)) ally.civName else "Unknown civilization"
            addText("Ally: [$name] with [${allyInfluence!!.toInt()}] Influence", style.muted)
        }
    }

    private fun addInfluence(addText: (String, Color) -> Unit) {
        if (theirs.relationshipIgnoreAfraid() >= RelationshipLevel.Friend) {
            val turns = theirs.getTurnsToRelationshipChange()
            if (turns != 0) addText("Relationship changes in another [$turns] turns", style.accent)
        }
        val loss = theirs.getCityStateInfluenceDegrade()
        if (loss > 0f && !isAtWar) addText("{Influence} -${(loss * 10).roundToInt() / 10f} {per turn}", style.muted)

        val protectors = functions.getProtectorCivs()
        if (protectors.isNotEmpty()) {
            val names = protectors.joinToString(", ") {
                (if (viewer.knows(it) || it == viewer) it.civName else "Unknown civilization").tr()
            }
            addText("{Protected by}: $names", style.muted)
        }
    }

    private fun addResources(table: Table) {
        val resources = functions.getCityStateResourcesForAlly().filter { it.resource.resourceType != ResourceType.Bonus }
        if (resources.isEmpty()) return
        val row = Table()
        row.add(style.text("Resources", style.small)).padTopDescent().padLeft(10f).padRight(10f)
        for (supply in resources) {
            val item = Table()
            item.touchable = Touchable.enabled
            item.add(ImageGetter.getResourcePortrait(supply.resource.name, style.inline + 4f)).padRight(5f)
            item.add(style.text(supply.amount.tr(), style.small)).padTopDescent()
            item.onClick { scene.screen.openCivilopedia(supply.resource.makeLink()) }
            row.add(item).minWidth(style.touch).height(style.touch * 0.8f)
        }
        table.add(row.left()).row()
    }

    /** Lit when they apply right now */
    private fun addBonuses(title: String, level: RelationshipLevel, current: RelationshipLevel, table: Table, addSection: (String) -> Unit) {
        val bonuses = CityStateFunctions.getCityStateBonuses(cityState.cityStateType, level).filterNot { it.isHiddenToUsers() }.toList()
        if (bonuses.isEmpty()) return
        addSection(title)
        val context = GameContext(viewer)
        for (bonus in bonuses) {
            val isActive = current == level && bonus.conditionalsApply(context)
            val row = Table()
            val mark = ImageGetter.getImage("OtherIcons/Checkmark").apply { color = style.good; isVisible = isActive }
            row.add(mark).size(style.small.toFloat()).pad(4f, 10f, 4f, 8f)
            row.add(style.wrapped(bonus.getDisplayText(), style.small, if (isActive) style.good else style.muted)).growX().left()
            table.add(row).row()
        }
    }
    //endregion

    //region Actions
    private fun getActions(): List<DeskAction> {
        val actions = ArrayList<DeskAction>()
        val whenAtWar = if (isAtWar) "You are at war" else ""
        actions += DeskAction("Give a Gift", "OtherIcons/Present", whenAtWar, isPossible = !isAtWar, isPrimary = true) { showGifts() }
        if (getPossibleImprovements().isNotEmpty()) {
            val isAllowed = theirs.getInfluence() >= 60
            actions += DeskAction("Gift Improvement", "OtherIcons/Improvements", if (isAllowed) "" else "Needs [60] influence",
                isPossible = isAllowed) { showImprovements() }
        }
        actions += getProtectionAction()
        actions += DeskAction("Demand Tribute", "OtherIcons/Banner", whenAtWar, isPossible = !isAtWar) { showTribute() }
        if (viewer.hasUnique(UniqueType.CityStateCanBeBoughtForGold)) {
            val cost = functions.getDiplomaticMarriageCost()
            actions += DeskAction("Diplomatic Marriage", "OtherIcons/NationSwap", "[$cost] Gold", isPossible = functions.canBeMarriedBy(viewer),
                reason = getMissingGold(cost) ?: "They only marry into the family of a long-standing ally.") { askToMarry(cost) }
        }
        if (!viewer.gameInfo.ruleset.modOptions.hasUnique(UniqueType.DiplomaticRelationshipsCannotChange))
            actions += if (isAtWar) getPeaceAction() else MajorCivDesk.getWarAction(scene, cityState)
        actions += MajorCivDesk.getMapAction(scene, cityState)
        return actions
    }

    private fun confirm(question: String, button: String, isPositive: Boolean, action: () -> Unit) {
        ConfirmPopup(scene.screen, question, button, isPositive) {
            action()
            scene.updateCivList()
            scene.showMain()
        }.open()
    }

    private fun getProtectionAction(): DeskAction {
        if (theirs.diplomaticStatus != DiplomaticStatus.Protector)
            return DeskAction("Pledge to protect", "OtherIcons/Shield", when {
                isAtWar -> "You are at war"
                theirs.hasFlag(DiplomacyFlags.RecentlyWithdrewProtection) -> "In [${theirs.getFlag(DiplomacyFlags.RecentlyWithdrewProtection)}] turns"
                theirs.getInfluence() < 0 -> "Needs [0] influence"
                else -> ""
            }, reason = if (theirs.hasFlag(DiplomacyFlags.RecentlyWithdrewProtection) && !isAtWar)
                "You revoked your protection recently. They will trust you again in [${theirs.getFlag(DiplomacyFlags.RecentlyWithdrewProtection)}] turns."
                else if (isAtWar) "You are at war" else "Needs [0] influence", isPossible = functions.otherCivCanPledgeProtection(viewer)) {
                confirm("Declare Protection of [${cityState.civName}]?", "Pledge to protect", true) { functions.addProtectorCiv(viewer) }
            }
        val boundFor = if (theirs.hasFlag(DiplomacyFlags.RecentlyPledgedProtection)) theirs.getFlag(DiplomacyFlags.RecentlyPledgedProtection) else 0
        return DeskAction("Revoke Protection", "OtherIcons/Shield", if (boundFor > 0) "In [$boundFor] turns" else "-${CityStateFunctions.INFLUENCE_LOST_BY_REVOKING} {Influence}",
            reason = "You pledged this recently. You can take it back in [$boundFor] turns.", isPossible = functions.otherCivCanWithdrawProtection(viewer)) {
            confirm("{Revoke protection for [${cityState.civName}]?}\n{You will lose [${CityStateFunctions.INFLUENCE_LOST_BY_REVOKING}] influence, and can't pledge again for [20] turns.}", "Revoke Protection", false) { functions.removeProtectorCiv(viewer) }
        }
    }

    private fun getPeaceAction(): DeskAction {
        val ours = viewer.getDiplomacyManager(cityState)!!
        val ally = cityState.allyCiv
        val isAllyAtWar = ally != null && viewer.knows(ally) && ally.isAtWarWith(viewer)
        val turnsLeft = ours.getFlag(DiplomacyFlags.DeclaredWar)
        return DeskAction("Negotiate Peace", "OtherIcons/Diplomacy",
            when {
                ours.hasFlag(DiplomacyFlags.DeclaredWar) -> "In [$turnsLeft] turns"
                isAllyAtWar -> "You are at war with their ally"
                else -> ""
            }, isPossible = !isAllyAtWar && !ours.hasFlag(DiplomacyFlags.DeclaredWar), isPrimary = true
        ) {
            confirm("Peace with [${cityState.civName}]?", "Negotiate Peace", true) {
                val trade = TradeLogic(viewer, cityState)
                val treaty = TradeOffer(Constants.peaceTreaty, TradeOfferType.Treaty, speed = viewer.gameInfo.speed)
                trade.currentTrade.ourOffers.add(treaty)
                trade.currentTrade.theirOffers.add(treaty.copy())
                trade.acceptTrade()
            }
        }
    }

    private fun askToMarry(cost: Int) {
        ConfirmPopup(scene.screen, "Marry into [${cityState.civName}] for [$cost] gold? Its cities become yours.", "Diplomatic Marriage", true) {
            val newCities = cityState.cities
            functions.diplomaticMarriage(viewer)
            UncivGame.Current.popScreen() // They no longer exist
            // Whether to annex or puppet is asked for each city
            for (city in newCities) viewer.popupAlerts.add(PopupAlert(AlertType.DiplomaticMarriage, city.id))
        }.open()
    }

    private fun Table.addChoice(label: String, icon: String, note: String, rejection: String?, action: () -> Unit) {
        val button = style.actionButton(scene.deskWidth, label, icon, note)
        if (rejection == null && scene.canAct) button.onClick { action() }
        else button.dimWithReason(if (!scene.canAct) notYourTurn else rejection!!)
        add(button).growX().height(style.touch).pad(3f).row()
    }

    private fun getMissingGold(needed: Int) =
        if (viewer.gold >= needed) null else "You need [${needed - viewer.gold}] more [Gold]"

    private fun Table.addTreasury() =
        add(style.text("Currently you have [${viewer.gold}] [Gold].", style.small, style.muted)).left().pad(4f, 10f, 6f, 10f).row()

    private fun showGifts() {
        val table = Table()
        table.addTreasury()
        for (amount in listOf(250, 500, 1000)) {
            val influence = functions.influenceGainedByGift(viewer, amount)
            table.addChoice("Gift [$amount] gold (+[$influence] influence)", "StatIcons/Gold", "", getMissingGold(amount)) {
                confirm("Give [$amount] gold to [${cityState.civName}]?", "Give a Gift", true) { functions.receiveGoldGift(viewer, amount) }
            }
        }
        scene.setDesk("Give a Gift", table, null, onBack = scene::showMain)
    }

    private fun getPossibleImprovements(): List<Pair<Tile, TileImprovement>> {
        val improvements = cityState.gameInfo.ruleset.tileImprovements.values.filter { it.turnsToBuild != -1 }
        return cityState.cities.flatMap { it.getTiles() }.filter {
            val resource = it.tileResource
            cityState.canSeeResource(resource) && resource.resourceType != ResourceType.Bonus
                && (it.improvement == null || !resource.isImprovedBy(it.improvement!!))
        }.flatMap { tile ->
            improvements.filter {
                tile.tileResource!!.isImprovedBy(it.name) && tile.improvementFunctions.canBuildImprovement(it, cityState.state)
            }.map { tile to it }
        }
    }

    private fun showImprovements() {
        val table = Table()
        table.addTreasury()
        for ((tile, improvement) in getPossibleImprovements())
            table.addChoice("Build [$improvement] on [${tile.tileResource}] (200 Gold)", "OtherIcons/Improvements", "", getMissingGold(200)) {
                confirm("Build [$improvement] on [${tile.tileResource}] (200 Gold)", "Gift Improvement", true) {
                    viewer.addGold(-200)
                    tile.stopWorkingOnImprovement()
                    tile.setImprovement(improvement, cityState)
                    cityState.cache.updateCivResources()
                }
            }
        scene.setDesk("Gift Improvement", table, null, onBack = scene::showMain)
    }

    private fun showTribute() {
        val table = Table()
        val modifiers = functions.getTributeModifiers(viewer, requireWholeList = true)
        val sum = modifiers.values.sum()
        fun addLine(text: String, value: Int) {
            val row = Table()
            val color = if (value >= 0) style.good else style.bad
            row.add(style.text(value.toStringSigned(), style.body, color)).width(style.touch).padLeft(10f)
            row.add(style.wrapped(text, style.small)).growX().left()
            table.add(row).growX().pad(2f, 0f, 2f, 0f).row()
        }
        table.add(style.sectionHeader("Tribute Willingness")).growX().row()
        for ((text, value) in modifiers) addLine(text, value)
        addLine("Sum:", sum)
        table.add(style.wrapped("At least 0 to take gold, at least 30 and size 4 city for worker", style.small, style.muted)).growX().pad(4f, 10f, 8f, 10f).row()

        val tooBrave = "They don't fear you enough for this."
        val choices = Table()
        val gold = "Take [${functions.goldGainedByTribute()}] gold (-15 Influence)"
        choices.addChoice(gold, "StatIcons/Gold", "", if (functions.getTributeWillingness(viewer, demandingWorker = false) >= 0) null else tooBrave) {
            confirm("Demand tribute from [${cityState.civName}]?", gold, false) { functions.tributeGold(viewer) }
        }
        val worker = "Take worker (-50 Influence)"
        choices.addChoice(worker, "StatIcons/Population", "", if (functions.getTributeWillingness(viewer, demandingWorker = true) >= 0) null else tooBrave) {
            confirm("Demand tribute from [${cityState.civName}]?", worker, false) { functions.tributeWorker(viewer) }
        }
        scene.setDesk("Demand Tribute", table, choices, onBack = scene::showMain)
    }
    //endregion
}
