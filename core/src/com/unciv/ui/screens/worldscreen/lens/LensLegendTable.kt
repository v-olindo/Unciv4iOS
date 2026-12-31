package com.unciv.ui.screens.worldscreen.lens

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.logic.lens.LensLegendEntry
import com.unciv.logic.lens.MapLens
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.tilegroups.layers.TileLayerOverlay
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen

/** Compact two-column key to the colors and the marker of a lens */
class LensLegendTable(entries: List<LensLegendEntry>, lens: MapLens) : Table() {
    private companion object {
        const val swatchSize = 16f
        const val fontSize = 14
        const val entriesPerRow = 2
    }

    init {
        touchable = Touchable.disabled
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/Minimap/LensLegend",
            BaseScreen.skinStrings.roundedEdgeRectangleSmallShape,
            BaseScreen.skinStrings.skinConfig.baseColor.darken(0.5f)
        )
        pad(5f)
        for ((index, entry) in entries.withIndex()) {
            val stat = entry.stat
            val icon = when {
                stat != null -> ImageGetter.getStatIcon(stat)
                entry.isMarker -> ImageGetter.getImage(TileLayerOverlay.getLensMarkerImageName(lens))
                entry.isHatched -> ImageGetter.getImage("OtherIcons/Close").apply { color = Color.LIGHT_GRAY }
                // Opaque, as there is no terrain below to mix with
                else -> ImageGetter.getImage("OtherIcons/Hexagon").apply { color = entry.color!!.cpy().apply { a = 1f } }
            }
            add(icon).size(swatchSize).padRight(5f)
            val label = entry.label.toLabel(Color.WHITE, fontSize, hideIcons = true)
            // The name of a stat brings its icon along, which is there already
            if (stat != null) label.setText(entry.label.tr(hideIcons = true, hideStats = true))
            val cell = add(label).left().padRight(8f)
            if (index % entriesPerRow == entriesPerRow - 1) cell.row()
        }
        pack()
    }

    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
}
