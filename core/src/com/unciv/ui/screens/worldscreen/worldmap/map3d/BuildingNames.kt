package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.Building
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.view.ForeignCityView

/** Which building is which: those of a city that have a model of their own, under a finger or by name */
object BuildingNames {
    /** How far beside a building a touch may be, in view units. About 13 pt on a phone. */
    private const val REACH = 22f

    /**
     *  What may be told of a city that others own: its wonders and its palace, which everybody knows of.
     *  @param places See [CityLife.places][com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife.places]
     */
    fun known(city: ForeignCityView, places: Map<String, BuildingPlace>): Map<String, BuildingPlace> {
        val constructions = city.getCity().cityConstructions
        val isOpen = city.tryGetCityView() != null
        return places.filterKeys { name ->
            constructions.isBuilt(name) && (isOpen || constructions.getBuiltBuildings().any { it.name == name && (it.isWonder || it.isPalace()) })
        }
    }

    private fun Building.isPalace() = name == PALACE || replaces == PALACE
    const val PALACE = "Palace"

    /**
     *  The building seen at a point: of those whose picture is there the nearest to the viewer, as it hides the others. Only if there is none, the one beside it.
     *  @param unit How long a world unit is in the middle of the view, in view units
     *  @return the names of all that this one building stands for, or nothing
     */
    fun at(viewX: Float, viewY: Float, places: Map<String, BuildingPlace>, unit: Float, projection: Projection): List<String> {
        val reach = minOf(REACH, 0.12f * unit)
        var found: BuildingPlace? = null
        var best: BuildingPlace.Touch? = null
        for (place in places.values) {
            val touch = place.touch(viewX, viewY, reach, projection) ?: continue
            val before = best
            if (before != null && (touch.distance > before.distance || touch.distance == before.distance && touch.depth >= before.depth)) continue
            found = place
            best = touch
        }
        return if (found == null) emptyList() else places.filterValues { it.isSame(found) }.keys.toList()
    }

    /** See [BuildingTag.Spot], for tests */
    fun spotFor(width: Float, height: Float, gap: Float, building: Rectangle, roofX: Float, roofY: Float, taken: List<Rectangle>, within: Rectangle?, out: Vector2) =
        BuildingTag.Spot.find(width, height, gap, building, roofX, roofY, taken, within, out).name
}

/** A small plate with the name of a building. It stands on its roof, or where it covers nothing else that is to be read. */
internal class BuildingTag(names: List<String>, fontSize: Int) : Table() {
    private val pointer = ImageGetter.getImage("OtherIcons/Triangle").apply {
        color = ThemeStyles.headingColor
        setSize(POINTER * 1.3f, POINTER)
        setOrigin(Align.center)
    }

    init {
        background = BaseScreen.skinStrings.getUiBackground("General/Panels/Chip", BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, BaseScreen.skinStrings.skinConfig.baseColor.darken(0.6f).apply { a = 0.95f })
        touchable = Touchable.disabled
        pad(5f, 10f, 5f, 12f)
        val shown = names.take(MOST)
        for ((i, name) in shown.withIndex()) {
            add(ImageGetter.getConstructionPortrait(name, fontSize * 1.5f)).size(fontSize * 1.5f).padRight(7f)
            add(name.toLabel(ThemeStyles.headingColor, fontSize, hideIcons = true)).left()
            if (i < shown.size - 1) row()
        }
        pack()
        addActor(pointer)
    }

    /**
     *  @param building Where the building is seen, in the same coordinates as [taken] and [within]
     *  @param roofX,roofY The top of it
     *  @param taken What may not be covered
     *  @param within Where there is room, null for anywhere
     *  @param scale Of this plate in those coordinates
     *  @return its lower left corner there
     */
    fun findRoom(building: Rectangle, roofX: Float, roofY: Float, taken: List<Rectangle>, within: Rectangle?, scale: Float, out: Vector2): Vector2 {
        val spot = Spot.find(width * scale, height * scale, POINTER * scale, building, roofX, roofY, taken, within, out)
        // Towards the building, as there are others all around
        pointer.rotation = when (spot) {
            Spot.Above -> 180f
            Spot.Below -> 0f
            Spot.Right -> 90f
            Spot.Left -> -90f
        }
        val alongX = ((roofX - out.x) / scale).coerceIn(POINTER, width - POINTER)
        when (spot) {
            Spot.Above -> pointer.setPosition(alongX, -POINTER / 2, Align.center)
            Spot.Below -> pointer.setPosition(alongX, height + POINTER / 2, Align.center)
            Spot.Right -> pointer.setPosition(-POINTER / 2, height / 2, Align.center)
            Spot.Left -> pointer.setPosition(width + POINTER / 2, height / 2, Align.center)
        }
        return out
    }

    /** On which side of a building its name stands. The first that is free, in this order. */
    enum class Spot {
        Above, Below, Right, Left;

        companion object {
            fun find(width: Float, height: Float, gap: Float, building: Rectangle, roofX: Float, roofY: Float, taken: List<Rectangle>, within: Rectangle?, out: Vector2): Spot {
                fun place(spot: Spot): Rectangle {
                    val x = when (spot) {
                        Above, Below -> roofX - width / 2
                        Right -> building.x + building.width + gap
                        Left -> building.x - gap - width
                    }
                    val y = when (spot) {
                        Above -> roofY + gap
                        Below -> building.y - gap - height
                        Right, Left -> building.y + building.height / 2 - height / 2
                    }
                    // Along the building it may be moved
                    val isAlong = within != null && (spot == Above || spot == Below)
                    return Rectangle(if (isAlong) x.coerceIn(within!!.x, maxOf(within.x, within.x + within.width - width)) else x, y, width, height)
                }
                val free = values().firstOrNull { spot -> place(spot).let { room -> taken.none { it.overlaps(room) } && (within == null || room.x >= within.x && room.y >= within.y && room.x + width <= within.x + within.width && room.y + height <= within.y + within.height) } } ?: Above
                place(free).let { out.set(it.x, it.y) }
                return free
            }
        }
    }

    companion object {
        /** Height of what points from it to the building, beyond its own edge */
        private const val POINTER = 11f
        /** A library, a public school */
        private const val MOST = 3
    }
}
