package com.unciv.logic.lens

import com.unciv.Constants
import com.unciv.logic.automation.unit.CityLocationTileRanker
import com.unciv.logic.city.City
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyFlags
import com.unciv.logic.lens.LensReason.Impact
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.tile.ResourceType
import com.unciv.models.ruleset.tile.TileResource
import com.unciv.models.ruleset.unique.GameContext
import com.unciv.models.ruleset.unique.UniqueType

/**
 *  [MapLens.Settler]: where to found a city, and why (not).
 *
 *  Scores come from [CityLocationTileRanker], the same code that sends AI settlers places.
 *  Unlike the AI, this never uses knowledge [viewer] doesn't have: a city [viewer] has not discovered does not
 *  block a tile here, unless [settler] is already standing on it (as then the game's refusal is visible anyway).
 */
class SettlerLens(private val viewer: Civilization, private val settler: MapUnit?) {
    companion object {
        /** How far from the settler to look */
        const val searchRange = 5
        /** How many of the best tiles to mark */
        const val recommendedCount = 3
        /** Percentage lost per tile of distance, same as in [CityLocationTileRanker.getBestTilesToFoundCity] */
        private const val distancePenaltyPercent = 3
        /** A good location must beat the minimum for an acceptable one by this factor (roughly the better half of
         *  all land on generated maps), so the best of a bad lot isn't called good... */
        private const val goodFactorOverMinimum = 1.5f
        /** ... and score this fraction of the best location in range, so that in rich lands the lens still discriminates */
        private const val goodFractionOfBest = 0.8f
        /** Cities further away than this from a tile don't influence its score, see [CityLocationTileRanker] */
        private const val cityInfluenceRange = 7
        /** The ranker looks at tiles up to this distance from the city center */
        private const val rankedRadius = 2
        private const val promiseRange = 6
    }

    private val gameInfo = viewer.gameInfo
    private val modConstants = gameInfo.ruleset.modOptions.constants
    private val settlerTile = settler?.getTile()
    private val foundingUniques = settler?.run {
        (getMatchingUniques(UniqueType.FoundCity, GameContext.IgnoreConditionals)
            + getMatchingUniques(UniqueType.FoundPuppetCity, GameContext.IgnoreConditionals)).toList()
    }

    private class Candidate(val tile: Tile, val nearbyCities: List<City>, val blockedReason: LensReason?, val score: Float)

    fun getTiles(): List<LensTile> {
        // This order matters for performance on large maps: filter cities once per origin, not once per tile
        val origins = if (settlerTile != null) listOf(settlerTile)
            else viewer.cities.map { it.getCenterTile() } +
                viewer.units.getCivUnits().filter { it.hasUnique(UniqueType.FoundCity) }.map { it.getTile() }
        if (origins.isEmpty()) return emptyList()

        val throwawayLuxuries = HashSet<TileResource>()
        val baseTileMap = HashMap<Tile, Float>()
        for (origin in origins)
            origin.forEachTileInDistance(searchRange + rankedRadius) { tile ->
                if (tile !in baseTileMap && viewer.hasExplored(tile))
                    CityLocationTileRanker.rankTile(tile, viewer, false, throwawayLuxuries, baseTileMap)
            }
        // Assume unexplored tiles are worth the average of the explored tiles around us
        val unexploredTilePrior = if (baseTileMap.isEmpty()) 0f else baseTileMap.values.average().toFloat()

        val allCities = gameInfo.getCities().toList()
        val candidates = LinkedHashMap<Tile, Candidate>()
        for (origin in origins) {
            val nearbyCities = allCities.filter {
                it.getCenterTile().aerialDistanceTo(origin) <= searchRange + cityInfluenceRange
            }
            origin.forEachTileInDistance(searchRange) { tile ->
                if (tile in candidates || !viewer.hasExplored(tile)) return@forEachTileInDistance
                val blockedReason = getBlockedReason(tile, nearbyCities)
                val score = if (blockedReason != null) 0f
                    else CityLocationTileRanker.rankTileToSettle(tile, viewer, nearbyCities.asSequence(), baseTileMap, unexploredTilePrior) *
                        (100 - getDistancePenalty(tile)) / 100
                candidates[tile] = Candidate(tile, nearbyCities, blockedReason, score)
            }
        }

        val legal = candidates.values.filter { it.blockedReason == null }
        val minimum = modConstants.minimumCityLocationTileValue // Same bar the AI uses
        // Where a settler would walk into the enemy's arms, however good the land
        val dangers = legal.mapNotNull { candidate -> getDanger(candidate.tile)?.let { candidate.tile to it } }.toMap()
        val safe = legal.filter { it.tile !in dangers }
        val goodThreshold = maxOf(minimum * goodFactorOverMinimum, (safe.maxOfOrNull { it.score } ?: 0f) * goodFractionOfBest)
        val recommended = safe.filter { it.score >= minimum && !isOccupied(it.tile) }
            .sortedByDescending { it.score }.take(recommendedCount).mapTo(HashSet()) { it.tile }

        return candidates.values.map { candidate ->
            val tile = candidate.tile
            val band = when {
                candidate.blockedReason != null -> LensBand.Blocked
                dangers[tile]?.isHere == true -> LensBand.Poor
                candidate.score >= goodThreshold && tile !in dangers && !breaksPromise(tile) -> LensBand.Good
                candidate.score >= minimum -> LensBand.Okay
                else -> LensBand.Poor
            }
            LensTile(
                tile.position,
                // Everybody knows you can't settle the sea, so don't darken half the map to say so
                fill = if (tile.isWater) null else LensColors.ofBand(band),
                band = band,
                outline = if (tile.isWater) null else LensColors.outlineOfBand(band),
                isHatched = band == LensBand.Blocked && !tile.isWater,
                score = candidate.score.takeIf { band != LensBand.Blocked },
                isHighlighted = tile in recommended
            ) {
                if (candidate.blockedReason != null) listOf(candidate.blockedReason)
                else listOfNotNull(dangers[tile]?.reason) + getReasons(candidate)
            }
        }
    }

    /** Mirrors [Tile.canBeSettled] and the checks of the "Found city" unit action, but says why and respects fog of war.
     *  @return null if a city can be founded on [tile] */
    private fun getBlockedReason(tile: Tile, nearbyCities: List<City>): LensReason? {
        fun blocked(text: String, link: String = "") = LensReason(text, Impact.Negative, link)

        if (viewer.isOneCityChallenger() && viewer.hasEverOwnedOriginalCapital)
            return blocked("You can only have one city in a One City Challenge")
        if (tile.isWater) return blocked("Cities can't be founded on water")
        if (tile.isImpassible()) return blocked("Impassable terrain", "Terrain/${tile.lastTerrain.name}")

        val tooClose = nearbyCities.mapNotNull { city ->
            val center = city.getCenterTile()
            val limit = if (center.getContinent() == tile.getContinent()) modConstants.minimalCityDistance
                else modConstants.minimalCityDistanceOnDifferentContinents
            val distance = center.aerialDistanceTo(tile)
            if (distance > limit) null else Triple(city, distance, limit)
        }
        val knownCity = tooClose.filter { viewer.hasExplored(it.first.getCenterTile()) }.minByOrNull { it.second }
        if (knownCity != null) {
            val (city, distance, limit) = knownCity
            return if (distance == 0) blocked("There is already a city here")
                else if (distance == 1) blocked("Too close to [${city.name}]: [$distance] tile away, the minimum is [${limit + 1}]")
                else blocked("Too close to [${city.name}]: [$distance] tiles away, the minimum is [${limit + 1}]")
        }
        if (tooClose.isNotEmpty() && tile == settlerTile)
            return blocked("Too close to an undiscovered city")

        val owner = tile.getOwner()
        if (owner != null && owner != viewer)
            return blocked(if (viewer.knows(owner)) "Territory of [${owner.civName}]" else "Territory of an unknown civilization")

        if (settler != null && foundingUniques!!.none { it.conditionalsApply(GameContext(unit = settler, tile = tile)) })
            return blocked("This unit can't found a city here")
        return null
    }

    /** [isHere]: the enemy holds the tile itself, not merely the ground around it */
    private class Danger(val reason: LensReason, val isHere: Boolean)

    /** Enemy soldiers in sight */
    private val enemies by lazy {
        viewer.viewableTiles.mapNotNull { it.militaryUnit }.filter { viewer.isAtWarWith(it.civ) && it.isVisibleTo(viewer) }
    }

    /** As the player last saw it */
    private fun hasKnownCamp(tile: Tile) = tile.getShownImprovement(viewer)
        ?.let { gameInfo.ruleset.tileImprovements[it] }?.isBarbarianCampEquivalent() == true

    /**
     *  Only what the player can see. A camp puts new units on the tiles next to it. A soldier in sight can be on
     *  any tile within its movement next turn, on open ground; rough ground shortens that, which errs on the safe side.
     */
    private fun getDanger(tile: Tile): Danger? {
        fun danger(text: String, isHere: Boolean, link: String = "") = Danger(LensReason(text, Impact.Negative, link), isHere)
        if (hasKnownCamp(tile)) return danger("Barbarian encampment here", true)
        if (enemies.any { it.getTile() == tile }) return danger("Enemy unit here", true)
        if (tile.neighbors.any { viewer.hasExplored(it) && hasKnownCamp(it) }) return danger("Barbarian encampment next to this tile", false)
        val isInReach = enemies.any {
            (tile.isWater || !it.baseUnit.isWaterUnit) && it.getTile().aerialDistanceTo(tile) <= it.getMaxMovement()
        }
        return if (isInReach) danger("Enemy unit within reach", false) else null
    }

    private fun getDistancePenalty(tile: Tile): Int =
        if (settlerTile == null) 0
        else (settlerTile.aerialDistanceTo(tile) * distancePenaltyPercent).coerceAtMost(99)

    /** Only looks at our own units, which are all we'd be sure to know about */
    private fun isOccupied(tile: Tile): Boolean {
        val unit = tile.civilianUnit ?: return false
        return settler != null && unit != settler && unit.civ == viewer
    }

    private fun getPromisedCivs(tile: Tile): List<Civilization> =
        viewer.getKnownCivs().filter { other ->
            other.isMajorCiv() && !viewer.isAtWarWith(other)
                && other.getDiplomacyManager(viewer)!!.hasFlag(DiplomacyFlags.AgreedToNotSettleNearUs)
                && other.cities.any {
                    it.getCenterTile().aerialDistanceTo(tile) <= promiseRange && viewer.hasExplored(it.getCenterTile())
                }
        }.toList()

    private fun breaksPromise(tile: Tile) = getPromisedCivs(tile).isNotEmpty()

    private fun getReasons(candidate: Candidate): List<LensReason> {
        val tile = candidate.tile
        val reasons = ArrayList<LensReason>()
        fun positive(text: String, link: String = "") { reasons += LensReason(text, Impact.Positive, link) }
        fun neutral(text: String, link: String = "") { reasons += LensReason(text, Impact.Neutral, link) }
        fun negative(text: String, link: String = "") { reasons += LensReason(text, Impact.Negative, link) }

        for (civ in getPromisedCivs(tile))
            negative("Breaks your promise to [${civ.civName}] not to settle near them")
        if (isOccupied(tile)) negative("Occupied by your [${tile.civilianUnit!!.name}]")

        if (tile.isAdjacentTo(Constants.freshWater, viewer)) positive("Fresh water")
        else negative("No fresh water")
        if (tile.isAdjacentToCoast()) positive("Coastal")
        if (tile.isHill()) positive("On a hill: extra production and defense")

        val workRange = modConstants.cityWorkRange
        val cityTiles = tile.getTilesInDistance(workRange).toList()
        val knownTiles = cityTiles.filter { viewer.hasExplored(it) }
        addResourceReasons(knownTiles, reasons)
        for (wonder in knownTiles.mapNotNull { it.naturalWonder }.distinct())
            positive("Natural wonder: [$wonder]", "Terrain/$wonder")

        val nearTiles = knownTiles.filter { it != tile && it.aerialDistanceTo(tile) <= rankedRadius && it.getOwner().let { owner -> owner == null || owner == viewer } }
        val stats = nearTiles.map { it.stats.getTileStats(null, viewer) }
        val food = stats.sumOf { it.food.toInt() }
        val production = stats.sumOf { it.production.toInt() }
        neutral(if (rankedRadius == 1) "[$food] food and [$production] production within [$rankedRadius] tile"
            else "[$food] food and [$production] production within [$rankedRadius] tiles")

        val unexplored = cityTiles.size - knownTiles.size
        if (unexplored > 0) neutral(tiles(unexplored, "unexplored tile in range", "unexplored tiles in range"))
        val foreignTiles = knownTiles.count { it.getOwner() != null && it.getOwner() != viewer }
        if (foreignTiles > 0)
            negative(tiles(foreignTiles, "tile in range belongs to other civilizations", "tiles in range belong to other civilizations"))
        for (city in candidate.nearbyCities) {
            if (city.civ != viewer) continue
            val shared = cityTiles.count { it.aerialDistanceTo(city.getCenterTile()) <= workRange }
            if (shared > 0) negative(if (shared == 1) "Shares [$shared] tile with [${city.name}]"
                else "Shares [$shared] tiles with [${city.name}]")
        }

        if (settlerTile != null && settlerTile != tile) {
            val distance = settlerTile.aerialDistanceTo(tile)
            negative(if (distance == 1) "Distance from the settler: [$distance] tile"
                else "Distance from the settler: [$distance] tiles")
        }
        return reasons
    }

    private fun tiles(count: Int, one: String, many: String) = "[$count] ${if (count == 1) one else many}"

    private fun addResourceReasons(tiles: List<Tile>, reasons: ArrayList<LensReason>) {
        val resources = tiles.filter { viewer.canSeeResource(it.tileResource) && it.getOwner().let { owner -> owner == null || owner == viewer } }
            .groupBy { it.tileResource!! }
        for (resource in resources.keys.filter { it.resourceType == ResourceType.Luxury })
            reasons += if (viewer.hasResource(resource)) LensReason("Duplicate luxury: [${resource.name}]", Impact.Neutral, resource.makeLink())
                else LensReason("New luxury: [${resource.name}]", Impact.Positive, resource.makeLink())
        for ((resource, resourceTiles) in resources) {
            if (resource.resourceType != ResourceType.Strategic) continue
            reasons += LensReason("Strategic resource: [${resource.name}] ([${resourceTiles.sumOf { it.resourceAmount }}])", Impact.Positive, resource.makeLink())
        }
    }
}
