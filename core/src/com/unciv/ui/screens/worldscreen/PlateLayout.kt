package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.math.Intersector
import com.badlogic.gdx.math.Rectangle

/** How a city's name plate is drawn. It is never drawn anywhere but directly above its city. */
enum class PlateState {
    Full,
    /** Emblem and name, nothing else */
    Chip,
    Hidden
}

/**
 *  One city's plate in stage coordinates.
 *  @param full Where the whole plate is, above the city
 *  @param chip Where the compact one would be, above the same spot
 *  @param anchorX, anchorY The point over the city that the plate rests on
 *  @param rank Higher ones are served first, see [plateRank]
 */
class PlateRequest(val full: Rectangle, val chip: Rectangle, val anchorX: Float, val anchorY: Float, val rank: Long)

/** Where the selected aircraft could go first, then the capital before the viewer's own cities, those before
 *  others, then the larger city */
fun plateRank(isCapital: Boolean, isOwn: Boolean, population: Int, isTarget: Boolean = false): Long =
    (if (isTarget) 4_000_000L else 0L) + (if (isCapital) 2_000_000L else 0L) + (if (isOwn) 1_000_000L else 0L) + population

/**
 *  The whole rule about which names are shown, and how (docs/ios-port/3D-architecture.md, "City name plates"):
 *  a city whose spot is off [screen] has no plate. Others are served by rank: the full plate if it is
 *  wholly on the screen, clear of the [hud] and of every plate already placed, else the chip on the same
 *  terms, else nothing. Nothing is ever moved.
 */
fun arrangePlates(plates: List<PlateRequest>, hud: List<Rectangle>, screen: Rectangle): List<PlateState> {
    val states = MutableList(plates.size) { PlateState.Hidden }
    val taken = ArrayList<Rectangle>()
    fun fits(area: Rectangle) = area.x >= screen.x && area.y >= screen.y
        && area.x + area.width <= screen.x + screen.width && area.y + area.height <= screen.y + screen.height
        && hud.none { it.overlaps(area) } && taken.none { it.overlaps(area) }
    for (index in plates.indices.sortedByDescending { plates[it].rank }) {
        val plate = plates[index]
        if (!screen.contains(plate.anchorX, plate.anchorY)) continue
        if (fits(plate.full)) {
            states[index] = PlateState.Full
            taken.add(plate.full)
        } else if (fits(plate.chip)) {
            states[index] = PlateState.Chip
            taken.add(plate.chip)
        }
    }
    return states
}

/** Whether a fair part of the name plate is under one of the [buttons]: the 2D map dims it then. */
fun isPlateHidden(plate: Rectangle, buttons: List<Rectangle>): Boolean {
    val common = Rectangle()
    return buttons.any {
        Intersector.intersectRectangles(plate, it, common) && common.width * common.height > 0.15f * plate.width * plate.height
    }
}
