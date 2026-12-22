package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.ui.images.ImageGetter

/** Outline of the ground seen by the 3D map on the minimap: a trapezoid rather than a rectangle */
internal class MinimapViewFrame : Group() {
    private val edges = List(4) { ImageGetter.getWhiteDot() }

    init {
        touchable = Touchable.disabled
        for (edge in edges) {
            edge.setOrigin(0f, lineWidth / 2)
            addActor(edge)
        }
    }

    /**
     *  Corners are moved onto the minimap rather than clipped, so the outline always stays closed.
     *  @param corners in minimap coordinates, going around the shape
     */
    fun setCorners(corners: List<Vector2>, maxX: Float, maxY: Float) {
        val points = corners.map { Vector2(it.x.coerceIn(0f, maxX), it.y.coerceIn(0f, maxY)) }
        val width = points.maxOf { it.x } - points.minOf { it.x }
        val height = points.maxOf { it.y } - points.minOf { it.y }
        isVisible = width > minSize && height > minSize
        for ((index, edge) in edges.withIndex()) {
            val from = points[index]
            val to = points[(index + 1) % points.size]
            edge.setBounds(from.x, from.y - lineWidth / 2, from.dst(to), lineWidth)
            edge.rotation = MathUtils.atan2(to.y - from.y, to.x - from.x) * MathUtils.radiansToDegrees
        }
    }

    private companion object {
        const val lineWidth = 2f
        /** A frame smaller than this is only a sliver of a wrapped copy */
        const val minSize = 8f
    }
}
