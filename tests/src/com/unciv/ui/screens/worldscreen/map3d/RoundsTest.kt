package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Rounds
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class RoundsTest {
    /** @return how many were up in each frame, and how often each was */
    private fun run(framesPerSecond: Int, size: Int, frames: Int): Pair<List<Int>, IntArray> {
        val rounds = Rounds(0.03f)
        val turns = IntArray(size)
        val each = List(frames) {
            rounds.advance(1f / framesPerSecond)
            (0 until size).count { index -> rounds.isTurnOf(index, size).also { if (it) turns[index]++ } }
        }
        return each to turns
    }

    @Test
    fun everybodyComesUpOnceInARound() {
        val (_, turns) = run(120, 97, 360) // 3 seconds
        assertTrue(turns.joinToString(), turns.all { it in 99..101 })
    }

    @Test
    fun noFrameHasMuchMoreToDoThanAnother() {
        val (each, _) = run(120, 100, 500)
        // 8.3 of 30 milliseconds
        assertTrue(each.joinToString(), each.all { it in 27..29 })
    }

    @Test
    fun allAreUpInLongFrames() {
        val (each, _) = run(10, 40, 20)
        assertTrue(each.all { it == 40 })
    }

    @Test
    fun nobodyIsLeftOutAfterALongTime() {
        val rounds = Rounds(0.03f)
        repeat(1_000_000) { rounds.advance(0.0083f) }
        val turns = IntArray(50)
        repeat(361) { rounds.advance(0.0083f); for (i in turns.indices) if (rounds.isTurnOf(i, 50)) turns[i]++ }
        assertTrue(turns.joinToString(), turns.all { it in 99..101 })
    }

    @Test
    fun aSmallerShareAddsUp() {
        val rounds = Rounds(0.03f)
        val shares = List(360) { rounds.advance(1f / 120); rounds.share(24) }
        assertEquals(2400f, shares.sum().toFloat(), 3f)
        assertTrue(shares.all { it in 6..7 })
    }
}
