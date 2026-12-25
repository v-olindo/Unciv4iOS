package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.utils.JsonReader
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.utils.ScreenOrientation
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BenchmarkTests {
    @Test
    fun `options are read from the text of a launch argument`() {
        val none = BenchmarkOptions.parse("")
        assertTrue(none.qualities.isEmpty() && none.scenes.isEmpty() && none.orientation == null && !none.exits)
        assertEquals(BenchmarkOptions.USUAL_FRAMES, none.frames)
        assertEquals(1, none.rounds)
        assertEquals(Int.MAX_VALUE, none.replayFrames)
        val some = BenchmarkOptions.parse("full,Economy, portrait,scenes=early+late-far,frames=20,step=50,rounds=2,replay=60,exit,nonsense")
        assertEquals(listOf(Map3DQuality.Economy, Map3DQuality.Full), some.qualities)
        assertEquals(setOf("early", "late-far"), some.scenes)
        assertEquals(ScreenOrientation.Portrait, some.orientation)
        assertEquals(20, some.frames)
        assertEquals(50, some.stepMillis)
        assertEquals(2, some.rounds)
        assertEquals(60, some.replayFrames)
        assertTrue(some.exits)
        assertEquals(BenchmarkOptions.ALL, BenchmarkOptions.parse("all").qualities)
    }

    @Test
    fun `percentiles and counts of frames`() {
        val times = FrameTimes()
        assertEquals(0f, times.workAt(0.5f), 0f)
        for (i in 300 downTo 1) times.add(i.toFloat(), i + 1f) // more than there is room for at first
        assertEquals(300, times.count)
        assertEquals(150.5f, times.mean, 0.01f)
        assertEquals(150f, times.workAt(0.5f), 0f)
        assertEquals(285f, times.workAt(0.95f), 0f)
        assertEquals(300f, times.max, 0f)
        assertEquals(250, times.over(50f))
        assertEquals(251, times.intervalsOver(50f))
    }

    private fun scene(value: Double, quality: Map3DQuality = Map3DQuality.Balanced) =
        SceneResult("late-far", "Test", quality).apply { atMost(Metric.DrawCalls, value, "here"); atMost(Metric.DrawCalls, value / 2, "there") }

    @Test
    fun `a scene is judged by its worst value`() {
        val budget = BenchmarkBudgets.of("late-far", Map3DQuality.Balanced, Metric.DrawCalls)!!
        assertEquals(Verdict.PASS, scene(budget.warn).verdict(true))
        assertEquals(Verdict.WARN, scene(budget.warn + 1).verdict(true))
        assertEquals(Verdict.WARN, scene(budget.fail).verdict(true))
        assertEquals(Verdict.FAIL, scene(budget.fail + 1).verdict(true))
        assertEquals("Budgets are for phones", Verdict.PASS, scene(budget.fail + 1).verdict(false))
        assertEquals("here", scene(3.0).worstPlaces[Metric.DrawCalls])
        assertEquals(Verdict.WARN, scene(1.0).apply { warnings.add("hot") }.verdict(true))
        assertEquals(Verdict.FAIL, scene(1.0).apply { error = "broken" }.verdict(true))
        assertEquals(Verdict.FAIL, scene(1.0).apply { atMost(Metric.GlErrors, 1.0, "") }.verdict(true))
    }

    @Test
    fun `every scene has budgets in every quality`() {
        for (scene in BenchmarkBudgets.SCENES) for (quality in Map3DQuality.entries) for (metric in Metric.entries) {
            val budget = BenchmarkBudgets.of(scene, quality, metric)!!
            assertTrue("$scene $quality $metric", budget.warn <= budget.fail)
        }
    }

    @Test
    fun `the file is valid and says what it was at when the game ended`() {
        val report = BenchmarkReport(mapOf("commit" to "abc"), mapOf("model" to "a \"quoted\" phone"), true)
        report.scenes.add(scene(12.5).apply {
            times["load"] = 12.34f
            facts["note"] = "two\nlines"
            frames["pan"] = FrameTimes().apply { add(40f, 60f) }
        })
        report.running = "stress Full"
        var json = JsonReader().parse(report.toJson())
        assertFalse(json.getBoolean("finished"))
        assertEquals("FAIL", json.getString("verdict"))
        assertEquals("stress Full", json.getString("running"))
        assertEquals("a \"quoted\" phone", json.get("device").getString("model"))
        val scene = json.get("scenes").get(0)
        assertEquals(12.5, scene.get("metrics").getDouble("drawCalls"), 0.0)
        assertEquals(12.3, scene.get("millis").getDouble("load"), 0.001)
        assertEquals("two\nlines", scene.get("facts").getString("note"))
        assertEquals(1, scene.get("frames").get("pan").getInt("over33"))
        assertEquals(0, scene.get("frames").get("pan").getInt("over50"))
        report.running = null
        report.isFinished = true
        json = JsonReader().parse(report.toJson())
        assertTrue(json.getBoolean("finished"))
        assertEquals("PASS", json.getString("verdict"))
    }
}
