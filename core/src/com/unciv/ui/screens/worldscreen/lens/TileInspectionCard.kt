package com.unciv.ui.screens.worldscreen.lens

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.logic.lens.LensColors
import com.unciv.logic.lens.LensReason
import com.unciv.logic.lens.LensTile
import com.unciv.models.stats.Stats
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.addSeparator
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.objectdescriptions.TileDescription
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.civilopediascreen.FormattedLine
import com.unciv.ui.screens.civilopediascreen.MarkupRenderer
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.view.TileView

/**
 *  Non-modal card about one tile, in two sizes:
 *  - [showLens]: compact, only why the active lens rates the tile the way it does. Opened by tapping a tile while a lens is on.
 *  - [showFull]: everything about the tile. Opened by long-pressing a tile, see [WorldScreen.inspectTile].
 */
class TileInspectionCard(private val worldScreen: WorldScreen) : Table(BaseScreen.skin) {
    private companion object {
        const val columnWidth = 290f
        const val margin = 8f
        const val closeButtonSize = 44f
        const val linkPadding = 6f
        const val maxHeightFraction = 0.68f
        val positiveColor: Color = Color.valueOf("7BE3A8")
        val negativeColor: Color = Color.valueOf("FF9C7D")
    }

    /** The tile the card is about, null if hidden */
    var tileView: TileView? = null
        private set
    private var isFull = false

    init {
        isVisible = false
        touchable = Touchable.enabled
        background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/TileInspectionCard",
            BaseScreen.skinStrings.roundedEdgeRectangleMidShape,
            BaseScreen.skinStrings.skinConfig.baseColor.darken(0.6f).apply { a = 0.95f }
        )
    }

    /** Takes effect with the next [update], as the active lens may depend on what else the same tap changed */
    fun showLens(tileView: TileView) {
        this.tileView = tileView
        isFull = false
    }

    fun showFull(tileView: TileView) {
        this.tileView = tileView
        isFull = true
    }

    private fun close() {
        hide()
        worldScreen.shouldUpdate = true // The tile is marked on the map
    }

    fun hide() {
        tileView = null
        clearChildren() // Also removes the key shortcut
        isVisible = false
    }

    /** Called on every world screen update, so the card always shows the current state */
    fun update() {
        val civView = worldScreen.getGameViewConsideringForOfWar().civView
        // A retained tile may still carry the previous spectator or civilization perspective
        val tileView = tileView?.let { civView.gameView.getTile(it) } ?: return hide()
        val lensTile = worldScreen.lensController.overlay[tileView.position()]?.takeIf { it.reasons.isNotEmpty() }
        if (!(tileView.isForceVisible() || civView.hasExplored(tileView)) || !isFull && lensTile == null) return hide()

        clearChildren()
        val content = Table().apply { defaults().top().left() }
        val isWide = worldScreen.stage.width > worldScreen.stage.height
        fun addColumn(column: Table) {
            content.add(column).width(columnWidth).pad(margin)
            if (!isWide) content.row()
        }
        if (isFull && lensTile != null) {
            // Three columns would cover too much of the map
            val column = Table().apply { defaults().left() }
            column.add(getYieldColumn(tileView)).growX().padBottom(margin).row()
            column.add(getDescriptionColumn(tileView))
            addColumn(column)
        } else if (isFull) {
            addColumn(getYieldColumn(tileView))
            addColumn(getDescriptionColumn(tileView))
        }
        if (lensTile != null) addColumn(getLensColumn(lensTile))

        val scrollPane = AutoScrollPane(content)
        scrollPane.setOverscroll(false, false)
        add(scrollPane).maxHeight(worldScreen.stage.height * maxHeightFraction)
        val closeButton = Table().apply {
            touchable = Touchable.enabled
            add(ImageGetter.getImage("OtherIcons/Close")).size(16f)
            onClick(::close)
            // Closes only the card, before the same key deselects the unit
            keyShortcuts.add(KeyboardBinding.DeselectOrQuit, priority = 5, action = ::close)
        }
        add(closeButton).size(closeButtonSize).top()
        pack()
        isVisible = true
        updatePosition(tileView)
    }

    /** Bottom edge of the free space between unit panel and minimap - or the top, if the tile itself is down there */
    private fun updatePosition(tileView: TileView) {
        val stage = worldScreen.stage
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        val minimap = worldScreen.minimapWrapper
        val left = worldScreen.bottomUnitTable.run { if (isVisible) x + width else safeArea.x }
        val right = if (minimap.isVisible) minimap.x else safeArea.x + safeArea.width
        val fitsBetween = right - left >= width + 2 * margin
        val centerX = if (fitsBetween) (left + right) / 2 else safeArea.x + safeArea.width / 2
        val bottomY = if (fitsBetween) margin
            else maxOf(worldScreen.bottomUnitTable.run { if (isVisible) top else 0f }, minimap.run { if (isVisible) top else 0f }) + margin

        val tileGroup = worldScreen.mapHolder.tileGroups[tileView]
        val tileOnStage = tileGroup?.parent?.localToStageCoordinates(Vector2(tileGroup.x + tileGroup.width / 2, tileGroup.y))
        val hidesTile = tileOnStage != null && tileOnStage.y < bottomY + height
            && tileOnStage.x in (centerX - width / 2)..(centerX + width / 2)
        val topY = worldScreen.topBar.y - margin - height
        val y = if (hidesTile) topY else bottomY.coerceAtMost(maxOf(topY, margin))
        setPosition(
            (centerX - width / 2).coerceIn(safeArea.x, maxOf(safeArea.x, stage.width - width)),
            y.coerceAtLeast(margin)
        )
    }

    private fun getYieldColumn(tileView: TileView): Table {
        val civView = worldScreen.getGameViewConsideringForOfWar().civView
        val column = Table().apply { defaults().left().padBottom(4f) }
        column.add("Tile yields".toLabel(fontSize = 22)).row()
        val total = tileView.getTileStats(civView)
        column.add(if (total.isEmpty()) "No yields".toLabel() else getStatsRow(total)).row()
        column.addSeparator(Color.GRAY)
        for ((source, stats) in tileView.getTileStatsBreakdown(civView)) {
            if (stats.isEmpty()) continue
            val row = Table()
            row.add(source.toLabel(hideIcons = true).apply { wrap = true }).width(columnWidth * 0.55f).left()
            row.add(getStatsRow(stats)).growX().left()
            column.add(row).growX().row()
        }
        return column
    }

    private fun getStatsRow(stats: Stats): Table {
        val row = Table()
        for ((stat, value) in stats) {
            val number = if (value % 1f == 0f) value.toInt().tr() else value.tr()
            row.add(ImageGetter.getStatIcon(stat.name)).size(20f).padRight(3f)
            row.add(number.toLabel()).padRight(10f)
        }
        return row
    }

    private fun getDescriptionColumn(tileView: TileView): Table {
        val lines = ArrayList<FormattedLine>()
        lines += TileDescription.toMarkup(tileView)
        val civView = worldScreen.getGameViewConsideringForOfWar().civView
        val owner = tileView.getOwner()
        lines += when {
            owner == null -> FormattedLine("Unowned")
            owner.isOwnedByViewer() || owner.getCiv() in civView.getKnownCivs().map { it.getCiv() } ->
                FormattedLine("Territory of [${owner.civName}]", link = "Nation/${owner.civName}")
            else -> FormattedLine("Territory of an unknown civilization")
        }
        return MarkupRenderer.render(lines, columnWidth, linkPadding / 2) { worldScreen.openCivilopedia(it) }
    }

    private fun getLensColumn(lensTile: LensTile): Table {
        val column = Table().apply { defaults().left().padBottom(3f) }
        val band = lensTile.band
        if (band != null) {
            val header = Table()
            header.add(ImageGetter.getCircle(LensColors.ofBand(band).cpy().apply { a = 1f }, 16f)).size(16f).padRight(8f)
            header.add(band.label.toLabel(fontSize = 22, hideIcons = true))
            column.add(header).row()
        } else column.add(worldScreen.lensController.active.label.toLabel(fontSize = 22, hideIcons = true)).row()

        for (reason in lensTile.reasons) {
            val (sign, color) = when (reason.impact) {
                LensReason.Impact.Positive -> "+" to positiveColor
                LensReason.Impact.Negative -> "–" to negativeColor
                LensReason.Impact.Neutral -> "•" to Color.LIGHT_GRAY
            }
            val row = Table()
            row.add(sign.toLabel(color)).width(16f).top()
            val label = reason.text.toLabel(color, alignment = Align.left).apply { wrap = true }
            row.add(label).width(columnWidth - 16f)
            if (reason.link.isNotEmpty()) {
                row.touchable = Touchable.enabled
                row.onClick { worldScreen.openCivilopedia(reason.link) }
            }
            column.add(row).padBottom(if (reason.link.isEmpty()) 3f else linkPadding).row()
        }
        return column
    }

    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
}
