package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.JsonReader
import com.unciv.Constants
import com.unciv.logic.map.tile.Tile
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Ground
import kotlin.math.hypot
import kotlin.math.max

/**
 *  Where world wonders stand: on a tile near their city that is like the place of the real one, if there is any. Liberty stands in the water before it, the pyramids on the edge of the
 *  desert, and Machu Picchu is the mountain itself. What is for the city, and what finds no such tile, stands in the city, see [CityPlan.wonderSites][com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan.wonderSites].
 *
 *  The kinds of tiles are data: `Models3D/WonderSites.json`. Nothing is saved: the tile follows from the land and from the order in which the wonders were built, both of which stay as they are.
 *  Only when another city takes that tile does a wonder move. So only the land itself may count here, and not what grows, is found or is built on it in the course of the game.
 */
/** @param isModelled Whether a wonder has a model with ground of its own */
internal class WonderSites(private val grid: HexGrid3D, private val isModelled: (String) -> Boolean = Monument::exists) {
    /** @param dx,dz From the middle of its city to that of the wonder. [x], [z]: the same from the middle of its own [tile]. [scale]: of its model */
    class Place(val wonder: String, val city: Int, val tile: Int, val x: Float, val z: Float, val dx: Float, val dz: Float, val scale: Float, val isInWater: Boolean, val fillsTile: Boolean, val ground: Ground)

    private var byTile = HashMap<Int, Place>()
    private var byCity = HashMap<Int, List<Place>>()

    fun on(tile: Int): Place? = byTile[tile]
    fun of(city: Int): List<Place> = byCity[city] ?: emptyList()
    /** Whether a wonder has become the mountain that was there */
    fun isLandform(tile: Int) = byTile[tile]?.fillsTile == true

    /** To be called before the land is looked at. @param wondersIn All world wonders of the city on a tile, in the order in which they were built, and last the one it works on, if we know */
    fun update(tiles: List<Tile>, wondersIn: (Int) -> List<String>) {
        val taken = HashMap<Int, Place>()
        val placed = HashMap<Int, List<Place>>()
        for (center in tiles) {
            if (!center.isCityCenter()) continue
            val city = center.zeroBasedIndex
            val mine = ArrayList<Place>()
            for (wonder in wondersIn(city)) {
                val rule = rules[wonder] ?: continue
                if (rule.on.isEmpty() || mine.any { it.wonder == wonder } || !isModelled(wonder)) continue
                val found = find(center, rule, taken) ?: continue
                val place = placeOn(wonder, rule, city, found)
                taken[found.tile.zeroBasedIndex] = place
                mine.add(place)
            }
            if (mine.isNotEmpty()) placed[city] = mine
        }
        byTile = taken
        byCity = placed
    }

    private class Found(val tile: Tile, val dx: Float, val dz: Float, val isInWater: Boolean)

    private fun find(center: Tile, rule: Rule, taken: Map<Int, Place>): Found? {
        val city = center.zeroBasedIndex
        var best: Found? = null
        var bestScore = Int.MAX_VALUE
        // Around it, then around those: with the way there, as the world may be round
        val seen = hashSetOf(city)
        var ring = listOf(floatArrayOf(city.toFloat(), 0f, 0f))
        for (distance in 1..rule.within) {
            val next = ArrayList<FloatArray>()
            for (from in ring) for (k in 0 until 6) {
                val index = grid.neighbors[from[0].toInt() * 6 + k]
                if (index < 0 || !seen.add(index)) continue
                val dx = from[1] + HexGrid3D.NEIGHBOR_X[k]
                val dz = from[2] + HexGrid3D.NEIGHBOR_Z[k]
                next.add(floatArrayOf(index.toFloat(), dx, dz))
                val tile = grid.tileMap.tileList[index]
                // Not only what it owns already: otherwise a wonder would move when the borders grow
                if (index in taken || tile.isCityCenter() || tile.naturalWonder != null || tile.getCity().let { it != null && it !== center.getCity() }) continue
                val kind = kindOf(tile, rule)
                if (kind < 0) continue
                // What lies behind the city is hidden by its name. Resources need their tile for themselves, and bring their own things along.
                val score = kind * 100 + distance * 30 + (if (tile.resource != null) 150 else 0) + (if (dz < -1f) 45 else if (dz < 0f) 40 else 0) + (if (dx < 0f) 1 else 0)
                if (score >= bestScore) continue
                bestScore = score
                best = Found(tile, dx, dz, tile.isWater)
            }
            ring = next
        }
        return best
    }

    private fun placeOn(wonder: String, rule: Rule, city: Int, found: Found): Place {
        val model = Wonders.model(wonder)
        val size = max(model?.width ?: 0.4f, model?.depth ?: 0.4f)
        val isHill = Constants.hill in found.tile.terrainFeatures
        val away = hypot(found.dx, found.dz)
        val scale = when {
            rule.fills -> 2 * FILLING / size
            found.isInWater -> WATER_SCALE
            else -> (2 * LARGEST / size).coerceAtMost(LAND_SCALE)
        }
        val radius = if (rule.fills) FILLING else size * scale / 2
        // In the water towards the city, on land at the back: units stand in the middle of the tile, and nothing may hide them
        val x = if (found.isInWater) -found.dx / away * TO_SHORE else 0f
        val z = if (found.isInWater) -found.dz / away * TO_SHORE else if (rule.fills || isHill) 0f else -BACK
        val tile = found.tile.zeroBasedIndex
        return Place(wonder, city, tile, x, z, found.dx + x, found.dz + z, scale, found.isInWater, rule.fills, Ground(x, z, if (rule.fills) 0.95f else radius * 0.92f, x, z + radius * 0.92f))
    }

    /** @param on Kinds of tiles, the best first: each a list of words that all have to be true */
    class Rule(val on: List<List<String>>, val within: Int, val fills: Boolean)

    companion object {
        private const val FILE = "Models3D/WonderSites.json"
        /** From the middle of its tile to the edge of what stands on it, and what fills it */
        private const val LARGEST = 0.50f
        private const val FILLING = 0.94f
        private const val LAND_SCALE = 1.9f
        private const val WATER_SCALE = 1.55f
        private const val BACK = 0.34f
        private const val TO_SHORE = 0.36f

        private fun isSea(tile: Tile) = tile.isWater && tile.baseTerrain == Constants.coast
        private fun isOpenLand(tile: Tile) = tile.isLand && tile.baseTerrain != Constants.mountain

        /** What the file may say of a tile */
        val WORDS: Map<String, (Tile) -> Boolean> = mapOf(
            "mountain" to { it.baseTerrain == Constants.mountain },
            "hill" to { isOpenLand(it) && Constants.hill in it.terrainFeatures },
            "flat" to { isOpenLand(it) && Constants.hill !in it.terrainFeatures },
            "desert" to { it.baseTerrain == Constants.desert },
            "grassland" to { it.baseTerrain == Constants.grassland },
            "plains" to { it.baseTerrain == Constants.plains },
            "tundra" to { it.baseTerrain == Constants.tundra },
            "river" to { it.isLand && it.isAdjacentToRiver() },
            "shore" to { it.isLand && it.neighbors.any(::isSea) },
            "coast" to { isSea(it) && Constants.ice !in it.terrainFeatures },
            "lake" to { it.isWater && !isSea(it) },
            "beside-mountain" to { tile -> tile.neighbors.any { it.baseTerrain == Constants.mountain } },
            "beside-desert" to { tile -> tile.neighbors.any { it.baseTerrain == Constants.desert } }
        )

        /** Which of the kinds of tiles the wonder wants this is, -1 for none */
        fun kindOf(tile: Tile, rule: Rule) = rule.on.indexOfFirst { words -> words.all { WORDS[it]?.invoke(tile) == true } }

        /** By the name of the wonder. Empty without the file, and then all stand in their cities. */
        val rules: Map<String, Rule> by lazy {
            val file = Gdx.files.internal(FILE)
            if (!file.exists()) return@lazy emptyMap()
            JsonReader().parse(file).associate { wonder ->
                wonder.name to Rule(wonder.get("on")?.map { it.asString().split('+') } ?: emptyList(), wonder.getInt("within", 1), wonder.getBoolean("fills", false))
            }
        }
    }
}
