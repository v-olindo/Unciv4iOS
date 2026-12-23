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
        val free = worldScreen.safeAreaBoundsInWorld()
        val blockers = worldScreen.getHudRects()
        val box = Rectangle(anchored)
        fun keepInside() {
            box.x = box.x.coerceIn(free.x, maxOf(free.x, free.x + free.width - box.width))
            box.y = box.y.coerceIn(free.y, maxOf(free.y, free.y + free.height - box.height))
        }
        keepInside()
        // Out of each panel by the shortest way that stays on the screen. A few rounds, as one way may lead into another
        repeat(4) {
            val blocker = blockers.firstOrNull { it.overlaps(box) } ?: return@repeat
            val ways = listOf(
                Vector2(blocker.x - box.width - box.x, 0f), Vector2(blocker.x + blocker.width - box.x, 0f),
                Vector2(0f, blocker.y - box.height - box.y), Vector2(0f, blocker.y + blocker.height - box.y))
            val way = ways.filter { free.contains(Rectangle(box.x + it.x, box.y + it.y, box.width, box.height)) }
                .minByOrNull { it.len2() } ?: return@repeat
            box.x += way.x
            box.y += way.y
        }
        if (box.x == anchored.x && box.y == anchored.y) return
        parent.stageToLocalCoordinates(corner.set(anchored.x, anchored.y))
        parent.stageToLocalCoordinates(far.set(box.x, box.y))
        shift.set(far.x - corner.x, far.y - corner.y)
        moveBy(shift.x, shift.y)
    }
}
