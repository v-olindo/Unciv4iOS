package com.unciv.ui.components.widgets

import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.WidgetGroup
import com.badlogic.gdx.scenes.scene2d.utils.ActorGestureListener
import com.badlogic.gdx.graphics.g2d.Batch
import yairm210.purity.annotations.Pure
import kotlin.math.max
import kotlin.math.min

/**
 *  Shows all of [content], whose width and height say how large it is, within its own size. Pinch to look closer, drag to move about.
 */
class FitAndZoom(private val content: Group) : WidgetGroup() {
    private var zoom = 1f
    private var panX = 0f
    private var panY = 0f
    private var pinchStart = 1f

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

    override fun layout() = place()

    private fun place() {
        if (content.width <= 0f || content.height <= 0f) return
        val scale = fitScale(content.width, content.height, width, height) * zoom
        content.setScale(scale)
        // Centered, and dragged no further than to its own edges
        val spareX = max(0f, (content.width * scale - width) / 2)
        val spareY = max(0f, (content.height * scale - height) / 2)
        panX = panX.coerceIn(-spareX, spareX)
        panY = panY.coerceIn(-spareY, spareY)
        content.setPosition(
            width / 2 - content.width / 2 * scale + panX,
            height / 2 - content.height / 2 * scale + panY
        )
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        validate()
        // The clip rectangle is in this widget's own coordinates, so those have to be in force first
        applyTransform(batch, computeTransform())
        batch.flush()
        if (clipBegin(0f, 0f, width, height)) {
            drawChildren(batch, parentAlpha)
            batch.flush()
            clipEnd()
        }
        resetTransform(batch)
    }

    companion object {
        private const val maxZoom = 6f

        @Pure
        fun fitScale(contentWidth: Float, contentHeight: Float, width: Float, height: Float) =
            min(width / contentWidth, height / contentHeight)
    }
}
