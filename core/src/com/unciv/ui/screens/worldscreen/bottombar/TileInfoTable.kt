package com.unciv.ui.screens.worldscreen.bottombar

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.ui.objectdescriptions.TileDescription
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addBorderAllowOpacity
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.onClick
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.civilopediascreen.FormattedLine
import com.unciv.ui.screens.civilopediascreen.FormattedLine.IconDisplay
import com.unciv.ui.screens.civilopediascreen.MarkupRenderer
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.utils.DebugUtils
import com.unciv.utils.Display
import com.unciv.view.CivView
import com.unciv.view.TileView

class TileInfoTable(private val worldScreen: WorldScreen) : Table(BaseScreen.skin) {
    private companion object {
        const val compactWidthOfStage = 0.25f
        const val compactMinWidth = 230f
        const val compactMaxWidth = 300f
        const val compactSeparatorWidth = 16f
    }

    var civView: CivView = worldScreen.selectedGameView.civView

    init {
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/TileInfoTable",
            tintColor = BaseScreen.skinStrings.skinConfig.baseColor.darken(0.5f)
        )
    }

    /** Rebuilds the box. It has zero size - and draws nothing - when there is nothing to show. */
    internal fun updateTileTable(selectedTileView: TileView?) {
        clearChildren()

        // A retained selection may still carry the previous spectator or civilization perspective.
        val tileView = selectedTileView?.let { civView.gameView.getTile(it) }
        if (tileView == null || !(DebugUtils.VISIBLE_MAP || civView.hasExplored(tileView))) {
            pad(0f)
            setSize(0f, 0f)
            return
        }
        // A framed background needs more room for the frame
        pad(if (BaseScreen.skinStrings.hasOwnImage("WorldScreen/TileInfoTable")) 9f else 5f)

        add(getStatsTable(tileView)).left().row()
        val lines = TileDescription.toMarkup(tileView)
        val details =
            // Phones: terrain only. City, production and units are on the map and in the long-press card
            if (Display.isPhoneSized()) renderCompact(
                TileDescription.toMarkup(tileView, hideUnits = true).dropWhile { !it.link.startsWith("Terrain/") }
            )
            else MarkupRenderer.render(lines, padding = 0f, iconDisplay = IconDisplay.None) {
                worldScreen.openCivilopedia(it)
            }
        add(details).padTop(5f).left().row()
        if (DebugUtils.VISIBLE_MAP) add(tileView.position().toPrettyString().toLabel()).colspan(2).pad(5f)
        if (DebugUtils.SHOW_TILE_IMAGE_LOCATIONS){
            val imagesString = "Images: " + worldScreen.mapHolder.tileGroups[tileView]!!.layerTerrain.tileBaseImages.joinToString{"\n"+it.name}
            add(imagesString.toLabel())
        }

        pack()
        if (!BaseScreen.skinStrings.hasOwnImage("WorldScreen/TileInfoTable")) addBorderAllowOpacity(1f, Color.WHITE)
    }

    /** Lays the description out as wrapping rows of " · " separated entries instead of one entry per line */
    private fun renderCompact(lines: List<FormattedLine>): Table {
        val maxWidth = (worldScreen.stage.width * compactWidthOfStage).coerceIn(compactMinWidth, compactMaxWidth)
        val result = Table()
        var row = Table()
        var rowWidth = 0f
        for (line in lines) {
            if (line.isEmpty() || line.separator) continue
            var entry = line.render(0f, IconDisplay.None)
            var entryWidth = (entry as? Table)?.prefWidth ?: entry.width
            if (entryWidth > maxWidth) {
                entry = line.render(maxWidth, IconDisplay.None)
                entryWidth = maxWidth
            }
            if (line.linkType == FormattedLine.LinkType.Internal)
                entry.onClick { worldScreen.openCivilopedia(line.link) }
            if (row.hasChildren() && rowWidth + compactSeparatorWidth + entryWidth > maxWidth) {
                result.add(row).left().row()
                row = Table()
                rowWidth = 0f
            }
            if (row.hasChildren()) {
                row.add("·".toLabel()).width(compactSeparatorWidth).center()
                rowWidth += compactSeparatorWidth
            }
            row.add(entry)
            rowWidth += entryWidth
        }
        if (row.hasChildren()) result.add(row).left().row()
        return result
    }

    private fun getStatsTable(tileView: TileView): Table {
        val table = Table()
        table.defaults().pad(2f)
        
        for ((key, value) in tileView.getTileStats(civView)) {
            table.add((key.character + value.toInt().toString()).toLabel())
                .align(Align.left).padRight(5f)
        }
        table.touchable = Touchable.enabled
        table.onClick {
            Popup(worldScreen).apply {
                for ((name, stats) in tileView.getTileStatsBreakdown(civView))
                    add("${name.tr()}: {${stats.clone()}}".toLabel()).row()
                addCloseButton()
            }.open()
        }
        return table
    }

    override fun draw(batch: Batch?, parentAlpha: Float) {
        // An image has a minimum size and would show even when this table has none
        if (hasChildren()) super.draw(batch, parentAlpha)
    }
}
