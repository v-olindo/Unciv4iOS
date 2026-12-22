package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.ui.images.ImageGetter

/** Outline of the ground seen by the 3D map on the minimap: a trapezoid rather than a rectangle */
class MinimapViewFrame : Group() {
    private val edges = List(10) { ImageGetter.getWhiteDot() }

    init {
        touchable = Touchable.disabled
        for (edge in edges) {
            edge.setOrigin(0f, lineWidth / 2)
            addActor(edge)
        }
    }

    /** @param corners in minimap coordinates, going around the shape, which must be convex. What reaches past the minimap is cut off along its edge. */
    fun setCorners(corners: List<Vector2>, maxX: Float, maxY: Float) {
        val points = clip(corners, 0f, maxX, 0f, maxY)
        isVisible = points.size > 2 && points.maxOf { it.x } - points.minOf { it.x } > minSize && points.maxOf { it.y } - points.minOf { it.y } > minSize
        if (!isVisible) return
        for ((index, edge) in edges.withIndex()) {
            edge.isVisible = index < points.size
            if (!edge.isVisible) continue
            val from = points[index]
            val to = points[(index + 1) % points.size]
            edge.setBounds(from.x, from.y - lineWidth / 2, from.dst(to), lineWidth)
            edge.rotation = MathUtils.atan2(to.y - from.y, to.x - from.x) * MathUtils.radiansToDegrees
        }
    }

    companion object {
        private const val lineWidth = 2f
        /** A frame smaller than this is only a sliver of a wrapped copy */
        private const val minSize = 8f

        /** The part of a convex shape inside a rectangle, which is again convex and closed. Each side of the rectangle adds at most one corner. */
        fun clip(shape: List<Vector2>, minX: Float, maxX: Float, minY: Float, maxY: Float): List<Vector2> {
            /** @param inside How far within this side of the rectangle a point is, negative beyond it */
            fun cut(points: List<Vector2>, inside: (Vector2) -> Float): List<Vector2> {
                val kept = ArrayList<Vector2>()
                for ((index, from) in points.withIndex()) {
                    val to = points[(index + 1) % points.size]
                    val a = inside(from)
                    val b = inside(to)
                    if (a >= 0f) kept.add(from)
                    if (a < 0f != b < 0f) kept.add(from.cpy().lerp(to, a / (a - b)))
                }
                return kept
            }
            return cut(cut(cut(cut(shape) { it.x - minX }) { maxX - it.x }) { it.y - minY }) { maxY - it.y }
        }
    }
}
