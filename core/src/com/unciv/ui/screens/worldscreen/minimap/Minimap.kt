package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.unciv.GUI
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.ui.components.NonTransformGroup
import com.unciv.ui.components.input.UncivActorGestureListener
import com.unciv.ui.images.ClippingImage
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapHolder
import yairm210.purity.annotations.Readonly
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sqrt

class TileLayerGroup: NonTransformGroup(){
    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
}

class Minimap(val mapHolder: WorldMapHolder, minimapSize: Int, private val civInfo: Civilization?) : NonTransformGroup() {
    private val tileLayer = TileLayerGroup()
    private val borderLayer = NonTransformGroup()
    private val cityLayer = NonTransformGroup()
            
    private val minimapTiles: List<MinimapTile>
    private val scrollPositionIndicators: List<ClippingImage>
    /** One per entry of [scrollPositionIndicators], used instead of it for the 3D map */
    private val viewFrames: List<MinimapViewFrame>

    private var tileSize = 0f
    private var tileMapWidth = 0f
    private var tileMapHeight = 0f
    private val minFrameSize = 8f

    init {
        // Set fixed minimap size
        val stageMinimapSize = calcMinimapSize(minimapSize)
        setSize(stageMinimapSize.x, stageMinimapSize.y)

        // Calculate max tileSize to fit in mimimap
        tileSize = calcTileSize(stageMinimapSize)
        minimapTiles = createMinimapTiles(tileSize)

        val tileExtension = MinimapTileUtil.spreadOutMinimapTiles(tileLayer, minimapTiles, tileSize)
        // there are tiles "below the zero",
        // so we zero out the starting position of the whole board so they will be displayed as well
        tileLayer.setSize(width, height)

        // Center tiles in minimap holder
        tileMapWidth = tileExtension.width
        tileMapHeight = tileExtension.height
        val padX =
                (stageMinimapSize.x - tileMapWidth) * 0.5f - (tileExtension.x)
        val padY =
                (stageMinimapSize.y - tileMapHeight) * 0.5f - (tileExtension.y)
        for (group in tileLayer.children) {
            group.moveBy(padX, padY)
        }


        addActor(tileLayer)
        addActor(borderLayer)
        addActor(cityLayer)
        
        val scrollIndicatorLayer = Group().apply { touchable = Touchable.disabled } // Do not block!
        scrollIndicatorLayer.setSize(width, height)
        scrollPositionIndicators = createScrollPositionIndicators()
        scrollPositionIndicators.forEach(scrollIndicatorLayer::addActor)
        viewFrames = List(scrollPositionIndicators.size) { MinimapViewFrame() }
        viewFrames.forEach { it.isVisible = false; scrollIndicatorLayer.addActor(it) }
        addActor(scrollIndicatorLayer)

        mapHolder.onViewportChangedListener = ::updateScrollPosition
        addClickListener()
    }

    @Readonly
    private fun calcTileSize(minimapSize: Vector2): Float {
        val height: Float
        val width: Float
        val mapParameters = mapHolder.tileMap.mapParameters

        if (civInfo != null) {
            height = civInfo.exploredRegion.getHeight().toFloat()
            width = civInfo.exploredRegion.getWidth().toFloat()
        } else {
            if (mapParameters.shape != MapShape.rectangular) {
                val diameter = mapParameters.mapSize.radius * 2f + 1f
                height = diameter
                width = diameter
            } else {
                height = mapParameters.mapSize.height.toFloat()
                width = mapParameters.mapSize.width.toFloat()
            }
        }

        val result =
                min(
                    minimapSize.y / (height + 1.5f) / sqrt(3f) * 4f, // 1.5 - padding, hex height = sqrt(3) / 2 * d / 2 -> d = height / sqrt(3) * 2 * 2
                    minimapSize.x / (width + 0.5f) / 0.75f // 0.5 - padding, hex width = 0.75 * d -> d = width / 0.75
                )

        return result
    }

    private fun calcMinTileSize(minimapSize: Int): Float {
        // Support rectangular maps with extreme aspect ratios by scaling to the larger coordinate with a slight weighting to make the bounding box 4:3
        val effectiveRadius =
                with(mapHolder.tileMap.mapParameters) {
                    if (shape != MapShape.rectangular) mapSize.radius
                    else max(
                        mapSize.height,
                        mapSize.width * 3 / 4
                    ) * MapSize.Huge.radius / MapSize.Huge.height
                }

        val mapSizePercent = if (minimapSize < 22) minimapSize + 9 else minimapSize * 5 - 75
        val smallerWorldDimension = mapHolder.worldScreen.stage.let { min(it.width, it.height) }
        return smallerWorldDimension * mapSizePercent / 100 / effectiveRadius
    }

    /**
     * Returns the closest mini map size for [targetSize] in pixels.
     * If [touchInside], the minimap is kept within [targetSize],
     * otherwise the minimap touches [targetSize] from outside.
     */
    fun getClosestMinimapSize(targetSize: Vector2, touchInside: Boolean = false): Int {
        val max = 30
        for (size in 0..max) {
            val calculatedSize = calcMinimapSize(size)
            if (touchInside && (calculatedSize.x > targetSize.x || calculatedSize.y > targetSize.y)) {
                return (size - 1).coerceIn(0, max)
            }
            if (!touchInside && calculatedSize.x > targetSize.x && calculatedSize.y > targetSize.y) {
                return size
            }
        }
        return max
    }
    
    /** The size setting whose minimap is closest to [width] x [height] */
    fun getNearestMinimapSize(width: Float, height: Float): Int = (0..30).minBy {
        val size = calcMinimapSize(it)
        abs(size.x - width) + abs(size.y - height)
    }

    private fun calcMinimapSize(minimapSize: Int): Vector2 {
        val minimapTileSize = calcMinTileSize(minimapSize)
        var height: Float
        var width: Float
        val mapParameters = mapHolder.tileMap.mapParameters

        if (mapParameters.shape != MapShape.rectangular) {
            val diameter = mapParameters.mapSize.radius * 2f + 1f
            height = diameter
            width = diameter
        } else {
            height = mapParameters.mapSize.height.toFloat()
            width = mapParameters.mapSize.width.toFloat()
        }

        // hex height = sqrt(3) / 2 * d / 2, number of rows = mapDiameter * 2
        height *= minimapTileSize * sqrt(3f) * 0.5f
        // hex width = 0.75 * d
        width = if (mapParameters.worldWrap)    (width - 1f) * minimapTileSize * 0.75f
                else                            width * minimapTileSize * 0.75f

        return Vector2(width, height)
    }

    private fun createScrollPositionIndicators(): List<ClippingImage> {
        // If we are continuous scrolling (world wrap), add another 2 scrollPositionIndicators which
        // get drawn at proper offsets to simulate looping
        val indicatorAmount = if (mapHolder.continuousScrollingX) 3 else 1

        return List(indicatorAmount, init = {
            val indicator = ClippingImage(ImageGetter.getDrawable("OtherIcons/Camera"))
            indicator.touchable = Touchable.disabled
            return@List indicator
        })
    }

    private fun createMinimapTiles(tileSize: Float): List<MinimapTile> {
        val tiles = ArrayList<MinimapTile>()
        val pad = if (mapHolder.tileMap.mapParameters.shape != MapShape.rectangular)
            mapHolder.tileMap.mapParameters.mapSize.radius * tileSize * 1.5f
        else
            (mapHolder.tileMap.mapParameters.mapSize.width - 1f) * tileSize * 0.75f
        val leftSide =
                if (civInfo != null) civInfo.exploredRegion.getMinimapLeft(tileSize) else -Float.MAX_VALUE
        for (tileInfo in mapHolder.tileMap.values) {
            if (civInfo?.exploredRegion?.isPositionInRegion(tileInfo.position) == false) continue
            val minimapTile = MinimapTile(tileInfo, tileSize)
            if (minimapTile.image.x < leftSide)
                minimapTile.image.x += pad
            tiles.add(minimapTile)
        }
        return tiles
    }

    private fun addClickListener() {
        // Single listener on the Minimap instead of one per MinimapTile - same approach as WorldMapHolder
        val imageToTile = minimapTiles.associateBy { it.image }
        fun tileAt(x: Float, y: Float) = (tileLayer.hit(x, y, true) as? Image)?.let { imageToTile[it]?.tile }
        val listener = object : UncivActorGestureListener() {
            override fun pan(event: InputEvent?, x: Float, y: Float, deltaX: Float, deltaY: Float) {
                // The corner of the resize handle is the holder's
                if (GUI.isTouchPlatform && !isResizeDrag) mapHolder.panTo(tileAt(x, y)?.position ?: return)
            }

            private var isResizeDrag = false
            override fun touchDown(event: InputEvent?, x: Float, y: Float, pointer: Int, button: Int) {
                // Same corner as MinimapHolder's, give or take the minimap's border
                isResizeDrag = x < 16f && y > height - 16f
            }

            override fun tap(event: InputEvent?, x: Float, y: Float, count: Int, button: Int) {
                // tileLayer is at (0,0) with no transform so Minimap coordinates == tileLayer coordinates
                mapHolder.setCenterPosition(tileAt(x, y)?.position ?: return)
            }
        }
        addListener(listener)
    }

    /**
     *  Shows the part of the map on screen: a rectangle for the 2D map, the trapezoid of ground for the 3D one.
     *
     *  Parts reaching past the minimap are cut off along its edge, so that every outline stays closed.
     */
    private fun updateScrollPosition(
        worldWidth: Float,
        worldHeight: Float,
        worldViewport: Rectangle
    ) {
        val worldToMiniFactor: Vector2
        val origin = Vector2()

        if (civInfo != null) {
            if (civInfo.exploredRegion.shouldRecalculateCoords()) civInfo.exploredRegion.calculateStageCoords(
                worldWidth,
                worldHeight
            )

            val exploredRectangle = civInfo.exploredRegion.getRectangle()
            worldToMiniFactor = Vector2(
                tileMapWidth / exploredRectangle.width,
                tileMapHeight / exploredRectangle.height
            )
            origin.set(exploredRectangle.x, exploredRectangle.y)
        } else
            worldToMiniFactor =
                    Vector2(tileLayer.width / worldWidth, tileLayer.height / worldHeight)

        fun toMini(x: Float, y: Float) = Vector2(
            (x - origin.x) * worldToMiniFactor.x + (tileLayer.width - tileMapWidth) * 0.5f,
            (y - origin.y) * worldToMiniFactor.y + (tileLayer.height - tileMapHeight) * 0.5f
        )

        val footprint = mapHolder.map3d?.groundFootprint()
        val corners = if (footprint != null) footprint.map { toMini(it.x, it.y) }
            else worldViewport.run { listOf(toMini(x, y), toMini(x + width, y), toMini(x + width, y + height), toMini(x, y + height)) }

        // A wrapping world gets two more copies, one wrap width to either side
        val wrapWidth = worldWidth * worldToMiniFactor.x
        val offsets = floatArrayOf(0f, -wrapWidth, wrapWidth)
        // From far enough away one can see all around the world. Without this the copies would overlap.
        val frameCorners = if (footprint == null || !mapHolder.tileMap.mapParameters.worldWrap) corners else {
            val middle = (corners[0].x + corners[1].x) / 2
            val near = corners[1].x - corners[0].x
            val far = corners[2].x - corners[3].x
            if (far > wrapWidth * 0.9f) {
                // The far edge of the view reaches all around. True to shape, the frame would be a zigzag through the whole map.
                val half = min((near + far) / 2, wrapWidth * 0.94f) / 2
                listOf(
                    Vector2(middle - half, corners[0].y), Vector2(middle + half, corners[0].y),
                    Vector2(middle + half, corners[2].y), Vector2(middle - half, corners[2].y)
                )
            } else MinimapViewFrame.clip(corners, middle - wrapWidth / 2, middle + wrapWidth / 2, -Float.MAX_VALUE, Float.MAX_VALUE)
        }
        for (index in scrollPositionIndicators.indices) {
            val shifted = frameCorners.map { Vector2(it.x + offsets[index], it.y) }
            val frame = viewFrames[index]
            val indicator = scrollPositionIndicators[index]
            if (footprint != null) {
                frame.setCorners(shifted, width, height)
                indicator.isVisible = false
                continue
            }
            frame.isVisible = false
            val left = shifted[0].x.coerceIn(0f, width)
            val bottom = shifted[0].y.coerceIn(0f, height)
            val right = shifted[2].x.coerceIn(0f, width)
            val top = shifted[2].y.coerceIn(0f, height)
            indicator.setBounds(left, bottom, right - left, top - bottom)
            indicator.isVisible = right - left > minFrameSize && top - bottom > minFrameSize
        }
    }

    fun update(viewingCiv: Civilization) {
        for (minimapTile in minimapTiles) {
            val tileInfo = minimapTile.tile
            val ownerChanged = minimapTile.owningCiv != tileInfo.getOwner()
            if (ownerChanged) {
                minimapTile.owningCiv = tileInfo.getOwner()
            }

            val shouldBeUnrevealed = !viewingCiv.hasExplored(tileInfo) && !viewingCiv.isSpectator()
            val revealStatusChanged = minimapTile.isUnrevealed != shouldBeUnrevealed
            if (revealStatusChanged || ownerChanged) {
                minimapTile.updateColor(shouldBeUnrevealed)
            }

            // If owner didn't change, neither city circle nor borders can have changed
            if (shouldBeUnrevealed || !ownerChanged) continue

            if (tileInfo.isCityCenter()) {
                minimapTile.updateCityCircle().updateActorsIn(cityLayer)
            }

            minimapTile.updateBorders().updateActorsIn(borderLayer)
        }
    }


    // For debugging purposes
    override fun draw(batch: Batch?, parentAlpha: Float) = super.draw(batch, parentAlpha)
}
