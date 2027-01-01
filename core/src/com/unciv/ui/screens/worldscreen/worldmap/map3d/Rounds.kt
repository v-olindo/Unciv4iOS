package com.unciv.ui.screens.worldscreen.worldmap.map3d

import kotlin.math.floor
import kotlin.math.min

/**
 *  Whose turn it is, where each of many needs something a few times a second but not in every frame.
 *
 *  Doing all of them in the same frame makes that one late, however few there are of these frames. So they take turns: each comes up once in [seconds],
 *  in every frame about as many as in any other. Those of a frame are neighbours, so that what they have changed is in one piece.
 */
class Rounds(private val seconds: Float) {
    /** In rounds. Starts again at each whole one, or it would lose its finer steps. */
    private var before = 0f
    private var now = 0f
    private var owed = 0f
    private var isAll = false

    fun advance(delta: Float) {
        val step = min(1f, delta / seconds)
        isAll = step >= 1f
        before = now - floor(now)
        now = before + step
        owed = step
    }

    /** @param index of [size], from 0. Everybody's in frames longer than a round. */
    fun isTurnOf(index: Int, size: Int): Boolean {
        if (isAll) return true
        val place = index.toFloat() / size
        return place >= before && place < now || place + 1f < now
    }

    private var part = 0f

    /** For when there is no time for all of them: how many of [count] in a round are up in this frame */
    fun share(count: Int): Int {
        part += owed * count
        val whole = floor(part)
        part -= whole
        return whole.toInt()
    }

    fun reset() {
        before = 0f
        now = 0f
        owed = 0f
        part = 0f
        isAll = false
    }
}
