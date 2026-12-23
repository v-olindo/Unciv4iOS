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

/** Kept free around a plate: its badges and bars stick out of it, and touching a button already looks wrong */
private const val sideMargin = 6f
private const val badgeMargin = 14f

/**
 *  How far a city's name plate has to slide to be clear of the [buttons] that stay where they are.
 *  @param notInto What a plate must not slide under, but what does not move one that lies there anyway
 *  @return Nothing to move as a zero vector, `null` if there is no free place within [reach]
 */
fun plateShift(plate: Rectangle, buttons: List<Rectangle>, reach: Float, notInto: List<Rectangle> = emptyList()): Vector2? {
    val padded = Rectangle(plate.x - sideMargin, plate.y - badgeMargin, plate.width + 2 * sideMargin, plate.height + 2 * badgeMargin)
    if (buttons.none { it.overlaps(padded) }) return Vector2()
    val around = Rectangle(padded.x - reach, padded.y - reach, padded.width + 2 * reach, padded.height + 2 * reach)
    val blockers = buttons + notInto
    val spot = HudClearTable.clearSpot(padded, around, blockers)
    if (blockers.any { it.overlaps(spot) }) return null
    return Vector2(spot.x - padded.x, spot.y - padded.y)
}
