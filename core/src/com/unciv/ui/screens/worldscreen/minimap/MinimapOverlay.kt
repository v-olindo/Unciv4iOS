package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Stack
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.feel.Appear
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter

/**
 *  The minimap on top of the map, until a tap beside it. Dragging in it and tapping it move the view as ever.
 *  @param right Where its right edge goes
 *  @param bottom Where its lower edge goes
 */
internal class MinimapOverlay(stage: Stage, map: Stack, right: Float, bottom: Float, close: () -> Unit) : Group() {
    init {
        setSize(stage.width, stage.height)
        // Dims the map a little, and takes the tap that closes, so that it moves no unit
        val outside = ImageGetter.getDot(Color(0f, 0f, 0f, 0.25f))
        outside.setSize(width, height)
        outside.onClick(action = close)
        addActor(outside)

        // A tap on its frame is not one beside it
        map.touchable = Touchable.enabled
        map.setSize(map.prefWidth, map.prefHeight)
        map.setPosition(right, bottom, Align.bottomRight)
        addActor(map)

        stage.addActor(this)
        Appear.play(map)
    }
}
