package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.wrapByWords
import com.unciv.ui.screens.basescreen.BaseScreen

/** A small labelled HUD button for touch devices: icon above a short text, at least 44pt each way */
class HudChip(icon: Actor, text: String) : Button(Button.ButtonStyle()) {
    companion object {
        const val chipWidth = 96f
        const val chipHeight = 76f
        private const val iconSize = 30f
    }

    init {
        val strings = BaseScreen.skinStrings
        style.up = strings.getUiBackground("WorldScreen/Minimap/LensChip",
            BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, strings.skinConfig.baseColor.darken(0.5f))
        touchable = Touchable.disabled // the holder around it reacts to taps

        // Portraits are groups that don't follow their cell's size, so scale them
        val naturalSize = icon.width.takeIf { it > 0f } ?: iconSize
        (icon as? Group)?.isTransform = true
        icon.setOrigin(naturalSize / 2, naturalSize / 2)
        icon.setScale(iconSize / naturalSize)
        add(icon).size(naturalSize).pad((iconSize - naturalSize).coerceAtLeast(0f) / 2).row()

        val label = text.toLabel(Color.WHITE, 13, Align.center, hideIcons = true)
        label.wrapByWords(chipWidth - 6f)
        add(label).width(chipWidth - 6f).padTop(1f)
        setSize(chipWidth, chipHeight)
    }

    override fun getPrefWidth() = chipWidth
    override fun getPrefHeight() = chipHeight
}
