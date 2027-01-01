package com.unciv.logic.map.mapunit

import com.unciv.models.UnitActionType
import com.unciv.testing.BaseTestRunner
import com.unciv.testing.TestGame
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** The rules for when a move has to be confirmed, see docs/ios-port/Worker-flow.md */
@RunWith(BaseTestRunner::class)
class BusyWorkTest {
    private val game = TestGame()
    private lateinit var worker: MapUnit
    private lateinit var warrior: MapUnit

    @Before
    fun setUp() {
        game.makeHexagonalMap(3, "Grassland")
        val civ = game.addCiv(isPlayer = true)
        for (tech in game.ruleset.technologies.values) civ.tech.addTechnology(tech.name)
        game.addCity(civ, game.getTile(0, 0))
        worker = game.addUnit("Worker", civ, game.getTile(1, 0))
        warrior = game.addUnit("Warrior", civ, game.getTile(2, 0))
    }

    private fun startFarm() = worker.getTile()
        .startWorkingOnImprovement(game.ruleset.tileImprovements["Farm"]!!, worker.civ, worker)

    @Test
    fun idleUnitsAreMovedAtOnce() {
        assertNull(BusyWork.of(worker))
        assertNull(BusyWork.of(warrior))
    }

    @Test
    fun aWorkerWithWorkInProgressIsBusy() {
        startFarm()
        val busy = BusyWork.of(worker)!!
        assertEquals(BusyWork.Kind.Working, busy.kind)
        assertEquals("Farm", busy.improvement)
        assertEquals(worker.getTile().turnsToImprovement, busy.turnsLeft)
        assertTrue(busy.turnsLeft > 0)
    }

    @Test
    fun aSleepingWorkerStillWorks() {
        startFarm()
        worker.action = UnitActionType.Sleep.value
        assertEquals(BusyWork.Kind.Working, BusyWork.of(worker)!!.kind)
    }

    @Test
    fun whoeverCannotBuildIsNotWorking() {
        startFarm()
        warrior.getTile().queueImprovement("Farm", 3)
        assertNull(BusyWork.of(warrior))
    }

    @Test
    fun movingAwayKeepsTheWorkDone() {
        startFarm()
        val tile = worker.getTile()
        val turns = tile.turnsToImprovement
        worker.movement.moveToTile(game.getTile(1, 1))
        assertEquals("Farm", tile.improvementInProgress)
        assertEquals(turns, tile.turnsToImprovement)
    }

    @Test
    fun ordersThatMovingWouldEnd() {
        val expected = mapOf(
            UnitActionType.Fortify.value to BusyWork.Kind.Fortified,
            UnitActionType.Guard.value to BusyWork.Kind.Fortified,
            UnitActionType.Sleep.value to BusyWork.Kind.Sleeping,
            UnitActionType.SetUp.value to BusyWork.Kind.SetUp,
            UnitActionType.Explore.value to BusyWork.Kind.Exploring,
        )
        for ((action, kind) in expected) {
            warrior.action = action
            assertEquals(action, kind, BusyWork.of(warrior)?.kind)
        }
        warrior.action = null
        warrior.automated = true
        assertEquals(BusyWork.Kind.Automated, BusyWork.of(warrior)?.kind)
    }

    @Test
    fun aUnitAlreadyOnItsWayMayBeSentElsewhere() {
        warrior.action = "moveTo 0,0"
        assertNull(BusyWork.of(warrior))
    }

    //region Confirming

    private val offer = PendingBusyMove(unitId = 7, x = 1, y = 2, shownAt = 1000, bySecondTap = true)
    private val later = 1000 + PendingBusyMove.ARM_DELAY_MS

    @Test
    fun aSecondTapOnTheDestinationConfirms() = assertTrue(offer.isConfirmedByTap(7, 1, 2, later))

    @Test
    fun aDoubleTapDoesNot() = assertFalse(offer.isConfirmedByTap(7, 1, 2, later - 1))

    @Test
    fun aTapElsewhereDoesNot() = assertFalse(offer.isConfirmedByTap(7, 2, 2, later))

    @Test
    fun norForAnotherUnit() {
        assertFalse(offer.isConfirmedByTap(8, 1, 2, later))
        assertFalse(offer.isConfirmedByTap(null, 1, 2, later))
    }

    @Test
    fun whereTheSecondTapMeansSomethingElseOnlyTheBubbleConfirms() =
        assertFalse(PendingBusyMove(7, 1, 2, 1000, bySecondTap = false).isConfirmedByTap(7, 1, 2, later))

    @Test
    fun aTapThatCatchesAMovingMapIsNotATap() {
        assertTrue(PendingBusyMove.isStoppingTheMap(touchDownAt = 5000, lastMapMotionAt = 4990))
        assertFalse(PendingBusyMove.isStoppingTheMap(touchDownAt = 5000, lastMapMotionAt = 4000))
    }

    //endregion
}
