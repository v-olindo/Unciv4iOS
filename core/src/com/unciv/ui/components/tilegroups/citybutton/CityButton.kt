package com.unciv.ui.components.tilegroups.citybutton

import kotlin.math.sqrt
import com.badlogic.gdx.math.MathUtils
import kotlin.math.abs
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.ui.components.extensions.center
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.components.tilegroups.TileGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.worldscreen.centerAside
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityReligionInfoTable
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.view.ForeignCityView
import com.unciv.ui.screens.diplomacyscreen.DiplomacyScreen
import yairm210.purity.annotations.Readonly

/**
 *  The city "button" with decorations on the WorldScreen map.
 *  - Manages moving down when selected ([moveButtonDown], [moveButtonUp]).
 *  - Does not include the garrison / air unit list when the city is selected.
 *
 *  Top to bottom:
 *  - [AirUnitTable] (if there are any)
 *  - [DefenceTable]
 *  - [CityTable]
 *  - [InfluenceTable] (city-states only)
 *  - [StatusTable]
 *  Floating:
 *  - Health bar (if damaged and viewable), positioned just inside the upper border of [CityTable]
 *  - Hidden unit markers (as little triangles just below [CityTable])
 */
class CityButton(val foreignCityView: ForeignCityView, private val tileGroup: TileGroup) : Table(BaseScreen.skin) {
    companion object {
        private val HEALTH_OUTLINE = Color(1f, 0.96f, 0.86f, 1f)
        val ColorConstruction: Color = Color.valueOf("#C48C3E")
        val ColorGrowth: Color = Color.valueOf("#82E14E")
    }

    init {
        touchable = Touchable.disabled // setButtonActions will override this
    }

    private lateinit var cityTable: CityTable

    private val listOfHiddenUnitMarkers: MutableList<Actor> = mutableListOf()
    private var isButtonMoved = false

    /** On touch devices the button stays put, so that a second tap in the same place opens the city.
     *  [isButtonMoved] then only records that it was tapped once. */
    private val isShiftedDown get() = isButtonMoved && !staysInPlace
    private val staysInPlace get() = GUI.isTouchPlatform || tileGroup.layerCityButton.staysInPlace
    private var isViewable = true

    val viewingPlayer = foreignCityView.getViewingCiv()

    @Readonly private fun belongsToViewingCiv() = foreignCityView.isOwnedByViewer()

    fun update(isCityViewable: Boolean) {
        val selectedPlayer = foreignCityView.getViewingCiv()
        isViewable = isCityViewable

        clear()
        setButtonActions()

        // Top-to-bottom layout

        // If any air units in the city - add number indicator
        val visibleAirUnits = tileGroup.tileView.getVisibleUnits().filter { it.isAirUnit() }
        val airUnits = if (isCityViewable && visibleAirUnits.isNotEmpty()) AirUnitTable(foreignCityView, visibleAirUnits.size) else null
        val defence = DefenceTable(foreignCityView, selectedPlayer)
        if (airUnits != null && tileGroup.layerCityButton.staysInPlace) {
            // On the 3D map units stand right behind the button, so it should not tower up. The strength stays in the middle.
            val badges = Table()
            badges.add().width(airUnits.prefWidth).padRight(4f)
            badges.add(defence).bottom()
            badges.add(airUnits).padLeft(4f).padBottom(1f)
            add(badges).row()
        } else {
            if (airUnits != null) add(airUnits).padBottom(5f).row()
            // Add City strength table
            add(defence).row()
        }

        // Add City main table: pop, name, religion, construction, nation icon
        cityTable = CityTable(foreignCityView)
        add(cityTable).row()

        // If city state - add influence bar
        if (foreignCityView.isCityState() && foreignCityView.civKnows(selectedPlayer)) {
            val diplomacyManager = foreignCityView.getDiplomacyManagerWith(selectedPlayer)!!
            add(InfluenceTable(diplomacyManager.getInfluence(), diplomacyManager.relationshipLevel())).padTop(1f).row()
        }

        // Add statuses: connection, resistance, puppet, raze, WLTKD
        add(StatusTable(foreignCityView)).padTop(3f)

        pack()

        updateHealthBar()

        setOrigin(Align.center)
        // Where it has slid to it stays, or it would be under a button again, and all that is worked out from [slid] would be wrong
        centerAside(this, tileGroup.width, slid)
        addLeader()

        updateHiddenUnitMarkers(isCityViewable)
    }

    private var healthBar: Actor? = null

    /** If city damaged - add health bar */
    internal fun updateHealthBar() {
        healthBar?.remove()
        healthBar = null
        val health = tileGroup.layerCityButton.heldHealth ?: foreignCityView.getHealth()
        if (!isViewable || health >= foreignCityView.getMaxHealth()) return
        val bar = ImageGetter.getHealthBar(health.toFloat(), foreignCityView.getMaxHealth().toFloat(), 100f, 5f)
        // Its own light outline around the dark track, or red would be lost on the button of a red nation
        val newBar = Table()
        newBar.background = ImageGetter.getWhiteDotDrawable().tint(HEALTH_OUTLINE)
        newBar.add(bar).pad(1f)
        newBar.pack()
        addActor(newBar)
        newBar.center(this)
        newBar.y = cityTable.y + cityTable.height - newBar.height / 2 - 1f // on the rim, clear of the name
        healthBar = newBar
    }

    private enum class HiddenUnitMarkerPosition {Left, Center, Right}

    private fun updateHiddenUnitMarkers(isCityViewable: Boolean) {
        // remove obsolete markers
        for (marker in listOfHiddenUnitMarkers)
            cityTable.removeActor(marker)
        listOfHiddenUnitMarkers.clear()

        if (!isCityViewable) return

        // detect civilian in the city center
        if (!isShiftedDown && (tileGroup.tileView.civilianUnit != null))
            insertHiddenUnitMarker(HiddenUnitMarkerPosition.Center)

        for (neighbor in tileGroup.tileView.getVisibleNeighbors()) {
            val direction = tileGroup.tileView.position().minus(neighbor.position())

            if (isShiftedDown) {
                when {
                    // detect civilian left-below the city
                    (neighbor.civilianUnit != null) && direction.x == 0 && direction.eq(0, 1) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Left)
                    // detect military under the city
                    neighbor.militaryUnit != null && direction.eq(1, 1) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Center)
                    // detect civilian right-below the city
                    (neighbor.civilianUnit != null) && direction.eq(1, 0) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Right)
                }
            } else if (neighbor.militaryUnit != null) {
                when {
                    // detect military left from the city
                    direction.eq(0, 1) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Left)
                    // detect military right from the city
                    direction.eq(1, 0) ->
                        insertHiddenUnitMarker(HiddenUnitMarkerPosition.Right)
                }
            }
        }
    }

    private fun insertHiddenUnitMarker(pos: HiddenUnitMarkerPosition) {
        // center of the city button +/- size of the 1.5 tiles
        val positionX = cityTable.width / 2 + (pos.ordinal - 1) * 60f

        val indicator = ImageGetter.getTriangle().apply {
            color = foreignCityView.getCivInnerColor()
            setSize(12f, 8f)
            setOrigin(Align.center)
            if (!isShiftedDown) {
                rotation = 180f
                setPosition(positionX - width / 2, -height)
            } else
                setPosition(positionX - width / 2, -height) // height compensation because of asymmetrical icon
        }
        cityTable.addActor(indicator)
        listOfHiddenUnitMarkers.add(indicator)
    }

    private fun setButtonActions() {
        val unitTable = GUI.getUnitTable()

        // So you can click anywhere on the button to go to the city
        touchable = Touchable.childrenOnly

        fun enterCityOrInfoPopup() {
            // second tap on the button will go to the city screen
            // if this city belongs to you and you are not iterating though the air units
            val cityView = foreignCityView.tryGetCityView()
            val isIteratingUnits = tileGroup.tileView.getVisibleUnits().none { it == unitTable.selectedUnit }
            if (cityView != null && isIteratingUnits) {
                GUI.pushScreen{ CityScreen(cityView) }
            }
            else if (foreignCityView.isKnownTo(viewingPlayer))
                foreignCityInfoPopup()
        }

        onClick {
            // Touch: our own city opens when tapped while selected. This runs before the map selects it,
            // and the unit picker over the tile gives access to units there.
            if (GUI.isTouchPlatform && belongsToViewingCiv()) {
                val cityView = foreignCityView.tryGetCityView()
                if (unitTable.selectedCity == foreignCityView && cityView != null)
                    GUI.pushScreen{ CityScreen(cityView) }
                else moveButtonDown()
                return@onClick
            }
            // clicking swings the button a little down to allow selection of units there.
            // this also allows to target selected units to move to the city tile from elsewhere.
            if (isButtonMoved) {
                enterCityOrInfoPopup()
            } else {
                moveButtonDown()
                if ((unitTable.selectedUnit == null || !unitTable.selectedUnit!!.hasMovement()) && belongsToViewingCiv())
                    unitTable.citySelected(foreignCityView)
            }
        }
        onRightClick(action = ::enterCityOrInfoPopup)

        // when deselected, move city button to its original position
        if (unitTable.selectedCity != foreignCityView && unitTable.selectedUnit?.getTile() != foreignCityView.getCenterTile() && unitTable.selectedSpy == null)
            moveButtonUp()
    }

    /** How far the button stands from its city's spot, in its parent's units, see [slideTo] */
    val slid = Vector2()
    private var leader: Actor? = null

    /** There is no place where the name could be read whole: then it is not shown at all, and takes no taps */
    var isCrowdedOut = false
    /** While the name of one of its buildings is shown, which may lie over it */
    var isDimmed = false

    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? =
        if (isCrowdedOut) null else super.hit(x, y, touchable)

    /** What says where a plate that stands aside belongs: a line to the city, or only an arrow pointing to it */
    enum class Tether { Line, Arrow }

    private var tether = Tether.Line

    /** Stands aside from its city, clear of a fixed button */
    fun slideTo(x: Float, y: Float, tether: Tether = Tether.Line): Boolean {
        if (slid.epsilonEquals(x, y, 0.5f) && this.tether == tether) return false
        moveBy(x - slid.x, y - slid.y)
        slid.set(x, y)
        this.tether = tether
        addLeader()
        return true
    }

    private fun addLeader() {
        leader?.remove()
        leader = null
        if (slid.isZero) return
        val (x, y) = slid.x to slid.y
        // From the edge of the plate, not across the name, to the city: a button's height under where the plate stood
        val towardsX = -x / scaleX
        val towardsY = -y / scaleY - height
        val edge = minOf(width / 2 / maxOf(abs(towardsX), 1f), height / 2 / maxOf(abs(towardsY), 1f))
        if (edge >= 1f) return // the city is still behind the plate
        val line = Group()
        line.touchable = Touchable.disabled
        val color = foreignCityView.owningCiv().getOuterColor().cpy()
        val fromX = width / 2 + towardsX * edge
        val fromY = height / 2 + towardsY * edge
        if (tether == Tether.Arrow) {
            // Just outside the plate. The arrow of the image points left.
            val angle = MathUtils.atan2(towardsY, towardsX) * MathUtils.radiansToDegrees
            val length = sqrt(towardsX * towardsX + towardsY * towardsY)
            // In the plate's two colors, so that one of them shows on any ground
            for ((size, tint) in listOf(24f to foreignCityView.owningCiv().getInnerColor().cpy(), 16f to color)) {
                val arrow = ImageGetter.getImage("OtherIcons/BackArrow")
                arrow.setSize(size, size)
                arrow.setOrigin(Align.center)
                arrow.rotation = angle + 180f
                arrow.color = tint
                arrow.setPosition(fromX + towardsX / length * 13f, fromY + towardsY / length * 13f, Align.center)
                line.addActor(arrow)
            }
        } else {
            // Thin and faint, in the plate's own color: it says whose plate this is, and nothing else
            color.a = 0.8f
            val endX = width / 2 + towardsX
            val endY = height / 2 + towardsY
            line.addActor(ImageGetter.getLine(fromX, fromY, endX, endY, 4f).apply { this.color = color })
            line.addActor(ImageGetter.getCircle(color, 9f).apply { setPosition(endX, endY, Align.center) })
        }
        addActor(line)
        leader = line
    }

    fun moveButtonDown() {
        if (isButtonMoved)
            return
        if (staysInPlace) {
            isButtonMoved = true
            return
        }
        val moveButtonAction = Actions.sequence(
            Actions.moveTo(tileGroup.x, tileGroup.y - height, 0.4f, Interpolation.swingOut),
            Actions.run {
                isButtonMoved = true
                updateHiddenUnitMarkers(isViewable)
            }
        )
        parent.addAction(moveButtonAction) // Move the whole cityButtonLayerGroup down, so the CityButton remains clickable
    }

    fun moveButtonUp() {
        if (!isButtonMoved)
            return
        if (staysInPlace) {
            isButtonMoved = false
            return
        }
        val moveButtonAction = Actions.sequence(
            Actions.moveTo(tileGroup.x, tileGroup.y, 0.4f, Interpolation.sine),
            Actions.run {
                isButtonMoved = false
                updateHiddenUnitMarkers(isViewable)
            }
        )
        parent.addAction(moveButtonAction)
    }

    private fun foreignCityInfoPopup() {
        fun openDiplomacy() = GUI.pushScreen{ 
            DiplomacyScreen(foreignCityView.gameView.civView, foreignCityView.owningCiv())
        }

        val espionageVisible = foreignCityView.isEspionageEnabled()
                && foreignCityView.spyIsSetUpAtCity(viewingPlayer)
        val espionageCityView = if (espionageVisible) foreignCityView.tryGetCityView() else null

        // If there's nothing to display cuz no Religion - skip popup
        if (!foreignCityView.isReligionEnabled() && !espionageVisible) return openDiplomacy()

        val popup = Popup(GUI.getWorldScreen()).apply {
            name = "ForeignCityInfoPopup"
            add(CityTable(foreignCityView, true)).fillX().padBottom(5f).colspan(3).row()
            if (foreignCityView.isReligionEnabled())
                add(CityReligionInfoTable(foreignCityView, true)).colspan(3).row()
            addOKButton("Diplomacy") { openDiplomacy() }
            if (espionageCityView != null) addButton("View") { GUI.pushScreen{
                CityScreen(espionageCityView)
            } }
            add().expandX()
            addCloseButton {
                GUI.getWorldScreen().run { nextTurnButton.update() }
            }
        }
        popup.open()
    }

    override fun draw(batch: Batch?, parentAlpha: Float) {
        if (!isCrowdedOut) super.draw(batch, if (isDimmed) parentAlpha * 0.3f else parentAlpha)
    }

    override fun act(delta: Float) {
        return // actions should only be for the CityButtonLayerGroup
    }
}
