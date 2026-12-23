package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Intersector
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.unciv.ui.screens.worldscreen.worldmap.HudClearTable

/** Whether a fair part of the name plate is under one of the [buttons]. A sliver of overlap does not count. */
fun isPlateHidden(plate: Rectangle, buttons: List<Rectangle>): Boolean {
    val common = Rectangle()
    return buttons.any {
        Intersector.intersectRectangles(plate, it, common) && common.width * common.height > 0.15f * plate.width * plate.height
    }
}

/**
 *  How far a city's name plate has to slide to be clear of the [buttons] that stay where they are.
 *  @return Nothing to move as a zero vector, `null` if there is no free place within [reach]
 */
fun plateShift(plate: Rectangle, buttons: List<Rectangle>, reach: Float): Vector2? {
    if (!isPlateHidden(plate, buttons)) return Vector2()
    val around = Rectangle(plate.x - reach, plate.y - reach, plate.width + 2 * reach, plate.height + 2 * reach)
    val spot = HudClearTable.clearSpot(plate, around, buttons)
    if (buttons.any { it.overlaps(spot) }) return null
    return Vector2(spot.x - plate.x, spot.y - plate.y)
}
