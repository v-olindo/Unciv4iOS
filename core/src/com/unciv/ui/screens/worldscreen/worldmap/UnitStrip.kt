package com.unciv.ui.screens.worldscreen.worldmap

import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen

/** The units of a crowded tile to choose from, just above the unit panel instead of all over the map */
class UnitStrip(private val worldScreen: WorldScreen) : Table() {
    init {
        background = BaseScreen.skinStrings.getUiBackground("WorldScreen/UnitStrip",
            tintColor = BaseScreen.skinStrings.skinConfig.baseColor.cpy().apply { a = 0.85f })
        touchable = Touchable.enabled // no taps through to the map between the units
    }

    override fun act(delta: Float) {
        super.act(delta)
        // The unit panel is filled in after this is opened
        setPosition(worldScreen.safeAreaBoundsInWorld().x + 8f, worldScreen.getBottomLeftTop() + 8f)
    }
}
