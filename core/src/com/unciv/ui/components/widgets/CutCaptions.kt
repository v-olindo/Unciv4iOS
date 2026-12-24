package com.unciv.ui.components.widgets

import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.unciv.utils.Display

/**
 *  On a phone, a strip of tabs which scrolls sideways shows a tab cut off at its edge: the box peeking in says
 *  there is more, but half a word reads as a fault. Its caption is left out until all of it is in view.
 *  Call each frame from the pane's `act`.
 */
fun ScrollPane.hideCutCaptions() {
    if (!Display.isPhoneSized()) return
    val strip = actor as? Group ?: return
    for (tab in strip.children) {
        if (tab !is Group) continue
        val isWhole = tab.x >= visualScrollX - 1f && tab.x + tab.width <= visualScrollX + scrollWidth + 1f
        for (child in tab.children) if (child is Label) child.isVisible = isWhole
    }
}
