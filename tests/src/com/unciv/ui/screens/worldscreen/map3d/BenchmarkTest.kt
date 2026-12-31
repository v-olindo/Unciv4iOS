package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.graphics.GL20
import com.unciv.UncivGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.DeviceNeeds
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark.BenchmarkMeasurement
import com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark.BenchmarkResults
import com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark.BenchmarkView
import com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark.BenchmarkWorld
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class BenchmarkTest {
    private fun measured(quality: Map3DQuality, work: Float, slowWork: Float = work) = BenchmarkView.entries.map { view ->
        BenchmarkMeasurement(quality, view).apply {
            for (i in 0 until 100) add(if (i < 10) slowWork else work, 33.3f, 50 + i, 1000)
        }
    }

    @Test
    fun `summary tells the usual and the slow frames`() {
        val measurement = BenchmarkMeasurement(Map3DQuality.Full, BenchmarkView.Pan)
        for (i in 100 downTo 0) measurement.add(i.toFloat(), 40f, i, 2 * i)
        assertEquals(50f, measurement.median, 0f)
        assertEquals(95f, measurement.slow, 0f)
        assertEquals(25f, measurement.framesPerSecond, 0.01f)
        assertEquals(100, measurement.drawCalls)
        assertEquals(200, measurement.triangles)
    }

    @Test
    fun `best looking quality that keeps up is recommended`() {
        val results = BenchmarkResults(
            measured(Map3DQuality.Economy, 8f) + measured(Map3DQuality.Balanced, 18f) + measured(Map3DQuality.Full, 24f, 40f), emptyMap(), listOf("a phone")
        )
        assertEquals(Map3DQuality.Balanced, results.recommended)
        assertTrue(results.report().contains("Recommended: Balanced"))
        assertTrue(results.report().contains("a phone"))
    }

    @Test
    fun `how fast it is as in a game decides, not what processor and GPU take together`() {
        val measurements = measured(Map3DQuality.Economy, 20f) + measured(Map3DQuality.Balanced, 30f) + measured(Map3DQuality.Full, 40f)
        for (it in measurements) repeat(50) { _ -> it.free.intervals.add(if (it.quality == Map3DQuality.Full) 25f else 8.4f) }
        val results = BenchmarkResults(measurements, emptyMap(), emptyList())
        assertEquals(Map3DQuality.Balanced, results.recommended)
        assertTrue(results.report(), "as in a game: 119 fps" in results.report())
    }

    @Test
    fun `economy is recommended when nothing keeps up`() {
        val results = BenchmarkResults(BenchmarkResults.ORDER.flatMap { measured(it, 50f) }, emptyMap(), emptyList())
        assertNull(results.fastEnough)
        assertEquals(Map3DQuality.Economy, results.recommended)
    }

    @Test
    fun `world is always the same`() {
        TestGame() // loads the rulesets
        UncivGame.Current.settings.tutorialTasksCompleted.add("Meet another civilization") // or it would save the settings
        fun describe(world: BenchmarkWorld) = world.game.tileMap.values.sortedBy { it.position.x * 1000 + it.position.y }.map { tile ->
            listOf(tile.position, tile.baseTerrain, tile.terrainFeatures, tile.improvement, tile.roadStatus, tile.naturalWonder, tile.tileResource?.name, tile.owningCity?.name,
                tile.getUnits().map { it.name }.toList())
        }
        val world = BenchmarkWorld()
        assertEquals(describe(world), describe(BenchmarkWorld()))
        assertEquals(5, world.game.getCities().count())
        assertTrue(world.capital.getCity()!!.cityConstructions.isBuilt(BenchmarkWorld.WONDER))
        assertTrue(world.attacker.getTile().neighbors.contains(world.defender.getTile()))
    }

    @Test
    fun `device that lacks something is told what`() {
        fun needs(vertexTextures: Int, bits: Int?) = DeviceNeeds({ if (it == GL20.GL_MAX_VERTEX_TEXTURE_IMAGE_UNITS) vertexTextures else 4096 }, bits)
        needs(16, 23).check()
        needs(16, null).check()
        val exception = assertThrows(UnsupportedOperationException::class.java) { needs(0, 10).check() }
        assertTrue(exception.message!!.contains("vertex textures: needs 2, has 0"))
        assertTrue(exception.message!!.contains("exact fragments"))
        assertFalse(exception.message!!.contains("texture size"))
    }
}
