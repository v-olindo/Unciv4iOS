package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.Building
import com.unciv.ui.components.extensions.darken
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.view.ForeignCityView

/** Which building is which: those of a city that have a model of their own, under a finger or by name */
object BuildingNames {
    /** How far beside a building a touch may be, in view units, if it is on nothing else. About 9 pt on a phone. */
    private const val REACH = 15f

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
     *  @param everything See [CityLife.everything][com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife.everything]
     *  @param unit How long a world unit is in the middle of the view, in view units
     *  @return the names of all that this one building stands for, or nothing
     */
    fun at(viewX: Float, viewY: Float, places: Map<String, BuildingPlace>, everything: BuildingPlace?, unit: Float, projection: Projection): List<String> {
        val first = everything?.touch(viewX, viewY, 0f, projection)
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
        // On something that has no name, in front of it or beside it
        if (first != null && best != null && (best.distance > 0f || best.depth > first.depth + 1e-5f)) return emptyList()
        return if (found == null) emptyList() else places.filterValues { it.isSame(found) }.keys.toList()
    }

    /** See [BuildingTag.Spot], for tests */
    fun spotFor(width: Float, height: Float, gap: Float, building: Rectangle, roofX: Float, roofY: Float, taken: List<Rectangle>, neighbors: List<Rectangle>, within: Rectangle, out: Vector2) =
        BuildingTag.Spot.find(width, height, gap, building, roofX, roofY, taken, neighbors, within, out).name
}

/** A small plate with the name of a building. It stands on its roof, or where it covers nothing else that is to be read. */
internal class BuildingTag(names: List<String>, fontSize: Int) : Table() {
    private val pointer = ImageGetter.getImage("OtherIcons/Triangle").apply {
        color = ThemeStyles.headingColor
        setSize(POINTER * 1.3f, POINTER)
        setOrigin(Align.center)
    }

    private val stem = ImageGetter.getDot(ThemeStyles.headingColor)

    init {
        background = BaseScreen.skinStrings.getUiBackground("General/Panels/Chip", BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, BaseScreen.skinStrings.skinConfig.baseColor.darken(0.6f).apply { a = 0.95f })
        touchable = Touchable.disabled
        pad(5f, 10f, 5f, 12f)
        val shown = names.take(MOST)
        for ((i, name) in shown.withIndex()) {
            add(ImageGetter.getConstructionPortrait(name, fontSize * 1.5f)).size(fontSize * 1.5f).padRight(7f)
            // One model may stand for several of a kind: a library, and the public school that came later. The oldest comes first.
            add(if (i == 0) name.toLabel(ThemeStyles.headingColor, fontSize, hideIcons = true) else "+ ${name.tr(hideIcons = true)}".toLabel(LESSER_COLOR, fontSize * 5 / 6, hideIcons = true)).left()
            if (i < shown.size - 1) row()
        }
        pack()
        addActor(stem)
        addActor(pointer)
    }

    /**
     *  @param building Where the building is seen, in the same coordinates as [taken] and [within]
     *  @param roofX,roofY The top of it
     *  @param taken What may not be covered
     *  @param neighbors Other buildings, better not covered either
     *  @param within Where there is room
     *  @param scale Of this plate in those coordinates
     *  @param out Gets its lower left corner there
     */
    fun findRoom(building: Rectangle, roofX: Float, roofY: Float, taken: List<Rectangle>, neighbors: List<Rectangle>, within: Rectangle, scale: Float, out: Vector2): Spot {
        val spot = Spot.find(width * scale, height * scale, POINTER * scale, building, roofX, roofY, taken, neighbors, within, out)
        // Towards the building, as there are others all around
        pointer.rotation = when (spot) {
            Spot.Above -> 180f
            Spot.Below -> 0f
            Spot.Right -> 90f
            Spot.Left -> -90f
        }
        val alongX = ((roofX - out.x) / scale).coerceIn(POINTER, width - POINTER)
        // Down to the roof, however high the plate had to go
        val stemLength = if (spot == Spot.Above) (out.y - roofY) / scale else 0f
        stem.isVisible = stemLength > POINTER
        stem.setBounds(alongX - STEM / 2, POINTER / 2 - stemLength, STEM, stemLength - POINTER / 2)
        when (spot) {
            Spot.Above -> pointer.setPosition(alongX, POINTER / 2 - stemLength, Align.center)
            Spot.Below -> pointer.setPosition(alongX, height + POINTER / 2, Align.center)
            Spot.Right -> pointer.setPosition(-POINTER / 2, height / 2, Align.center)
            Spot.Left -> pointer.setPosition(width + POINTER / 2, height / 2, Align.center)
        }
        return spot
    }

    /** On which side of a building its name stands. The first that is free, in this order. */
    enum class Spot {
        Above, Below, Right, Left;

        companion object {
            /** How much farther from the roof than usual, in lengths of the pointer */
            private val LIFTS = floatArrayOf(1f, 2f, 3f, 4f, 5f, 6f)

            /** @param gap Length of the pointer */
            fun find(width: Float, height: Float, gap: Float, building: Rectangle, roofX: Float, roofY: Float, taken: List<Rectangle>, neighbors: List<Rectangle>, within: Rectangle, out: Vector2): Spot {
                // Along the building it may be moved
                val alongX = (roofX - width / 2).coerceIn(within.x, maxOf(within.x, within.x + within.width - width))
                fun isFree(room: Rectangle) = taken.none { it.overlaps(room) } &&
                    room.x >= within.x && room.y >= within.y && room.x + width <= within.x + within.width && room.y + height <= within.y + within.height
                fun covered(room: Rectangle) = neighbors.sumOf {
                    val shareX = minOf(it.x + it.width, room.x + width) - maxOf(it.x, room.x)
                    val shareY = minOf(it.y + it.height, room.y + height) - maxOf(it.y, room.y)
                    if (shareX <= 0f || shareY <= 0f) 0.0 else (shareX * shareY).toDouble()
                }
                val above = LIFTS.map { Rectangle(alongX, roofY + gap * (it + 1), width, height) }
                // The stem crosses nothing either
                val best = above.filter { room -> isFree(room) && taken.none { it.overlaps(Rectangle(roofX - 1f, roofY, 2f, room.y - roofY)) } }.minByOrNull(::covered)
                if (best != null) {
                    out.set(best.x, best.y)
                    return Above
                }
                val middleY = building.y + building.height / 2 - height / 2
                val rooms = listOf(
                    // So near only if there is not even room for the shortest stem
                    Above to Rectangle(alongX, roofY + gap, width, height), Below to Rectangle(alongX, building.y - gap - height, width, height),
                    Right to Rectangle(building.x + building.width + gap, middleY, width, height), Left to Rectangle(building.x - gap - width, middleY, width, height)
                )
                val (spot, room) = rooms.firstOrNull { isFree(it.second) } ?: rooms.first()
                out.set(room.x, room.y)
                return spot
            }
        }
    }

    companion object {
        /** Height of what points from it to the building, beyond its own edge */
        private const val POINTER = 11f
        /** Width of the line from a plate that stands higher */
        private const val STEM = 3f
        /** A library, a public school */
        private const val MOST = 3
        private val LESSER_COLOR = ThemeStyles.headingColor.cpy().lerp(Color.GRAY, 0.35f)
    }
}
