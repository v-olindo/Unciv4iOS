package com.unciv.ui.screens.worldscreen

import com.unciv.utils.launchOnGLThread
import com.unciv.utils.Concurrency
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.Gdx
import com.unciv.logic.civilization.managers.GoldenAgeManager
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.components.input.onClick
import com.badlogic.gdx.scenes.scene2d.ui.Container
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.unciv.ui.screens.worldscreen.moments.Moments
import com.unciv.utils.Display
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.utils.Align
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.battle.BattleUnitCapture
import com.unciv.logic.city.City
import com.unciv.logic.city.managers.ConquestForecast
import com.unciv.logic.city.managers.OccupationForecast
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.CivilopediaAction
import com.unciv.logic.civilization.DiplomacyAction
import com.unciv.logic.civilization.LocationAction
import com.unciv.logic.civilization.NotificationCategory
import com.unciv.logic.civilization.NotificationIcon
import com.unciv.logic.civilization.PopupAlert
import com.unciv.logic.civilization.diplomacy.*
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.fillPlaceholders
import com.unciv.models.translations.tr
import com.unciv.ui.audio.MusicMood
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.pad
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.diplomacyscreen.LeaderIntroTable
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderMoods
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderStrip
import com.unciv.ui.screens.victoryscreen.VictoryScreen
import com.unciv.ui.theme.LeaderMood
import com.unciv.ui.theme.PanelStyle
import yairm210.purity.annotations.Readonly
import java.util.EnumSet
import kotlin.text.ifEmpty

/**
 * [Popup] communicating events other than trade offers to the player.
 * (e.g. First Contact, Wonder built, Tech researched,...)
 *
 * **Opens itself at the end of instantiation!**
 *
 * (In rare cases, it chooses not to: Mods making a RecapturedCivilian not find the unit as it was illegal and removed after the actual capture)
 *
 * Called in [WorldScreen].update, which pulls them from viewingCiv.popupAlerts.
 *
 * @param worldScreen The parent screen
 * @param popupAlert The [PopupAlert] entry to present
 *
 * @see AlertType
 *
 * Attention developers: This is a Popup with `Scrollability.WithoutButtons`, and that means the
 * content area has two parts - one scrolls and the bottom not. Use Popup's normal `add` for stuff that
 * should go to the upper scrolling part and all typical closing buttons should *only* use Popup's
 * add*Button methods - for a good exception see `addCityConquered`.
 * That also means colspan is independent for top and bottom, and you need no row() between them.
 */
private val CHIP_LOSS = Color(0.55f, 0.16f, 0.13f, 1f)
private val CHIP_EVEN = Color(0.18f, 0.36f, 0.26f, 1f)
private val CHIP_UNKNOWN = Color(0.3f, 0.32f, 0.34f, 1f)

class AlertPopup(
    private val worldScreen: WorldScreen,
    private val popupAlert: PopupAlert
): Popup(worldScreen) {
    
    companion object {
        private const val SEPARATOR_LINE_TO_TEXT_PADDING = 25f
        private val LIGHTER_RED_COLOR = Color(1f, 1/3f, 1/3f, 1f)
        private val LIGHTER_GREEN_COLOR = Color(1/3f, 1f, 1/3f, 1f)
        private val LIGHTER_ORANGE_COLOR = Color(1f, 2/5f, 0f, 1f)
    }

    //region convenience getters
    private val music get() = UncivGame.Current.musicController
    private val gameInfo get() = worldScreen.gameInfo
    private val viewingCiv get() = worldScreen.selectedGameView.civView.getCiv()
    private val stageWidth get() = worldScreen.stage.width
    private val stageHeight get() = worldScreen.stage.height
    @Readonly private fun getCiv(civName: String) = gameInfo.getCivilization(civName)
    @Readonly private fun getCity(cityId: String) = gameInfo.getCities().first { it.id == cityId }
    //endregion

    /** The column the option being built goes into, `null` to add it to the popup itself */
    private var optionColumn: Table? = null
    /** Of the option being built, what only the (i) shows */
    private var optionDetails: Table? = null
    private val optionColumns = ArrayList<Table>()

    /** A phone has no height for the choices one below the other: all have to be seen when this opens */
    private val useOptionColumns = Display.isPhoneSized()
    private val optionsAreSideBySide get() = useOptionColumns && stageWidth > stageHeight
    private val optionWidth get() =
        // Side by side, the columns and the space around them have to fit into the popup
        if (optionsAreSideBySide) (maxPopupWidth - 64f) / optionCount - 16f else maxPopupWidth * 0.86f
    private var optionCount = 1

    /** Who speaks, unless this is the classic look or nobody does */
    private var leaderStrip: LeaderStrip? = null

    // This redirects all addCloseButton uses with only text and no action to accept the space key
    private fun addCloseButton(text: String = Constants.close) =
        addCloseButton(text, KeyboardBinding.NextTurnAlternate, null)

    init {
        var shouldOpen = true

        // This makes the buttons fill up available width. See comments in #9559.
        // To implement a middle ground, I would either simply replace growX() with minWidth(240f) or so,
        // or replace the Popup.equalizeLastTwoButtonWidths() function with something intelligent not
        // limited to two buttons.
        bottomTable.defaults().growX()

        when (popupAlert.type) {
            // Cities
            AlertType.CityConquered -> addCityConquered()
            AlertType.CityTraded -> addCityTraded()
            AlertType.DiplomaticMarriage -> addDiplomaticMarriage()
            // Demands and diplomacy
            AlertType.FirstContact -> addFirstContact()
            AlertType.WarDeclaration -> shouldOpen = addWarDeclaration()
            AlertType.BorderConflict -> shouldOpen = addBorderConflict()
            AlertType.TilesStolen -> shouldOpen = addTilesStolen()
            AlertType.Denounced -> shouldOpen = addDenouncement()
            
            // demands
            AlertType.DemandToStopSettlingCitiesNear -> shouldOpen = addDemand(Demand.DoNotSettleNearUs)
            AlertType.CitySettledNearOtherCivDespiteOurPromise -> shouldOpen = addDemandViolationNoticed(Demand.DoNotSettleNearUs)
            AlertType.DemandToStopSpreadingReligion -> shouldOpen = addDemand(Demand.DoNotSpreadReligion)
            AlertType.ReligionSpreadDespiteOurPromise -> shouldOpen = addDemandViolationNoticed(Demand.DoNotSpreadReligion)
            AlertType.DemandToStopSpyingOnUs -> shouldOpen = addDemand(Demand.DontSpyOnUs)
            AlertType.SpyingOnUsDespiteOurPromise -> shouldOpen = addDemand(Demand.DontSpyOnUs)
            AlertType.DemandToNotAttackUs -> shouldOpen = addDemand(Demand.DoNotAttackUs)
            AlertType.AttackedUsDespitePromise -> shouldOpen = addDemandViolationNoticed(Demand.DoNotAttackUs)
            AlertType.AcceptingDemand -> shouldOpen = addAcceptingDemand()
            AlertType.RejectingDemand -> shouldOpen = addRejectingDemand()
            
            AlertType.DeclarationOfFriendship -> shouldOpen = addDeclarationOfFriendship()
            AlertType.BulliedProtectedMinor, AlertType.AttackedProtectedMinor, AlertType.AttackedAllyMinor -> 
                shouldOpen = addBulliedOrAttackedProtectedOrAlliedMinor()
            AlertType.Defeated -> addDefeated()
            // We did stuff
            AlertType.WonderBuilt -> addWonderBuilt()
            AlertType.TechResearched -> addTechResearched()
            AlertType.GoldenAge -> addGoldenAge()
            AlertType.StartIntro -> addStartIntro()
            AlertType.RecapturedCivilian -> shouldOpen = addRecapturedCivilian()
            AlertType.GameHasBeenWon -> addGameHasBeenWon()
            AlertType.Event -> shouldOpen = addEvent()
        }
        if (shouldOpen) open()
        else viewingCiv.popupAlerts.remove(popupAlert)
    }

    //region AlertType handlers

    private fun addBorderConflict(): Boolean {
        val civInfo = getCiv(popupAlert.value)
        if (civInfo.isDefeated()) return false
        addLeaderName(civInfo, LeaderMood.Angry)
        addSpeech("Remove your troops in our border immediately!")
        addCloseButton("Sorry.", KeyboardBinding.Confirm)
        addCloseButton("Never!", KeyboardBinding.Cancel)
        return true
    }
    
    private fun addTilesStolen(): Boolean {
        val civInfo = getCiv(popupAlert.value)
        if (civInfo.isDefeated()) return false
        addLeaderName(civInfo, LeaderMood.Angry)
        addSpeech("Those lands were not yours to take. This has not gone unnoticed.")
        addCloseButton()
        return true
    }

    private fun addBulliedOrAttackedProtectedOrAlliedMinor(): Boolean {
        val involvedCivs = popupAlert.value.split('@')
        val bullyOrAttacker = getCiv(involvedCivs[0])
        if (bullyOrAttacker.isDefeated()) return false
        val cityState = getCiv(involvedCivs[1])
        val player = viewingCiv
        val isAtLeastNeutral = bullyOrAttacker.getDiplomacyManager(player)!!.isRelationshipLevelGE(RelationshipLevel.Neutral)
        addLeaderName(bullyOrAttacker, LeaderMoods.unlessHostile(!isAtLeastNeutral, bullyOrAttacker, player))

        val text = when {
            popupAlert.type == AlertType.BulliedProtectedMinor && isAtLeastNeutral ->  // Nice message
                "I've been informed that my armies have taken tribute from [${cityState.civName}], a city-state under your protection.\nI assure you, this was quite unintentional, and I hope that this does not serve to drive us apart."
            popupAlert.type == AlertType.BulliedProtectedMinor ->  // Nasty message
                "We asked [${cityState.civName}] for a tribute recently and they gave in.\nYou promised to protect them from such things, but we both know you cannot back that up."
            isAtLeastNeutral ->  // Nice message
                "It's come to my attention that I may have attacked [${cityState.civName}].\nWhile it was not my goal to be at odds with your empire, this was deemed a necessary course of action."
            else ->  // Nasty message
                "I thought you might like to know that I've launched an invasion of one of your little pet states.\nThe lands of [${cityState.civName}] will make a fine addition to my own."
        }
        addSpeech(text)
        
        if (!player.isAtWarWith(bullyOrAttacker)) {
            addCloseButton("THIS MEANS WAR!", KeyboardBinding.Confirm) {
            ConfirmPopup(worldScreen, "Declare war on [${bullyOrAttacker.civName}]?", "Declare war") {
                player.getDiplomacyManager(bullyOrAttacker)!!.sideWithCityState()
                val warReason = if (popupAlert.type == AlertType.AttackedAllyMinor) WarType.AlliedCityStateWar else WarType.ProtectedCityStateWar
                player.getDiplomacyManager(bullyOrAttacker)!!.declareWar(DeclareWarReason(warReason, cityState))
                cityState.getDiplomacyManager(player)!!.influence += 20f // You went to war for us!!
            }.open(force = true)
        }.row()}

        addCloseButton("You'll pay for this!", KeyboardBinding.Confirm) {
            player.getDiplomacyManager(bullyOrAttacker)!!.sideWithCityState()
        }.row()

        addCloseButton("Very well.", KeyboardBinding.Cancel) {
            player.addNotification("You have broken your Pledge to Protect [${cityState.civName}]!",
                cityState.cityStateFunctions.getNotificationActions(), NotificationCategory.Diplomacy, cityState.civName)
            cityState.cityStateFunctions.removeProtectorCiv(player, forced = true)
        }.row()
        
        return true
    }

    private fun addCityConquered() {
        val city = getCity(popupAlert.value)
        addQuestionAboutTheCity(city.name)
        val conqueringCiv = gameInfo.getCurrentPlayerCivilization()

        val mayLiberate = city.foundingCivObject != null
                && city.civ != city.foundingCivObject // can't liberate if the city actually belongs to those guys
                && conqueringCiv != city.foundingCivObject // or belongs originally to us
        optionCount = (if (conqueringCiv.isOneCityChallenger()) 1 else 3) + (if (mayLiberate) 1 else 0)
        if (mayLiberate) {
            nextOption()
            addLiberateOption(city, conqueringCiv)
        }

        if (conqueringCiv.isOneCityChallenger()) {
            nextOption()
            addDestroyOption {
                city.puppetCity(conqueringCiv)
                city.destroyCity()
            }
        } else {
            val mayAnnex = !conqueringCiv.hasUnique(UniqueType.MayNotAnnexCities)
            forecastWaiting = ArrayList()
            nextOption()
            addAnnexOption(city, mayAnnex = mayAnnex) {
                city.puppetCity(conqueringCiv)
            }

            nextOption()
            addPuppetOption(city, mayAnnex = mayAnnex) {
                city.puppetCity(conqueringCiv)
            }

            nextOption()
            addRazeOption(city, mayAnnex = mayAnnex, conqueringCiv)
            startForecast(conqueringCiv, city, mayAnnex)
        }
        finishOptions()
    }

    private fun addDemandViolationNoticed(demand: Demand): Boolean {
        val otherciv = getCiv(popupAlert.value)
        if (otherciv.isDefeated()) return false
        addLeaderName(otherciv, LeaderMood.Angry)
        addSpeech(demand.violationNoticedText)
        addCloseButton("Very well.")
        return true
    }

    private fun addCityTraded() {
        val city = getCity(popupAlert.value)
        addQuestionAboutTheCity(city.name)
        val conqueringCiv = gameInfo.getCurrentPlayerCivilization()

        if (!conqueringCiv.isAtWarWith(city.foundingCivObject!!)) {
            nextOption()
            addLiberateOption(city, conqueringCiv)
            finishOptions()
            if (!useOptionColumns) addSeparator()
        }
        addCloseButton("Keep it").row()
    }

    private fun addDeclarationOfFriendship(): Boolean {
        val otherciv = getCiv(popupAlert.value)
        if (otherciv.isDefeated() || otherciv.getDiplomacyManager(viewingCiv)!!.diplomaticStatus == DiplomaticStatus.War) return false
        val playerDiploManager = viewingCiv.getDiplomacyManager(otherciv)!!
        addLeaderName(otherciv, LeaderMood.Pleased)
        addTopicHeader("DECLARATION OF FRIENDSHIP", LIGHTER_GREEN_COLOR)
        addSpeech(
                if (otherciv.nation.declaringFriendship.isNotEmpty()) otherciv.nation.declaringFriendship else "My friend, shall we declare our friendship to the world?"
        )
        addCloseButton("Declare Friendship ([30] turns)", KeyboardBinding.Confirm) {
            playerDiploManager.signDeclarationOfFriendship()
        }.row()
        addCloseButton("We are not interested.", KeyboardBinding.Cancel) {
            playerDiploManager.otherCivDiplomacy().setFlag(DiplomacyFlags.DeclinedDeclarationOfFriendship, 20)
        }.row()
        val music = UncivGame.Current.musicController
        music.playVoice("${otherciv.nation.name}.declaringFriendship")
        return true
    }

    private fun addDenouncement(): Boolean {
        val denouncer = getCiv(popupAlert.value)
        if (denouncer.isDefeated())
            return false
        addLeaderName(denouncer, LeaderMood.Angry)
        addTopicHeader("DENOUNCEMENT", LIGHTER_ORANGE_COLOR)
        // normal message unless we are enemies
        val leaderMessage = if (denouncer.getDiplomacyManager(viewingCiv)!!.isRelationshipLevelGE(RelationshipLevel.Competitor)) {
            music.playVoice("${denouncer.nation.name}.neutralDenouncing")
            denouncer.nation.neutralDenouncing.ifEmpty { "You have violated our bond of trust. This is intolerable!" }
        } else {
            music.playVoice("${denouncer.nation.name}.hateDenouncing")
            denouncer.nation.hateDenouncing.ifEmpty { "You are a scourge upon this earth. I denounce you!" }
        }
        addSpeech(leaderMessage)
        val diplomacy = viewingCiv.getDiplomacyManager(denouncer)!!
        addCloseButton("Very well.", KeyboardBinding.Cancel).row()
        if (diplomacy.canDeclareWar()) {
            // Buttons of popups that follow each other sit where the last one was: war is set apart, asks first,
            // and takes no tap for a moment
            addSeparator().padTop(12f).padBottom(12f)
            val war = addCloseButton("THIS MEANS WAR! (Declare war)") {
                ConfirmPopup(worldScreen, "Declare war on [${denouncer.civName}]?", "Declare war") {
                    diplomacy.declareWar()
                }.open(force = true)
            }
            war.actor.touchable = Touchable.disabled
            war.actor.addAction(Actions.delay(0.8f, Actions.touchable(Touchable.enabled)))
            war.row()
        }
        return true
    }
    
    private fun addDefeated() {
        val civInfo = getCiv(popupAlert.value)
        addLeaderName(civInfo, LeaderMood.Defeated)
        addSpeech(civInfo.nation.defeated)
        addCloseButton("Farewell.")
        music.chooseTrack(civInfo.civName, MusicMood.Defeat, EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
        music.playVoice("${civInfo.civName}.defeated")
    }

    private fun addDemand(demand: Demand): Boolean {
        val otherciv = getCiv(popupAlert.value)
        if (otherciv.isDefeated()) return false
        
        val playerDiploManager = viewingCiv.getDiplomacyManager(otherciv)!!
        addLeaderName(otherciv)
        addSpeech(demand.demandText)
        addCloseButton(demand.acceptDemandText, KeyboardBinding.Confirm) {
            playerDiploManager.agreeToDemand(demand)
        }.row()
        addCloseButton(demand.refuseDemandText, KeyboardBinding.Cancel) {
            playerDiploManager.refuseDemand(demand)
            if (demand == Demand.DoNotAttackUs)
                viewingCiv.getDiplomacyManager(otherciv)!!.declareWar()
        }
        return true
    }

    private fun addAcceptingDemand(): Boolean {
        val otherCiv = getCiv(popupAlert.value)
        if (otherCiv.isDefeated())
            return false
        addLeaderName(otherCiv)
        addTopicHeader("ACCEPTING DEMAND", Color.YELLOW)
        val leaderMessage = otherCiv.nation.acceptingDemand.ifEmpty {
            "We will comply, but our consent is given grudgingly."
        }
        addSpeech(leaderMessage)
        music.playVoice("${otherCiv.civName}.acceptingDemand")
        addCloseButton("Very well.", KeyboardBinding.Cancel)
        return true
    }
    
    private fun addRejectingDemand(): Boolean {
        val otherCiv = getCiv(popupAlert.value)
        if (otherCiv.isDefeated())
            return false
        val theirDiplomacy = otherCiv.getDiplomacyManager(viewingCiv)!!
        addLeaderName(otherCiv, LeaderMoods.unlessHostile(!theirDiplomacy.isRelationshipLevelGE(RelationshipLevel.Competitor), otherCiv, viewingCiv))
        addTopicHeader("REJECTING DEMAND", LIGHTER_ORANGE_COLOR)
        val leaderMessage = if (theirDiplomacy.isRelationshipLevelGE(RelationshipLevel.Competitor)) {
            music.playVoice("${otherCiv.nation.name}.neutralRejectingDemand")
            otherCiv.nation.neutralRejectingDemand.ifEmpty {
                "Your demands are in poor taste. We shall decide this matter on our own."
            }
        } else {
            music.playVoice("${otherCiv.nation.name}.hateRejectingDemand")
            otherCiv.nation.hateRejectingDemand.ifEmpty {
                "Did you really expect us to bend to such brazen demands?"
            }
        }
        addSpeech(leaderMessage)
        addCloseButton("You'll pay for this!")
        addCloseButton("Very well.", KeyboardBinding.Cancel)
        equalizeLastTwoButtonWidths()
        return true
    }

    private fun addDiplomaticMarriage() {
        val city = getCity(popupAlert.value)
        addGoodSizedLabel(city.name.tr() + ": " + "What would you like to do with the city?".tr(), Constants.headingFontSize) // Add name because there might be several cities
            .padBottom(20f).row()
        val marryingCiv = gameInfo.getCurrentPlayerCivilization()

        if (marryingCiv.isOneCityChallenger()) {
            nextOption()
            addDestroyOption {
                city.destroyCity(overrideSafeties = true)
            }
        } else {
            val mayAnnex = !marryingCiv.hasUnique(UniqueType.MayNotAnnexCities)
            optionCount = 2
            nextOption()
            addAnnexOption(city, mayAnnex) {}

            nextOption()
            addPuppetOption(city, mayAnnex) {
                city.isPuppet = true
                city.cityStats.update()
            }
        }
        finishOptions()
    }

    private fun addFirstContact() {
        val civInfo = getCiv(popupAlert.value)
        val nation = civInfo.nation
        addLeaderName(civInfo)
        music.chooseTrack(civInfo.civName, MusicMood.themeOrPeace, MusicTrackChooserFlags.setSpecific)
        music.playVoice("${civInfo.civName}.introduction")
        if (civInfo.isCityState) {
            addSpeech("We have encountered the City-State of [${nation.name}]!")
            addCloseButton("Excellent!")
        } else {
            addSpeech(nation.introduction)
            addCloseButton("A pleasure to meet you.")
        }
    }

    private fun addGameHasBeenWon() {
        val victoryData = gameInfo.victoryData!!
        addGoodSizedLabel("[${victoryData.winningCivObject.civName}] has won a [${victoryData.victoryType}] Victory!").row()
        addButton("Victory status") { close(); worldScreen.game.pushScreen{ VictoryScreen(worldScreen) } }.row()
        addCloseButton()
    }

    private fun addGoldenAge() {
        addGoodSizedLabel("GOLDEN AGE")
        addSeparator().padBottom(SEPARATOR_LINE_TO_TEXT_PADDING)
        addGoodSizedLabel(if (popupAlert.value == GoldenAgeManager.EARNED) GoldenAgeManager.EARNED_TEXT else GoldenAgeManager.BROUGHT_TEXT).row()
        addCloseButton()
        music.chooseTrack(viewingCiv.civName, MusicMood.Golden, MusicTrackChooserFlags.setSpecific)
    }

    /** @return false to skip opening this Popup, as we're running in the initialization phase before the Popup is open */
    private fun addRecapturedCivilian(): Boolean {
        val position = HexCoord.fromString(popupAlert.value)
        val tile = gameInfo.tileMap[position]
        val capturedUnit = tile.civilianUnit  // This has got to be it
            ?: return false // the unit disappeared somehow? maybe a modded action?
        val originalOwner = capturedUnit.originalOwningCiv!!
        if (originalOwner.isDefeated()) return false
        val captor = viewingCiv

        addGoodSizedLabel("Return [${capturedUnit.name}] to [${originalOwner.civName}]?")
        addSeparator().padBottom(SEPARATOR_LINE_TO_TEXT_PADDING)
        addGoodSizedLabel("The [${capturedUnit.name}] we liberated originally belonged to [${originalOwner.civName}]. They will be grateful if we return it to them.").row()

        bottomTable.defaults().pad(0f, 30f) // Small buttons, plenty of pad so we don't fat-finger it

        addCloseButton(Constants.yes, KeyboardBinding.Confirm) {
            // Return it to original owner
            val unitName = capturedUnit.baseUnit.name
            capturedUnit.destroy()
            val closestCity = originalOwner.cities.minByOrNull { it.getCenterTile().aerialDistanceTo(tile) }

            if (closestCity != null) {
                // Attempt to place the unit near their nearest city
                originalOwner.units.placeUnitNearTile(closestCity.location.toHexCoord(), unitName)
            }

            if (originalOwner.isCityState) {
                originalOwner.getDiplomacyManagerOrMeet(captor).addInfluence(45f)
            } else if (originalOwner.isMajorCiv()) {
                // No extra bonus from doing it several times
                originalOwner.getDiplomacyManagerOrMeet(captor)
                    .setModifier(DiplomaticModifiers.ReturnedCapturedUnits, 20f)
            }
            val notificationSequence = sequence {
                yield(LocationAction(tile.position))
                if (closestCity != null)
                    yield(LocationAction(closestCity.location))
                yield(DiplomacyAction(captor))
                yield(CivilopediaAction("Tutorial/Barbarians"))
            }
            originalOwner.addNotification("Your captured [${unitName}] has been returned by [${captor.civName}]", notificationSequence, NotificationCategory.Diplomacy, NotificationIcon.Trade, unitName, captor.civName)
        }
        addCloseButton(Constants.no, KeyboardBinding.Cancel) {
            // Take it for ourselves
            BattleUnitCapture.captureOrConvertToWorker(capturedUnit, captor)
        }
        return true
    }

    private fun addStartIntro() {
        val civInfo = viewingCiv
        addLeaderName(civInfo)
        addSpeech(civInfo.nation.startIntroPart1)
        addSpeech(civInfo.nation.startIntroPart2)
        addCloseButton("Let's begin!")
        showScrollBar()

        // Since there's introduction text, play the startIntroPart1 voice hook with the nation's theme.
        val music = UncivGame.Current.musicController
        music.chooseTrack(civInfo.nation.name, MusicMood.themeOrPeace, MusicTrackChooserFlags.setSpecific)
        music.playVoice("${civInfo.nation.name}.startIntroPart1")
    }

    private fun addTechResearched() {
        val tech = gameInfo.ruleset.technologies[popupAlert.value]!!
        addGoodSizedLabel(tech.name)
        addSeparator().padBottom(SEPARATOR_LINE_TO_TEXT_PADDING)
        val centerTable = Table()
        centerTable.add(tech.quote.toLabel().apply { wrap = true }).width(stageWidth / 3)
        centerTable.add(ImageGetter.getTechIconPortrait(tech.name, 100f)).pad(20f)
        val descriptionScroll = ScrollPane(tech.getDescription(viewingCiv).toLabel().apply { wrap = true })
        centerTable.add(descriptionScroll).width(stageWidth / 3).maxHeight(stageHeight / 2)
        add(centerTable).row()
        addCloseButton()
        music.chooseTrack(tech.name, MusicMood.Researched, MusicTrackChooserFlags.setSpecific)
    }

    private fun addWarDeclaration(): Boolean {
        val civInfo = getCiv(popupAlert.value)
        // technically they already declared war, but if they're dead it'll be strange that they talk to us
        if (civInfo.isDefeated()) return false
        addLeaderName(civInfo, LeaderMood.Angry)
        addTopicHeader("DECLARATION OF WAR", LIGHTER_RED_COLOR)
        val leaderMessage = civInfo.nation.declaringWar
        if (leaderMessage.isNotEmpty())
            addSpeech(leaderMessage)
        addCloseButton("You'll pay for this!")
        addCloseButton("Very well.")
        equalizeLastTwoButtonWidths()
        music.chooseTrack(civInfo.civName, MusicMood.War, MusicTrackChooserFlags.setSpecific)
        music.playVoice("${civInfo.civName}.declaringWar")
        return true
    }

    private fun addTopicHeader(text: String, color: Color) {
        leaderStrip?.let { return it.setTopic(text, isGood = color == LIGHTER_GREEN_COLOR || color == Color.YELLOW) }
        addGoodSizedLabel(text, color=color, size=Constants.smallerHeadingFontSize)
            .padBottom(20f).row()
    }

    private fun addWonderBuilt() {
        val wonder = gameInfo.ruleset.buildings[popupAlert.value]!!
        addGoodSizedLabel(wonder.name)
        addSeparator().padBottom(10f)
        if(ImageGetter.wonderImageExists(wonder.name)) {    // Wonder Graphic exists
            if(stageHeight * 3 > stageWidth * 4) {    // Portrait
                add(ImageGetter.getWonderImage(wonder.name))
                    .width(stageWidth / 1.5f)
                    .height(stageWidth / 3)
                    .row()
            }
            else {  // Landscape (or squareish)
                add(ImageGetter.getWonderImage(wonder.name))
                    .width(stageWidth / 2.5f)
                    .height(stageWidth / 5)
                    .row()
            }
        } else {    // Fallback
            add(ImageGetter.getConstructionPortrait(wonder.name, 100f)).pad(20f).row()
        }

        val centerTable = Table()
        val centerTableColumnWidth = stageWidth / if (wonder.quote.isEmpty()) 2 else 3
        if (wonder.quote.isNotEmpty()) {
            centerTable.add(wonder.quote.toLabel().apply { wrap = true })
                .width(centerTableColumnWidth)
                .pad(10f)
        }
        centerTable.add(wonder.getShortDescription().toLabel().apply { wrap = true })
            .width(centerTableColumnWidth)
            .pad(10f)
        add(centerTable).row()
        addCloseButton()
        music.chooseTrack(wonder.name, MusicMood.Wonder, MusicTrackChooserFlags.setSpecific)
    }

    //endregion
    //region Helpers

    /** What the leader says */
    /** A speech longer than the screen says so: there is a bar beside it from the start */
    private fun showScrollBar() {
        val scroll = getScrollPane() ?: return
        val style = ScrollPane.ScrollPaneStyle(scroll.style)
        style.vScrollKnob = ImageGetter.getWhiteDotDrawable().tint(Color.LIGHT_GRAY).also { it.minWidth = 6f }
        scroll.style = style
        scroll.fadeScrollBars = false
        scroll.setScrollbarsVisible(true)
    }

    private fun addSpeech(text: String) {
        val strip = leaderStrip
        if (strip != null) strip.say(text)
        else addGoodSizedLabel(text).row()
    }

    /** @param mood The face that goes with what they say. Unless told, it shows how things stand between us. */
    private fun addLeaderName(civInfo: Civilization, mood: LeaderMood = LeaderMoods.of(civInfo, viewingCiv)) {
        // The answers have to be as easy to hit as anything else
        bottomTable.defaults().minHeight(PanelStyle.minTouchSize)
        leaderStrip = LeaderStrip.create(worldScreen, civInfo, mood = mood)
        leaderStrip?.let {
            add(it).width(it.stripWidth).padBottom(10f).row()
            return
        }
        add(LeaderIntroTable(civInfo))
        addSeparator().padBottom(SEPARATOR_LINE_TO_TEXT_PADDING)
    }

    private fun addQuestionAboutTheCity(cityName: String) {
        addGoodSizedLabel("What would you like to do with the city of [$cityName]?",
            Constants.headingFontSize, hideIcons = true).padBottom(20f).row()
    }

    //region City options

    /** Starts the next choice: a separator, or on phones a column of its own */
    private fun nextOption() {
        if (!useOptionColumns) {
            if (optionColumns.isNotEmpty()) addSeparator()
            optionColumns += Table() // only counts them here
            return
        }
        optionColumn = Table().apply { top() }.also { optionColumns += it }
        optionDetails = null
    }

    private fun finishOptions() {
        if (!useOptionColumns) return
        optionColumn = null
        optionDetails = null
        val options = Table()
        for (column in optionColumns) {
            options.add(column).width(optionWidth).top().pad(4f, 8f, 4f, 8f)
            if (!optionsAreSideBySide) options.row()
        }
        add(options).row()
    }

    private fun addOptionButton(button: TextButton) {
        val column = optionColumn
        if (column == null) add(button).row()
        else {
            button.label.wrap = true
            column.add(button).width(optionWidth).minHeight(PanelStyle.minTouchSize).padBottom(4f).row()
        }
    }

    /**
     *  On a phone a choice is read at a glance: one line, what it does to happiness as a number, and the rest
     *  behind the (i). All text added after this goes there.
     *  @param city whose taking changes happiness, shown as a number; `null` if it changes nothing worth one
     */
    private fun addOptionSummary(line: String, city: City? = null, isPuppet: Boolean = false,
                                 pick: (ConquestForecast) -> Int = { if (isPuppet) it.puppet else it.annex }) {
        val column = optionColumn ?: return
        val row = Table()
        if (city != null) {
            val now = gameInfo.getCurrentPlayerCivilization().getHappiness()
            fun background(tint: Color) = BaseScreen.skinStrings.getUiBackground("WorldScreen/ChoiceChip",
                BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, tint)
            val chip = Table()
            chip.background = background(CHIP_UNKNOWN)
            chip.pad(4f, 8f, 4f, 8f)
            chip.add(ImageGetter.getStatIcon("Happiness")).size(20f).padRight(4f)
            val number = "...".toLabel(fontSize = 20)
            val numberCell = chip.add(number).minWidth(32f)
            row.add(chip).padRight(8f)
            whenHappinessKnown(city, isPuppet, { afterwards ->
                val change = afterwards - now
                number.setText(if (change > 0) "+${change.tr()}" else change.tr())
                chip.background = background(if (change < 0) CHIP_LOSS else CHIP_EVEN)
                chip.pad(4f, 8f, 4f, 8f)
                numberCell.prefWidth(number.prefWidth)
                chip.invalidateHierarchy()
            }, pick)
        }
        val label = line.toLabel(fontSize = 18)
        label.wrap = true
        row.add(label).growX().left()
        val details = Table()
        val holder = Container<Table>().fill()
        // A round mark alone, with room around it for the finger
        val more = Table().apply {
            touchable = Touchable.enabled
            add(PanelStyle(stageHeight > stageWidth).infoMark())
        }
        more.onClick {
            holder.actor = if (holder.actor == null) details else null
            holder.invalidateHierarchy()
        }
        row.add(more).size(PanelStyle.minTouchSize).padLeft(8f)
        column.add(row).width(optionWidth).padBottom(4f).row()
        column.add(holder).width(optionWidth).row()
        optionDetails = details
    }

    private fun addOptionText(text: String, color: Color = Color.WHITE): Label {
        val column = optionDetails ?: optionColumn
        if (column == null) {
            val cell = addGoodSizedLabel(text, color = color)
            cell.row()
            return cell.actor
        }
        val label = text.toLabel(color, 16, Align.center)
        label.wrap = true
        column.add(label).width(optionWidth).padBottom(2f).row()
        return label
    }

    /** @param isPuppet `null` if the city won't be ours */
    /** Set while the choices of a city just conquered are being tried out on a copy of the game: what waits for that */
    private var forecastWaiting: ArrayList<(ConquestForecast) -> Unit>? = null

    /**
     *  Calls [show] with the happiness a choice leaves: at once, estimated, for a city already ours; after a
     *  conquest when it has been tried out, as [pick] says.
     */
    private fun whenHappinessKnown(city: City, isPuppet: Boolean, show: (Int) -> Unit,
                                   pick: (ConquestForecast) -> Int = { if (isPuppet) it.puppet else it.annex }) {
        val waiting = forecastWaiting
        if (waiting == null) show(OccupationForecast.getHappiness(gameInfo.getCurrentPlayerCivilization(), city, isPuppet))
        else waiting.add { show(pick(it)) }
    }

    /** Off the render thread: on a large game it can take seconds, and the card must not wait for it */
    private fun startForecast(civ: Civilization, city: City, mayAnnex: Boolean) {
        val waiting = forecastWaiting ?: return
        val tryOut = ConquestForecast.prepare(civ, city, mayAnnex)
        Concurrency.run("ConquestForecast") {
            // If it fails the numbers stay unknown, the choices work all the same
            val forecast = tryOut()
            launchOnGLThread {
                for (fill in waiting) fill(forecast)
                Gdx.graphics.requestRendering()
            }
        }
    }

    private fun addHappinessForecast(city: City, isPuppet: Boolean,
                                     pick: (ConquestForecast) -> Int = { if (isPuppet) it.puppet else it.annex }) {
        val now = gameInfo.getCurrentPlayerCivilization().getHappiness()
        val label = addOptionText("...")
        whenHappinessKnown(city, isPuppet, { afterwards ->
            val text = if (afterwards == now) "Your happiness will stay at [$now]." else "Your happiness will change from [$now] to [$afterwards]."
            label.setText(text.tr())
            if (afterwards < 0 && afterwards < now) label.color = LIGHTER_RED_COLOR
        }, pick)
    }

    private fun addDestroyOption(destroyAction: () -> Unit) {
        val button = "Destroy".toTextButton()
        button.onActivation {
            destroyAction()
            close()
        }
        button.keyShortcuts.add('d')
        addOptionButton(button)
        addOptionSummary("Gone at once.")
        addOptionText("Destroying the city instantly razes the city to the ground.")
    }

    private fun addAnnexOption(city: City, mayAnnex: Boolean, annexAction: () -> Unit) {
        val button = "Annex".toTextButton()
        button.apply {
            if (!mayAnnex) disable() else {
                button.onActivation {
                    annexAction()
                    city.annexCity()
                    close()
                }
                button.keyShortcuts.add('a')
            }
        }
        addOptionButton(button)
        if (mayAnnex) {
            addOptionSummary("Yours to run.", city, isPuppet = false)
            addHappinessForecast(city, isPuppet = false)
            addOptionText("Annexed cities become part of your regular empire.")
            addOptionText("Their citizens generate 2x the unhappiness, unless you build a courthouse.")
        } else {
            addOptionText("Your civilization may not annex this city.")
        }

    }

    private fun addPuppetOption(city: City, mayAnnex: Boolean, puppetAction: () -> Unit) {
        val button = "Puppet".toTextButton()
        button.onActivation {
            puppetAction()
            close()
        }
        button.keyShortcuts.add('p')
        addOptionButton(button)
        addOptionSummary("Runs itself.", city, isPuppet = true)
        addHappinessForecast(city, isPuppet = true)
        addOptionText("Puppeted cities do not increase your tech or policy cost.")
        addOptionText("You have no control over the production of puppeted cities.")
        addOptionText("Puppeted cities also generate 25% less Science and Culture.")
        if (mayAnnex) addOptionText("A puppeted city can be annexed at any time.")
    }

    private fun addLiberateOption(city: City, conqueringCiv: Civilization) {
        val button = "Liberate (city returns to [originalOwner])".fillPlaceholders(city.foundingCivObject!!.civName).toTextButton()
        button.onActivation {
            city.liberateCity(conqueringCiv)
            Moments.announceLiberation(conqueringCiv, city)
            worldScreen.shouldUpdate = true
            close()
        }
        button.keyShortcuts.add('l')
        addOptionButton(button)
        addOptionSummary("Back to its founder, with their thanks.")
        addOptionText("Liberating a city returns it to its original owner, giving you a massive relationship boost with them!")
    }

    private fun addRazeOption(city: City, mayAnnex: Boolean, conqueringCiv: Civilization) {
        val canRaze = city.canBeDestroyed(justCaptured = true)
        val button = "Raze".toTextButton()
        button.apply {
            if (!canRaze) disable()
            else {
                onActivation {
                    city.puppetCity(conqueringCiv)
                    if (mayAnnex) { city.annexCity() }
                    city.isBeingRazed = true
                    close()
                }
                keyShortcuts.add('r')
            }
        }
        addOptionButton(button)
        if (canRaze) {
            addOptionSummary("Burns until nothing is left.", city, !mayAnnex) { it.raze }
            addHappinessForecast(city, !mayAnnex) { it.raze }
            if (mayAnnex) {
                addOptionText("Razing the city annexes it, and starts burning the city to the ground.")
            } else {
                addOptionText("Razing the city puppets it, and starts burning the city to the ground.")
            }
            addOptionText("The population will gradually dwindle until the city is destroyed.")
        } else {
            addOptionText("Original capitals and holy cities cannot be razed.")
        }
    }

    //endregion

    /** Returns if event was triggered correctly */
    private fun addEvent(): Boolean {
        // The event string is in the format "eventName" + (Constants.stringSplitCharacter + "unitId=1234")?
        // We explicitly specify that this is a unitId, to enable us to add other context info in the future - for example city id
        val splitString = popupAlert.value.split(Constants.stringSplitCharacter)
        val eventName = splitString[0]
        var unit: MapUnit? = null
        for (i in 1 until splitString.size) {
            if (splitString[i].startsWith("unitId=")){
                val unitId = splitString[i].substringAfter("unitId=").toInt()
                unit = viewingCiv.units.getUnitById(unitId)
            }
        }
        
        
        val event = gameInfo.ruleset.events[eventName] ?: return false
        val render = RenderEvent(event, worldScreen, unit) { close() }
        if (!render.isValid) return false
        add(render).pad(0f).row()
        getScrollPane()?.fadeScrollBars = false
        return true
    }

    //endregion

    override fun close() {
        viewingCiv.popupAlerts.remove(popupAlert)
        worldScreen.shouldUpdate = true
        super.close()
    }
}
