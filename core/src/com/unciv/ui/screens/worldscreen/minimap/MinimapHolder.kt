package com.unciv.ui.screens.worldscreen.minimap

import com.unciv.ui.screens.worldscreen.status.TurnCluster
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
import com.unciv.ui.components.extensions.widenTouch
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
import com.unciv.utils.Display

class MinimapHolder(val mapHolder: WorldMapHolder) : OneActorActs() {
    private companion object {
        /** 44pt in total, mostly outside the minimap */
        const val defaultSize = 6
        const val maxSize = 30
        /** Border and background around the map itself */
        const val frame = 12f
        /** The lens button, or two chips with a lens in use */
        const val lensRoom = 215f
        /** The unit panel in landscape */
        const val unitPanelRoom = 360f
        /** Little beyond what is drawn, or taps meant for the map beside it are swallowed */
        const val RESIZE_OUTSIDE = 8f
        const val RESIZE_INSIDE = 48f
    }
    private val worldScreen = mapHolder.worldScreen
    private var minimapSize = Int.MIN_VALUE
    private var lastCutoutSetting = false
    lateinit var minimap: Minimap
    private lateinit var minimapStack: Stack
    private lateinit var minimapCell: Cell<Stack>

    /** Lens chips, shown to the left of the minimap */
    internal val lensBar = LensBar(worldScreen)

    /** The chips fade in and answer the finger */
    override val animated: Actor get() = lensBar

    /** On a phone the minimap may stay off the map until its chip, beside "Lenses", is tapped */
    val isBehindButton = GUI.isTouchPlatform && Display.isPhoneSized() &&
        worldScreen.game.settings.run { minimapBehindButton && showMinimap }
    private var overlay: MinimapOverlay? = null
    val isOpen get() = overlay != null
    private var shownCiv: Civilization? = null

    fun open() {
        val civ = shownCiv ?: return
        if (!isBehindButton || isOpen || !::minimapStack.isInitialized) return
        minimap.update(civ)
        isMapBlank = false
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        overlay = MinimapOverlay(worldScreen.stage, minimapStack, safeArea.x + safeArea.width - 4f,
            safeArea.y + TurnCluster.buttonTop + 6f, ::close)
        mapHolder.onViewportChanged()
    }

    fun close() {
        overlay?.remove()
        overlay = null
    }

    /** Whether the holder goes above the turn button, see [LensBar.isRaised] */
    fun isLensBarRaised() = lensBar.isRaised()

    private fun rebuildIfSizeChanged(civInfo: Civilization) {
        // For Spectator should not restrict minimap
        val civ: Civilization? = civInfo.takeUnless { GUI.getWorldScreen().selectedGameView.spectatorMode }
        val newMinimapSize = worldScreen.game.settings.minimapSize
        val cutoutSetting = worldScreen.game.settings.androidCutout
        if (newMinimapSize == minimapSize && civ?.exploredRegion?.shouldUpdateMinimap() != true && cutoutSetting == lastCutoutSetting) return
        lastCutoutSetting = cutoutSetting
        minimapSize = newMinimapSize
        rebuild(civ)
        isMapBlank = true
        // The new minimap's view frame is not placed until it hears about the viewport
        mapHolder.onViewportChanged()
    }

    private fun rebuild(civInfo: Civilization?) {
        close()
        this.clear()
        if (::minimap.isInitialized) minimap.dispose()
        minimap = Minimap(mapHolder, minimapSize, civInfo)
        val fitting = largestFitting()
        // Opened on top of the map it can be as large as there is room for
        if (minimapSize > fitting || isBehindButton && minimapSize < fitting) {
            minimap.dispose()
            minimap = Minimap(mapHolder, fitting, civInfo)
        }
        val wrappedMinimap = getWrappedMinimap()
        add(lensBar).bottom().padRight(5f)

        val stack = Stack()
        stack.add(wrappedMinimap)
        // A small glyph on touch, it shouldn't cover a small map
        if (!isBehindButton) {
            val handleSize = if (GUI.isTouchPlatform) 12f else 20f
            stack.addInTable(getCornerHandleIcon()).size(handleSize).pad(if (GUI.isTouchPlatform) 3f else 8f).top().left()
            val alignment = if (worldScreen.game.settings.androidCutout) Align.topRight else Align.bottomRight
            stack.addInTable(getMaximizeToggleButton(civInfo, alignment)).size(40f).align(alignment) // more click area
        }
        minimapCell = add(stack).bottom()
        // The cell stays for when it steps aside, the map waits for [open]
        if (isBehindButton) minimapCell.setActor<Stack>(null)

        pack()
        if (stage != null) {
            val safeArea = worldScreen.safeAreaBoundsInWorld()
            x = safeArea.x + safeArea.width - width
            y = safeArea.y
        }

        minimapStack = stack
        if (!isBehindButton) addListener(ResizeDragListener(civInfo))
    }

    /** Call when the screen it belongs to is gone for good */
    fun dispose() {
        if (::minimap.isInitialized) minimap.dispose()
    }

    private fun rebuildAndUpdateMap(civInfo: Civilization?) {
        InputDisabling.withInputDisabled {
            rebuild(civInfo) // re-create views
            civInfo?.let { minimap.update(it) } // update map
            minimap.mapHolder.onViewportChanged() // update scroll position
            // The new one was placed in the corner: the screen puts it clear of the turn button again
            worldScreen.shouldUpdate = true
        }
    }

    /** Each tap on the arrows: the next of three sizes, up to the largest that fits. It is remembered. */
    private fun getMaximizeToggleButton(civInfo: Civilization?, alignment: Int): Actor {
        val largest = largestFitting()
        val small = minOf(defaultSize, largest)
        val sizes = listOf(small, (small + largest) / 2, largest).distinct()
        val toggle = fun() {
            val next = sizes.firstOrNull { it > minimapSize } ?: sizes.first()
            worldScreen.game.settings.minimapSize = next
            minimapSize = next
            rebuildAndUpdateMap(civInfo)
        }

        val table = Table()
        if (shouldShowMapButtons()) {
            // table provides larger click area. we want the resize icon to be small to not cover the map
            val name = if (minimapSize >= largest) "Reduce" else "Increase"
            val image = ImageGetter.getImage("OtherIcons/$name")
            table.add(image).expand().size(20f).pad(8f).align(alignment)
            table.touchable = Touchable.enabled
            table.onActivation(toggle)
            table.setSize(40f, 40f) // as its cell will be, so the wider touch area is placed by it
            table.widenTouch(shiftX = -16f, shiftY = if (Align.isTop(alignment)) -16f else 16f)
        } else {
            // map is really small: use whole MinimapHolder as click area to enlarge it
            table.isVisible = false
            minimap.touchable = Touchable.disabled
            touchable = Touchable.enabled
            onActivation(toggle)
        }
        return table
    }

    /** The room beside the lens button and whatever else has its place on that row: on a phone the minimap may not
     *  push them off the screen or onto each other */
    private fun roomForMinimap(): Vector2 {
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        if (!GUI.isTouchPlatform) return Vector2(safeArea.width, safeArea.height)
        if (isBehindButton) return if (safeArea.height > safeArea.width) Vector2(safeArea.width - 16f, safeArea.height * 0.45f)
            else Vector2(safeArea.width * 0.5f, safeArea.height * 0.65f)
        val isUpright = safeArea.height > safeArea.width
        val beside = if (isUpright) lensRoom else lensRoom + TurnCluster.width + unitPanelRoom
        return Vector2(safeArea.width - beside, safeArea.height * if (isUpright) 0.4f else 0.6f)
    }

    private fun largestFitting(): Int {
        val room = roomForMinimap()
        return (maxSize downTo 0).firstOrNull { minimap.sizeFor(it).let { size -> size.x + frame <= room.x && size.y + frame <= room.y } } ?: 0
    }

    private fun getCornerHandleIcon(): Image {
        return ImageGetter.getImage("OtherIcons/Corner").apply {
            touchable = Touchable.disabled
            isVisible = shouldShowMapButtons()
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

    private var isMapBlank = true

    /** @param isMapStale Whether the map in it has to be drawn again, which takes a while on big maps, or only the rest may have changed */
    fun update(civInfo: Civilization, isMapStale: Boolean = true) {
        rebuildIfSizeChanged(civInfo)
        val showMinimap = UncivGame.Current.settings.showMinimap
        // On touch the lens chips are here too, and are wanted without the map
        isVisible = showMinimap || GUI.isTouchPlatform
        if (isVisible) {
            shownCiv = civInfo
            if (showMinimap && (!isBehindButton || isOpen)) {
                if (isMapStale || isMapBlank) {
                    minimap.update(civInfo)
                    isMapBlank = false
                }
            } else if (isMapStale) isMapBlank = true // Drawn when it is opened
            if (!showMinimap) close()
            // An enlarged minimap steps aside for the lens chips rather than let them cover the unit panel
            val stepAside = !showMinimap || isBehindButton ||
                GUI.isTouchPlatform && lensBar.isExpanded && !lensBar.fitsBeside(minimapStack.prefWidth)
            val wasAside = minimapCell.actor == null
            if (stepAside != wasAside) minimapCell.setActor<Stack>(if (stepAside) null else minimapStack)
            val openMinimap = if (isBehindButton && showMinimap) ::open else null
            if (lensBar.update(if (stepAside) 0f else minimapStack.prefWidth, openMinimap) || stepAside != wasAside) pack()
        }
    }

    // For debugging purposes
    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)

    /**
     *  On touch, the resize corner: a square around the handle, mostly on the minimap's frame and corner. [point] is in the minimap stack's coordinates.
     */
    private fun isResizeCorner(point: Vector2) =
        point.x in -RESIZE_OUTSIDE..RESIZE_INSIDE &&
        point.y in (minimapStack.height - RESIZE_INSIDE)..(minimapStack.height + RESIZE_OUTSIDE)

    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? {
        // The corner reaches beyond the holder's own bounds
        if (GUI.isTouchPlatform && isVisible && shouldShowMapButtons()
                && isResizeCorner(Vector2(x - minimapCell.actorX, y - minimapCell.actorY))
                && minimapCell.actor != null && !worldScreen.isOnCityName(localToStageCoordinates(Vector2(x, y))))
            return this
        return super.hit(x, y, touchable)
    }

    /** What shows of the minimap, frame included, or `null` while it has stepped aside */
    internal fun getFrame(): Actor? = if (::minimapCell.isInitialized) minimapCell.actor else null

    inner class ResizeDragListener(val civInfo: Civilization?): DragListener() {
        private var dragged = false
        private val start = Vector2()
        private val startSize = Vector2()

        override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int): Boolean {
            if (GUI.isTouchPlatform && !isResizeCorner(minimapStack.stageToLocalCoordinates(Vector2(event.stageX, event.stageY))))
                return false
            dragged = false
            start.set(event.stageX, event.stageY)
            startSize.set(minimap.width, minimap.height)
            return super.touchDown(event, x, y, pointer, button)
        }

        override fun touchDragged(event: InputEvent, x: Float, y: Float, pointer: Int) {
            super.touchDragged(event, x, y, pointer)
            if (!isDragging)
                return
            dragged = true
            // The size follows the finger: what it was, plus how far the corner was pulled out
            val newMinimapSize = minOf(largestFitting(), minimap.getNearestMinimapSize(
                startSize.x + start.x - event.stageX, startSize.y + event.stageY - start.y))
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
