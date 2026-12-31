package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.badlogic.gdx.utils.IntArray
import com.unciv.models.ruleset.tile.ResourceType
import com.unciv.models.ruleset.tile.TileResource
import com.unciv.ui.images.ImageGetter
import com.unciv.view.CivView
import com.unciv.view.TileView
import kotlin.math.pow

/**
 *  Signs that stand on the land beside resources and burnt improvements. The flat map has round icons instead.
 *
 *  Most of what they say can be seen anyway: herds graze, corn grows, mines have ore in front of them. So they only stand
 *  - for luxury and strategic resources that nobody uses yet, as people search the map for those
 *  - for bonus resources seen from afar, where the things themselves are too small
 *  - for whatever is on the selected tile, and for everything while the resources lens is on
 *  - where an improvement has to be repaired
 *  They make way for what matters more: there is none in a city, and none beside a unit unless it was asked for. Where a unit stands on the tile in
 *  front, whose flag would be before the sign, it moves aside, and beside a city to the side away from its houses.
 *
 *  The pictures come from tools/markers3d. Their size does not depend on the mesh, so zooming costs nothing.
 */
internal class MapMarkers(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    /** Always there */
    private val firm = BillboardBatch(isRefilled = true)
    /** Only seen from afar */
    private val quiet = BillboardBatch(isRefilled = true)
    private val sample = TerrainField.Sample()
    /** Tiles from back to front, as signs may overlap */
    private val order = (0 until grid.size).sortedBy { grid.z[it] }.toIntArray()
    private var shown = 0
    /** Where the sign of the tile that is being dealt with goes: to the left or the right of its middle */
    private var aside = 0f

    /** @param tiles By index
     *  @param selectedTile -1 for none */
    fun update(tiles: List<TileView>, civView: CivView, selectedTile: Int, areWanted: Boolean, isLensOn: Boolean, isNear: TileTest) {
        this.isNear = isNear
        rough.clear()
        firm.begin()
        quiet.begin()
        shown = 0
        if (areWanted || isLensOn) for (index in order) {
            val tile = tiles[index]
            if (!tile.isExplored() && !tile.isForceVisible()) continue
            if (tile.isCityCenter()) continue
            val improvement = tile.getShownImprovement()
            val isPillaged = field.held.isPillaged(grid.tileMap.tileList[index])
            aside = -0.45f
            if (improvement != null && isPillaged) add(firm, index, "Pillaged", isBeside = tile.resource != null)
            val resource = tile.getViewableResource(civView) ?: continue
            val isAsked = isLensOn || index == selectedTile
            val isUsed = improvement != null && !isPillaged && resource.isImprovedBy(improvement)
            if (isUsed && !isAsked) continue
            val isOccupied = hasUnit(tile)
            if (isOccupied && !isAsked) continue
            val isCrowded = isOccupied || neighbor(tiles, index, SOUTH)?.let { hasUnit(it) } == true
            // Away from the houses of a city behind it
            val isBesideCity = neighbor(tiles, index, NORTH_WEST)?.isCityCenter() == true
            aside = (if (isCrowded) 0.76f else 0.45f) * (if (isBesideCity) 1 else -1)
            val isBonus = resource.resourceType == ResourceType.Bonus
            addResource(if (isBonus && !isAsked) quiet else firm, index, resource, tile.resourceAmount, isUsed && isLensOn)
        }
        firm.finish()
        quiet.finish()
    }

    private fun neighbor(tiles: List<TileView>, tile: Int, k: Int) = tiles.getOrNull(grid.neighbors[tile * 6 + k])
    private fun hasUnit(tile: TileView) = !tile.isCityCenter() && tile.getVisibleUnits().any { !it.isAirUnit() }

    private fun addResource(batch: BillboardBatch, tile: Int, resource: TileResource, amount: Int, isUsed: Boolean) {
        val kind = resource.resourceType.name
        when {
            ImageGetter.imageExists("$FOLDER/${resource.name}") -> add(batch, tile, resource.name)
            // Mods bring pictures for the flat map
            ImageGetter.imageExists("ResourcePortraits/${resource.name}") -> addForeign(batch, tile, kind, "ResourcePortraits/${resource.name}", Color.WHITE)
            ImageGetter.imageExists("ResourceIcons/${resource.name}") -> addForeign(batch, tile, kind, "ResourceIcons/${resource.name}", if (resource.resourceType == ResourceType.Bonus) INK else Color.WHITE)
            else -> add(batch, tile, "Any $kind")
        }
        if (amount > 0) add(batch, tile, "Amount ${amount.coerceAtMost(MOST_COUNTED)}", 0.34f, 0.36f, 0.36f)
        if (isUsed) add(batch, tile, "Connected", 0.36f, -0.36f, 1.02f)
    }

    private fun addForeign(batch: BillboardBatch, tile: Int, kind: String, picture: String, color: Color) {
        add(batch, tile, "Blank $kind")
        val region = ImageGetter.getDrawableOrNull(picture)?.region ?: return
        place(tile, false) { x, y, z -> batch.add(region, x, y, z, 0.62f, 0.62f, 0f, HEAD_AT, TOWARDS_EYE + 0.01f, color) }
    }

    /** @param width Of the sign, in widths of a whole one
     *  @param right,up Where the middle of a smaller one goes */
    private fun add(batch: BillboardBatch, tile: Int, picture: String, width: Float = 1f, right: Float = 0f, up: Float = Float.NaN, isBeside: Boolean = false) {
        val region = ImageGetter.getDrawableOrNull("$FOLDER/$picture")?.region ?: return
        val height = width * region.regionHeight / region.regionWidth
        // The picture ends a little below the post's foot
        val middle = if (up.isNaN()) height / 2 - 0.06f else up
        place(tile, isBeside) { x, y, z -> batch.add(region, x, y, z, width, height, right, middle, TOWARDS_EYE + (if (up.isNaN()) 0f else 0.01f), Color.WHITE) }
        shown++
    }

    /** Behind the middle and to one side, off the units and most of what is built */
    private inline fun place(tile: Int, isBeside: Boolean, action: (x: Float, y: Float, z: Float) -> Unit) {
        val x = grid.x[tile] + (if (isBeside) 0.45f else aside)
        val z = grid.z[tile] - 0.22f
        // What has been dug and raised there takes much longer to find out, and nobody sees it yet
        val y = if (isNear.test(tile)) field.surfaceHeight(tile, x, z, sample) else {
            rough.add(tile)
            field.naturalHeight(tile, x, z, sample)
        }
        action(x, y, z)
    }

    private var isNear = TileTest { true }
    /** Asked for many tiles in every frame, so not a function type of Kotlin, which would make an object of each number */
    fun interface TileTest { fun test(tile: Int): Boolean }
    /** Tiles whose signs stand where the land would be without anything built */
    private val rough = IntArray()

    /** Whether [update] is due because the view has come closer to some that were out of sight */
    fun isRoughNear(): Boolean {
        for (i in 0 until rough.size) if (isNear.test(rough[i])) return true
        return false
    }

    /** @return number of draw calls. The shader must be ready to use. */
    fun draw(shader: ShaderProgram, camera: Map3DCamera, zoom: Float): Int {
        if (shown == 0) return 0
        // On the screen they grow more slowly than the land
        val size = SIZE * zoom.pow(-0.65f)
        var drawCalls = 0
        fun draw(batch: BillboardBatch, size: Float, alpha: Float) {
            if (alpha < 0.05f) return
            shader.setUniformf("u_size", size)
            shader.setUniformf("u_alpha", alpha)
            // Where the world wraps around, a second copy may be in view
            for (copy in -1..1) {
                val offset = copy * grid.wrapWidth
                if (copy != 0 && (grid.wrapWidth == 0f || !camera.isAnyInView(grid.minX + offset, grid.maxX + offset))) continue
                shader.setUniformf("u_offsetX", offset)
                drawCalls += batch.draw(shader)
            }
        }
        val near = smoothStep(0.46f, 0.62f, zoom)
        draw(quiet, size * 0.82f, near * smoothStep(1.25f, 1.0f, zoom) * 0.92f)
        draw(firm, size, near)
        shader.setUniformf("u_size", 1f)
        shader.setUniformf("u_alpha", 1f)
        shader.setUniformf("u_offsetX", 0f)
        return drawCalls
    }

    override fun dispose() {
        firm.dispose()
        quiet.dispose()
    }

    companion object {
        private const val FOLDER = "MapMarkers"
        // Neighbours as the player sees them
        private const val SOUTH = 4
        private const val NORTH_WEST = 2
        /** World units across at zoom 1 */
        private const val SIZE = 0.74f
        /** Middle of the sign's head above the ground, in widths */
        private const val HEAD_AT = 0.72f
        private const val TOWARDS_EYE = 0.12f
        private const val MOST_COUNTED = 20
        private val INK = Color(0.17f, 0.11f, 0.06f, 1f)
    }
}
