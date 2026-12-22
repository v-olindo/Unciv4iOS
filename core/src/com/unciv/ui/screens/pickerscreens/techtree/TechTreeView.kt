package com.unciv.ui.screens.pickerscreens.techtree

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.InputListener
import com.badlogic.gdx.scenes.scene2d.actions.TemporalAction
import com.badlogic.gdx.scenes.scene2d.utils.ActorGestureListener
import com.unciv.ui.components.extensions.isControlKeyPressed
import com.unciv.ui.components.widgets.AutoScrollPane
import kotlin.math.max
import kotlin.math.min

/** Scrolls and zooms a [TechTreeCanvas], and turns touches into taps on techs */
class TechTreeView(private val canvas: TechTreeCanvas) : AutoScrollPane(canvas) {
    /** A tech, or `null` for the space between cards */
    var onTap: ((tech: String?, count: Int) -> Unit)? = null
    /** Long press or right click */
    var onLongPress: ((tech: String) -> Unit)? = null

    val zoom get() = canvas.zoom

    /** Parts of this that the detail panel covers */
    var coveredRight = 0f
    var coveredBottom = 0f
    private val openWidth get() = width - coveredRight
    private val openHeight get() = height - coveredBottom

    /** Shows all rows, unless names would become unreadable or the tree is small */
    val overviewZoom get() = ((height - coveredBottom) / canvas.layout.height).coerceIn(0.4f, 0.55f)
    private val minZoom get() = 0.35f
    private val maxZoom get() = 1.5f

    init {
        setOverscroll(false, false)
        // Ctrl + wheel, for the desktop. The wheel alone scrolls.
        addCaptureListener(object : InputListener() {
            override fun scrolled(event: InputEvent, x: Float, y: Float, amountX: Float, amountY: Float): Boolean {
                if (!Gdx.input.isControlKeyPressed()) return false
                zoomTo(zoom * if (amountY > 0) 0.85f else 1 / 0.85f, x, y)
                event.stop()
                return true
            }
        })
    }

    /** Replaces the default, because pinching must keep working after the first finger already scrolled a little */
    override fun getFlickScrollListener(): ActorGestureListener = object : ActorGestureListener(12f, 0.4f, 0.5f, 0.15f) {
        private val focus = Vector2()
        private var lastDistance = 0f

        override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int) {
            this@TechTreeView.fling(0f, 0f, 0f)
            lastDistance = 0f
        }

        override fun pan(event: InputEvent, x: Float, y: Float, deltaX: Float, deltaY: Float) {
            setScrollbarsVisible(true)
            scrollX -= deltaX
            scrollY += deltaY
            updateVisualScroll()
        }

        override fun fling(event: InputEvent, velocityX: Float, velocityY: Float, button: Int) =
            this@TechTreeView.fling(1f, velocityX, velocityY)

        override fun pinch(event: InputEvent, initial1: Vector2, initial2: Vector2, pointer1: Vector2, pointer2: Vector2) {
            val distance = pointer1.dst(pointer2)
            val x = (pointer1.x + pointer2.x) / 2
            val y = (pointer1.y + pointer2.y) / 2
            if (lastDistance > 0f) {
                scrollX -= x - focus.x
                scrollY += y - focus.y
                zoomTo(zoom * distance / lastDistance, x, y)
            }
            lastDistance = distance
            focus.set(x, y)
        }

        override fun tap(event: InputEvent, x: Float, y: Float, count: Int, button: Int) {
            val tech = techAt(x, y)
            if (button == Input.Buttons.RIGHT) tech?.let { onLongPress?.invoke(it) }
            else onTap?.invoke(tech, count)
        }

        override fun longPress(actor: Actor, x: Float, y: Float): Boolean {
            val tech = techAt(x, y) ?: return false
            onLongPress?.invoke(tech)
            return true
        }
    }

    private fun techAt(x: Float, y: Float): String? {
        val point = canvas.parentToLocalCoordinates(Vector2(x, y))
        return canvas.cardAt(point.x, point.y)?.name
    }

    /** Changes the zoom and keeps what is at [x], [y] of this pane in place */
    fun zoomTo(newZoom: Float, x: Float = openWidth / 2, y: Float = coveredBottom + openHeight / 2) {
        val new = newZoom.coerceIn(minZoom, maxZoom)
        if (new == zoom) return
        val treeX = (scrollX + x - canvas.offsetX) / zoom
        val treeY = (scrollY + height - y - canvas.offsetTop) / zoom  // from the top
        canvas.zoom = new
        validate()
        scrollX = treeX * new + canvas.offsetX - x
        scrollY = treeY * new + canvas.offsetTop - (height - y)
        updateVisualScroll()
    }

    fun animateZoomTo(newZoom: Float, centerOn: String? = null) {
        clearActions()
        val start = zoom
        val card = centerOn?.let { canvas.layout.cards[it] }
        addAction(object : TemporalAction(0.25f, Interpolation.pow3Out) {
            override fun update(percent: Float) {
                zoomTo(start + (newZoom - start) * percent)
                if (card != null) showCard(card, true)
            }
        })
    }

    private fun showCard(card: TechTreeLayout.Card, center: Boolean) {
        val slack = 24f
        // In pixels of the scrolled content, from its upper left corner
        val left = card.x * zoom + canvas.offsetX - slack
        val right = left + card.width * zoom + 2 * slack
        val top = canvas.offsetTop + (canvas.layout.height - card.y - card.height) * zoom - slack
        val bottom = top + card.height * zoom + 2 * slack
        if (center) {
            scrollX = (left + right - openWidth) / 2
            scrollY = (top + bottom - openHeight) / 2
        } else {
            scrollX = min(max(scrollX, right - openWidth), left)
            scrollY = min(max(scrollY, bottom - openHeight), top)
        }
    }

    /** Whether the detail panel lies on this card, at least on a part of it */
    fun isCovered(tech: String): Boolean {
        val card = canvas.layout.cards[tech] ?: return false
        return card.right * zoom + canvas.offsetX - visualScrollX > openWidth ||
            canvas.offsetTop + (canvas.layout.height - card.y) * zoom - visualScrollY > openHeight
    }

    /** Scrolls there smoothly, or only as far as needed if not [center] */
    fun show(tech: String, center: Boolean, immediately: Boolean = false) {
        validate()
        showCard(canvas.layout.cards[tech] ?: return, center)
        if (immediately) updateVisualScroll()
    }

    fun showEra(era: TechTreeLayout.EraBand) {
        scrollX = era.x * zoom + canvas.offsetX
    }

    /** Middle of the view in tree coordinates, for restoring it on another screen size */
    var center: Vector2
        get() = Vector2((scrollX + width / 2 - canvas.offsetX) / zoom, (scrollY + height / 2 - canvas.offsetTop) / zoom)
        set(value) {
            validate()
            scrollX = max(0f, value.x * zoom + canvas.offsetX - width / 2)
            scrollY = max(0f, value.y * zoom + canvas.offsetTop - height / 2)
            updateVisualScroll()
        }
}
