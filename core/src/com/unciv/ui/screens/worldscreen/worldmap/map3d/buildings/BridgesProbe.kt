package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField

/** Bridges and fords without a screen, for tests */
object BridgesProbe {
    /** [pieces]: name, where it begins and ends, and how high it is there. [water]: places along the way where the river is, as far as the eye can see. Everything from the middle of the edge outwards. */
    class Crossing(val tile: Int, val side: Int, val type: String, val isFord: Boolean, val waterFrom: Float, val waterTo: Float, val landFrom: Float, val landTo: Float, val water: List<Float>, val pieces: List<Piece>, val near: Float, val far: Float, val wayHeights: List<Float>)
    class Piece(val name: String, val from: Float, val to: Float, val yFrom: Float, val yTo: Float)

    val types get() = Bridges.Type.entries.map { it.name }
    const val HALF = Ways.BRIDGE

    private fun ways(grid: HexGrid3D, field: TerrainField, kinds: (Int) -> String?, isEarly: (Int) -> Boolean) =
        Ways(grid, field, { false }, isEarly) { when (kinds(it)) { "City" -> WayKind.City; "Rail" -> WayKind.Rail; "Road" -> WayKind.Road; else -> WayKind.None } }
            .also { ways -> field.groundworks = Earthworks(grid).apply { update(ways, field) {} } }

    fun dig(grid: HexGrid3D, field: TerrainField, kinds: (Int) -> String?) { ways(grid, field, kinds) { false } }

    /** What is laid along a straight way of length 1 that is on a bridge up to 0.3 and from 0.7 on, at places 0.01 apart: how much higher it is than the way, or nothing where there is none.
     *  @param isFirm Whether the decks are of masonry */
    fun laidOver(isRail: Boolean, isFirm: Boolean): List<Float?> {
        val points = FloatArray(21 * Ways.STRIDE)
        for (i in 0..20) {
            points[i * Ways.STRIDE] = i * 0.05f
            points[i * Ways.STRIDE + 2] = 1f
            if (i <= 6 || i >= 14) points[i * Ways.STRIDE + 5] = Ways.BRIDGED
        }
        val route = TrackWork.Route(Ways.Strand(0, 3, 0, isRail, points).also { it.isFirstDeckFirm = isFirm; it.isLastDeckFirm = isFirm })
        return (0..100).map { route.goTo(it / 100f); if (route.isHidden) null else route.y }
    }

    /** All crossings of roads and railways over rivers, each seen from both of its tiles */
    fun crossings(grid: HexGrid3D, field: TerrainField, kinds: (Int) -> String?, era: Int, culture: String, isEarly: (Int) -> Boolean): List<Crossing> {
        val ways = ways(grid, field, kinds, isEarly)
        val sample = TerrainField.Sample()
        val found = ArrayList<Crossing>()
        for (tile in 0 until grid.size) for (side in 0 until 6) {
            if (!ways.isRail(tile, side) && !ways.isRoad(tile, side) || !field.hasRiverOn(tile, side)) continue
            val water = (-36..36).map { it / 100f }.filter { at ->
                val reach = 0.5f * (1 + at / HexGrid3D.HALF_ROW)
                field.naturalHeight(tile, grid.x[tile] + HexGrid3D.NEIGHBOR_X[side] * reach, grid.z[tile] + HexGrid3D.NEIGHBOR_Z[side] * reach, sample)
                sample.river < 0.34f
            }
            val heights = ways.strands(tile).filter { it.from == side || it.to == side }.map { if (it.from == side) it.y(0) else it.y(it.size - 1) }
            val bridge = ways.bridge(tile, side)
            if (bridge == null) { found.add(Crossing(tile, side, "", ways.isFord(tile, side), 0f, 0f, 0f, 0f, water, emptyList(), 0f, 0f, heights)); continue }
            val type = Bridges.typeOf(ways.isRail(tile, side), era, culture)
            val pieces = Bridges.pieces(bridge, type, era).map { piece ->
                val model = Prefabs["works/${piece.name}"] ?: Prefabs[Works.MODELS.find(piece.name, culture, era) ?: error("No model for ${piece.name}, $culture, $era")]!!
                val a = (if (piece.turned) -model.maxX else model.minX) * piece.stretch
                val b = (if (piece.turned) -model.minX else model.maxX) * piece.stretch
                val slope = if (piece.turned) -piece.slope else piece.slope
                Piece(piece.name, piece.at + a, piece.at + b, piece.y + a * slope, piece.y + b * slope)
            }
            found.add(Crossing(tile, side, type.name, false, bridge.waterFrom, bridge.waterTo, bridge.landFrom, bridge.landTo, water, pieces, bridge.near, bridge.far, heights))
        }
        return found
    }
}
