package com.unciv.ui.screens.worldscreen.moments

import com.unciv.logic.civilization.NotificationCategory
import com.unciv.logic.battle.MapUnitCombatant
import com.unciv.logic.battle.Nuke
import com.unciv.logic.civilization.diplomacy.WarForecast
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.UncivGame
import com.unciv.logic.city.City
import com.unciv.logic.civilization.AlertType
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PopupAlert
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.RoutineAlerts
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class MomentsTest {
    private val testGame = TestGame()
    private lateinit var civ: Civilization
    private val tracker = MomentTracker()

    @Before
    fun setUp() {
        testGame.makeHexagonalMap(5)
        civ = testGame.addCiv(isPlayer = true)
        testGame.addCity(civ, testGame.getTile(0, 0))
    }

    /** [TestGame] replaces global state that other tests rely on */
    @After
    fun tearDown() {
        UncivGame.Current = UncivGame()
    }

    @Test
    fun `a conquest is celebrated before the decision, and not again after it`() {
        val enemy = testGame.addCiv()
        civ.diplomacyFunctions.makeCivilizationsMeet(enemy)
        civ.getDiplomacyManager(enemy)!!.declareWar()
        val city = testGame.addCity(enemy, testGame.getTile(3, 0))
        update()
        civ.popupAlerts.add(PopupAlert(AlertType.CityConquered, city.id))

        assertEquals(MomentKind.CityCaptured, Moments.nextConquest(civ, tracker)?.kind)
        assertNull(Moments.nextConquest(civ, tracker))
        assertEquals("the question still waits", 1, civ.popupAlerts.count { it.type == AlertType.CityConquered })

        city.puppetCity(civ)
        assertTrue(update().none { it.first == MomentKind.CityCaptured })
    }

    @Test
    fun `loading an earlier save is no loss of what came later`() {
        val second = testGame.addCity(civ, testGame.getTile(3, 0))
        update()
        assertEquals("a clone carries on, as the next turn does", testGame.gameInfo.lineage, testGame.gameInfo.clone().lineage)
        // As after loading a save from before that city: another game in memory, without it
        second.destroyCity(true)
        testGame.gameInfo.lineage = Any()
        assertTrue(update().isEmpty())
    }

    @Test
    fun `only a golden age that happiness brought credits the citizens`() {
        civ.goldenAges.enterGoldenAge(8)
        assertEquals("", civ.popupAlerts.last { it.type == AlertType.GoldenAge }.value)
        civ.goldenAges.turnsLeftForCurrentGoldenAge = 0
        civ.goldenAges.storedHappiness = civ.goldenAges.happinessRequiredForNextGoldenAge()
        civ.goldenAges.endTurn(0)
        assertEquals(com.unciv.logic.civilization.managers.GoldenAgeManager.EARNED, civ.popupAlerts.last { it.type == AlertType.GoldenAge }.value)
    }

    @Test
    fun `a city we have razed ourselves is no city lost`() {
        val second = testGame.addCity(civ, testGame.getTile(3, 0))
        second.isBeingRazed = true
        update()
        second.destroyCity(true)
        val told = update()
        assertTrue(told.none { it.first == MomentKind.CityLost })
        assertTrue(told.any { it.first == MomentKind.CityRazed })
    }

    @Test
    fun `a settler taken from us is told, and before what has been researched`() {
        val settler = testGame.addUnit("Settler", civ, testGame.getTile(3, 0))
        update()
        civ.addNotification("An enemy [Brute] has captured our [Settler]", NotificationCategory.War)
        settler.destroy()
        assertTrue(update().any { it.first == MomentKind.CivilianLost })
        assertTrue(MomentKind.CivilianLost < MomentKind.TechResearched)
    }

    @Test
    fun `one report of a capture is told once, not again when another settler is used up`() {
        val captured = testGame.addUnit("Settler", civ, testGame.getTile(3, 0))
        val founder = testGame.addUnit("Settler", civ, testGame.getTile(-3, 0))
        update()
        civ.addNotification("An enemy [Brute] has captured our [Settler]", NotificationCategory.War)
        captured.destroy()
        assertTrue(update().any { it.first == MomentKind.CivilianLost })
        founder.destroy()
        assertTrue(update().none { it.first == MomentKind.CivilianLost })
    }

    @Test
    fun `a settler that has founded a city is not lost`() {
        val settler = testGame.addUnit("Settler", civ, testGame.getTile(3, 0))
        update()
        settler.destroy()
        assertTrue(update().none { it.first == MomentKind.CivilianLost })
    }

    private fun update() = tracker.update(civ).map { it.kind to it.subject }
    private fun kinds(vararg moments: Moment) = MomentQueue.ordered(moments.toList()).map { it.kind }

    //region Queue and setting

    @Test
    fun queueIsOrderedAndWithoutDuplicates() {
        val tech = Moment(MomentKind.TechResearched, "Writing")
        assertEquals(listOf(MomentKind.WarDeclared, MomentKind.TechResearched, MomentKind.EraEntered),
            kinds(Moment(MomentKind.EraEntered, "x"), tech, tech, Moment(MomentKind.WarDeclared, "y")))
        assertEquals("Different ones of a kind stay", 2, kinds(tech, Moment(MomentKind.TechResearched, "Optics")).size)
    }

    @Test
    fun endOfTheGameStandsAlone() =
        assertEquals(listOf(MomentKind.Victory), kinds(Moment(MomentKind.TechResearched, "a"), Moment(MomentKind.Victory), Moment(MomentKind.WarDeclared, "b")))

    @Test
    fun queueStepsAndSkips() {
        val queue = MomentQueue(listOf("a", "b", "c").map { Moment(MomentKind.TechResearched, it) })
        assertEquals("a", queue.current!!.subject)
        assertTrue(queue.next())
        assertEquals("b", queue.current!!.subject)
        assertEquals(2, queue.position)
        assertTrue(queue.hasNext)
        assertTrue(queue.next())
        assertFalse(queue.hasNext)
        assertFalse(queue.next())
        assertNull(queue.current)

        val skipped = MomentQueue(listOf("a", "b").map { Moment(MomentKind.TechResearched, it) })
        skipped.skipAll()
        assertNull(skipped.current)
        assertFalse(MomentQueue(emptyList()).hasNext)
    }

    @Test
    fun settingDecidesWhatBecomesAToast() {
        val moments = listOf(Moment(MomentKind.WarDeclared, "Rome"), Moment(MomentKind.TechResearched, "Writing"))
        assertTrue(MomentSetting.Full.toasts(moments).isEmpty())
        assertEquals(moments, MomentSetting.Brief.toasts(moments))
        assertEquals("War is never silent", moments.take(1), MomentSetting.Off.toasts(moments))
    }

    //endregion
    //region Tracker

    @Test
    fun firstLookFindsNothing() {
        civ.naturalWonders.add("Mount Fuji")
        assertTrue(update().isEmpty())
        assertTrue(update().isEmpty())
    }

    @Test
    fun changesAreFoundOnce() {
        update()
        civ.naturalWonders.add("Mount Fuji")
        civ.goldenAges.turnsLeftForCurrentGoldenAge = 3
        assertEquals(listOf(MomentKind.NaturalWonderFound to "Mount Fuji"), update())
        assertTrue(update().isEmpty())

        civ.goldenAges.turnsLeftForCurrentGoldenAge = 0
        assertEquals(listOf(MomentKind.GoldenAgeEnded to ""), update())
    }

    @Test
    fun foundedAndCapturedCitiesDiffer() {
        val enemy = testGame.addCiv()
        val captured = testGame.addCity(enemy, testGame.getTile(3, 0))
        update()
        val founded = testGame.addCity(civ, testGame.getTile(0, 4))
        assertEquals(listOf(MomentKind.CityFounded to founded.name), update())

        testGame.addCity(enemy, testGame.getTile(-4, 0))  // so that it survives
        update()
        conquer(captured)
        assertTrue("Nothing is decided yet", update().isEmpty())
        captured.puppetCity(civ)
        assertEquals("Puppet", listOf(MomentKind.CityCaptured to captured.name), update())
        captured.annexCity()
        assertTrue("Once is enough", update().isEmpty())
    }

    /** Up to the question what to do with it */
    private fun conquer(city: City) {
        val owner = city.civ
        if (!civ.knows(owner)) civ.diplomacyFunctions.makeCivilizationsMeet(owner)
        if (!civ.isAtWarWith(owner)) civ.getDiplomacyManager(owner)!!.declareWar()
        city.hasJustBeenConquered = true
    }

    @Test
    fun capturedAndAnnexedOrRazedAtOnce() {
        val enemy = testGame.addCiv()
        val cities = listOf(3 to 0, 0 to 4, -4 to 0).map { (x, y) -> testGame.addCity(enemy, testGame.getTile(x, y)) }
        update()
        for ((city, isRazed) in listOf(cities[0] to false, cities[1] to true)) {
            conquer(city)
            city.puppetCity(civ)
            city.annexCity()
            city.isBeingRazed = isRazed
            assertEquals(listOf(MomentKind.CityCaptured to city.name), update())
        }
    }

    @Test
    fun liberatedCityIsNoConquest() {
        val founder = testGame.addCiv()
        val enemy = testGame.addCiv()
        val city = testGame.addCity(founder, testGame.getTile(3, 0))
        testGame.addCity(founder, testGame.getTile(0, 4))
        testGame.addCity(enemy, testGame.getTile(-4, 0))
        city.moveToCiv(enemy)
        update()
        conquer(city)
        if (!civ.knows(founder)) civ.diplomacyFunctions.makeCivilizationsMeet(founder)
        city.liberateCity(civ)
        assertEquals(founder, city.civ)
        assertTrue(update().isEmpty())
    }

    @Test
    fun tradedCityIsNoConquest() {
        val other = testGame.addCiv()
        val city = testGame.addCity(other, testGame.getTile(3, 0))
        testGame.addCity(other, testGame.getTile(-4, 0))
        update()
        city.moveToCiv(civ)
        assertTrue(update().isEmpty())
    }

    @Test
    fun branchEraAndGreatPerson() {
        update()
        val branch = testGame.ruleset.policyBranches["Tradition"]!!
        for (policy in listOf(branch) + branch.policies.filter { it !== branch && !it.name.endsWith(" Complete") }) {
            civ.policies.freePolicies++
            civ.policies.adopt(policy)
        }
        assertEquals(listOf(MomentKind.PolicyBranchCompleted to "Tradition"), update())

        civ.units.placeUnitNearTile(testGame.getTile(1, 0).position, testGame.ruleset.units["Great Scientist"]!!)
        assertEquals(listOf(MomentKind.GreatPersonBorn to "Great Scientist"), update())

        val tech = testGame.ruleset.technologies.values.first { it.column!!.era == "Medieval era" }
        civ.tech.addTechnology(tech.name)
        assertEquals(listOf(MomentKind.EraEntered to "Medieval era"), update())
    }

    @Test
    fun wonderIsLostOnlyIfWeWorkedOnIt() {
        val other = testGame.addCiv()
        val city = testGame.addCity(other, testGame.getTile(3, 0))
        civ.cities.first().cityConstructions.inProgressConstructions["Stonehenge"] = 10
        update()
        city.cityConstructions.addBuilding("Stonehenge")
        city.cityConstructions.addBuilding("The Pyramids")
        civ.cities.first().cityConstructions.inProgressConstructions.clear()
        val lost = tracker.update(civ).single()
        assertEquals(MomentKind.WonderLost to "Stonehenge", lost.kind to lost.subject)
        assertEquals("We don't know them, so we are not told where", "", lost.place)
    }

    @Test
    fun loadingAnotherTurnIsNoReasonToCelebrate() {
        update()
        civ.naturalWonders.add("Mount Fuji")
        testGame.gameInfo.turns += 1
        assertEquals(1, update().size)
        civ.naturalWonders.add("Krakatoa")
        testGame.gameInfo.turns += 20
        assertTrue(update().isEmpty())
    }

    //endregion

    @Test
    fun collectTakesItsAlertsAndLeavesTheOthers() {
        val enemy = testGame.addCiv()
        testGame.addCity(enemy, testGame.getTile(3, 0))
        civ.popupAlerts.clear()
        civ.popupAlerts.add(PopupAlert(AlertType.TechResearched, "Writing"))
        civ.popupAlerts.add(PopupAlert(AlertType.FirstContact, enemy.civID))
        civ.popupAlerts.add(PopupAlert(AlertType.WarDeclaration, enemy.civID))
        civ.popupAlerts.add(PopupAlert(AlertType.TechResearched, "removed by a mod update"))
        civ.popupAlerts.add(PopupAlert(AlertType.CityConquered, "some city"))
        assertEquals(listOf(MomentKind.TechResearched to "Writing", MomentKind.WarDeclared to enemy.civID),
            Moments.collect(civ, tracker).map { it.kind to it.subject })
        assertEquals(listOf(AlertType.FirstContact, AlertType.CityConquered), civ.popupAlerts.map { it.type })
    }

    @Test
    fun aCityWonBackIsLiberatedNotConquered() {
        val enemy = testGame.addCiv()
        val ours = testGame.addCity(civ, testGame.getTile(3, 0))
        ours.moveToCiv(enemy)
        civ.diplomacyFunctions.makeCivilizationsMeet(enemy)
        civ.getDiplomacyManager(enemy)!!.declareWar()
        update()
        ours.moveToCiv(civ)
        assertEquals(listOf(MomentKind.CityLiberated to ours.name), update())
    }

    @Test
    fun aCityFreedForItsFounderIsToldOfAlthoughItIsNotOurs() {
        val friend = testGame.addCiv()
        val city = testGame.addCity(friend, testGame.getTile(3, 0))
        update()
        tracker.announce(civ, Moment(MomentKind.CityLiberated, city.name, friend.civName))
        assertEquals(listOf(MomentKind.CityLiberated to city.name), update())
        assertTrue("Once", update().isEmpty())
    }

    @Test
    fun aMoveGivenUpForAnEnemyIsSaidOnce() {
        val enemy = testGame.addCiv()
        civ.diplomacyFunctions.makeCivilizationsMeet(enemy)
        civ.getDiplomacyManager(enemy)!!.declareWar()
        val settler = testGame.addUnit("Settler", civ, testGame.getTile(1, 0))
        testGame.addUnit("Warrior", enemy, testGame.getTile(2, 0))
        settler.currentMovement = 2f
        settler.action = "moveTo -3,0"
        settler.doAction()
        assertNull(settler.action)
        val expected = "Our [Settler] stopped moving: enemy nearby"
        assertEquals(listOf(expected), RoutineAlerts.newlyStoppedMoves(civ))
        assertTrue(RoutineAlerts.newlyStoppedMoves(civ).isEmpty())
    }

    @Test
    fun aLostCityIsNewsAndSoIsWhoTookIt() {
        val enemy = testGame.addCiv()
        val outpost = testGame.addCity(civ, testGame.getTile(3, 0))
        civ.diplomacyFunctions.makeCivilizationsMeet(enemy)
        civ.getDiplomacyManager(enemy)!!.declareWar()
        update()
        outpost.moveToCiv(enemy)
        val lost = tracker.update(civ).single()
        assertEquals(MomentKind.CityLost to outpost.name, lost.kind to lost.subject)
        assertEquals(enemy.civName, lost.place)
        assertEquals("Not the capital", 0, lost.number)
    }

    @Test
    fun aCityGivenAwayInPeaceIsNoLoss() {
        val friend = testGame.addCiv()
        val outpost = testGame.addCity(civ, testGame.getTile(3, 0))
        civ.diplomacyFunctions.makeCivilizationsMeet(friend)
        update()
        outpost.moveToCiv(friend)
        assertTrue(update().isEmpty())
    }

    @Test
    fun manyDeclarationsOfWarAreOneCard() {
        val enemies = List(3) { testGame.addCiv() }
        for (enemy in enemies) {
            testGame.addCity(enemy, testGame.getTile(enemies.indexOf(enemy) * 2 - 2, 2))
            civ.popupAlerts.add(PopupAlert(AlertType.WarDeclaration, enemy.civID))
        }
        val wars = Moments.collect(civ, tracker).filter { it.kind == MomentKind.WarDeclared }
        assertEquals(enemies.map { it.civID }, listOf(wars.single().subject) + wars.single().others)
        assertTrue(civ.popupAlerts.none { it.type == AlertType.WarDeclaration })
    }

    @Test
    fun theLossOfACityComesBeforeLesserNews() = assertEquals(
        listOf(MomentKind.CityLost, MomentKind.WarDeclared, MomentKind.GreatPersonBorn),
        kinds(Moment(MomentKind.GreatPersonBorn, "a"), Moment(MomentKind.WarDeclared, "b"), Moment(MomentKind.CityLost, "c")))

    /** The card and the forecast before declaring must name the same ones: the target's pact partners send no alert */
    @Test
    fun theWarCardNamesEveryoneTheForecastDid() {
        val target = testGame.addCiv()
        val partner = testGame.addCiv()
        val cityState = testGame.addCiv(cityStateType = "Militaristic")
        for ((index, other) in listOf(target, partner, cityState).withIndex()) testGame.addCity(other, testGame.getTile(index * 2 - 2, 3))
        civ.diplomacyFunctions.makeCivilizationsMeet(target)
        target.diplomacyFunctions.makeCivilizationsMeet(partner)
        cityState.diplomacyFunctions.makeCivilizationsMeet(target)
        cityState.getDiplomacyManager(target)!!.setInfluence(80f)
        target.getDiplomacyManager(partner)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
        partner.getDiplomacyManager(target)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
        Moments.collect(civ, tracker) // what was before

        val forecast = WarForecast.of(civ, target)
        civ.getDiplomacyManager(target)!!.declareWar()
        val card = Moments.collect(civ, tracker).single { it.kind == MomentKind.WarDeclared }

        val named = (listOf(card.subject) + card.others).toSet()
        assertEquals((forecast.against + target).map { it.civID }.toSet(), named)
        assertEquals("Partner and city-state are among them", 3, named.size)
        assertEquals("We started it", 1, card.number)
    }

    @Test
    fun ourOwnWarWithNobodyJoiningNeedsNoCard() {
        val target = testGame.addCiv()
        testGame.addCity(target, testGame.getTile(3, 0))
        civ.diplomacyFunctions.makeCivilizationsMeet(target)
        Moments.collect(civ, tracker)
        civ.getDiplomacyManager(target)!!.declareWar()
        assertTrue(Moments.collect(civ, tracker).none { it.kind == MomentKind.WarDeclared })
    }

    /** The preview of a strike names those the strike then brings into the war */
    @Test
    fun theStrikeForecastNamesWhoJoins() {
        val target = testGame.addCiv()
        val partner = testGame.addCiv()
        val cityState = testGame.addCiv(cityStateType = "Militaristic")
        testGame.addCity(civ, testGame.getTile(-4, 0))
        testGame.addCity(target, testGame.getTile(3, 0))
        testGame.addCity(partner, testGame.getTile(0, 4))
        testGame.addCity(cityState, testGame.getTile(0, -4))
        for (other in listOf(target, partner, cityState)) civ.diplomacyFunctions.makeCivilizationsMeet(other)
        target.diplomacyFunctions.makeCivilizationsMeet(partner)
        cityState.diplomacyFunctions.makeCivilizationsMeet(target)
        cityState.getDiplomacyManager(target)!!.setInfluence(80f)
        target.getDiplomacyManager(partner)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
        partner.getDiplomacyManager(target)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
        testGame.getTile(3, 0).setExplored(civ, true)
        val bomb = testGame.addUnit("Atomic Bomb", civ, testGame.getTile(-4, 0))

        val strikeAt = testGame.getTile(3, 0)
        val forecast = WarForecast.ofNuke(civ, strikeAt, 2)
        assertEquals(setOf(target, partner, cityState), forecast.toSet())
        assertTrue("Civilizations first", forecast.last().isCityState)

        Nuke.NUKE(MapUnitCombatant(bomb), strikeAt)

        assertEquals(forecast.map { it.civID }.toSet(),
            civ.getCivsAtWarWith().filterNot { it.isBarbarian }.map { it.civID }.toSet())
    }

    /** Who joins as a partner is not declared on again, so their own partners stay out */
    @Test
    fun theStrikeForecastPassesOverThoseAlreadyIn() {
        val target = testGame.addCiv()
        val partner = testGame.addCiv()
        val partnersPartner = testGame.addCiv()
        testGame.addCity(civ, testGame.getTile(-4, 0))
        testGame.addCity(target, testGame.getTile(3, 0))
        testGame.addCity(partner, testGame.getTile(3, 2))
        testGame.addCity(partnersPartner, testGame.getTile(-4, -4))
        for (other in listOf(target, partner, partnersPartner)) civ.diplomacyFunctions.makeCivilizationsMeet(other)
        for ((a, b) in listOf(target to partner, partner to partnersPartner)) {
            a.diplomacyFunctions.makeCivilizationsMeet(b)
            a.getDiplomacyManager(b)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
            b.getDiplomacyManager(a)!!.diplomaticStatus = DiplomaticStatus.DefensivePact
        }
        testGame.getTile(3, 0).setExplored(civ, true)
        testGame.getTile(3, 2).setExplored(civ, true)
        val bomb = testGame.addUnit("Atomic Bomb", civ, testGame.getTile(-4, 0))

        // Both cities are within reach
        val strikeAt = testGame.getTile(3, 0)
        val forecast = WarForecast.ofNuke(civ, strikeAt, 2)
        Nuke.NUKE(MapUnitCombatant(bomb), strikeAt)

        assertEquals(civ.getCivsAtWarWith().filterNot { it.isBarbarian }.map { it.civID }.toSet(),
            forecast.map { it.civID }.toSet())
        assertTrue(partnersPartner !in forecast)
    }
}
