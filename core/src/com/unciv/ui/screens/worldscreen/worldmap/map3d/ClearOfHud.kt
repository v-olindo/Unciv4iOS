package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2

/** Finds room beside buttons and panels for something small that belongs to a place behind them */
object ClearOfHud {
    /**
     *  @param box Where it would like to be
     *  @param taken What it must not touch
     *  @param area What it has to stay in
     *  @return how far to move it: as little as possible. (0, 0) if it is fine where it is, or if there is no room anywhere.
     */
    fun nudge(box: Rectangle, taken: List<Rectangle>, area: Rectangle, out: Vector2 = Vector2()): Vector2 {
        out.set(0f, 0f)
        val near = taken.filter { it.overlaps(area) }
        if (near.none { it.overlaps(box) }) return out
        // The nearest free place touches something on each axis it is moved along
        val xs = near.flatMapTo(arrayListOf(box.x, area.x, area.x + area.width - box.width)) { listOf(it.x - box.width - GAP, it.x + it.width + GAP) }
        val ys = near.flatMapTo(arrayListOf(box.y, area.y, area.y + area.height - box.height)) { listOf(it.y - box.height - GAP, it.y + it.height + GAP) }
        val spot = Rectangle(box)
        var least = Float.MAX_VALUE
        for (x in xs) for (y in ys) {
            val way = Vector2.len2(x - box.x, y - box.y)
            if (way >= least || x < area.x || y < area.y || x + box.width > area.x + area.width || y + box.height > area.y + area.height) continue
            spot.setPosition(x, y)
            if (near.any { it.overlaps(spot) }) continue
            least = way
            out.set(x - box.x, y - box.y)
        }
        return out
    }

    private const val GAP = 3f
}
