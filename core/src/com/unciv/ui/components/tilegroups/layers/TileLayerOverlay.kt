package com.unciv.ui.components.tilegroups.layers

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.unciv.view.CivView
import com.unciv.logic.lens.MapLens
import com.unciv.ui.components.tilegroups.TileGroup
import com.unciv.ui.images.ImageGetter

class TileLayerOverlay(tileGroup: TileGroup, size: Float) : TileLayer(tileGroup, size) {

    companion object {
        fun getLensMarkerImageName(lens: MapLens) = when (lens) {
            MapLens.Settler -> "OtherIcons/Cities"
            MapLens.TradeRoutes -> "OtherIcons/ExclamationMark"
            else -> "OtherIcons/Star"
        }
    }
    /** Set when the whole map has one layer for unexplored and unseen tiles, so no fog per tile is needed */
    var fogIsDrawnByMap = false

    private var highlight: Image? = null // for blue and red circles/emphasis on the tile
    private var crosshair: Image? = null // for when a unit is targeted
    private var lensMarker: Image? = null
    private var fog: Image? = null
    private var unexplored: Image? = null

    // For the 3D map, which draws these its own way
    internal val highlightColor: Color? get() = highlight?.color
    internal val hasCrosshair get() = crosshair != null
    internal val crosshairAlpha get() = crosshair?.color?.a ?: 0f
    internal val lensMarkerImage: Drawable? get() = lensMarker?.drawable

    private fun getHighlight() = ImageGetter.getImage(strings.highlight).setHexagonSize()
    private fun getCrosshair() = ImageGetter.getImage(strings.crosshair).setHexagonSize()
    private fun getLensMarker(lens: MapLens) = ImageGetter.getImage(getLensMarkerImageName(lens)).setHexagonSize(0.25f)
    private fun getFog() = ImageGetter.getImage(strings.crosshatchHexagon).setHexagonSize().apply {
        color = Color.WHITE.cpy().apply { a = 0.2f }
    }
    private fun getUnexplored() = ImageGetter.getImage(strings.unexploredTile).setHexagonSize()

    fun showCrosshair(alpha: Float = 1f) {
        if (crosshair == null) {
            crosshair = getCrosshair()
            addOwnedActor(crosshair!!)
            determineVisibility()
        }
        crosshair?.color?.a = alpha
        tileGroup.isMarked = true
    }

    fun hideCrosshair() {
        if (crosshair == null) return
        removeOwnedActor(crosshair!!)
        crosshair = null
        determineVisibility()
    }

    fun showHighlight(color: Color = Color.WHITE, alpha: Float = 0.3f) {
        if (highlight == null) {
            highlight = getHighlight()
            addOwnedActor(highlight!!)
            determineVisibility()
        }
        highlight?.color = color.cpy().apply { a = alpha }
        tileGroup.isMarked = true
    }

    fun hideHighlight() {
        if (highlight == null) return
        removeOwnedActor(highlight!!)
        highlight = null
        determineVisibility()
    }

    /** Marks a tile the active lens [highlights][com.unciv.logic.lens.LensTile.isHighlighted] */
    fun showLensMarker(lens: MapLens) {
        if (lensMarker != null) return
        lensMarker = getLensMarker(lens)
        tileGroup.isMarked = true
        addOwnedActor(lensMarker!!)
        determineVisibility()
    }

    fun hideLensMarker() {
        if (lensMarker == null) return
        removeOwnedActor(lensMarker!!)
        lensMarker = null
        determineVisibility()
    }

    fun reset() {
        hideHighlight()
        hideCrosshair()
        hideLensMarker()
        hasCamp = false
        determineVisibility()
    }

    override fun doUpdate(viewingCiv: CivView?) {
        val isViewable = isViewable(viewingCiv)

        setFog(isViewable)

        if (viewingCiv == null) return

        setUnexplored(viewingCiv)
        val tileView = tileGroup.tileView
        val improvement = tileView.getRuleset().tileImprovements[tileView.getShownImprovement()]
        hasCamp = improvement?.isBarbarianCampEquivalent() == true && viewingCiv.hasExplored(tileView)
        if (hasCamp) showHighlight(Color.RED)
    }

    /** Takes away all marks but those that do not depend on what is selected */
    internal fun resetMarks() {
        hideHighlight()
        hideCrosshair()
        hideLensMarker()
        if (hasCamp) showHighlight(Color.RED)
    }

    /** As of the last [update] */
    private var hasCamp = false

    fun setUnexplored(viewingCiv: CivView) {
        val unexploredShouldBeVisible = !fogIsDrawnByMap && !viewingCiv.hasExplored(tileGroup.tileView)
        val unexploredIsVisible = unexplored != null
        if (unexploredIsVisible && !unexploredShouldBeVisible) {
            removeOwnedActor(unexplored!!)
            unexplored = null
            determineVisibility()
        } else if (!unexploredIsVisible && unexploredShouldBeVisible
                && ImageGetter.imageExists(strings.unexploredTile)) {
            unexplored = getUnexplored()
            addOwnedActor(unexplored!!)
            determineVisibility()
        }
    }

    private fun setFog(isViewable: Boolean) {
        val fogShouldBeVisible = !fogIsDrawnByMap && !isViewable
        val fogIsVisible = fog != null
        if (fogIsVisible && !fogShouldBeVisible) {
            removeOwnedActor(fog!!)
            fog = null
            determineVisibility()
        } else if (!fogIsVisible && fogShouldBeVisible) {
            fog = getFog()
            addOwnedActor(fog!!)
            determineVisibility()
        }
    }

    override fun determineVisibility() {
        isVisible = fog != null || unexplored != null || highlight != null || crosshair != null || lensMarker != null
    }

}
