package com.unciv.ui.screens.worldscreen

import com.unciv.UncivGame
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.NotificationCategory
import com.unciv.logic.civilization.PopupAlert
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.After
import org.junit.Assert
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class RoutineAlertsTest {
    private val testGame = TestGame()

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(3)
    }

    /** [TestGame] replaces global state that other tests rely on */
    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    private fun isRoutine(type: AlertType, value: String = "") =
        RoutineAlerts.isRoutine(PopupAlert(type, value), testGame.gameInfo.civilizations.first())

    @Test
    fun informationIsRoutineDecisionsAreNot() {
        testGame.addCiv(isPlayer = true)
        Assert.assertTrue(isRoutine(AlertType.FirstContact))
        Assert.assertTrue(isRoutine(AlertType.GoldenAge))
        for (type in listOf(AlertType.WarDeclaration, AlertType.WonderBuilt, AlertType.CityConquered,
            AlertType.DeclarationOfFriendship, AlertType.DemandToNotAttackUs, AlertType.Event))
            Assert.assertFalse(type.name, isRoutine(type))
    }

    @Test
    fun theEndOfAMajorCivIsAPopupOfACityStateAToast() {
        testGame.addCiv(isPlayer = true)
        val rival = testGame.addCiv()
        val cityState = testGame.addCiv(cityStateType = testGame.ruleset.cityStateTypes.keys.first())
        Assert.assertTrue(rival.isMajorCiv())
        Assert.assertTrue(cityState.isCityState)
        Assert.assertFalse(isRoutine(AlertType.Defeated, rival.civID))
        Assert.assertTrue(isRoutine(AlertType.Defeated, cityState.civID))
    }

    @Test
    fun researchOnlyBlocksWhenItStartsANewEra() {
        val civ = testGame.addCiv(isPlayer = true)
        val tech = testGame.ruleset.technologies.values.maxBy { it.column!!.columnNumber }
        Assert.assertTrue(isRoutine(AlertType.TechResearched, tech.name))
        civ.addNotification("You have entered the [${tech.era()}]!", NotificationCategory.General)
        Assert.assertFalse(isRoutine(AlertType.TechResearched, tech.name))
    }
}
