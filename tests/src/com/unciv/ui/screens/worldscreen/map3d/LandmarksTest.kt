package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.models.ruleset.tile.TerrainType
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.LandmarkProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/** The models of natural wonders that tools/landmarks3d makes */
@RunWith(GdxTestRunner::class)
class LandmarksTest {
    private val names = File("Models3D/Landmarks").listFiles()!!.filter { it.extension == "bin" }.map { it.nameWithoutExtension }.sorted()

    @Test
    fun `each belongs to a natural wonder and can be read`() {
        TestGame() // loads the rulesets
        val wonders = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!.terrains.values.filter { it.type == TerrainType.NaturalWonder }.map { it.name.replace("'", "") }
        assertTrue(names.isNotEmpty())
        assertEquals(emptyList<String>(), names - wonders.toSet())
        for (name in names) {
            val found = LandmarkProbe.look(name)!!
            assertTrue(name, found.isSound)
            // Three levels of detail, each much simpler than the one before, within what a phone may be asked to draw
            assertTrue("$name ${found.triangles}", found.triangles[0] in 5000..27000 && found.triangles[1] in 1500..5500 && found.triangles[2] in 300..950)
            assertTrue("$name reaches ${found.radius}", found.radius in 0.5f..1.05f && found.top in 0.05f..1.6f)
            assertTrue("$name has ${found.plants} plants", found.plants <= 900)
            // Its edge lies on the ground
            assertEquals(name, 0f, LandmarkProbe.heightAt(name, 1.13f, 1.13f), 0.01f)
        }
    }

    @Test
    fun `what a mod adds has none`() = assertNull(LandmarkProbe.look("Victoria Falls"))
}
