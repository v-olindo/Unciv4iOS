package com.unciv.ui.components.tilegroups.layers

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.view.CivView
import com.unciv.view.ForeignCityView
import com.unciv.ui.components.tilegroups.citybutton.CityButton
import com.unciv.ui.components.tilegroups.TileGroup
import com.unciv.ui.components.tilegroups.WorldTileGroup
import com.unciv.utils.DebugUtils

class TileLayerCityButton(tileGroup: TileGroup, size: Float) : TileLayer(tileGroup, size) {

    /** Out of sight for a while, whatever updates come: a bomb is going off where the name would be */
    var isPutAway = false
        set(value) {
            field = value
            isVisible = !value && hasButton()
        }

    private var cityButton: CityButton? = null

    // Per-city-tile wrapper Group so that CityButton.moveButtonDown/Up can still call
    // `parent.addAction(moveTo(...))` and have the action processed by the actable cityButtonMapLayer.
    private var cityButtonWrapper: Group? = null

    /** Set by the 3D map, which positions the button itself: selecting the city then does not move it out of the way */
    internal var staysInPlace = false

    /** Set by the 3D map while a city's health must not yet tell how a fight ends */
    internal var heldHealth: Int? = null
        set(value) {
            if (field == value) return
            field = value
            cityButton?.updateHealthBar()
        }

    /** Likewise the number of its people, while the bomb that takes some of them is still on its way */
    internal var heldPopulation: Int? = null
        set(value) {
            if (field == value) return
            field = value
            cityButton?.updatePopulation()
        }

    /** Set by the 3D map: a city that is gone, or somebody else's, while what the player sees has not got that far. It cannot be tapped. */
    internal var heldCity: ForeignCityView? = null
        set(value) {
            if (field == value) return
            field = value
            // Another button for whatever is there now
            cityButtonWrapper?.let { removeOwnedActor(it) }
            cityButtonWrapper = null
            cityButton = null
        }

    /** Likewise how strong it is, which goes by its people. In defence, and when it bombards. */
    internal var heldStrength: Int? = null
        set(value) {
            if (field == value) return
            field = value
            cityButton?.updateStrength()
        }
    internal var heldBombardStrength: Int? = null

    fun moveUp() {
        cityButton?.moveButtonUp()
    }

    fun moveDown() {
        cityButton?.moveButtonDown()
    }

    /** Returns true when a CityButton is currently displayed on this tile. */
    fun hasButton(): Boolean = cityButton != null

    /** The city's banner, if this tile shows one */
    internal val banner: CityButton? get() = cityButton

    val buttonWidth get() = cityButton?.width ?: 0f
    val buttonHeight get() = cityButton?.height ?: 0f

    /** Enables or disables scene-graph transform on the city button wrapper (for scaling). */
    fun setButtonTransform(isTransform: Boolean) {
        cityButtonWrapper?.isTransform = isTransform
    }

    /** Scales the city button wrapper (use together with [setButtonTransform]). */
    fun setButtonScale(scale: Float) {
        cityButtonWrapper?.setScale(scale)
    }

    override fun doUpdate(viewingCiv: CivView?) {
        if (tileGroup !is WorldTileGroup) return

        val cityView = heldCity ?: tileGroup.tileView.owningCity()

        // There used to be a city here but it was razed
        if (cityView == null && cityButtonWrapper != null) {
            removeOwnedActor(cityButtonWrapper!!)
            cityButtonWrapper = null
            cityButton = null
        }

        if (viewingCiv == null) return
        if (cityView == null || heldCity == null && !tileGroup.tileView.isCityCenter()) return

        // Create wrapper + city button if not yet present
        if (cityButton == null) {
            cityButtonWrapper = Group().apply {
                isTransform = false
                touchable = if (heldCity == null) Touchable.childrenOnly else Touchable.disabled
                setPosition(tileX, tileY)
                setOrigin(size / 2f, size / 2f)
            }
            cityButton = CityButton(cityView, tileGroup)
            cityButtonWrapper!!.addActor(cityButton!!)
            addOwnedActor(cityButtonWrapper!!)
        }

        cityButton!!.update(DebugUtils.VISIBLE_MAP || heldCity != null || isViewable(viewingCiv))
    }

    override fun determineVisibility() {
        isVisible = cityButton != null && !isPutAway
    }
}
