package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.screens.basescreen.SafeAreaViewport
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.cityscreen.panels.CityLand
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildingTag
import com.unciv.ui.screens.worldscreen.worldmap.map3d.StillView
import com.unciv.ui.theme.PanelStyle
import kotlin.math.abs

/**
 *  What is behind everything: the city from nearby, or its land from above. Each is a still picture of the 3D world, or the flat map if that is off.
 *  Both pictures share one place in memory, so only one can be shown, and the last one stays until the next is ready.
 *
 *  @param onLand The land around the city was tapped, not one of its buildings
 *  @param onSwipe To the next city (1) or the previous one (-1)
 *  @param onBuilding The name over a building was tapped
 *  @param obstacles Where that name must not be
 */
internal class CityViews(
    private val cityScreen: CityScreen, private val style: PanelStyle,
    private val onLand: () -> Unit, private val onSwipe: (Int) -> Unit, private val onBuilding: (String) -> Unit,
    private val obstacles: () -> List<Actor>
) {
    private val city = cityScreen.cityView.getCity()
    private val picture = StillView.createOrNull(city.civ.gameInfo, city.getCenterTile())
    private val landPicture = picture?.let { StillView.createOrNull(city.civ.gameInfo, city.getCenterTile(), looksDown = true) }
    private val land = landPicture?.let { CityLand(cityScreen, it, ::removeOldPicture) }
    private val tag = Tag()
    private val free = Rectangle()
    private var isLandWanted = false

    val hasPicture get() = picture != null && !picture.hasFailed
    fun isOnPicture(building: String) = picture?.shows(building) == true
    fun canShow(building: String) = hasPicture && picture!!.canShow(building)

    fun addToStage() {
        if (picture == null) return
        val stage = cityScreen.stage
        val bounds = (stage.viewport as SafeAreaViewport).drawingBounds
        for (actor in listOfNotNull(picture, landPicture, land)) {
            actor.setBounds(bounds.x, bounds.y, bounds.width, bounds.height)
            actor.isVisible = false
            stage.addActor(actor)
        }
        picture.onFailure = { refresh() }
        landPicture?.onFailure = { refresh() }
        picture.addListener(object : ClickListener() {
            private var downX = 0f
            private var downY = 0f
            override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int): Boolean {
                if (pointer == 0) { downX = x; downY = y }
                return super.touchDown(event, x, y, pointer, button)
            }
            override fun clicked(event: InputEvent, x: Float, y: Float) {
                val dx = x - downX
                val dy = y - downY
                when {
                    abs(dx) > SWIPE && abs(dx) > 2 * abs(dy) -> onSwipe(if (dx < 0) 1 else -1)
                    abs(dx) > SLIP || abs(dy) > SLIP -> {}
                    else -> tapped(x, y)
                }
            }
        })
        stage.addActor(tag)
    }

    /** A wonder, a palace or a public building tells its name. Anywhere else it is about the land. */
    private fun tapped(x: Float, y: Float) {
        val name = picture!!.buildingsAt(x, y).firstOrNull()
        nameBuilding(name)
        if (name == null) onLand()
    }

    fun nameBuilding(name: String?) = tag.show(name)
    /** Puts one there that is not among those shown */
    fun showBuilding(name: String) { picture?.show(name) }

    /** @param free What nothing covers. The city, or all the land it can use, is put in the middle of it. */
    fun show(isLandWanted: Boolean, free: Rectangle) {
        val isSame = this.isLandWanted == isLandWanted && this.free == free
        this.isLandWanted = isLandWanted
        this.free.set(free)
        if (!hasPicture) {
            cityScreen.showMap(true)
            if (!isSame) cityScreen.centerMapIn(free)
            return
        }
        refresh()
    }

    private fun refresh() {
        val wanted = if (isLandWanted) landPicture else picture
        val other = if (isLandWanted) picture else landPicture
        if (wanted == null || wanted.hasFailed) {
            wanted?.isVisible = false
            other?.isVisible = false
        } else {
            if (isLandWanted) landPicture!!.centerIn(free, land!!.getRelevantTiles().map { it.zeroBasedIndex }) else picture!!.centerIn(free)
            if (!wanted.isVisible) {
                wanted.invalidate()
                wanted.isVisible = true
            }
        }
        removeOldPicture()
        if (isLandWanted) land?.place()
        cityScreen.showMap(picture?.isVisible != true && landPicture?.isVisible != true)
    }

    /** Has to be called in every frame, as nothing tells when a picture is ready */
    private fun removeOldPicture() {
        val wanted = if (isLandWanted) landPicture else picture
        val other = if (isLandWanted) picture else landPicture
        if (wanted?.isReady == true) {
            other?.isVisible = false
            // The first one after a game was loaded comes out too dark, as if the light was not there yet
            val game = System.identityHashCode(city.civ.gameInfo)
            if (retakenFor != game) {
                retakenFor = game
                wanted.invalidate()
            }
        }
        if (wanted?.isReady == false && wanted.isVisible) Gdx.graphics.requestRendering() // To look again
        land?.isVisible = isLandWanted && landPicture?.hasFailed == false && (landPicture.isReady || land.isVisible)
    }

    fun update(groups: List<CityTileGroup>) { land?.update(groups) }

    /** The place in memory of the pictures is only borrowed */
    fun onResume() {
        picture?.invalidate()
        landPicture?.invalidate()
    }

    /** The name of a building, over it on the [picture] */
    private inner class Tag : Group() {
        private var building: String? = null
        private val roof = Vector2()
        private val seen = Rectangle()

        fun show(name: String?) {
            building = name
            clearChildren()
            Gdx.graphics.requestRendering()
        }

        /** The picture may only be there after some frames */
        override fun act(delta: Float) {
            super.act(delta)
            val name = building ?: return
            if (isLandWanted || picture?.isVisible != true || !picture.findBuilding(name, seen, roof)) return clearChildren()
            if (!hasChildren()) {
                val tag = BuildingTag(picture.namesBeside(name), style.small)
                tag.touchable = Touchable.enabled
                tag.onClick { onBuilding(name) }
                addActor(tag)
            }
            val tag = children.first() as BuildingTag
            seen.setPosition(seen.x + picture.x, seen.y + picture.y)
            val taken = obstacles().filter { it.isVisible && it.stage != null }.map { Rectangle(it.x, it.y, it.width, it.height) }
            val others = picture.buildingsAround(name).onEach { it.setPosition(it.x + picture.x, it.y + picture.y) }
            tag.findRoom(seen, picture.x + roof.x, picture.y + roof.y, taken, others, free, 1f, roof)
            tag.setPosition(roof.x, roof.y)
        }
    }

    private companion object {
        /** Which game that has been done for */
        private var retakenFor = 0
        /** In stage units */
        const val SWIPE = 130f
        const val SLIP = 30f
    }
}
