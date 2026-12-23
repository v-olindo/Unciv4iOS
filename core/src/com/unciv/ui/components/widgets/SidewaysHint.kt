package com.unciv.ui.components.widgets

import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.WidgetGroup
import com.badlogic.gdx.scenes.scene2d.utils.Layout
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter

/**
 *  Arrow buttons beside a sideways [scroll] pane whose content does not fit.
 *
 *  They have their own strips at the sides, so they never cover the content. Each is shown while there
 *  is more in its direction, and a tap moves most of a page there.
 */
class SidewaysHint(
    private val scroll: ScrollPane,
    /** How far a tap moves, by default most of a page */
    private val step: Float? = null
) : WidgetGroup() {
    companion object {
        /** 44pt on a landscape phone */
        const val arrowWidth = 72f
    }

    private fun arrow(rotation: Float, direction: Int): Table {
        val glyph = ImageGetter.getImage("OtherIcons/BackArrow").apply {
            setSize(26f, 26f)
            setOrigin(Align.center)
            this.rotation = rotation
        }.surroundWithCircle(40f, resizeActor = false, color = ImageGetter.CHARCOAL)
        return Table().apply {
            add(glyph).size(40f)
            touchable = Touchable.enabled
            onClick {
                scroll.scrollX = (scroll.scrollX + direction * (step ?: (scroll.width * 0.7f))).coerceIn(0f, scroll.maxX)
            }
        }
    }

    private val left = arrow(0f, -1)
    private val right = arrow(180f, 1)
    private var isOverflowing = false

    init {
        addActor(scroll)
        addActor(left)
        addActor(right)
    }

    override fun getPrefWidth() = scroll.prefWidth
    override fun getMinWidth() = 0f  // like the pane: it may be narrower than its content
    override fun getPrefHeight() = scroll.prefHeight

    override fun layout() {
        isOverflowing = ((scroll.actor as? Layout)?.prefWidth ?: 0f) > width + 1f
        val inset = if (isOverflowing) arrowWidth else 0f
        scroll.setBounds(inset, 0f, width - 2 * inset, height)
        scroll.validate()
        left.setBounds(0f, 0f, arrowWidth, height)
        right.setBounds(width - arrowWidth, 0f, arrowWidth, height)
        updateArrows()
    }

    private fun updateArrows() {
        left.isVisible = isOverflowing && scroll.scrollX > 1f
        right.isVisible = isOverflowing && scroll.scrollX < scroll.maxX - 1f
    }

    override fun act(delta: Float) {
        super.act(delta)
        updateArrows()
    }
}
