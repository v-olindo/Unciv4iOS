package com.unciv.ui

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.unciv.ui.screens.worldscreen.ReplayOrder
import com.unciv.ui.screens.worldscreen.worldmap.map3d.PlacedFlags
import org.junit.Assert.assertEquals
import org.junit.Test

class ReplayOrderTest {
    private class Attack(val name: String, val place: String, vararg val units: String, val isLoss: Boolean = false)
    private fun order(vararg attacks: Attack) =
        ReplayOrder.lossesLast(attacks.toList(), { it.isLoss }, { it.place }, { it.units.toList() }).joinToString("") { it.name }

    @Test
    fun attacksOnALostCityComeLastInTheirOrder() = assertEquals("cdab",
        order(Attack("a", "Rome", "1"), Attack("b", "Rome", "2", isLoss = true), Attack("c", "hill", "3", "4"), Attack("d", "ford", "5", "6")))

    @Test
    fun othersStayAsTheyWere() = assertEquals("abc", order(Attack("a", "Rome", "1"), Attack("b", "hill", "2", "3"), Attack("c", "Rome", "4")))

    @Test
    fun nobodyIsSeenInTwoPlaces() = assertEquals("abc",
        order(Attack("a", "Rome", "1", isLoss = true), Attack("b", "hill", "1", "3"), Attack("c", "ford", "4", "5")))

    @Test
    fun twoLostCities() = assertEquals("cab",
        order(Attack("a", "Rome", "1", isLoss = true), Attack("b", "Ostia", "2", isLoss = true), Attack("c", "ford", "4", "5")))

    @Test
    fun noFlagStaysWithoutAPlace() {
        val group = Group()
        val placed = Actor().also(group::addActor)
        val forgotten = Actor().also(group::addActor)      // made at the lower left corner, as all actors are
        val nowhere = Actor().also(group::addActor)
        val noFlag = Actor().also(group::addActor)
        val flags = PlacedFlags(-5000f)
        flags.begin()
        flags.place(placed, 10f, 20f)
        flags.place(nowhere, Float.NaN, 3f)
        flags.hideOthers(group) { it !== noFlag }
        assertEquals(listOf(10f, -5000f, -5000f, 0f), listOf(placed, forgotten, nowhere, noFlag).map { it.x })

        // Its unit has gone since
        flags.begin()
        flags.place(forgotten, 1f, 2f)
        flags.hideOthers(group) { it !== noFlag }
        assertEquals(listOf(-5000f, 1f), listOf(placed, forgotten).map { it.x })
    }

    @Test
    fun `whoever withdraws twice goes first to where it is attacked again`() {
        class Attack(val defender: Any?, val place: String)
        val ship = Any()
        val attacks = listOf(Attack(ship, "bay"), Attack(Any(), "hill"), Attack(ship, "cape"), Attack(null, "town"))
        fun refuge(i: Int) = ReplayOrder.refugeOf(attacks[i], attacks, { it.defender }, { it.place }, now = "harbour")
        assertEquals("cape", refuge(0))
        assertEquals("harbour", refuge(2))
    }
}
