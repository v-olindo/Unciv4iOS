package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Cell
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Stack
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.utils.DragListener
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.ui.components.InputDisabling
import com.unciv.ui.components.extensions.addInTable
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.lens.LensBar
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapHolder

class MinimapHolder(val mapHolder: WorldMapHolder) : Table() {
    private companion object {
        const val RESIZE_CORNER = 72f
    }
    private val worldScreen = mapHolder.worldScreen
    private var minimapSize = Int.MIN_VALUE
    private var maximized = false
    private var lastCutoutSetting = false
    lateinit var minimap: Minimap
    private lateinit var minimapStack: Stack
    private lateinit var minimapCell: Cell<Stack>

    /** Lens chips, shown to the left of the minimap */
    internal val lensBar = LensBar(worldScreen)

    private fun rebuildIfSizeChanged(civInfo: Civilization) {
        // For Spectator should not restrict minimap
        val civ: Civilization? = civInfo.takeUnless { GUI.getWorldScreen().selectedGameView.spectatorMode }
        val newMinimapSize = worldScreen.game.settings.minimapSize
        val cutoutSetting = worldScreen.game.settings.androidCutout
        if (newMinimapSize == minimapSize && civ?.exploredRegion?.shouldUpdateMinimap() != true && cutoutSetting == lastCutoutSetting) return
        lastCutoutSetting = cutoutSetting
        minimapSize = newMinimapSize
        maximized = false
        rebuild(civ)
        // The new minimap's view frame is not placed until it hears about the viewport
        mapHolder.onViewportChanged()
    }

    private fun rebuild(civInfo: Civilization?) {
        this.clear()
        minimap = Minimap(mapHolder, minimapSize, civInfo)
        val wrappedMinimap = getWrappedMinimap()
        add(lensBar).bottom().padRight(5f)

        val stack = Stack()
        stack.add(wrappedMinimap)
        stack.addInTable(getCornerHandleIcon()).size(20f).pad(8f).top().left()
        val alignment = if (worldScreen.game.settings.androidCutout) Align.topRight else Align.bottomRight
        stack.addInTable(getMaximizeToggleButton(civInfo, alignment)).size(40f).align(alignment) // more click area
        minimapCell = add(stack).bottom()

        pack()
        if (stage != null) {
            val safeArea = worldScreen.safeAreaBoundsInWorld()
            x = safeArea.x + safeArea.width - width
            y = safeArea.y
        }

        minimapStack = stack
        addListener(ResizeDragListener(civInfo))
    }

    private fun rebuildAndUpdateMap(civInfo: Civilization?) {
        InputDisabling.withInputDisabled {
            rebuild(civInfo) // re-create views
            civInfo?.let { minimap.update(it) } // update map
            minimap.mapHolder.onViewportChanged() // update scroll position
        }
    }

    private fun getMaximizeToggleButton(civInfo: Civilization?, alignment: Int): Actor {

        // when maximized, collapse map when a location was clicked
        if (maximized) {
            minimap.onClick { maximized = false }
        }

        val toggle = fun() {
            maximized = !maximized
            minimapSize = if (maximized && stage!=null) {
                minimap.getClosestMinimapSize(Vector2(stage.width, stage.height), touchInside = true)
            } else {
                worldScreen.game.settings.minimapSize
            }
            rebuildAndUpdateMap(civInfo)
        }

        val table = Table()
        if (shouldShowMapButtons()) {
            // table provides larger click area. we want the resize icon to be small to not cover the map
            val name = if (maximized) "Reduce" else "Increase"
            val image = ImageGetter.getImage("OtherIcons/$name")
            table.add(image).expand().size(20f).pad(8f).align(alignment)
            table.touchable = Touchable.enabled
            table.onActivation(toggle)
        } else {
            // map is really small: use whole MinimapHolder as click area to maximize map
            table.isVisible = false
            minimap.touchable = Touchable.disabled
            touchable = Touchable.enabled
            onActivation(toggle)
        }
        return table
    }

    private fun getCornerHandleIcon(): Image {
        return ImageGetter.getImage("OtherIcons/Corner").apply {
            touchable = Touchable.disabled
            isVisible = !maximized && shouldShowMapButtons()
        }
    }

    private fun shouldShowMapButtons() = minimapSize > 0 &&
        (minimap.width > 100f || minimap.height > 100f)

    private fun getWrappedMinimap(): Table {
        val internalMinimapWrapper = Table()
        internalMinimapWrapper.add(minimap)

        internalMinimapWrapper.background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/Minimap/Background",
            tintColor = Color.GRAY
        )
        internalMinimapWrapper.pack()

        val externalMinimapWrapper = Table()
        externalMinimapWrapper.add(internalMinimapWrapper).pad(5f)
        externalMinimapWrapper.background = BaseScreen.skinStrings.getUiBackground(
            "WorldScreen/Minimap/Border",
            tintColor = Color.WHITE
        )
        externalMinimapWrapper.pack()

        return externalMinimapWrapper
    }

    fun update(civInfo: Civilization) {
        rebuildIfSizeChanged(civInfo)
        isVisible = UncivGame.Current.settings.showMinimap
        if (isVisible) {
            minimap.update(civInfo)
            // An enlarged minimap steps aside for the lens chips rather than let them cover the unit panel
            val stepAside = GUI.isTouchPlatform && lensBar.isExpanded && !lensBar.fitsBeside(minimapStack.prefWidth)
            val wasAside = minimapCell.actor == null
            if (stepAside != wasAside) minimapCell.setActor<Stack>(if (stepAside) null else minimapStack)
            if (lensBar.update(otherWidth = if (stepAside) 0f else minimapStack.prefWidth) || stepAside != wasAside) pack()
        }
    }

    // For debugging purposes
    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? = super.hit(x, y, touchable)
    override fun act(delta: Float){} // No actions

    inner class ResizeDragListener(val civInfo: Civilization?): DragListener() {
        private var dragged = false

        /** On touch only the corner with the handle resizes (44pt), a drag on the map itself moves the view */
        override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int): Boolean {
            if (GUI.isTouchPlatform) {
                val point = minimapStack.stageToLocalCoordinates(Vector2(event.stageX, event.stageY))
                if (point.x !in 0f..RESIZE_CORNER || point.y !in (minimapStack.height - RESIZE_CORNER)..minimapStack.height)
                    return false
            }
            dragged = false
            return super.touchDown(event, x, y, pointer, button)
        }

        override fun touchDragged(event: InputEvent, x: Float, y: Float, pointer: Int) {
            super.touchDragged(event, x, y, pointer)
            if (!isDragging || maximized)
                return
            dragged = true
            val targetSize = Vector2(stage.width - event.stageX, event.stageY)
            val newMinimapSize = minimap.getClosestMinimapSize(targetSize) 
            if (newMinimapSize == minimapSize) return
            
            minimapSize = newMinimapSize
            rebuildAndUpdateMap(civInfo)
        }
        override fun touchUp(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int) {
            super.touchUp(event, x, y, pointer, button)
            if (dragged) {
                worldScreen.game.settings.minimapSize = minimapSize
                GUI.setUpdateWorldOnNextRender() // full update
            }
        }
    }
}
