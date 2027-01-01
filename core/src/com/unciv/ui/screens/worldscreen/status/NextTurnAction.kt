package com.unciv.ui.screens.worldscreen.status

import com.unciv.view.MapUnitView
import com.unciv.ui.screens.worldscreen.TradePopup
import com.unciv.ui.screens.pickerscreens.PromotionPickerScreen
import com.unciv.UncivGame
import com.unciv.GUI
import com.badlogic.gdx.graphics.Color
import com.unciv.Constants
import com.unciv.models.Counter
import com.unciv.models.ruleset.BeliefType
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.enable
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.ConfirmPopup
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.CityPanels
import com.unciv.ui.screens.cityscreen.phone.PhoneCityLayout
import com.unciv.ui.screens.overviewscreen.EspionageOverviewScreen
import com.unciv.ui.screens.pickerscreens.DiplomaticVotePickerScreen
import com.unciv.ui.screens.pickerscreens.PantheonPickerScreen
import com.unciv.ui.screens.pickerscreens.policytree.PolicyTreeScreen
import com.unciv.ui.screens.pickerscreens.ReligiousBeliefsPickerScreen
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.utils.Concurrency
import com.unciv.utils.launchOnGLThread
import yairm210.purity.annotations.Readonly

enum class NextTurnAction(protected val text: String, val color: Color) {
    Default("", ImageGetter.CHARCOAL) {
        override val icon get() = null
        override fun isChoice(worldScreen: WorldScreen) = false
    },
    RetryUpload("Retry Upload", Color.RED) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.failedUpload
        override fun action(worldScreen: WorldScreen) =
            worldScreen.nextTurn()
    },
    AutoPlay("AutoPlay", Color.WHITE) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.autoPlay.isAutoPlaying()
        override fun action(worldScreen: WorldScreen) =
            worldScreen.autoPlay.stopAutoPlay()
    },
    Working(Constants.working, Color.GRAY) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.isNextTurnUpdateRunning()
    },
    Waiting("Waiting for other players...",Color.GRAY) {
        override fun getText(worldScreen: WorldScreen) =
            if (worldScreen.gameInfo.gameParameters.isOnlineMultiplayer)
                "Waiting for [${worldScreen.gameInfo.currentPlayerCiv}]..."
            else text
        override fun isChoice(worldScreen: WorldScreen) =
            !worldScreen.isPlayersTurn
    },
    // Ending the turn now would throw away the fights that are still to be shown, so that is not offered
    SkipReplay("Skip replay", Color.WHITE) {
        override fun isChoice(worldScreen: WorldScreen) =
            GUI.isTouchPlatform && worldScreen.mapHolder.map3d?.hasUnseenReplay == true
        override fun action(worldScreen: WorldScreen) {
            worldScreen.mapHolder.map3d?.skipReplay()
            worldScreen.shouldUpdate = true
        }
    },
    PickGreatPerson("Choose a free great person", Color.GOLD) {
        override val icon = "OtherIcons/Personality"
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.hasPendingFreeGreatPerson()
        override fun action(worldScreen: WorldScreen) =
            worldScreen.openGreatPersonPicker()
    },
    PickConstruction("Pick construction", Color.CORAL) {
        override fun getSubText(worldScreen: WorldScreen): String? =
            if (GUI.isTouchPlatform) getCityWithNoProductionSet(worldScreen)?.name else null
        override fun isChoice(worldScreen: WorldScreen) =
            getCityWithNoProductionSet(worldScreen) != null
        override fun action(worldScreen: WorldScreen) {
            val city = getCityWithNoProductionSet(worldScreen) ?: return
            PhoneCityLayout.showProduction()
            CityPanels.showProduction() // Not whatever side was looked at last
            worldScreen.game.pushScreen{ CityScreen(city) }
        }
    },
    PickTech("Pick a tech", Color.SKY) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.shouldOpenTechPicker()
        override fun action(worldScreen: WorldScreen) =
            worldScreen.game.pushScreen{
                TechTreeScreen.create(worldScreen.selectedGameView.civView.getCiv(), null)
            }.let {  }
    },
    PickPolicy("Pick a policy", Color.VIOLET) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.shouldShowPolicyPicker() || isPostponed(worldScreen)
        // Upstream stops asking once the picker was opened. Here it's asked again, but after everything else.
        override fun isPostponed(worldScreen: WorldScreen) = GUI.isTouchPlatform && worldScreen.canChangeState
            && worldScreen.selectedGameView.civView.canAdoptPolicy() && !worldScreen.selectedGameView.civView.shouldShowPolicyPicker()
        override fun action(worldScreen: WorldScreen) {
            worldScreen.game.pushScreen { PolicyTreeScreen.create(worldScreen.selectedCiv, worldScreen.canChangeState) }
            worldScreen.selectedGameView.civView.tryDismissPolicyPicker()
        }
    },
    MoveSpies("Move Spies", Color.WHITE) {
        override fun isChoice(worldScreen: WorldScreen) =
                worldScreen.gameInfo.isEspionageEnabled() && worldScreen.selectedGameView.civView.shouldShowMoveSpies()
        override fun action(worldScreen: WorldScreen) {
            worldScreen.game.pushScreen { EspionageOverviewScreen(worldScreen.selectedCiv, worldScreen) }
            worldScreen.selectedGameView.civView.tryDismissMoveSpies()
            // Asked once per spy: opening the screen is the question, whatever stays in the hideout is meant to
            if (GUI.isTouchPlatform) worldScreen.selectedGameView.civView.tryLeaveIdleSpies()
        }
    },
    FoundPantheon("Found Pantheon", Color.valueOf(BeliefType.Pantheon.color)) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.canFoundPantheon()
        override fun action(worldScreen: WorldScreen) =
            worldScreen.game.pushScreen { PantheonPickerScreen(worldScreen.selectedGameView.civView.getCiv()) }.let {  }
    },
    ExpandPantheon("Expand Pantheon", Color.valueOf(BeliefType.Pantheon.color)) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.canExpandPantheon()
        override fun action(worldScreen: WorldScreen) =
            worldScreen.game.pushScreen { PantheonPickerScreen(worldScreen.selectedGameView.civView.getCiv()) }.let {  }
    },
    FoundReligion("Found Religion", Color.valueOf(BeliefType.Founder.color)) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.isFoundingReligion()
        override fun action(worldScreen: WorldScreen) =
            openReligionPicker(worldScreen, true, worldScreen.selectedGameView.civView.getBeliefsToChooseAtFounding()).let {  }
    },
    EnhanceReligion("Enhance a Religion", Color.valueOf(BeliefType.Enhancer.color)) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.isEnhancingReligion()
        override fun action(worldScreen: WorldScreen) =
            openReligionPicker(worldScreen, false, worldScreen.selectedGameView.civView.getBeliefsToChooseAtEnhancing()).let {  }
    },
    ReformReligion("Reform Religion", Color.valueOf(BeliefType.Enhancer.color)) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.hasFreeBeliefs()
        override fun action(worldScreen: WorldScreen) =
            openReligionPicker(worldScreen, false, worldScreen.selectedGameView.civView.freeBeliefsAsEnums()).let {  }
    },
    WorldCongressVote("Vote for World Leader", Color.MAROON) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.mayVoteForDiplomaticVictory()
        override fun action(worldScreen: WorldScreen) =
            worldScreen.game.pushScreen { DiplomaticVotePickerScreen(worldScreen.selectedGameView.civView.getCiv()) }.let {  }
    },
    NextUnit("Next unit", Color.WHITE) {
        override fun getText(worldScreen: WorldScreen) = if (GUI.isTouchPlatform) "Unit needs orders" else text
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.game.settings.checkForDueUnits && worldScreen.selectedGameView.civView.dueUnitsCount() > 0
        override fun action(worldScreen: WorldScreen) {
            val selected = worldScreen.bottomUnitTable.selectedUnit?.getUnit()
            val onlyDueUnit = worldScreen.selectedGameView.civView.getCiv().units.getDueUnits().singleOrNull()
            if (GUI.isTouchPlatform && selected != null && selected == onlyDueUnit) {
                // There is no other unit to go to: point at this one and at what it can do. No menu on a tap, which
                // the next tap would only close again - that is what holding the button is for
                worldScreen.bottomUnitTable.selectedUnit?.let { worldScreen.mapHolder.pointOut(it.getTile()) }
                worldScreen.pointOutUnitActions()
            } else {
                // Asked for the next one: no message is left lying over it
                worldScreen.notificationColumn?.collapseAll()
                worldScreen.switchToNextUnit(!worldScreen.game.settings.checkForDueUnitsCycles)
            }
        }
        override fun getSubText(worldScreen: WorldScreen): String? =
            getIdleUnitsText(worldScreen)
    },
    PickPromotion("Choose a promotion", Color.GOLD) {
        override val icon = "UnitActionIcons/Promote"
        override val hasDarkIcon get() = true
        override fun isChoice(worldScreen: WorldScreen) =
            GUI.isTouchPlatform && getUnitToPromote(worldScreen) != null
        override fun action(worldScreen: WorldScreen) {
            val unit = getUnitToPromote(worldScreen) ?: return
            UncivGame.Current.offeredPromotions.add(promotionKey(unit))
            worldScreen.selectUnit(unit)
            worldScreen.game.pushScreen { PromotionPickerScreen(unit.getUnit()) }
        }
        override fun getSubText(worldScreen: WorldScreen): String? = getUnitToPromote(worldScreen)?.getUnit()?.displayName()
    },
    AnswerTrade("Answer trade offer", Color.WHITE) {
        override val icon = "OtherIcons/DiplomacyW"
        override fun isChoice(worldScreen: WorldScreen) = GUI.isTouchPlatform
            && worldScreen.selectedGameView.civView.getCiv().tradeRequests.isNotEmpty()
        override fun action(worldScreen: WorldScreen) {
            TradePopup(worldScreen).open()
        }
    },
    MoveAutomatedUnits("Move automated units", Color.WHITE) {
        override fun isChoice(worldScreen: WorldScreen) =
            worldScreen.canMoveAutomatedUnits()
        override fun action(worldScreen: WorldScreen) =
            moveAutomatedUnits(worldScreen)
    },
    NextTurn("Next turn", Color.WHITE) {
        override fun isChoice(worldScreen: WorldScreen) =
            true  // When none of the others is active..
        override fun action(worldScreen: WorldScreen) =
            worldScreen.confirmedNextTurn()
        override fun getSubText(worldScreen: WorldScreen): String? =
            getIdleUnitsText(worldScreen)
    },

    ;
    open val icon: String? get() = if (text != "AutoPlay") "NotificationIcons/$name" else "NotificationIcons/Working"
    /** A black drawing, which no tint can lighten: it goes on a light disc instead of the usual dark one */
    open val hasDarkIcon: Boolean get() = false
    open fun getText(worldScreen: WorldScreen) = text
    open fun getSubText(worldScreen: WorldScreen): String? = null
    abstract fun isChoice(worldScreen: WorldScreen): Boolean
    /** The player has looked at it and left it for later, see [TurnAttention] */
    open fun isPostponed(worldScreen: WorldScreen) = false
    open fun action(worldScreen: WorldScreen) {}

    companion object {
        /** Puts all promotions off until the next turn */
        fun postponePromotions(worldScreen: WorldScreen) {
            UncivGame.Current.promotionsPostponedTurn = turnOf(worldScreen)
            worldScreen.shouldUpdate = true
        }

        // Readability helpers to allow concise enum instances
        /** A promotion can be saved for later, so each one is only asked about once */
        @Readonly
        private fun promotionKey(unit: MapUnitView) =
            "${unit.getUnit().id}/${unit.getUnit().promotions.numberOfPromotions}"

        @Readonly
        private fun getUnitToPromote(worldScreen: WorldScreen): MapUnitView? =
            if (UncivGame.Current.promotionsPostponedTurn == turnOf(worldScreen)) null
            else worldScreen.selectedGameView.civView.getUnits().firstOrNull {
                val unit = it.getUnit()
                unit.promotions.canBePromoted() && unit.hasMovement() && unit.attacksThisTurn == 0
                    && promotionKey(it) !in UncivGame.Current.offeredPromotions
            }

        @Readonly
        private fun turnOf(worldScreen: WorldScreen) =
            "${worldScreen.gameInfo.gameId}/${worldScreen.gameInfo.turns}/${worldScreen.selectedGameView.civView.getCiv().civID}"

        @Readonly
        private fun getCityWithNoProductionSet(worldScreen: WorldScreen) =
            worldScreen.selectedGameView.civView.cities()
            .firstOrNull {
                !it.isPuppet() && it.isLeftIdle()
            }

        private fun openReligionPicker(
                worldScreen: WorldScreen,
                pickIconAndName: Boolean,
                beliefs: Counter<BeliefType>
            ) =
            worldScreen.game.pushScreen {
                ReligiousBeliefsPickerScreen(
                    worldScreen.selectedGameView.civView.getCiv(),
                    beliefs,
                    pickIconAndName = pickIconAndName
                )
            }

        @Readonly
        private fun WorldScreen.canMoveAutomatedUnits(): Boolean {
            if (selectedGameView.civView.isSpectator()) return false
            if (game.settings.automatedUnitsMoveOnTurnStart) return false
            if (selectedGameView.civView.hasMovedAutomatedUnitsThisTurn()) return false
            return selectedGameView.civView.hasUnitsReadyToAutomate()
        }

        private fun moveAutomatedUnits(worldScreen: WorldScreen) {
            // Don't allow double-click of 'n' to spawn 2 processes trying to automate units
            if (!worldScreen.isPlayersTurn) return

            worldScreen.isPlayersTurn = false // Disable state changes
            worldScreen.selectedGameView.civView.tryMarkMovedAutomatedUnits()
            worldScreen.nextTurnButton.disable()
            Concurrency.run("Move automated units") {
                worldScreen.selectedGameView.civView.tryAutomateAllUnits()
                launchOnGLThread {
                    worldScreen.shouldUpdate = true
                    worldScreen.isPlayersTurn = true //Re-enable state changes
                    worldScreen.nextTurnButton.enable()
                }
            }
        }

        private fun WorldScreen.confirmedNextTurn() {
            fun action() {
                game.settings.addCompletedTutorialTask("Pass a turn")
                nextTurn()
            }
            if (game.settings.confirmNextTurn) {
                ConfirmPopup(this, "Confirm next turn", "Next turn",
                    true, action = ::action).open()
            } else action()
        }

        /**
        Show due units in next-unit and next-turn phase, encouraging the player to give order to
        idle units.
        It also serves to inform new players that the NextUnit-Button cycles units. That's easy
        to grasp, because the number doesn't change when repeatedly clicking the button.
        We also show due units on the NextTurn button, so players see due units in case the
        the NextTurn phase is disabled.
        */
        private fun getIdleUnitsText(worldScreen: WorldScreen): String? {
            val count = worldScreen.selectedGameView.civView.dueUnitsCount()
            if (count > 0) {
                return if (count == 1) "[$count] unit idle" else "[$count] units idle"
            }
            return null
        }
    }
}
