package com.unciv.ui.screens.cityscreen.panels

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.models.stats.Stat
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.components.tilegroups.CityTileState
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.phone.TileMode
import com.unciv.view.CityView
import com.unciv.view.TileView

/**
 *  What the city screen shows on top of a tile: who works it, what it costs, and when the borders will reach it.
 *  Sizes are map units, a hex is about 80 x 69 of them. Markers don't take taps, the tile below them does.
 *
 *  A large city would drown in symbols, so yields are only shown where someone works. Free tiles get theirs, and a
 *  clear "+", while the Citizens tab is open.
 */
class CityTileMarkers(private val cityView: CityView, private val nextTile: TileView?, private val showPrices: Boolean,
                      private val isManagingCitizens: () -> Boolean,
                      private val getMode: () -> TileMode? = { null }) {
    private companion object {
        const val freeSize = 14f
        const val circleSize = 28f
        const val chipFontSize = 18
        const val chipIconSize = 15f
    }

    private val skinStrings = BaseScreen.skinStrings
    private val ink = skinStrings.getNamedColor("ink-950", ImageGetter.CHARCOAL)
    private val working = skinStrings.getNamedColor("good", Color(0.5f, 0.9f, 0.55f, 1f))
    private val locked = skinStrings.getNamedColor("brass-400", Color(0.95f, 0.75f, 0.3f, 1f))
    private val ring = skinStrings.getNamedColor("brass-200", Color.WHITE)
    private val muted = skinStrings.getNamedColor("text-muted", Color.LIGHT_GRAY)

    /** Called after [CityTileGroup.tileState] was set */
    fun getMarker(tileGroup: CityTileGroup): Actor? {
        val tile = tileGroup.tileView
        val mode = getMode()
        if (mode == TileMode.Buy) return if (cityView.isOwnedTile(tile)) null else getChips(tile)
        return when {
            tile.isCityCenter() && tile.owningCity() == cityView ->
                citizen("OtherIcons/Star", locked, ink)
            tileGroup.tileState == CityTileState.BLOCKADED ->
                citizen("OtherIcons/Blockade", skinStrings.getNamedColor("oxblood-500", Color.FIREBRICK), Color.WHITE)
            tileGroup.tileState == CityTileState.WORKABLE -> when {
                tile.isLocked() -> citizen("OtherIcons/LockSmall", locked, ink)
                tile.isWorked() -> citizen("StatIcons/Specialist", working, ink)
                isManagingCitizens() || mode == TileMode.Citizens -> free()
                else -> ImageGetter.getCircle(ink, freeSize).surroundWithCircle(freeSize + 3f, false, muted).apply { color.a = 0.6f }
            }
            else -> if (mode == null) getChips(tile) else null
        }
    }

    fun showsYields(tileGroup: CityTileGroup): Boolean {
        val tile = tileGroup.tileView
        val mode = getMode()
        if (mode == TileMode.Buy) return showPrices && cityView.canBuyTile(tile)
        return when (tileGroup.tileState) {
            CityTileState.WORKABLE -> tile.isWorked() || isManagingCitizens() || mode == TileMode.Citizens
            CityTileState.BLOCKADED -> isManagingCitizens()
            else -> tile.isCityCenter() && tile.owningCity() == cityView
        }
    }

    /** Dark with a light rim and "+": the opposite of the filled marker of a worked tile */
    private fun free(): Group =
        ImageGetter.getImage("OtherIcons/New").apply { color = ring }
            .surroundWithCircle(circleSize - 5f, true, ink)
            .surroundWithCircle(circleSize - 2f, false, muted)
            .surroundWithCircle(circleSize, false, ink)

    private fun citizen(image: String, color: Color, iconColor: Color): Group {
        val icon = ImageGetter.getImage(image).apply { this.color = iconColor }
        return icon.surroundWithCircle(circleSize - 5f, true, color)
            .surroundWithCircle(circleSize - 2f, false, ring.darken(0.35f))
            .surroundWithCircle(circleSize, false, ink)
    }

    private fun getChips(tile: TileView): Actor? {
        val table = Table()
        if (showPrices && cityView.canBuyTile(tile)) {
            val price = cityView.getGoldCostOfTile(tile)
            val canAfford = cityView.owningCivView.hasStatToBuy(Stat.Gold, price)
            table.add(chip(Stat.Gold.name, price.tr(), canAfford)).row()
        }
        if (tile == nextTile)
            cityView.getTurnsToNextTile()?.let { table.add(chip(Stat.Culture.name, it.tr() + Fonts.turn, true)).padTop(1f) }
        if (!table.hasChildren()) return null
        table.pack()
        return table
    }

    private fun chip(stat: String, text: String, isActive: Boolean): Table {
        val chip = Table()
        chip.background = skinStrings.getUiBackground("General/Panels/TileChip",
            skinStrings.roundedEdgeRectangleSmallShape, if (isActive) ink else ink.cpy().apply { a = 0.7f })
        val icon = ImageGetter.getStatIcon(stat)
        if (!isActive) icon.color.a = 0.45f
        chip.pad(0f, 5f, 0f, 6f)
        chip.add(icon).size(chipIconSize).padRight(3f)
        chip.add(text.toLabel(if (isActive) Color.WHITE else muted, chipFontSize)).height(21f)
        return chip
    }
}
