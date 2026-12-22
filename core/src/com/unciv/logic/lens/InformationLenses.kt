package com.unciv.logic.lens

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.lens.LensReason.Impact
import com.unciv.logic.map.BFS
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.tile.ResourceType
import kotlin.math.ceil

/** The lenses that show facts instead of judging tiles */
internal object InformationLenses {
    private fun exploredTiles(viewer: Civilization) = viewer.gameInfo.tileMap.tileList.asSequence().filter { viewer.hasExplored(it) }

    private fun displayName(civ: Civilization, viewer: Civilization) =
        if (civ == viewer || viewer.knows(civ) || viewer.isSpectator()) "[${civ.civName}]" else "an unknown civilization"

    fun getResources(viewer: Civilization): List<LensTile> = exploredTiles(viewer)
        .filter { viewer.canSeeResource(it.tileResource) }
        .map { tile ->
            val resource = tile.tileResource!!
            LensTile(
                tile.position,
                fill = LensColors.ofResource(resource.resourceType),
                // A luxury we could add to our collection
                isHighlighted = resource.resourceType == ResourceType.Luxury && tile.getOwner() == null && !viewer.hasResource(resource)
            ) {
                val reasons = arrayListOf(LensReason("${resource.resourceType.name} resource", link = resource.makeLink()))
                if (tile.providesResources(viewer)) reasons += LensReason("Connected to your trade network", Impact.Positive)
                else {
                    val improvements = resource.getImprovements().joinToString { "{$it}" }
                    if (improvements.isNotEmpty()) reasons += LensReason("Improved by [$improvements]")
                }
                if (resource.resourceType == ResourceType.Luxury && !viewer.hasResource(resource))
                    reasons += LensReason("You don't have this luxury yet", Impact.Positive)
                reasons
            }
        }.toList()

    fun getYields(viewer: Civilization): List<LensTile> = exploredTiles(viewer)
        .map { tile -> LensTile(tile.position, statsProvider = { tile.stats.getTileStats(tile.getCity(), viewer) }) }
        .toList()

    fun getBorders(viewer: Civilization): List<LensTile> {
        val nextTiles = HashMap<Tile, LensReason>()
        for (city in viewer.cities) {
            val nextTile = city.expansion.chooseNewTileToOwn() ?: continue
            if (!viewer.hasExplored(nextTile)) continue
            val culture = city.cityStats.currentCityStats.culture
            val missing = city.expansion.getCultureToNextTile() - city.expansion.cultureStored
            nextTiles[nextTile] = if (culture <= 0f) LensReason("Next border tile of [${city.name}]")
                else LensReason("Next border tile of [${city.name}]: [${getTurnsText(ceil(missing / culture).toInt())}]", Impact.Positive)
        }
        return exploredTiles(viewer).filter { it.getOwner() != null || it in nextTiles }.map { tile ->
            val owner = tile.getOwner()
            LensTile(
                tile.position,
                fill = owner?.let { LensColors.ofTerritory(it.nation.getOuterColor()) },
                isHighlighted = tile in nextTiles
            ) {
                val reasons = ArrayList<LensReason>()
                nextTiles[tile]?.let { reasons += it }
                if (owner != null) reasons += LensReason("Territory of ${displayName(owner, viewer)}")
                reasons
            }
        }.toList()
    }

    private fun getTurnsText(turns: Int) = if (turns <= 1) "1 turn" else "$turns {turns}"

    fun getReligion(viewer: Civilization): List<LensTile> {
        val religionIndexes = viewer.gameInfo.religions.keys.withIndex().associate { it.value to it.index }
        return exploredTiles(viewer).mapNotNull { tile ->
            val city = tile.getCity() ?: return@mapNotNull null
            if (!viewer.hasExplored(city.getCenterTile())) return@mapNotNull null
            val religion = city.religion.getMajorityReligion()
            LensTile(
                tile.position,
                fill = if (religion == null) LensColors.noReligion else LensColors.ofReligion(religionIndexes[religion.name] ?: 0),
                isHighlighted = tile.isCityCenter() && (city.religion.religionThisIsTheHolyCityOf != null)
            ) {
                val reasons = ArrayList<LensReason>()
                if (religion == null) reasons += LensReason("[${city.name}] has no majority religion")
                else {
                    reasons += LensReason("[${city.name}] follows [${religion.getReligionDisplayName()}]")
                    reasons += LensReason("Followers: [${city.religion.getFollowersOfMajorityReligion()}] of [${city.population.population}]")
                }
                if ((city.religion.religionThisIsTheHolyCityOf != null)) reasons += LensReason("Holy City", Impact.Positive)
                reasons
            }
        }.toList()
    }

    /** In this game a trade route is a connection between a city and the capital, over roads or between harbors */
    fun getTradeRoutes(viewer: Civilization): List<LensTile> {
        val capital = viewer.getCapital()
        val connectedCities = viewer.cities.filter { it.isConnectedToCapital() }
        // Roads count as part of the network if they lead to a connected city, no matter how that is connected to the capital
        val network = HashSet<Tile>()
        for (city in connectedCities) {
            if (city.getCenterTile() in network) continue
            val bfs = BFS(city.getCenterTile()) { tile ->
                val owner = tile.getOwner()
                viewer.hasExplored(tile) && (tile.isCityCenter() || tile.hasConnection(viewer))
                    && (owner == null || viewer.diplomacyFunctions.canPassThroughTiles(owner))
            }
            bfs.stepToEnd()
            network.addAll(bfs.getReachedTiles())
        }

        return exploredTiles(viewer).mapNotNull { tile ->
            val owningCity = tile.getCity()?.takeIf { it.civ == viewer }
            val city = owningCity?.takeIf { tile.isCityCenter() }
            val isRoad = tile.roadStatus != RoadStatus.None && !tile.isCityCenter()
            if (city == null && !isRoad) {
                if (owningCity == null) return@mapNotNull null
                val isConnected = owningCity in connectedCities
                return@mapNotNull LensTile(
                    tile.position,
                    fill = if (isConnected) LensColors.connectedTerritory else LensColors.disconnectedTerritory
                ) {
                    listOf(if (isConnected) LensReason("[${owningCity.name}] is connected to the capital", Impact.Positive)
                        else LensReason("[${owningCity.name}] is not connected to the capital", Impact.Negative))
                }
            }
            val isPillaged = isRoad && tile.roadIsPillaged
            val isConnected = if (city != null) city in connectedCities else tile in network
            val reason = when {
                city != null && city == capital -> LensReason("Your capital, where all trade routes lead")
                city != null && isConnected -> LensReason("[${city.name}] is connected to the capital", Impact.Positive)
                city != null -> LensReason("[${city.name}] is not connected to the capital", Impact.Negative)
                isPillaged -> LensReason("Pillaged: this [${tile.roadStatus.name}] connects nothing", Impact.Negative)
                isConnected -> LensReason("Part of your trade network", Impact.Positive)
                else -> LensReason("This [${tile.roadStatus.name}] does not connect to your capital")
            }
            LensTile(
                tile.position,
                fill = when {
                    isPillaged -> LensColors.pillaged
                    isConnected -> LensColors.connected
                    else -> LensColors.disconnected
                },
                isHighlighted = city != null && !isConnected
            ) { listOf(reason) }
        }.toList()
    }
}
