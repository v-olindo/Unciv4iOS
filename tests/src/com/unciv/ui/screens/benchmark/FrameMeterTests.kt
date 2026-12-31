package com.unciv.ui.screens.benchmark

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class FrameMeterTests {
    private val meter = FrameMeter()
    private var now = 1_000_000_000L

    private fun frame(work: Float, rest: Float, doing: String = "", collections: Int = 0): Float {
        val interval = meter.begin(now, collections)
        meter.doing = doing
        now += (work * 1e6).toLong()
        meter.end(now)
        now += (rest * 1e6).toLong()
        return interval
    }

    @Test
    fun `a pause in which nothing moved is no slow frame`() {
        frame(4f, 4f)
        assertEquals(8f, frame(4f, 5000f), 0.01f)
        assertEquals("nobody wanted a frame", 0f, frame(4f, 4f), 0f)
        assertEquals(1, meter.count)
    }

    @Test
    fun `a frame that takes long itself is one, and what it did is told`() {
        frame(4f, 4f)
        frame(400f, 4f, "world updated", collections = 0)
        frame(4f, 4f, collections = 1)
        val report = meter.report(mapOf("model" to "test"))
        assertEquals(2, meter.count)
        assertTrue(report, "longer than 34.0: 1" in report)
        assertTrue(report, "404.0, processor 400.0, collected garbage, world updated" in report)
        assertTrue(report, "worst: 404.0" in report && "model: test" in report)
    }

    @Test
    fun `frames per second and the slowest hundredth`() {
        repeat(200) { frame(3f, 5f) }
        repeat(4) { frame(17f, 3f) }
        frame(3f, 5f)
        val text = meter.describeRecent()
        assertTrue(text, text.startsWith("121 fps  1% low 50  worst 20.0 ms"))
        assertTrue(meter.report(emptyMap()), "from frame to frame: p50.0 8.5, p90.0 8.5" in meter.report(emptyMap()))
    }
}
