package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MonumentProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/** The models of world wonders that tools/wonders3d makes */
@RunWith(GdxTestRunner::class)
class MonumentsTest {
    private val names = File("Models3D/Wonders").listFiles()!!.filter { it.extension == "bin" }.map { it.nameWithoutExtension }.sorted()

    @Test
    fun `each belongs to a wonder and can be read`() {
        TestGame() // loads the rulesets
        val wonders = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!.buildings.values.filter { it.isWonder }.map { it.name }
        assertTrue(names.isNotEmpty())
        assertEquals(emptyList<String>(), names - wonders.toSet())
        for (name in names) {
            val found = MonumentProbe.look(name)!!
            assertTrue(name, found.isSound)
            assertTrue("$name ${found.triangles}", found.triangles[0] in 3000..23000 && found.triangles[1] in 1000..6500)
            // Two pictures in two sizes, as they are on the GPU
            assertTrue("$name ${found.smallBytes} ${found.largeBytes}", found.smallBytes < 330_000 && found.largeBytes < 1_260_000)
            // Something stands at every quarter of the work, no two of them alike
            assertTrue("$name lacks a simple version of a stage", found.hasUnfinished)
            assertTrue("$name ${found.atStage}", found.atStage.all { it > 200 } && found.atStage.toSet().size == found.atStage.size)
        }
    }

    @Test
    fun `what a mod adds has none`() = assertNull(MonumentProbe.look("Hall of Mirrors"))
}
