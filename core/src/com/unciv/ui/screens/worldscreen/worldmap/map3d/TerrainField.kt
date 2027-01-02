package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.Constants
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.tile.TerrainType
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.pow
import kotlin.math.min
import kotlin.math.round
import kotlin.math.sin
import kotlin.math.sqrt

/**
 *  The shape and colour of the land as one continuous function of world position.
 *
 *  Each point blends the tile it is in with that tile's neighbours. A tile's influence reaches [REACH], which is short enough that
 *  every tile able to affect a shared edge is a neighbour of both tiles sharing it. So both compute the same value there, and the map has
 *  no cracks and no visible hexagons.
 */
class TerrainField(private val grid: HexGrid3D) {
    /** Where the land is shown as it was before a strike */
    val held = HeldLand(grid.size)

    /** Result of [sample]. Reused by callers to avoid allocation. */
    class Sample {
        /** Height, negative under water */
        var height = 0f
        var r = 0f
        var g = 0f
        var b = 0f
        /** Material weights choosing the shader's detail pattern */
        var grass = 0f
        var sand = 0f
        var rock = 0f
        var snow = 0f
        /** 0 on a river, 1 away from any */
        var river = 1f
    }

    private class Look(
        val r: Float, val g: Float, val b: Float,
        val grass: Float = 0f, val sand: Float = 0f, val rock: Float = 0f, val snow: Float = 0f,
    ) {
        /** For noise of its own, the same for all tiles that look like this */
        val seed = 200 + ((r * 97 + g * 193 + b * 389).toInt() and 63)
    }

    private enum class Relief { Flat, Hill, Mountain, Coast, Ocean, Lake, Marsh, Oasis, Ice, Atoll, Crater, Island, Plinth, Reef, Blast }

    private val looks = arrayOfNulls<Look>(grid.size)
    private val reliefs = Array(grid.size) { Relief.Flat }
    /** Bits 0-5: river on that edge. Bits 6-11: river leading away from that corner, between two neighbours. */
    private val rivers = IntArray(grid.size)
    private val signatures = IntArray(grid.size)
    /** Farmed, or laid down by a river: as level as land gets */
    private val isLevel = BooleanArray(grid.size)
    /** The [Massif] of each mountain */
    private val massifs = arrayOfNulls<Massif>(grid.size)
    /** Whether any neighbour looks different */
    private val isMixed = BooleanArray(grid.size)

    /** Cuts and banks. Whoever sets or changes it says which tiles have to be built again. */
    var groundworks: Groundworks? = null
    /** Mountains that have become a wonder, which brings its own. To be set before [refresh]. */
    var isLandform: (tile: Int) -> Boolean = { false }
    /** Goes up with every change of the land itself */
    var version = 0
        private set

    // Frequencies are nudged so that a whole number of noise cells fits around a wrapping world
    private val warpNoise = PeriodicNoise(0.9f)
    private val hillNoise = PeriodicNoise(1.35f)
    private val fineNoise = PeriodicNoise(2.6f)
    private val gullyNoise = PeriodicNoise(4.9f)
    private val windNoise = PeriodicNoise(0.22f)
    private val swellNoise = PeriodicNoise(0.40f)

    private inner class PeriodicNoise(frequency: Float) {
        private val period = if (grid.wrapWidth == 0f) 0 else max(1, round(grid.wrapWidth * frequency).toInt())
        private val scaleX = if (period == 0) frequency else period / grid.wrapWidth
        private val scaleZ = frequency
        operator fun invoke(x: Float, z: Float, seed: Int) = Noise3D.value(x * scaleX, z * scaleZ, seed, period)
    }

    init {
        for (tile in grid.tileMap.tileList) readTile(tile, isFarmed = false)
        for (i in 0 until grid.size) readSurroundings(i)
    }

    /** Re-reads the map. Calls [onChanged] for each tile whose terrain is no longer what it was.
     *  @param isFarmed As far as the player knows: the ground must not give away what others build */
    fun refresh(tiles: List<Tile>, isFarmed: (Tile) -> Boolean, onChanged: (Int) -> Unit) {
        val changed = ArrayList<Int>()
        for (tile in tiles) {
            val i = tile.zeroBasedIndex
            if (held.isHeld(i)) continue
            val farmed = isFarmed(tile)
            if (signatures[i] == signature(tile, farmed)) continue
            val wasMountain = isMountain(i)
            readTile(tile, farmed)
            changed.add(i)
            onChanged(i)
            // The whole range takes another shape
            if (wasMountain != isMountain(i)) for (k in 0 until 6) if (isMountainBeside(i, k)) onChanged(grid.neighbors[i * 6 + k])
        }
        if (changed.isEmpty()) return
        for (i in 0 until grid.size) readSurroundings(i)
        version++
        for (i in changed) noteChange(i, 2)
    }

    /** A tile shapes the land of those next to it, and so what is built up to their edges */
    private fun noteChange(tile: Int, reach: Int) {
        versions[tile] = version
        if (reach > 0) for (k in 0 until 6) grid.neighbors[tile * 6 + k].let { if (it >= 0) noteChange(it, reach - 1) }
    }
    private val versions = IntArray(grid.size)
    /** The [version] in which the land on or around a tile has last changed. What was found out about it since then still holds. */
    fun versionAt(tile: Int) = versions[tile]

    private fun signature(tile: Tile, isFarmed: Boolean): Int {
        var hash = tile.baseTerrain.hashCode()
        for (feature in held.features(tile)) hash = hash * 31 + feature.hashCode()
        hash = hash * 31 + tile.naturalWonder.hashCode()
        if (isLandform(tile.zeroBasedIndex)) hash++
        if (hasFallout(tile) || tile.isCityCenter()) hash = hash * 31 + (if (isGroundZero(tile)) 2 else 0) + (if (isBesideFallout(tile)) 1 else 0)
        return hash * 16 + (if (isFarmed) 8 else 0) + (if (tile.hasBottomLeftRiver) 1 else 0) + (if (tile.hasBottomRiver) 2 else 0) + (if (tile.hasBottomRightRiver) 4 else 0)
    }

    private fun hasFallout(tile: Tile) = held.hasFallout(tile)
    private fun falloutAround(tile: Tile) = tile.neighbors.count { hasFallout(it) }
    /** A city that was hit, going by the land around it. It has no fallout itself. */
    fun isBesideFallout(tile: Tile) = falloutAround(tile) >= 2

    fun isBesideFallout(tile: Int) = isBesideFallout(grid.tileMap.tileList[tile])
    fun isGroundZero(tile: Int) = isGroundZero(grid.tileMap.tileList[tile])

    /** Where the bomb came down. Nobody keeps a record of that, so it is the tile with the most fallout around it, if it is not a city. */
    fun isGroundZero(tile: Tile): Boolean {
        if (!hasFallout(tile)) return false
        val here = falloutAround(tile)
        if (here < 2) return false
        return tile.neighbors.none { other ->
            if (!hasFallout(other) && !other.isCityCenter()) return@none false
            val there = falloutAround(other)
            there > here || there == here && (other.isCityCenter() || other.zeroBasedIndex < tile.zeroBasedIndex)
        }
    }

    private fun readTile(tile: Tile, isFarmed: Boolean) {
        val i = tile.zeroBasedIndex
        signatures[i] = signature(tile, isFarmed)
        isLevel[i] = isFarmed || FLOOD_PLAINS in tile.terrainFeatures
        reliefs[i] = getRelief(tile)
        looks[i] = getLook(tile, reliefs[i])

        var bits = rivers[i] and 0b111.inv()
        fun riverOn(edge: Int, isRiver: Boolean) {
            if (isRiver) bits = bits or (1 shl edge) else bits = bits and (1 shl edge).inv()
        }
        riverOn(3, tile.hasBottomLeftRiver)
        riverOn(4, tile.hasBottomRiver)
        riverOn(5, tile.hasBottomRightRiver)
        val tiles = grid.tileMap.tileList
        fun neighbor(edge: Int) = grid.neighbors[i * 6 + edge].let { if (it < 0) null else tiles[it] }
        riverOn(0, neighbor(0)?.hasBottomLeftRiver == true)
        riverOn(1, neighbor(1)?.hasBottomRiver == true)
        riverOn(2, neighbor(2)?.hasBottomRightRiver == true)
        rivers[i] = bits
    }

    private fun readSurroundings(i: Int) {
        massifs[i] = if (reliefs[i] == Relief.Mountain) Massif(i) else null
        isMixed[i] = (0 until 6).any { k -> grid.neighbors[i * 6 + k].let { it >= 0 && looks[it] !== looks[i] } }
        var bits = rivers[i] and 0b111111
        for (corner in 0 until 6) {
            // The edge leaving this corner separates neighbours (corner - 1) and (corner)
            val neighbor = grid.neighbors[i * 6 + corner]
            if (neighbor >= 0 && rivers[neighbor] and (1 shl (corner + 4) % 6) != 0) bits = bits or (64 shl corner)
        }
        rivers[i] = bits
    }

    private fun getRelief(tile: Tile): Relief {
        val features = held.features(tile)
        return when {
            Constants.ice in features -> Relief.Ice
            ATOLL in features -> Relief.Atoll
            tile.naturalWonder == "Barringer Crater" -> Relief.Crater
            tile.naturalWonder == "Lake Victoria" -> Relief.Lake
            tile.naturalWonder == "Great Barrier Reef" -> Relief.Reef
            tile.naturalWonder == "Krakatoa" -> Relief.Island
            tile.baseTerrain == Constants.ocean -> Relief.Ocean
            tile.baseTerrain == LAKES -> Relief.Lake
            tile.isWater -> Relief.Coast
            tile.naturalWonder != null -> Relief.Plinth // for a model or sprite to stand on
            isLandform(tile.zeroBasedIndex) -> Relief.Plinth
            tile.baseTerrain == Constants.mountain -> Relief.Mountain
            isGroundZero(tile) && !tile.isAdjacentToRiver() -> Relief.Blast
            Constants.hill in features -> Relief.Hill
            OASIS in features -> Relief.Oasis
            MARSH in features -> Relief.Marsh
            else -> Relief.Flat
        }
    }

    private fun getLook(tile: Tile, relief: Relief): Look {
        val base = when (relief) {
            Relief.Ice -> ICE
            Relief.Coast, Relief.Atoll -> SHALLOWS
            Relief.Reef -> REEF
            Relief.Ocean -> DEEP
            Relief.Lake -> LAKE
            Relief.Mountain -> MOUNTAIN
            Relief.Crater -> CRATER
            Relief.Island -> SHALLOWS
            Relief.Plinth -> WONDER_GROUNDS[tile.naturalWonder] ?: (if (tile.naturalWonder == null) LOOKS[Constants.grassland] else null) ?: LOOKS[tile.baseTerrain] ?: moddedLook(tile)
            else -> LOOKS[tile.baseTerrain] ?: moddedLook(tile)
        }
        val features = held.features(tile)
        return when {
            FALLOUT in features -> burnt(base, 0.94f)
            tile.isCityCenter() && isBesideFallout(tile) -> burnt(base, 0.70f)
            Constants.jungle in features -> tint(base, 0.15f, 0.30f, 0.10f, 0.75f)
            Constants.forest in features && base !== LOOKS[Constants.tundra] -> tint(base, 0.20f, 0.32f, 0.13f, 0.60f)
            Constants.forest in features -> tint(base, 0.27f, 0.32f, 0.22f, 0.50f)
            MARSH in features -> tint(base, 0.25f, 0.32f, 0.16f, 0.65f)
            FLOOD_PLAINS in features -> tint(base, 0.42f, 0.55f, 0.20f, 0.75f)
            OASIS in features -> tint(base, 0.36f, 0.56f, 0.20f, 0.55f)
            else -> base
        }
    }

    /** Ash and bare, scorched soil */
    private fun burnt(look: Look, amount: Float) = Look(
        mix(look.r, 0.235f, amount), mix(look.g, 0.215f, amount), mix(look.b, 0.185f, amount),
        look.grass * (1 - amount), mix(look.sand, 0.45f, amount), mix(look.rock, 0.30f, amount), look.snow * (1 - amount)
    )

    private fun tint(look: Look, r: Float, g: Float, b: Float, amount: Float) = Look(
        mix(look.r, r, amount), mix(look.g, g, amount), mix(look.b, b, amount),
        max(look.grass, amount), look.sand * (1 - amount), look.rock, look.snow * (1 - amount)
    )

    /** Terrain added by a mod: use the colour its ruleset gives for the minimap */
    private fun moddedLook(tile: Tile): Look {
        val terrain = tile.getBaseTerrain()
        if (terrain.type == TerrainType.Water) return SHALLOWS
        val color = terrain.getColor()
        return Look(color.r * 0.85f, color.g * 0.85f, color.b * 0.85f, grass = 0.5f, sand = 0.3f)
    }

    enum class Ground { Land, Heights, Shore, Water }

    /** What can be seen between the corners of a tile, whatever its neighbours do to it */
    fun groundOf(tile: Int): Ground {
        val isOpenWater = isDeep(tile)
        for (k in 0 until 6) {
            val neighbor = grid.neighbors[tile * 6 + k]
            if (neighbor >= 0 && isDeep(neighbor) != isOpenWater) return Ground.Shore
            if (neighbor >= 0 && !isOpenWater && isWet(neighbor)) return Ground.Shore
        }
        return when {
            isOpenWater -> Ground.Water
            isWet(tile) -> Ground.Shore
            isRocky(tile) || (0 until 6).any { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && isRocky(it) } } -> Ground.Heights
            else -> Ground.Land
        }
    }

    /** Under water all over */
    private fun isDeep(tile: Int) = when (reliefs[tile]) {
        Relief.Coast, Relief.Ocean, Relief.Lake -> true
        else -> false
    }

    private fun isRocky(tile: Int) = reliefs[tile] == Relief.Mountain || reliefs[tile] == Relief.Hill || reliefs[tile] == Relief.Crater || reliefs[tile] == Relief.Blast

    /** Partly under water, or crossed by a river */
    private fun isWet(tile: Int) = rivers[tile] != 0 || when (reliefs[tile]) {
        Relief.Ice, Relief.Atoll, Relief.Island, Relief.Marsh, Relief.Oasis, Relief.Reef -> true
        else -> false
    }

    /** Whether its ground has shapes that the gentle pattern of [TerrainChunkBuilder] would lose even at the usual distance */
    fun needsAllPoints(tile: Int) = groundworks?.isNear(tile) == true || reliefs[tile] == Relief.Plinth || isRocky(tile) || isWetOrShallow(tile)
    /** The same when seen from afar: a hill can do with fewer, but not a peak, a river or a shore */
    fun needsAllPointsFromAfar(tile: Int) = isMountain(tile) || isWetOrShallow(tile)
    private fun isWetOrShallow(tile: Int) = isWet(tile) || !isDeep(tile) && (0 until 6).any { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && isDeep(it) } }

    /** Water with no land next to it */
    fun isOpenSea(tile: Int) = isWater(tile) && (0 until 6).all { k -> grid.neighbors[tile * 6 + k].let { it < 0 || isWater(it) } }

    /** Whether there is water here deep enough to swim in. @param x In the same wrap period as the tile's own position */
    fun isSwimmable(tile: Int, x: Float, z: Float, sample: Sample): Boolean {
        sample(tile, x, z, sample, heightOnly = true)
        return sample.height < -0.04f
    }

    fun hasRiver(tile: Int) = rivers[tile] != 0
    /** @param side As in [HexGrid3D.neighbors] */
    fun hasRiverOn(tile: Int, side: Int) = rivers[tile] and (1 shl side) != 0
    fun isMountain(tile: Int) = reliefs[tile] == Relief.Mountain
    fun isHill(tile: Int) = reliefs[tile] == Relief.Hill || reliefs[tile] == Relief.Crater

    fun isWater(tile: Int) = when (reliefs[tile]) {
        Relief.Coast, Relief.Ocean, Relief.Lake, Relief.Ice, Relief.Atoll, Relief.Reef -> true
        else -> false
    }

    /** Height at a tile's centre, never below the water surface */
    fun groundHeight(tile: Int, sample: Sample): Float = surfaceHeight(tile, grid.x[tile], grid.z[tile], sample)

    /** Height of whatever is visible here: land, or the water surface */
    fun surfaceHeight(tile: Int, x: Float, z: Float, sample: Sample): Float {
        sample(tile, x, z, sample, heightOnly = true)
        return max(0f, sample.height)
    }

    /** Height of the land, or of the water, before anybody has dug there */
    fun naturalHeight(tile: Int, x: Float, z: Float, sample: Sample): Float {
        sampleNature(tile, x, z, sample, heightOnly = true)
        return max(0f, sample.height)
    }

    /** Like [sample], for points beyond the map's edge: the land there looks as it does at the nearest place on the map */
    fun sampleBeyond(x: Float, z: Float, out: Sample, heightOnly: Boolean = false): Boolean {
        val tile = grid.nearestTile(x, z)
        if (tile < 0) return false
        val localX = grid.wrapNear(x, grid.x[tile]) - grid.x[tile]
        val localZ = z - grid.z[tile]
        val shrink = 1 / max(1f, sqrt(localX * localX + localZ * localZ))
        sample(tile, grid.x[tile] + localX * shrink, grid.z[tile] + localZ * shrink, out, heightOnly)
        return true
    }

    /** How ruffled the sea is, 0 to 1, in patches of many tiles */
    fun wind(x: Float, z: Float) = smoothStep(0.25f, 0.75f, 0.7f * windNoise(x, z, 41) + 0.3f * warpNoise(x, z, 42))

    /** Shifts that give a line drawn along straight edges the look of having been drawn by hand, from -0.5 to 0.5 */
    fun wander(x: Float, z: Float, axis: Int) = hillNoise(x, z, 44 + axis) - 0.5f

    /** Where different kinds of land meet, each has places where it gets farther into the other, and islands there */
    private fun spread(look: Look, x: Float, z: Float): Float {
        val strength = 0.10f + 1.4f * smoothStep(0.28f, 0.72f, 0.55f * hillNoise(x, z, look.seed) + 0.45f * fineNoise(x, z, look.seed))
        return strength * strength * strength
    }

    /**
     *  @param tile The tile containing the point, or either of the tiles when it lies on an edge
     *  @param x In the same wrap period as the tile's own position
     */
    fun sample(tile: Int, x: Float, z: Float, out: Sample, heightOnly: Boolean = false) {
        sampleNature(tile, x, z, out, heightOnly)
        val works = groundworks ?: return
        if (works.isNear(tile)) works.shape(tile, x - grid.x[tile], z - grid.z[tile], out, heightOnly)
    }

    /** Like [sample], before anybody has dug there */
    fun sampleNature(tile: Int, x: Float, z: Float, out: Sample) = sampleNature(tile, x, z, out, heightOnly = false)

    private fun sampleNature(tile: Int, x: Float, z: Float, out: Sample, heightOnly: Boolean) {
        val localX = x - grid.x[tile]
        val localZ = z - grid.z[tile]

        // Bend the blending so borders wander instead of following hexagon edges
        val warpX = (warpNoise(x, z, 11) - 0.5f) * WARP + (fineNoise(x, z, 13) - 0.5f) * WARP * 0.5f
        val warpZ = (warpNoise(x, z, 12) - 0.5f) * WARP + (fineNoise(x, z, 14) - 0.5f) * WARP * 0.5f

        val isMixed = !heightOnly && isMixed[tile]
        val ownSpread = if (isMixed) spread(looks[tile]!!, x, z) else 1f
        var weightSum = 0f
        var height = 0f
        /** The share of mountains among it, and their height */
        var mountain = 0f
        var range = 0f
        cleft = 0f
        var colorSum = 0f
        var r = 0f
        var g = 0f
        var b = 0f
        var grass = 0f
        var sand = 0f
        var rock = 0f
        var snow = 0f
        for (k in -1 until 6) {
            val index = if (k < 0) tile else grid.neighbors[tile * 6 + k]
            if (index < 0) continue
            val dx = localX - (if (k < 0) 0f else NEIGHBOR_X[k])
            val dz = localZ - (if (k < 0) 0f else NEIGHBOR_Z[k])
            val warpedX = dx + warpX
            val warpedZ = dz + warpZ
            val falloff = 1 - (warpedX * warpedX + warpedZ * warpedZ) / (REACH * REACH)
            if (falloff <= 0f) continue
            val weight = falloff * falloff * falloff
            weightSum += weight
            val relief = weight * reliefHeight(index, x, z, dx, dz, weight)
            if (reliefs[index] == Relief.Mountain) {
                mountain += weight
                range += relief
            } else height += relief
            if (heightOnly) continue
            val look = looks[index]!!
            val colorWeight = when {
                !isMixed -> weight * weight
                weight < 0.001f -> 0f
                look === looks[tile] -> weight * falloff * ownSpread
                else -> weight * falloff * spread(look, x, z)
            }
            colorSum += colorWeight
            r += colorWeight * look.r
            g += colorWeight * look.g
            b += colorWeight * look.b
            grass += colorWeight * look.grass
            sand += colorWeight * look.sand
            rock += colorWeight * look.rock
            snow += colorWeight * look.snow
        }
        // Far from the tile nothing has a say
        height = if (weightSum <= 0f) 0f else if (mountain == 0f) height / weightSum else {
            // Mountains run out gently towards other land. Among themselves their share is 1, and nothing comes off.
            val share = mountain / weightSum
            val around = if (mountain < weightSum) height / (weightSum - mountain) else 0f
            mix(around, range / mountain, share * (0.25f + 0.75f * share))
        }

        // Rivers meander more than borders do, and are nowhere the same width
        val river = if (rivers[tile] == 0) 1f else riverDistance(
            tile, localX, localZ,
            (hillNoise(x, z, 15) - 0.5f) * MEANDER + warpX * 0.3f, (hillNoise(x, z, 16) - 0.5f) * MEANDER + warpZ * 0.3f,
            // Pools and narrows, and wide where it comes to the sea
            width = mix(0.70f, 1.12f, smoothStep(0.3f, 0.7f, hillNoise(x, z, 17))) + 0.38f * smoothStep(0.10f, 0.0f, height)
        )
        // Just enough for the shader to tell a marsh from the sea: no surf, no beaches
        out.river = if (reliefs[tile] == Relief.Marsh) min(river, 0.97f) else river
        if (river < 1f && height > 0f) height = mix(min(height, 0.025f), height, smoothStep(0.36f, 0.78f, river))
        out.height = height
        if (heightOnly) return
        out.r = r / colorSum
        out.g = g / colorSum
        out.b = b / colorSum
        out.grass = grass / colorSum
        out.sand = sand / colorSum
        out.rock = rock / colorSum
        out.snow = snow / colorSum
        if (mountain == 0f) return
        // The meadows around a mountain end at its foot, and do not go on wherever there is a ledge
        val bare = smoothStep(0.36f, 0.66f, height + 0.30f * (gullyNoise(x, z, 44) - 0.5f)) * smoothStep(0.12f, 0.45f, mountain / weightSum)
        // Little light gets into the gullies
        val dark = 1 - 0.62f * bare * cleft / mountain
        out.r = mix(out.r, MOUNTAIN.r, bare) * dark
        out.g = mix(out.g, MOUNTAIN.g, bare) * dark
        out.b = mix(out.b, MOUNTAIN.b, bare) * dark
        out.grass *= 1 - bare
        out.sand *= 1 - bare
        out.rock = mix(out.rock, 1f, bare)
    }

    /** Always the same for a tile, 0 to 1 */
    private fun chance(tile: Int, seed: Int) = Noise3D.hash(grid.column[tile], grid.row[tile], seed)

    /**
     *  One mountain's part of a range: its summit, and the crests that lead from there to the mountains next to it. Where those meet, half way, both have the
     *  same place and height, so that the crest of a range goes on across all of its tiles.
     */
    private inner class Massif(tile: Int) {
        /** Each is a mountain in its own right, and some are much higher than those around them */
        val peak: Float
        /** Summits do not stand in rows, as the middles of tiles do */
        val summitX = (chance(tile, 61) - 0.5f) * 0.62f
        val summitZ = (chance(tile, 62) - 0.5f) * 0.62f
        var crests = 0
            private set
        /** From the summit to the end of each crest, and how high that is */
        val towardsX = FloatArray(6)
        val towardsZ = FloatArray(6)
        val saddle = FloatArray(6)

        init {
            peak = peakOf(tile)
            for (k in 0 until 6) {
                if (!isMountainBeside(tile, k)) continue
                val other = grid.neighbors[tile * 6 + k]
                val link = linkBetween(tile, other)
                // Where three mountains meet, the weakest of the three links is a valley, or the crests would make a net of triangles
                val isValley = isWeaker(tile, other, k + 1, link) || isWeaker(tile, other, k + 5, link)
                // The place is that of the edge, whichever side it is seen from
                val slide = (Noise3D.hash(min(tile, other), max(tile, other), 64) - 0.5f) * (if (tile < other) 0.5f else -0.5f)
                towardsX[crests] = NEIGHBOR_X[k] / 2 - NEIGHBOR_Z[k] / HexGrid3D.SQRT3 * slide - summitX
                towardsZ[crests] = NEIGHBOR_Z[k] / 2 + NEIGHBOR_X[k] / HexGrid3D.SQRT3 * slide - summitZ
                saddle[crests++] = min(peakOf(tile), peakOf(other)) * (if (isValley) 0.46f else 0.62f + 0.14f * link)
            }
        }

        /** The direction of the range here. Opposite ways are the same, hence the double angle. */
        private val axis: Float
        init {
            var x = 0.3f * (chance(tile, 65) - 0.5f)
            var z = 0.3f * (chance(tile, 66) - 0.5f)
            for (k in 0 until crests) {
                val angle = 2 * atan2(towardsZ[k], towardsX[k])
                x += cos(angle) * saddle[k]
                z += sin(angle) * saddle[k]
            }
            axis = atan2(z, x) / 2
        }
        private val axisX = cos(axis)
        private val axisZ = sin(axis)
        private val phase = chance(tile, 67) * 40f

        /** Which way each face of the summit looks, times how steep it is */
        private val faceX = FloatArray(FACES)
        private val faceZ = FloatArray(FACES)
        init {
            for (k in 0 until FACES) {
                val angle = (k + 0.7f * chance(tile, 70 + k)) * 2 * PI.toFloat() / FACES + phase
                val steepness = 1.0f + 0.35f * chance(tile, 80 + k)
                faceX[k] = cos(angle) * steepness
                faceZ[k] = sin(angle) * steepness
            }
        }

        /** Ribs that run down from the crest on both sides, with gullies between them, about -0.45 to 0.55 */
        fun spurs(dx: Float, dz: Float): Float {
            val along = dx * axisX + dz * axisZ
            val across = dz * axisX - dx * axisZ
            val broad = 1 - abs(2 * Noise3D.value(phase + along * 3.1f, phase + across * 1.05f, 25) - 1)
            val narrow = 1 - abs(2 * Noise3D.value(phase + along * 6.4f, phase - across * 1.9f, 39) - 1)
            return 0.72f * broad * (0.5f + 0.5f * broad) + 0.28f * narrow - 0.45f
        }

        private fun isWeaker(tile: Int, other: Int, side: Int, link: Float): Boolean {
            if (!isMountainBeside(tile, side % 6)) return false
            val third = grid.neighbors[tile * 6 + side % 6]
            return link < linkBetween(tile, third) && link < linkBetween(other, third)
        }

        /** Relative to the middle of the tile */
        fun height(dx: Float, dz: Float): Float {
            val px = dx - summitX
            val pz = dz - summitZ
            // A horn of flat faces that meet in sharp edges, not a cone
            var out = 0f
            for (k in 0 until FACES) out = max(out, (px * faceX[k] + pz * faceZ[k]))
            val distance = 0.25f * sqrt(px * px + pz * pz) + 0.75f * out
            // A great summit is a broad one as well, though not at its foot
            var best = flank(peak, distance * (if (peak > GREAT) mix(0.80f, 1.04f, smoothStep(0.3f, 0.9f, distance)) else 1f))
            for (k in 0 until crests) {
                val crestX = towardsX[k]
                val crestZ = towardsZ[k]
                val along = ((px * crestX + pz * crestZ) / (crestX * crestX + crestZ * crestZ)).coerceIn(0f, 1f)
                val offX = px - crestX * along
                val offZ = pz - crestZ * along
                // Steeply down from the summit, then level towards the saddle
                best = max(best, flank(mix(peak, saddle[k], along * (2 - along)), sqrt(offX * offX + offZ * offZ)))
            }
            return best
        }

        /** Hollow, as ice and water leave it: steep below the crest, gentle at the foot */
        private fun flank(crest: Float, distance: Float): Float {
            val near = 1 - distance / FLANK
            return if (near <= 0f) 0f else crest * near * (0.24f + 0.76f * near)
        }
    }

    private fun isMountainBeside(tile: Int, side: Int) = grid.neighbors[tile * 6 + side].let { it >= 0 && reliefs[it] == Relief.Mountain }
    private fun linkBetween(a: Int, b: Int) = Noise3D.hash(min(a, b), max(a, b), 63)
    /** The highest of its neighbours is a great summit, so there is one every few tiles in any range */
    private fun peakOf(tile: Int): Float {
        val rank = chance(tile, 60)
        for (k in 0 until 6) if (isMountainBeside(tile, k) && chance(grid.neighbors[tile * 6 + k], 60) > rank) return 1.66f + 0.30f * rank
        return GREAT + 0.08f + 0.18f * rank
    }

    /** Of the point [sample] is at: how deep in a gully it lies, times the weight of the mountains */
    private var cleft = 0f

    /**
     *  The blend with the tiles around it does the rest: among mountains the range stays as high as it is, towards other land it runs out.
     *  @param dx,dz Position relative to the tile's centre
     */
    private fun mountainHeight(tile: Int, x: Float, z: Float, dx: Float, dz: Float, weight: Float): Float {
        val massif = massifs[tile] ?: return 0.2f
        // Nothing in nature is straight
        val px = dx + (hillNoise(x, z, 34) - 0.5f) * 0.40f + (fineNoise(x, z, 35) - 0.5f) * 0.13f
        val pz = dz + (hillNoise(x, z, 36) - 0.5f) * 0.40f + (fineNoise(x, z, 37) - 0.5f) * 0.13f
        val height = massif.height(px, pz)
        val slope = (height * (massif.peak - height)).coerceIn(0f, 0.60f)
        val spur = massif.spurs(px, pz)
        cleft += weight * smoothStep(0.05f, -0.36f, spur) * smoothStep(0f, 0.35f, slope)
        return min(MAX_PEAK, 0.17f + height + slope * (1.25f * spur + 0.30f * (gullyNoise(x, z, 39) - 0.5f)) - 0.10f * height * abs(gullyNoise(x, z, 45) - 0.5f))
    }

    private fun reliefHeight(tile: Int, x: Float, z: Float, dx: Float, dz: Float, weight: Float): Float {
        if (reliefs[tile] == Relief.Mountain) return mountainHeight(tile, x, z, dx, dz, weight)
        if (reliefs[tile] == Relief.Reef) return reefHeight(x, z, dx, dz)
        val height = reliefHeight(tile, x, z, sqrt(dx * dx + dz * dz))
        if (reliefs[tile] != Relief.Flat && reliefs[tile] != Relief.Hill) return height
        // Foothills on the side of a mountain
        var nearness = 0f
        for (k in 0 until 6) {
            val neighbor = grid.neighbors[tile * 6 + k]
            if (neighbor < 0 || reliefs[neighbor] != Relief.Mountain) continue
            val awayX = dx - NEIGHBOR_X[k]
            val awayZ = dz - NEIGHBOR_Z[k]
            nearness = max(nearness, smoothStep(1.75f, 1.0f, sqrt(awayX * awayX + awayZ * awayZ)))
        }
        return height + nearness * (if (isLevel[tile]) 0.3f else 1f) * (0.10f + 0.34f * smoothStep(0.35f, 0.85f, fineNoise(x, z, 43)))
    }

    /** A long wall that the waves break on, a lagoon behind it with patches of coral, and an islet of sand */
    private fun reefHeight(x: Float, z: Float, dx: Float, dz: Float): Float {
        val distance = sqrt(dx * dx + dz * dz)
        val curve = 0.17f * sin(dx * 2.7f + 1f) + 0.22f * (fineNoise(x, z, 51) - 0.5f)
        // Broken by channels through which the tide runs
        val wall = smoothStep(0.26f, 0.10f, abs(dz - 0.36f - curve)) * smoothStep(0.10f, 0.24f, hillNoise(x, z, 52))
        val patches = smoothStep(0.30f, 0.10f, abs(dz + 0.26f - curve * 0.8f)) * smoothStep(0.34f, 0.50f, gullyNoise(x, z, 53))
        val inside = smoothStep(1.00f, 0.55f, distance + 0.5f * (fineNoise(x, z, 55) - 0.5f))
        val lagoon = inside * smoothStep(0.60f, 0.40f, dz - curve)
        val bed = mix(-0.34f, -0.085f, lagoon)
        val height = mix(bed, -0.038f, max(wall, patches) * inside)
        val islet = sqrt((dx - 0.46f) * (dx - 0.46f) + (dz + 0.08f) * (dz + 0.08f) * 1.7f) + 0.10f * (fineNoise(x, z, 54) - 0.5f)
        return max(height, mix(0.085f, -0.30f, smoothStep(0.05f, 0.34f, islet)))
    }

    private fun reliefHeight(tile: Int, x: Float, z: Float, distance: Float): Float = when (reliefs[tile]) {
        // A swell longer than a tile, too gentle to be taken for hills. Without any, a plain looks like a table top.
        Relief.Flat -> 0.13f + (if (isLevel[tile]) 0.012f else 0.055f) * smoothStep(0.2f, 0.8f, swellNoise(x, z, 21))
        Relief.Hill -> 0.17f + 0.55f * smoothStep(0.2f, 0.9f, hillNoise(x, z, 22)) * smoothStep(1.25f, 0.45f, distance) + 0.12f * fineNoise(x, z, 23)
        Relief.Mountain, Relief.Reef -> 0.2f // have their own
        Relief.Island -> mix(0.10f, -0.16f, smoothStep(0.74f, 0.98f, distance + 0.12f * (fineNoise(x, z, 31) - 0.5f))) // what stands on it is a landmark
        Relief.Plinth -> 0.14f
        Relief.Crater -> mix(0.02f, 0.14f, smoothStep(0.26f, 0.60f, distance)) // the hollow; its rim and walls are a landmark
        // A bowl with a rim of what was thrown out of it. Not below the sea, or it would be a pond.
        Relief.Blast -> mix(0.05f, 0.20f, smoothStep(0.14f, 0.50f, distance)) + 0.22f * smoothStep(0.24f, 0.02f, abs(distance + 0.14f * (fineNoise(x, z, 56) - 0.5f) - 0.58f)) + 0.03f * gullyNoise(x, z, 57)
        // Sandbanks and deeper channels
        Relief.Coast -> -0.09f - 0.15f * smoothStep(0.25f, 0.75f, hillNoise(x, z, 26)) - 0.17f * smoothStep(0.40f, 0.80f, warpNoise(x, z, 27))
        Relief.Ocean -> -0.50f - 0.20f * hillNoise(x, z, 40)
        Relief.Lake -> -0.20f
        Relief.Marsh -> -0.035f + 0.13f * fineNoise(x, z, 27)
        Relief.Oasis -> mix(-0.16f, 0.14f, smoothStep(0.18f, 0.48f, distance + 0.2f * (fineNoise(x, z, 28) - 0.5f)))
        Relief.Ice -> -0.10f + 0.24f * smoothStep(0.36f, 0.56f, fineNoise(x, z, 29))
        Relief.Atoll -> -0.16f + 0.27f * smoothStep(0.24f, 0.05f, abs(distance - 0.55f)) * smoothStep(0.3f, 0.5f, hillNoise(x, z, 30))
    }

    /** Distance to the nearest river as a fraction of [RIVER_REACH], capped at 1 */
    private fun riverDistance(tile: Int, localX: Float, localZ: Float, wobbleX: Float, wobbleZ: Float, width: Float): Float {
        val bits = rivers[tile]
        if (bits == 0) return 1f
        val px = localX + wobbleX
        val pz = localZ + wobbleZ
        val reach = RIVER_REACH * width
        var best = reach * reach
        for (k in 0 until 6) {
            val cornerX = CORNER_X[k]
            val cornerZ = CORNER_Z[k]
            if (bits and (1 shl k) != 0)
                best = min(best, segmentDistance2(px, pz, cornerX, cornerZ, CORNER_X[(k + 1) % 6], CORNER_Z[(k + 1) % 6]))
            if (bits and (64 shl k) != 0)
                best = min(best, segmentDistance2(px, pz, cornerX, cornerZ, cornerX * 2, cornerZ * 2))
        }
        return min(1f, sqrt(best) / reach)
    }

    private fun segmentDistance2(px: Float, pz: Float, ax: Float, az: Float, bx: Float, bz: Float): Float {
        val dx = bx - ax
        val dz = bz - az
        val t = (((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz)).coerceIn(0f, 1f)
        val ex = px - ax - t * dx
        val ez = pz - az - t * dz
        return ex * ex + ez * ez
    }

    companion object {
        /** How far from its centre a tile influences the land */
        const val REACH = 1.6f
        private const val WARP = 0.34f
        /** How far the side of a mountain reaches from its crest */
        private const val FLANK = 1.50f
        /** Summits higher than this are the great ones */
        private const val GREAT = 2.04f
        /** Of a summit */
        private const val FACES = 5
        /** The camera and the search for what a finger points at rely on nothing being higher */
        private const val MAX_PEAK = Map3DCamera.MAX_TERRAIN_HEIGHT - 0.22f

        // Base ruleset names that have no entry in Constants
        const val LAKES = "Lakes"
        const val ATOLL = "Atoll"
        const val OASIS = "Oasis"
        const val MARSH = "Marsh"
        const val FALLOUT = "Fallout"
        const val FLOOD_PLAINS = "Flood plains"

        private const val MEANDER = 0.55f
        /** Distance at which a river stops shaping its banks */
        const val RIVER_REACH = 0.42f

        private val CRATER = Look(0.70f, 0.585f, 0.42f, sand = 1f)
        private val SHALLOWS = Look(0.74f, 0.68f, 0.48f, sand = 1f)
        private val REEF = Look(0.70f, 0.60f, 0.42f, sand = 1f)
        private val DEEP = Look(0.30f, 0.34f, 0.36f, sand = 0.4f)
        private val LAKE = Look(0.42f, 0.45f, 0.32f, sand = 0.5f)
        private val ICE = Look(0.76f, 0.83f, 0.89f, snow = 1f)
        private val MOUNTAIN = Look(0.46f, 0.45f, 0.44f, rock = 1f)
        private val LOOKS = hashMapOf(
            Constants.grassland to Look(0.35f, 0.47f, 0.21f, grass = 1f),
            Constants.plains to Look(0.585f, 0.565f, 0.315f, grass = 0.7f, sand = 0.2f),
            Constants.desert to Look(0.81f, 0.70f, 0.515f, sand = 1f),
            Constants.tundra to Look(0.45f, 0.44f, 0.29f, grass = 0.72f, rock = 0.26f, snow = 0.02f),
            Constants.snow to Look(0.76f, 0.80f, 0.86f, snow = 1f),
        )

        /** Natural wonders turn into mountains or plains in the ruleset, whatever land they lie in */
        private val WONDER_GROUNDS = LOOKS.let { looks ->
            val grass = looks[Constants.grassland]!!
            val plains = looks[Constants.plains]!!
            val desert = looks[Constants.desert]!!
            hashMapOf(
                "Mount Fuji" to grass, "Mount Kilimanjaro" to plains, "Mount Kailash" to looks[Constants.tundra]!!, "Mount Sinai" to desert, "Sri Pada" to grass,
                "Cerro de Potosi" to plains, "Rock of Gibraltar" to grass, "Grand Mesa" to plains, "Uluru" to Look(0.76f, 0.58f, 0.42f, sand = 1f),
                "Old Faithful" to Look(0.60f, 0.57f, 0.48f, sand = 0.4f, rock = 0.2f), "King Solomon's Mines" to plains, "El Dorado" to grass, "Fountain of Youth" to grass
            )
        }
    }
}
