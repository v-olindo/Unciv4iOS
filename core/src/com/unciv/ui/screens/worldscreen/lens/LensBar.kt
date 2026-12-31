package com.unciv.ui.screens.worldscreen.lens

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.utils.Display
import com.unciv.ui.components.feel.Appear
import com.unciv.GUI
import com.unciv.logic.lens.MapLens
import com.unciv.ui.screens.worldscreen.status.TurnCluster
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.setSize
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.wrapByWords
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen

/**
 *  Labelled, touch-sized chips to switch map lenses. Shown next to the minimap.
 *
 *  Collapsed, it is a "Lenses" chip, plus one chip to turn the current lens on and off with a single tap.
 *  Expanded, it offers all lenses, and stays open to compare them until the player taps the map.
 *  Above either is the legend of the active lens.
 */
class LensBar(private val worldScreen: WorldScreen) : Table() {
    private companion object {
        /** About 44pt on an iPhone at the default screen size setting */
        const val chipHeight = 80f
        const val chipWidth = 96f
        const val mapChipWidth = 72f
        const val chipPad = 3f
        const val iconSize = 24f
        /** Between the frame and what is in it */
        const val chipInset = 9f
        const val fontSize = 14
        /** Part of the screen width the expanded bar and minimap may use, the rest belongs to the unit panel */
        const val maxScreenFraction = 0.74f
    }

    private val controller get() = worldScreen.lensController
    var isExpanded = false
        private set
    private var shownState: Any? = null
    private var wasExpanded = false

    /** "Lenses" and the quick lens are then buttons in the top left row, see TechPolicyDiplomacyButtons.
     *  Only as icons: with names under them the row would not fit a phone held upright. */
    val isInTopRow = GUI.isTouchPlatform && worldScreen.game.settings.run { lensesInTopRow && compactShortcutButtons }

    /** The one lens that a single tap turns on and off: the active one, or what a settler wants to know */
    val quickLens: MapLens? get() = when {
        controller.active != MapLens.None -> controller.active
        controller.isSettlerSelected -> MapLens.Settler
        else -> null
    }

    fun toggleExpanded() {
        isExpanded = !isExpanded
        worldScreen.panelsChanged()
    }

    fun toggle(lens: MapLens) {
        controller.toggle(lens)
        // On a phone the open menu would lie over the very map it just changed
        if (Display.isPhoneSized()) collapse()
    }

    init {
        // The empty space beside the legend belongs to the map
        touchable = Touchable.childrenOnly
    }

    fun collapse() {
        if (!isExpanded) return
        isExpanded = false
        worldScreen.panelsChanged()
    }

    private fun getAvailableWidth(otherWidth: Float): Float {
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        val available = safeArea.width * maxScreenFraction - otherWidth
        // In landscape, the unit panel and its actions are on the same height, and the turn button too
        if (!GUI.isTouchPlatform || safeArea.width <= safeArea.height) return available
        // Above the turn button, only the unit panel limits the width
        if (isRaised()) return safeArea.width - otherWidth - worldScreen.getBottomLeftWidth() - 8f
        return minOf(available,
            safeArea.width - otherWidth - worldScreen.getBottomLeftWidth() - TurnCluster.width - 16f)
    }

    /** Whether there is too little room between the unit panel and the turn button, as on a tablet */
    fun isRaised(): Boolean {
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        if (!GUI.isTouchPlatform || !isExpanded || safeArea.width <= safeArea.height) return false
        return safeArea.width - worldScreen.getBottomLeftWidth() - TurnCluster.width - 16f < 3 * (chipWidth + 2 * chipPad)
    }

    /** Whether the expanded bar has room for a few columns beside [otherWidth] */
    fun fitsBeside(otherWidth: Float) = getAvailableWidth(otherWidth) >= 3 * (chipWidth + 2 * chipPad)

    /** @param otherWidth Space taken by whatever is on the same row (the minimap)
     *  @return true if the size may have changed */
    fun update(otherWidth: Float, openMinimap: (() -> Unit)? = null): Boolean {
        val available = getAvailableWidth(otherWidth)
        val maxColumns = (available / (chipWidth + 2 * chipPad)).toInt().coerceAtLeast(2)
        val chipCount = controller.choices().size + 1 // the "Close" chip
        val rows = (chipCount + maxColumns - 1) / maxColumns
        val columns = (chipCount + rows - 1) / rows // Even rows instead of a single leftover
        val quickLens = quickLens
        val state = listOf(isExpanded, columns, quickLens, controller.active, controller.choices(), controller.overlay.legend, openMinimap != null)
        if (state == shownState) return false
        shownState = state

        clearChildren()
        val legend = controller.overlay.legend
        if (legend.isNotEmpty()) add(LensLegendTable(legend, controller.active)).right().padRight(chipPad).row()
        // Don't let taps between chips go through to the map
        val chipTable = Table().apply { defaults().pad(chipPad); touchable = Touchable.enabled }
        if (isExpanded) {
            val chips = controller.choices().map { getLensChip(it) } +
                getChip("Close", MapLens.None.iconName, false) { collapse() }
            for ((index, chip) in chips.withIndex()) {
                val cell = chipTable.add(chip).size(chipWidth, chipHeight)
                if (index % columns == columns - 1) cell.row()
            }
        } else {
            if (!isInTopRow) {
                if (quickLens != null) chipTable.add(getLensChip(quickLens)).size(chipWidth, chipHeight)
                chipTable.add(getChip("Lenses", "OtherIcons/Search", false) { toggleExpanded() }).size(chipWidth, chipHeight)
            }
            if (openMinimap != null)
                chipTable.add(getChip("Map", "OtherIcons/Terrains", false, mapChipWidth, openMinimap)).size(mapChipWidth, chipHeight)
        }
        add(chipTable).right()
        pack()
        if (isExpanded && !wasExpanded) Appear.play(chipTable)
        wasExpanded = isExpanded
        return true
    }

    private fun getLensChip(lens: MapLens) = getChip(lens.label, lens.iconName, controller.active == lens) { toggle(lens) }

    private fun getChip(label: String, iconName: String, isActive: Boolean, width: Float = chipWidth, action: () -> Unit): Table {
        val chip = Table()
        val baseColor = BaseScreen.skinStrings.skinConfig.baseColor
        // Two calls with literal paths, or UiElementDocsWriter does not list them
        val skinStrings = BaseScreen.skinStrings
        chip.background =
            if (isActive) skinStrings.getUiBackground("WorldScreen/Minimap/LensChipActive", skinStrings.roundedEdgeRectangleSmallShape, Color.WHITE)
            else skinStrings.getUiBackground("WorldScreen/Minimap/LensChip", skinStrings.roundedEdgeRectangleSmallShape, baseColor.darken(0.5f))
        val color = if (isActive) ImageGetter.CHARCOAL else Color.WHITE
        val painted = StatArt.painted(iconName)
        val icon = painted ?: ImageGetter.getImage(iconName)
        icon.setSize(iconSize)
        // Stat icons bring their own colors
        if (painted == null && !iconName.startsWith("StatIcons/")) icon.color = color
        chip.add(icon).size(iconSize).row()
        val text = label.toLabel(color, fontSize, Align.center, hideIcons = true)
        text.wrapByWords(width - 18f, smallestSize = 9)
        // Two lines and the icon have to stay inside the frame, also with a large font
        val textRoom = chipHeight - 2 * chipInset - iconSize - 1f
        text.width = width - 18f
        text.validate()
        repeat(4) {
            if (text.prefHeight <= textRoom) return@repeat
            text.setFontScale(text.fontScaleX * 0.9f)
            text.invalidate()
        }
        chip.pad(chipInset, 0f, chipInset, 0f)
        chip.add(text).width(width - 18f).maxHeight(textRoom).padTop(1f)
        chip.touchable = Touchable.enabled
        chip.onClick(action)
        return chip
    }

    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
}
