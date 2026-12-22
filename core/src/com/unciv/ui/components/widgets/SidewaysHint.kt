package com.unciv.ui.components.widgets

import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.badlogic.gdx.scenes.scene2d.ui.WidgetGroup
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.images.ImageGetter

/** Arrows at the edges of a sideways [scroll] pane, shown while there is more in that direction */
class SidewaysHint(private val scroll: ScrollPane) : WidgetGroup() {
    private fun arrow(rotation: Float) = ImageGetter.getImage("OtherIcons/BackArrow").apply {
        setSize(26f, 26f)
        setOrigin(Align.center)
        this.rotation = rotation
    }.surroundWithCircle(40f, resizeActor = false, color = ImageGetter.CHARCOAL).apply {
        touchable = Touchable.disabled
    }
    private val left = arrow(0f)
    private val right = arrow(180f)

    init {
        addActor(scroll)
        addActor(left)
        addActor(right)
    }

    override fun getPrefWidth() = scroll.prefWidth
    override fun getMinWidth() = 0f  // like the pane: it may be narrower than its content
    override fun getPrefHeight() = scroll.prefHeight

    override fun layout() {
        scroll.setBounds(0f, 0f, width, height)
        scroll.validate()
        left.setPosition(0f, height / 2, Align.left)
        right.setPosition(width, height / 2, Align.right)
    }

    override fun act(delta: Float) {
        super.act(delta)
        left.isVisible = scroll.scrollX > 1f
        right.isVisible = scroll.scrollX < scroll.maxX - 1f
    }
}
