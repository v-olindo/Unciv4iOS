package com.unciv.ui.screens.worldscreen.lens

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import com.unciv.utils.Display
import com.unciv.ui.components.feel.Appear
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
        const val columnWidth = 325f
        const val margin = 8f
        /** 44pt on a phone */
        val closeButtonSize get() = if (Display.isPhoneSized()) 72f else 44f
        const val linkPadding = 6f
        val cardWidth get() = columnWidth + 2 * margin + closeButtonSize
        /** The visible hexagon is this much larger than its TileGroup on all sides */
        const val tilePadding = 15f
        val positiveColor: Color = Color.valueOf("7BE3A8")
        val negativeColor: Color = Color.valueOf("FF9C7D")
    }

    /** The tile the card is about, null if hidden */
    var tileView: TileView? = null
        private set
    private var isFull = false
    /** Who was selected when the card first showed. It is about that moment, and goes with it. */
    private var openedFor: Pair<Int?, String?>? = null
    private fun whoIsSelected() = worldScreen.bottomUnitTable.run { selectedUnit?.id to selectedCity?.name }
    val isShowingFull get() = isVisible && isFull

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
        openedFor = null
        isFull = false
    }

    fun showFull(tileView: TileView) {
        this.tileView = tileView
        openedFor = null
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
        // Another unit or city has been picked up since: the card would only be in its way
        val who = whoIsSelected()
        if (openedFor == null) openedFor = who else if (openedFor != who) return hide()
        val lensTile = worldScreen.lensController.overlay[tileView.position()]?.takeIf { it.reasons.isNotEmpty() }
        // While an attack is being weighed up, its card says who the other side is
        val strangers = if (worldScreen.battleTable.isVisible) emptyList() else ForeignIdentity.of(tileView)
        if (!(tileView.isForceVisible() || civView.hasExplored(tileView)) || !isFull && lensTile == null && strangers.isEmpty()) return hide()

        clearChildren()
        // One narrow column, so the card fits beside the tile it is about
        val content = Table().apply { defaults().top().left().width(columnWidth).pad(margin) }
        for (stranger in strangers) content.add(getIdentityColumn(stranger)).row()
        if (isFull) {
            content.add(getYieldColumn(tileView)).row()
            content.add(getDescriptionColumn(tileView)).row()
        }
        if (lensTile != null) content.add(getLensColumn(lensTile)).row()
        content.pack()

        val dock = chooseDock(tileView, content.prefHeight + 2 * margin)
        val scrollPane = AutoScrollPane(content)
        scrollPane.setOverscroll(false, false)
        add(scrollPane).maxHeight(dock.height - 2 * margin)
        val closeButton = Table().apply {
            touchable = Touchable.enabled
            add(ImageGetter.getImage("OtherIcons/Close")).size(16f)
            onClick(::close)
            // Closes only the card, before the same key deselects the unit
            keyShortcuts.add(KeyboardBinding.DeselectOrQuit, priority = 5, action = ::close)
        }
        add(closeButton).size(closeButtonSize).top()
        padBottom(6f) // The last line stays off the frame
        pack()
        val isNew = !isVisible
        isVisible = true
        setPosition(dock.x, dock.y)
        if (isNew) Appear.play(this)
    }

    private fun getIdentityColumn(who: ForeignIdentity): Table {
        val civView = worldScreen.getGameViewConsideringForOfWar().civView
        val civ = who.owner.getCiv()
        val column = Table().apply { defaults().left().padBottom(4f) }
        val header = Table()
        header.add(ImageGetter.getNationPortrait(civ.nation, 36f)).padRight(8f)
        val names = Table().apply { defaults().left() }
        names.add(who.name.toLabel(fontSize = 24, hideIcons = true)).row()
        val about = ForeignIdentity.describe(civ, civView.getCiv()).toLabel(fontSize = 18, hideIcons = true)
        about.wrap = true
        names.add(about).width(columnWidth - 52f)
        header.add(names)
        column.add(header).row()
        if (who.strength > 0) column.add(("{Strength}: " + who.strength.tr()
            + if (who.rangedStrength > 0) "  {Ranged strength}: ${who.rangedStrength.tr()}" else "").toLabel()).row()
        column.add("{Health}: ${who.health.tr()}/${who.maxHealth.tr()}".toLabel()).row()
        if (!civ.isBarbarian && !civView.isSpectator() && civView.getKnownCivs().any { it.getCiv() == civ }) {
            val button = "Diplomacy".toTextButton()
            button.onClick { GUI.pushScreen { DiplomacyScreen(civView, who.owner) } }
            column.add(button).minHeight(closeButtonSize).row()
        }
        return column
    }

    /** @return the area for a card of [wantedHeight]: on the side away from [tileView], and never covering it */
    private fun chooseDock(tileView: TileView, wantedHeight: Float): Rectangle {
        val tileArea = getStageArea(tileView)
        val tileCenter = tileArea.getCenter(Vector2())
        val civView = worldScreen.getGameViewConsideringForOfWar().civView
        val minimapArea = worldScreen.minimapWrapper.run { Rectangle(x, y, width, height) }
        val docks = worldScreen.getCardDocks(cardWidth).map { it.fit(wantedHeight) }
        val banner = worldScreen.openTutorialBanner()
        // Nor what the player has in hand
        val inHand = (worldScreen.bottomUnitTable.selectedUnit?.getUnit()?.currentTile
            ?: worldScreen.bottomUnitTable.selectedCity?.getCenterTile()?.let { worldScreen.gameInfo.tileMap[it.position()] })
            ?.let { tile -> civView.gameView.tileMapView.getTile(tile.position) }?.let { getStageArea(it) }
        fun covers(dock: Rectangle, area: Rectangle?) = area != null && dock.overlaps(Rectangle(area.x, area.y, area.width, area.height * 1.5f))
        return docks.maxWithOrNull(
            compareBy<Rectangle> { !covers(it, tileArea) }
                .thenBy { !covers(it, inHand) }
                .thenBy { banner == null || !it.overlaps(banner) }
                .thenBy { it.height } // Rather no scrolling. If it fits all are equally high.
                .thenBy { !it.overlaps(minimapArea) }
                .thenBy { it.getCenter(Vector2()).dst2(tileCenter) }
        )!!
    }

    private fun Rectangle.fit(wantedHeight: Float) = Rectangle(x, y, width, wantedHeight.coerceAtMost(height))

    private fun getStageArea(tileView: TileView): Rectangle {
        val tileGroup = worldScreen.mapHolder.tileGroups[tileView] ?: return Rectangle()
        val bottomLeft = tileGroup.localToStageCoordinates(Vector2(-tilePadding, -tilePadding))
        val topRight = tileGroup.localToStageCoordinates(Vector2(tileGroup.width + tilePadding, tileGroup.height + tilePadding))
        return Rectangle(bottomLeft.x, bottomLeft.y, topRight.x - bottomLeft.x, topRight.y - bottomLeft.y)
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
            header.add(ImageGetter.getCircle(LensColors.outlineOfBand(band).cpy().apply { a = 1f }, 16f)).size(16f).padRight(8f)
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
            row.add(sign.toLabel(color, 22)).width(18f).top().padTop(-4f)
            // Not in that color, as it would also tint icons within the text
            val label = reason.text.toLabel().apply { wrap = true }
            row.add(label).width(columnWidth - 18f)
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
