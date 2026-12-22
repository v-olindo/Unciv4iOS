package com.unciv.ui.theme

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.MathUtils
import com.unciv.ui.images.ImageGetter
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

/**
 *  An orthogonal line with rounded corners, for trees. Not an actor: draw many from one actor, they share one texture.
 *
 *  @param points corners as x, y pairs. Each piece must be horizontal or vertical.
 */
class RoutedLine(points: FloatArray, cornerRadius: Float = 10f) {
    /** Straight pieces as x1, y1, x2, y2 */
    private val pieces = roundCorners(points, cornerRadius)
    private val dot = ImageGetter.getWhiteDotDrawable().region

    fun draw(batch: Batch, color: Color, thickness: Float, alpha: Float, offsetX: Float = 0f, offsetY: Float = 0f) {
        batch.setColor(color.r, color.g, color.b, color.a * alpha)
        for (i in pieces.indices step 4) {
            val x1 = pieces[i] + offsetX
            val y1 = pieces[i + 1] + offsetY
            val dx = pieces[i + 2] - pieces[i]
            val dy = pieces[i + 3] - pieces[i + 1]
            when {
                dy == 0f -> batch.draw(dot, min(x1, x1 + dx), y1 - thickness / 2, abs(dx), thickness)
                dx == 0f -> batch.draw(dot, x1 - thickness / 2, min(y1, y1 + dy), thickness, abs(dy))
                else -> {
                    // A little longer, to close the wedge between two directions
                    val length = sqrt(dx * dx + dy * dy)
                    val extra = thickness * 0.2f
                    batch.draw(dot, x1 - extra, y1 - thickness / 2, extra, thickness / 2, length + 2 * extra, thickness,
                        1f, 1f, MathUtils.atan2(dy, dx) * MathUtils.radiansToDegrees)
                }
            }
        }
    }

    private companion object {
        const val stepsPerCorner = 4

        fun roundCorners(p: FloatArray, cornerRadius: Float): FloatArray {
            val result = ArrayList<Float>()
            var x = p[0]
            var y = p[1]
            fun lineTo(toX: Float, toY: Float) {
                result += listOf(x, y, toX, toY)
                x = toX
                y = toY
            }
            for (i in 2 until p.size - 2 step 2) {
                val cornerX = p[i]
                val cornerY = p[i + 1]
                val before = max(abs(cornerX - p[i - 2]), abs(cornerY - p[i - 1]))
                val after = max(abs(cornerX - p[i + 2]), abs(cornerY - p[i + 3]))
                val radius = min(cornerRadius, min(before, after) / 2)
                val inX = MathUtils.clamp(cornerX - p[i - 2], -1f, 1f) * radius
                val inY = MathUtils.clamp(cornerY - p[i - 1], -1f, 1f) * radius
                val outX = MathUtils.clamp(p[i + 2] - cornerX, -1f, 1f) * radius
                val outY = MathUtils.clamp(p[i + 3] - cornerY, -1f, 1f) * radius
                lineTo(cornerX - inX, cornerY - inY)
                for (step in 1..stepsPerCorner) {
                    // Quadratic curve with the corner as its control point
                    val t = step.toFloat() / stepsPerCorner
                    val a = (1 - t) * (1 - t)
                    val b = t * t
                    lineTo(cornerX - inX * a + outX * b, cornerY - inY * a + outY * b)
                }
            }
            lineTo(p[p.size - 2], p[p.size - 1])
            return result.toFloatArray()
        }
    }
}
