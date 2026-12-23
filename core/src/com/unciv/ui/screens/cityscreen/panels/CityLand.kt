package com.unciv.ui.screens.cityscreen.panels

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.InputListener
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.unciv.logic.map.tile.Tile
import com.unciv.ui.components.input.onClick
import com.unciv.ui.components.input.onDoubleClick
import com.unciv.ui.components.input.onRightClick
import com.unciv.ui.components.tilegroups.CityTileGroup
import com.unciv.ui.components.tilegroups.CityTileState
import com.unciv.ui.components.tilegroups.YieldGroup
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.StillView
import kotlin.math.hypot

/**
 *  What the city's citizens can work, on top of a [StillView] that looks down on it: the 3D counterpart of the map of [CityTileGroup]s.
 *
 *  Those still exist. They decide what state a tile is in and handle its taps, but are neither drawn nor hit.
 *  Everything here lies above the picture, so no model can hide it. Must have the same bounds as the [view].
 */
class CityLand(private val cityScreen: CityScreen, private val view: StillView, private val onFrame: () -> Unit) : Group() {
    private companion object {
        /** How far around the city land is dimmed: beyond any screen's edge */
        const val DIMMED_RADIUS = 11
        /** Width of a [CityTileGroup]'s hexagon, which the markers are made for */
        const val HEXAGON_WIDTH = 80f
        /** Smaller ones can't be read on a phone */
        const val MIN_SCALE = 1.05f
        const val MAX_SCALE = 1.7f
        /** About how much flatter the land looks from the camera's angle */
        const val FORESHORTENING = 0.85f
    }

    private class Line(val tile: Tile, val edges: List<Int>, val color: Color, val width: Float)

    private val city = cityScreen.cityView.getCity()
    private val tiles = city.getCenterTile().getTilesInDistance(DIMMED_RADIUS).toList()
    private val dimming = skinColor("ink-950", ImageGetter.CHARCOAL).cpy().apply { a = 0.5f }
    private val casing = skinColor("ink-950", ImageGetter.CHARCOAL).cpy().apply { a = 0.6f }
    private val selection = skinColor("brass-200", Color.WHITE)
    private val borderColor = skinColor("brass-400", Color.GOLD)

    private var groups: Map<Tile, CityTileGroup> = emptyMap()
    private var fills: List<Pair<Tile, Color>> = emptyList()
    private var lines: List<Line> = emptyList()
    private val markers = Group()

    /** Corners of quads as the batch wants them. Only made anew when something has changed. */
    private var vertices = FloatArray(0)
    private var vertexCount = 0
    private var isOutdated = true

    private var tapX = 0f
    private var tapY = 0f

    init {
        isTransform = false
        markers.isTransform = false
        markers.touchable = Touchable.disabled // The whole tile is the target
        addActor(markers)
        touchable = Touchable.enabled
        addCaptureListener(object : InputListener() {
            override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int): Boolean {
                if (pointer != 0) return false
                tapX = x
                tapY = y
                return false
            }
        })
        onClick { tappedTile()?.let(cityScreen::tileGroupOnClick) }
        onDoubleClick { tappedTile()?.let(cityScreen::tileGroupOnDoubleClick) }
        onRightClick { tappedTile()?.let(cityScreen::tileGroupOnRightClick) }
        view.onAimed = { place() }
    }

    private fun skinColor(name: String, default: Color) = BaseScreen.skinStrings.getNamedColor(name, default)

    /** The tile whose middle is nearest, as tiles can be smaller than a fingertip. One that can be used wins over a dimmed one
     *  if it is about as near. A wrong guess never costs anything: a card or a question comes before every purchase. */
    private fun tappedTile(): CityTileGroup? {
        val tileWidth = getTileWidth() ?: return null
        var best: CityTileGroup? = null
        var bestDistance = tileWidth // Beyond that is land that isn't known
        for ((tile, group) in groups) {
            if (!view.project(tile.zeroBasedIndex, 0f, 0f, point)) continue
            var distance = hypot(point.x - tapX, (point.y - tapY) / FORESHORTENING)
            if (group.tileState == CityTileState.NONE && !group.tileView.isCityCenter()) distance += tileWidth * 0.15f
            if (distance >= bestDistance) continue
            bestDistance = distance
            best = group
        }
        return best
    }

    private fun getTileWidth(): Float? {
        val center = city.getCenterTile().zeroBasedIndex
        if (!view.project(center, -1f, 0f, point) || !view.project(center, 1f, 0f, point2)) return null
        return point2.x - point.x
    }

    /** Whether a button could be there without covering any of [tiles] */
    fun isFree(area: Rectangle, tiles: List<Int>): Boolean {
        val tileWidth = getTileWidth() ?: return false
        return tiles.none {
            view.project(it, 0f, 0f, point) &&
                x + point.x + tileWidth * 0.4f > area.x && x + point.x - tileWidth * 0.4f < area.x + area.width &&
                y + point.y + tileWidth * 0.3f > area.y && y + point.y - tileWidth * 0.3f < area.y + area.height
        }
    }

    /** The tiles that all have to be in view: within the city's reach those it has, those it can borrow from other cities, and those it could buy.
     *  Must not depend on who works where, or the view would jump when a citizen is moved. */
    fun getRelevantTiles(): List<Int> = tiles.filter {
        it == city.getCenterTile() || it in city.tilesInRange && (it.getCity() == city || city.expansion.canBuyTile(it) ||
            it.getOwner() == city.civ && (it.getWorkingCity() == null || it.getWorkingCity() == city))
    }.map { it.zeroBasedIndex }

    private fun CityTileGroup.tile() = city.civ.gameInfo.tileMap[tileView.position()]

    /** Call after the [tileGroups] have been updated */
    fun update(tileGroups: List<CityTileGroup>) {
        groups = tileGroups.associateBy { it.tile() }
        val brightTiles = groups.filter { isOfUse(it.value) }.keys
        val fills = ArrayList<Pair<Tile, Color>>()
        val lines = ArrayList<Line>()
        for (tile in tiles) if (tile !in brightTiles) fills.add(tile to dimming)
        for (tile in tiles) {
            if (tile.getOwner() != city.civ) continue
            val edges = (0 until 6).filter { edge ->
                val neighbor = view.neighborOf(tile.zeroBasedIndex, edge)
                neighbor < 0 || city.civ.gameInfo.tileMap.tileList[neighbor].getOwner() != city.civ
            }
            if (edges.isNotEmpty()) lines.add(Line(tile, edges, borderColor, 2.5f))
        }
        val allEdges = (0 until 6).toList()
        for ((tile, group) in groups) {
            val color = cityScreen.getOutlineColor(group) ?: continue
            fills.add(tile to color.cpy().apply { a *= 0.45f })
            lines.add(Line(tile, allEdges, color, 3f))
        }
        cityScreen.selectedTile?.let { selected ->
            groups.entries.firstOrNull { it.value.tileView == selected }?.let { lines.add(Line(it.key, allEdges, selection, 4f)) }
        }
        this.fills = fills
        this.lines = lines
        place()
    }

    /** Whether the citizens of this city could work there. All else is dimmed. */
    private fun isOfUse(group: CityTileGroup): Boolean {
        val tile = group.tileView
        if (!cityScreen.cityView.isInRange(tile) || tile.owningCity()?.isSameCivAs(cityScreen.cityView) != true) return false
        return tile.isCityCenter() && cityScreen.cityView.isOwnedTile(tile) ||
            !tile.isCityCenter() && (!tile.isWorked() || tile.getWorkingCity() == cityScreen.cityView)
    }

    private val point = Vector2()
    private val point2 = Vector2()

    private fun place() {
        isOutdated = true
        markers.clearChildren()
        val tileWidth = getTileWidth() ?: return
        val scale = (tileWidth / HEXAGON_WIDTH).coerceIn(MIN_SCALE, MAX_SCALE)
        // Those nearer to the viewer above those behind them
        for ((tile, group) in groups.entries.sortedByDescending { it.key.position.x + it.key.position.y }) {
            if (!view.project(tile.zeroBasedIndex, 0f, 0f, point)) continue
            val source = group.markers ?: continue
            val marker = source.getMarker(group)
            if (source.showsYields(group)) {
                val yields = YieldGroup()
                yields.setStats(group.tileView.getTileStats(cityScreen.cityView.viewingCiv(), cityScreen.cityView))
                if (group.tileState == CityTileState.WORKABLE && !group.tileView.isWorked()) yields.color.a = 0.6f
                add(yields, scale * 0.8f, -14f * scale)
            }
            if (marker != null) add(marker, scale, (if (group.tileState == CityTileState.WORKABLE || group.tileView.isCityCenter()) 15f else 0f) * scale)
        }
    }

    /** Puts it into the middle above the [point] */
    private fun add(actor: Actor, scale: Float, above: Float) {
        val holder = Group() // Not every actor can be scaled itself
        holder.addActor(actor)
        actor.setPosition(-actor.width / 2, -actor.height / 2)
        holder.setScale(scale)
        holder.setPosition(point.x, point.y + above)
        markers.addActor(holder)
    }

    override fun act(delta: Float) {
        super.act(delta)
        onFrame()
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        if (isOutdated) buildShapes()
        val region = ImageGetter.getWhiteDotDrawable().region
        val u = (region.u + region.u2) / 2
        val v = (region.v + region.v2) / 2
        for (i in 0 until vertexCount) {
            vertices[i * 5 + 3] = u
            vertices[i * 5 + 4] = v
        }
        if (vertexCount > 0) batch.draw(region.texture, vertices, 0, vertexCount * 5)
        super.draw(batch, parentAlpha)
    }

    private fun buildShapes() {
        isOutdated = false
        val quads = fills.size * 2 + lines.sumOf { it.edges.size } * 2
        if (vertices.size < quads * 20) vertices = FloatArray(quads * 20)
        vertexCount = 0
        val cornersX = FloatArray(6)
        val cornersY = FloatArray(6)
        fun findCorners(tile: Tile): Boolean {
            for (i in 0 until 6) {
                if (!view.project(tile.zeroBasedIndex, HexGrid3D.CORNER_X[i], HexGrid3D.CORNER_Z[i], point)) return false
                cornersX[i] = x + point.x
                cornersY[i] = y + point.y
            }
            return true
        }
        fun corner(i: Int, color: Float) = vertex(cornersX[i], cornersY[i], color)
        for ((tile, color) in fills) {
            if (!findCorners(tile)) continue
            val bits = color.toFloatBits()
            for (i in intArrayOf(0, 1, 2, 3, 0, 3, 4, 5)) corner(i, bits)
        }
        // First all casings, so that none lies on a line
        for (isCasing in booleanArrayOf(true, false)) for (line in lines) {
            if (!findCorners(line.tile)) continue
            val bits = (if (isCasing) casing else line.color).toFloatBits()
            for (edge in line.edges) {
                val next = (edge + 1) % 6
                addLine(cornersX[edge], cornersY[edge], cornersX[next], cornersY[next], if (isCasing) line.width + 3f else line.width, bits)
            }
        }
    }

    private fun addLine(fromX: Float, fromY: Float, toX: Float, toY: Float, width: Float, color: Float) {
        val length = hypot(toX - fromX, toY - fromY)
        if (length == 0f) return
        // Along the line, half its width. Reaches that much over its ends to leave no gaps at the corners.
        val alongX = (toX - fromX) / length * width / 2
        val alongY = (toY - fromY) / length * width / 2
        val end = 0.6f
        vertex(fromX - alongX * end - alongY, fromY - alongY * end + alongX, color)
        vertex(fromX - alongX * end + alongY, fromY - alongY * end - alongX, color)
        vertex(toX + alongX * end + alongY, toY + alongY * end - alongX, color)
        vertex(toX + alongX * end - alongY, toY + alongY * end + alongX, color)
    }

    private fun vertex(x: Float, y: Float, color: Float) {
        val i = vertexCount++ * 5
        vertices[i] = x
        vertices[i + 1] = y
        vertices[i + 2] = color
    }
}
