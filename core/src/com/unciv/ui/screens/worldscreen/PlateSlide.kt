package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Intersector
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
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

/** As `contains`, but flush with an edge is inside too, which is where a plate moved back in ends up */
private fun Rectangle.holds(other: Rectangle) =
    other.x >= x - 0.5f && other.y >= y - 0.5f && other.x + other.width <= x + width + 0.5f && other.y + other.height <= y + height + 0.5f

/**
 *  How far a city's name plate has to slide to be clear of the [buttons] that stay where they are.
 *  @param notInto What a plate must not slide under, but what does not move one that lies there anyway
 *  @param screen Where a plate can be seen whole; one reaching past it moves back in
 *  @return Nothing to move as a zero vector, `null` if there is no free place within [reach]
 */
fun plateShift(
    plate: Rectangle, buttons: List<Rectangle>, reach: Float,
    notInto: List<Rectangle> = emptyList(), screen: Rectangle? = null
): Vector2? {
    val padded = Rectangle(plate.x - sideMargin, plate.y - badgeMargin, plate.width + 2 * sideMargin, plate.height + 2 * badgeMargin)
    // The plate itself has to be on the screen, the room kept around it does not
    val isCut = screen != null && !screen.holds(plate)
    if (!isCut && buttons.none { it.overlaps(padded) }) return Vector2()
    val around = Rectangle(padded.x - reach, padded.y - reach, padded.width + 2 * reach, padded.height + 2 * reach)
    if (screen != null) {
        val left = maxOf(around.x, screen.x - sideMargin)
        val bottom = maxOf(around.y, screen.y - badgeMargin)
        val right = minOf(around.x + around.width, screen.x + screen.width + sideMargin)
        val top = minOf(around.y + around.height, screen.y + screen.height + badgeMargin)
        if (right - left < padded.width || top - bottom < padded.height) return null
        around.set(left, bottom, right - left, top - bottom)
    }
    val blockers = buttons + notInto
    val spot = HudClearTable.clearSpot(padded, around, blockers)
    if (blockers.any { it.overlaps(spot) }) return null
    if (screen != null && !screen.holds(Rectangle(plate.x + spot.x - padded.x, plate.y + spot.y - padded.y, plate.width, plate.height))) return null
    return Vector2(spot.x - padded.x, spot.y - padded.y)
}

/** Puts a refreshed plate, which may have another width now, back over the middle of its tile, or as far aside as it has [slid]: whoever moves it next counts on that */
fun centerAside(plate: Actor, tileWidth: Float, slid: Vector2) {
    plate.x = (tileWidth - plate.width) / 2 + slid.x
}
