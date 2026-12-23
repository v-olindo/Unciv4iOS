package com.unciv.ui.components.widgets

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Widget
import com.badlogic.gdx.scenes.scene2d.ui.WidgetGroup
import com.badlogic.gdx.scenes.scene2d.utils.ActorGestureListener
import com.badlogic.gdx.graphics.g2d.Batch
import yairm210.purity.annotations.Pure
import kotlin.math.max
import kotlin.math.min

/**
 *  Shows all of [content] within its own size, however large that is. Pinch to look closer, drag to move about.
 */
class FitAndZoom(private val content: Group) : WidgetGroup() {
    private var zoom = 1f
    private var panX = 0f
    private var panY = 0f
    private var pinchStart = 1f
    private val bounds = Rectangle()

    init {
        addActor(content)
        content.isTransform = true
        content.touchable = Touchable.disabled
        touchable = Touchable.enabled
        addListener(object : ActorGestureListener() {
            override fun touchDown(event: InputEvent?, x: Float, y: Float, pointer: Int, button: Int) {
                pinchStart = zoom
            }
            override fun zoom(event: InputEvent?, initialDistance: Float, distance: Float) {
                zoom = (pinchStart * distance / initialDistance).coerceIn(1f, maxZoom)
                place()
            }
            override fun pan(event: InputEvent?, x: Float, y: Float, deltaX: Float, deltaY: Float) {
                panX += deltaX
                panY += deltaY
                place()
            }
        })
    }

    /** Where the pieces of the content really are: its own size need not say */
    private fun measure() {
        var left = Float.MAX_VALUE
        var bottom = Float.MAX_VALUE
        var right = -Float.MAX_VALUE
        var top = -Float.MAX_VALUE
        for (child: Actor in content.children) {
            left = min(left, child.x)
            bottom = min(bottom, child.y)
            right = max(right, child.x + child.width)
            top = max(top, child.y + child.height)
        }
        if (left > right) bounds.set(0f, 0f, content.width, content.height)
        else bounds.set(left, bottom, right - left, top - bottom)
    }

    override fun layout() = place()

    private fun place() {
        measure()
        if (bounds.width <= 0f || bounds.height <= 0f) return
        val scale = fitScale(bounds.width, bounds.height, width, height) * zoom
        content.setScale(scale)
        // Centered, and dragged no further than to its own edges
        val spareX = max(0f, (bounds.width * scale - width) / 2)
        val spareY = max(0f, (bounds.height * scale - height) / 2)
        panX = panX.coerceIn(-spareX, spareX)
        panY = panY.coerceIn(-spareY, spareY)
        content.setPosition(
            width / 2 - (bounds.x + bounds.width / 2) * scale + panX,
            height / 2 - (bounds.y + bounds.height / 2) * scale + panY
        )
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        validate()
        batch.flush()
        if (!clipBegin(0f, 0f, width, height)) return
        super.draw(batch, parentAlpha)
        batch.flush()
        clipEnd()
    }

    companion object {
        private const val maxZoom = 6f

        @Pure
        fun fitScale(contentWidth: Float, contentHeight: Float, width: Float, height: Float) =
            min(width / contentWidth, height / contentHeight)
    }
}
