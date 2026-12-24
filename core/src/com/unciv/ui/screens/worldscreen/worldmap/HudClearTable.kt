package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.ui.screens.worldscreen.WorldScreen

/**
 *  Buttons anchored on the map which must stay tappable: where their tile puts them under the HUD or off
 *  the screen, they are drawn beside it instead. The shift is re-evaluated on each frame, as the map moves.
 */
class HudClearTable(private val worldScreen: WorldScreen) : Table() {
    private val shift = Vector2()
    private val corner = Vector2()
    private val far = Vector2()

    override fun draw(batch: Batch?, parentAlpha: Float) {
        avoidHud()
        super.draw(batch, parentAlpha)
    }

    /** What the buttons cover, in stage coordinates */
    private fun buttonBounds(): Rectangle? {
        var bounds: Rectangle? = null
        for (child in children) {
            child.localToStageCoordinates(corner.set(0f, 0f))
            child.localToStageCoordinates(far.set(child.width, child.height))
            val box = Rectangle(minOf(corner.x, far.x), minOf(corner.y, far.y),
                kotlin.math.abs(far.x - corner.x), kotlin.math.abs(far.y - corner.y))
            bounds = bounds?.merge(box) ?: box
        }
        return bounds
    }

    private fun avoidHud() {
        if (parent == null) return
        moveBy(-shift.x, -shift.y)
        shift.setZero()
        validate()
        val anchored = buttonBounds() ?: return
        // Nor on a city's name, which is as much in the way as a button
        val box = clearSpot(anchored, worldScreen.safeAreaBoundsInWorld(), worldScreen.getHudRects() + worldScreen.getCityBannerRects())
        if (box.x == anchored.x && box.y == anchored.y) return
        parent.stageToLocalCoordinates(corner.set(anchored.x, anchored.y))
        parent.stageToLocalCoordinates(far.set(box.x, box.y))
        shift.set(far.x - corner.x, far.y - corner.y)
        moveBy(shift.x, shift.y)
    }

    companion object {
        /** Gap to a panel, which also absorbs rounding */
        private const val GAP = 1f

        /** The place nearest to [wanted] that lies inside [free] and on none of the [blockers].
         *  All places beside panels are tried: stepping out of one panel at a time can bounce between two. */
        fun clearSpot(wanted: Rectangle, free: Rectangle, blockers: List<Rectangle>): Rectangle {
            val maxX = maxOf(free.x, free.x + free.width - wanted.width)
            val maxY = maxOf(free.y, free.y + free.height - wanted.height)
            val inside = Rectangle(wanted.x.coerceIn(free.x, maxX), wanted.y.coerceIn(free.y, maxY), wanted.width, wanted.height)
            if (blockers.none { it.overlaps(inside) }) return inside
            val xs = blockers.flatMap { listOf(it.x - wanted.width - GAP, it.x + it.width + GAP) } + inside.x
            val ys = blockers.flatMap { listOf(it.y - wanted.height - GAP, it.y + it.height + GAP) } + inside.y
            var best = inside
            var bestDistance = Float.MAX_VALUE
            val candidate = Rectangle(inside)
            for (x in xs) for (y in ys) {
                if (x < free.x || x > maxX || y < free.y || y > maxY) continue
                val distance = Vector2.dst2(x, y, wanted.x, wanted.y)
                if (distance >= bestDistance) continue
                candidate.setPosition(x, y)
                if (blockers.any { it.overlaps(candidate) }) continue
                best = Rectangle(candidate)
                bestDistance = distance
            }
            return best
        }
    }
}
