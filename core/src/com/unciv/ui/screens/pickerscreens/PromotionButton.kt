package com.unciv.ui.screens.pickerscreens

import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.unit.Promotion
import com.unciv.ui.components.widgets.BorderedTable
import com.unciv.ui.components.extensions.fitName
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.utils.Display

internal class PromotionButton(
    val node: PromotionTree.PromotionNode,
    val isPickable: Boolean,
    private val adoptedLabelStyle: Label.LabelStyle,
    maxWidth: Float,
    /** Icon above the name, which wraps */
    isStacked: Boolean = false
) : BorderedTable(
    path="PromotionScreen/PromotionButton",
    defaultBgShape = BaseScreen.skinStrings.roundedEdgeRectangleMidShape,
    defaultBgBorder = BaseScreen.skinStrings.roundedEdgeRectangleMidBorderShape
) {
    private val label = node.promotion.name.toLabel(hideIcons = true)
    private val defaultLabelStyle = label.style
    private val colors = BaseScreen.skin[PromotionScreenColors::class.java]
    /** 44pt on phones */
    private val phoneHeight = 72f

    override fun getPrefHeight() =
        super.getPrefHeight().let { if (Display.isPhoneSized()) it.coerceAtLeast(phoneHeight) else it }
    override fun getMinHeight() =
        super.getMinHeight().let { if (Display.isPhoneSized()) it.coerceAtLeast(phoneHeight) else it }

    init {

        touchable = Touchable.enabled
        borderSize = 5f

        pad(5f)
        align(Align.left)
        if (isStacked) {
            align(Align.center)
            add(ImageGetter.getPromotionPortrait(node.promotion.name)).row()
            label.wrap = true
            label.setAlignment(Align.center)
            label.setFontScale(label.fontScaleX * 0.85f)
            add(label).width(maxWidth)
        } else {
            add(ImageGetter.getPromotionPortrait(node.promotion.name)).padRight(10f)
            if (label.prefWidth <= maxWidth) add(label).left()
            else {
                // A long name, "Extended Range", gets smaller or a second line rather than cut off
                label.fitName(maxWidth)
                add(label).left().width(maxWidth)
            }
        }

        updateColor(false, emptySet(), emptySet())
    }

    fun updateColor(isSelected: Boolean, pathToSelection: Set<Promotion>, prerequisites: Set<PromotionTree.PromotionNode>) {
        bgColor = when {
            isSelected -> colors.selected
            node.isAdopted -> colors.promoted
            node.promotion in pathToSelection -> colors.pathToSelection
            node in prerequisites -> colors.prerequisite
            isPickable -> colors.pickable
            else -> colors.default
        }

        label.style = if (!isSelected && node.isAdopted) adoptedLabelStyle
            else defaultLabelStyle
    }

}
