package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.logic.map.tile.Tile
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.components.tilegroups.CityTileState
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.cityscreen.panels.CityTileMarkers
import com.unciv.ui.screens.cityscreen.panels.getTurnsToNextTile
import com.unciv.view.CityView
import com.unciv.view.TileView

/** Either who works where, or what land costs, never both */
internal class PhoneTileMarkers(cityView: CityView, nextTile: TileView?, private val layout: PhoneCityLayout) :
    CityTileMarkers(cityView, nextTile, showPrices = false, { layout.tileMode == TileMode.Citizens && layout.canChangeCity }) {

    private fun TileView.tile(): Tile = cityView.getCity().civ.gameInfo.tileMap[position()]

    override fun getMarker(tileGroup: CityTileGroup): Actor? {
        val tile = tileGroup.tileView
        if (layout.tileMode != TileMode.Buy) {
            val isOfCity = tileGroup.tileState == CityTileState.WORKABLE || tileGroup.tileState == CityTileState.BLOCKADED || tile.isCityCenter()
            return if (isOfCity) super.getMarker(tileGroup) else null
        }
        if (!cityView.canBuyTile(tile)) return null
        val table = Table()
        val offers = layout.offers
        val own = tile.tile()
        if (own in offers.priced || layout.isSelected(tile)) {
            val price = cityView.getGoldCostOfTile(tile)
            table.add(if (own == offers.best?.tile) bestChip(price) else chip(Stat.Gold.name, price.tr(), cityView.canAfford(price))).row()
        } else if (tile != nextTile) return ImageGetter.getStatIcon(Stat.Gold.name).apply { setSize(13f, 13f) }.surroundWithCircle(19f, false, ink).apply { color.a = 0.85f }
        if (tile == nextTile) cityView.getTurnsToNextTile()?.let { table.add(chip(Stat.Culture.name, it.tr() + Fonts.turn, true)).padTop(1f) }
        if (!table.hasChildren()) return null
        table.pack()
        return table
    }

    /** Gold, as everything that is suggested */
    private fun bestChip(price: Int) = Table().apply {
        background = skinStrings.getUiBackground("General/Panels/TileChip", skinStrings.roundedEdgeRectangleSmallShape,
            skinStrings.getNamedColor("brass-200", Color.GOLD))
        pad(1f, 6f, 1f, 7f)
        val dark = skinStrings.getNamedColor("text-on-brass", ImageGetter.CHARCOAL)
        add(ImageGetter.getImage("OtherIcons/Star").apply { color = dark }).size(14f).padRight(3f)
        add(price.tr().toLabel(dark, 20)).height(23f)
    }

    override fun showsYields(tileGroup: CityTileGroup): Boolean {
        val tile = tileGroup.tileView
        if (layout.tileMode != TileMode.Buy) return super.showsYields(tileGroup)
        return cityView.canBuyTile(tile) && (tile.tile() in layout.offers.priced || layout.isSelected(tile))
    }
}
