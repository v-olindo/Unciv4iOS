package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.MathUtils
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
    /** How far a touch may be from the middle of a building, in view units. About 22 pt on a phone. */
    private const val REACH = 38f
    /** Of the size of the models themselves */
    private const val HALF_WIDTH = 0.17f

    private val foot = Vector2()
    private val top = Vector2()

    /**
     *  What may be told of a city that others own: its wonders and its palace, which everybody knows of.
     *  @param places See [CityLife.places][com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife.places]
     */
    fun known(city: ForeignCityView, places: Map<String, FloatArray>): Map<String, FloatArray> {
        val constructions = city.getCity().cityConstructions
        val isOpen = city.tryGetCityView() != null
        return places.filterKeys { name ->
            constructions.isBuilt(name) && (isOpen || constructions.getBuiltBuildings().any { it.name == name && (it.isWonder || it.isPalace()) })
        }
    }

    private fun Building.isPalace() = name == PALACE || replaces == PALACE
    const val PALACE = "Palace"

    /**
     *  @param unit How long a world unit is in the middle of the view, in view units
     *  @param project From world coordinates to those of the view
     *  @return the names of all that this one building stands for, or nothing
     */
    fun at(viewX: Float, viewY: Float, places: Map<String, FloatArray>, unit: Float, project: (x: Float, y: Float, z: Float, out: Vector2) -> Unit): List<String> {
        var best: FloatArray? = null
        var bestDistance = Float.MAX_VALUE
        val reach = maxOf(HALF_WIDTH * unit, minOf(REACH, 0.30f * unit))
        for (place in places.values) {
            project(place[0], place[3], place[2], foot)
            project(place[0], place[1], place[2], top)
            // From the line up its middle
            val share = if (top.y - foot.y < 1f) 0f else ((viewY - foot.y) / (top.y - foot.y)).coerceIn(0f, 1f)
            val distance = Vector2.len(viewX - MathUtils.lerp(foot.x, top.x, share), viewY - MathUtils.lerp(foot.y, top.y, share))
            if (distance > reach || distance >= bestDistance) continue
            best = place
            bestDistance = distance
        }
        val found = best ?: return emptyList()
        return places.filterValues { it[0] == found[0] && it[2] == found[2] }.keys.toList()
    }
}

/** A small plate with the name of a building, standing on its roof */
internal class BuildingTag(names: List<String>, fontSize: Int) : Table() {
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
        setOrigin(Align.bottom)
        // Down to the roof, as there are others all around
        addActor(ImageGetter.getImage("OtherIcons/Triangle").apply {
            color = ThemeStyles.headingColor
            setSize(POINTER * 1.3f, POINTER)
            setOrigin(Align.center)
            rotation = 180f
            setPosition((this@BuildingTag.width - width) / 2, -POINTER)
        })
    }

    companion object {
        /** Height of what points down from it, below its own edge */
        const val POINTER = 11f
        /** A library, a public school */
        private const val MOST = 3
    }
}
