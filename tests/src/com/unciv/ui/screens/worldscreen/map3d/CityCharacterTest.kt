package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.unciv.UncivGame
import com.unciv.logic.files.UncivFiles
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityProbe
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityCharacter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityTraits
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File
import kotlin.random.Random

@RunWith(GdxTestRunner::class)
class CityCharacterTest {
    private val names by lazy { CityCharacter.modelNames() }
    private val traits by lazy { CityTraits.parse(File("Models3D/CityTraits.json").readText()) }
    private fun describe(c: CityCharacter) = listOf(c.layout, c.turn, c.bend, c.stretch, c.stretchAngle, c.patchiness, c.blocks, c.centreZ, c.mainColour, c.roofShift.toList(), c.wallShift.toList(), c.sideGates, c.centrepiece, c.everyday(12) { true })
    private val sizes = listOf(0.15f to 0.11f, 0.17f to 0.13f, 0.25f to 0.20f, 0.20f to 0.15f, 0.24f to 0.13f, 0.19f to 0.15f).map { CityPlan.Size("house", it.first, it.second) }

    @Test
    fun `the same city has the same character every time`() {
        for (name in listOf("Rome", "Nowhere")) assertEquals(describe(CityCharacter(name, 17, traits[name])), describe(CityCharacter(name, 17, traits[name])))
    }

    @Test
    fun `palaces of the first two eras stay in their era`() {
        val cultures = listOf("Mediterranean", "NorthEurope", "EastEurope", "Egypt", "NearEast", "EastAsia", "SouthAsia", "Steppe", "SubSaharan", "America", "NorthAmerica", "Mesoamerica", "Andes", "Oceania")
        for (culture in cultures) {
            assertEquals("$culture/palace@0", CityProbe.palace(culture, 0))
            assertEquals("$culture/palace@=1", CityProbe.palace(culture, 1))
            // The New World of the settlers has none of its own between the Classical and the Industrial era
            for (era in 2..6) if (culture != "America" || era > 3) assertTrue("$culture, era $era", CityProbe.palace(culture, era)!!.let { !it.endsWith("@0") && "@=" !in it })
        }
    }

    @Test
    fun `cities differ by name and by place`() {
        val characters = listOf("Ariminum", "Placentia", "Mutina", "Bononia").map { describe(CityCharacter(it, 5, null)) } + listOf(6, 7, 8).map { describe(CityCharacter("Mutina", it, null)) }
        assertEquals(characters.size, characters.toSet().size)
    }

    @Test
    fun `an unknown city has no homage but a character of its own`() {
        assertNull(traits["Nowhere"])
        val city = CityCharacter("Nowhere", 3, traits["Nowhere"])
        assertTrue(city.homage(3) { true }.isEmpty())
        assertTrue(city.everyday(12) { true }.size == 3)
    }

    @Test
    fun `nothing is faked where the land does not have it`() {
        for ((name, trait) in traits) for (era in 0..8) {
            val dry = CityCharacter(name, 1, trait).homage(era) { CityCharacter.isPossible(it, hasRiver = false, hasSea = false, isHill = false) }
            assertTrue("$name: $dry", dry.none { it in listOf("bridge", "canal", "ghats", "mole", "causeway", "castle", "fort", "rock-temple", "terraces") })
        }
        assertEquals(listOf("bridge"), CityCharacter("London", 1, traits["London"]).homage(0) { CityCharacter.isPossible(it, hasRiver = true, hasSea = false, isHill = false) })
    }

    @Test
    fun `landmarks come and go with the ages`() {
        val cardiff = CityCharacter("Cardiff", 1, traits["Cardiff"])
        assertTrue("clock-tower" !in cardiff.homage(3) { true } && "clock-tower" in cardiff.homage(5) { true })
        val touch = CityTraits.parseTouch("circus@0-3")
        assertEquals(listOf("circus", 1, 3), listOf(touch.name, touch.from, touch.to))
    }

    @Test
    fun `a larger town keeps the everyday landmarks it had`() {
        for (name in listOf("A", "B", "C")) CityCharacter(name, 1, null).let { assertEquals(it.everyday(5) { true }, it.everyday(20) { true }.take(2)) }
    }

    @Test
    fun `a city grows without moving its houses`() {
        for (name in listOf("Ariminum", "Placentia", "Mutina", "Bononia", "Cremona", "Pisae")) {
            fun houses(population: Int) = CityPlan(Random(9), population, CityPlan.Size("centre", 0.5f, 0.48f), -0.12f, sizes, 0f, 0f, isWalled = true, character = CityCharacter(name, 4, null)) { _, _ -> true }
                .also { it.settle() }.lots.filter { it.rank < 1f }.map { it.x to it.z }
            val small = houses(6).take(12)
            assertTrue(name, houses(20).containsAll(small))
        }
    }

    @Test
    fun `every capital and city-state has something to be known by`() {
        TestGame()
        for (ruleset in RulesetCache.values.filter { it.name.startsWith("Civ V") }) for (nation in ruleset.nations.values) {
            val name = if (nation.isCityState) nation.name else if (nation.isMajorCiv) nation.cities.firstOrNull() ?: continue else continue
            assertTrue("$name of ${nation.name}", !traits[name]?.touches.isNullOrEmpty())
        }
    }

    @Test
    fun `no palms in the north`() {
        for (place in 0..60) assertTrue("palms" !in CityCharacter("Town", place, null).everyday(20) { CityCharacter.isUsual(it, "NorthEurope") })
    }

    @Test
    fun `a mod adds cities and changes ours, and a broken file does no harm`() {
        TestGame()
        UncivGame.Current.files = UncivFiles(Gdx.files)
        val good = UncivGame.Current.files.getModFolder("City traits test")
        val broken = UncivGame.Current.files.getModFolder("City traits broken test")
        try {
            good.child("jsons/CityTraits.json").writeString("""{ "Atlantis": { "layout": "Radial", "touches": ["mole", "column@2"] }, "Rome": { "touches": ["pond"] } }""", false, "UTF-8")
            broken.child("jsons/CityTraits.json").writeString("{ this is no list of cities", false, "UTF-8")
            val all = CityTraits.load(CityTraits.filesOf(listOf("City traits test", "City traits broken test", "No such mod")))
            assertEquals(CityCharacter.Layout.Radial, all.getValue("Atlantis").layout)
            assertEquals(listOf("mole", "column"), all.getValue("Atlantis").touches.map { it.name })
            assertEquals(listOf("pond"), all.getValue("Rome").touches.map { it.name })
            assertTrue(all.getValue("Kyoto").touches.isNotEmpty())
        } finally {
            good.deleteDirectory()
            broken.deleteDirectory()
        }
    }

    @Test
    fun `nothing stands before its age, and everything listed has a model`() {
        assertTrue("clock-tower" !in CityCharacter("X", 1, CityTraits(null, listOf(CityTraits.parseTouch("clock-tower")))).homage(1) { true })
        for ((name, trait) in traits) for (touch in trait.touches)
            assertTrue("$name: ${touch.name}", touch.name in listOf("bridge", "canal", "causeway", "aqueduct") || "touch/${touch.name}" in names || "works/${touch.name}" in names)
    }
}
