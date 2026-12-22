package com.unciv.ui.screens.cityscreen.panels

import com.unciv.logic.city.City
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.stats.Stat
import com.unciv.models.stats.Stats
import kotlin.math.roundToInt

/**
 *  What a building would do for a city if it stood there now.
 *
 *  Calculated by comparing two copies of the city, with and without the building, so percentages, policies and
 *  "for every ..." effects are all in. The city, its civilization and the map stay untouched.
 *  Not included: effects on other cities, free gifts on completion, and that citizens may be reassigned.
 */
class ConstructionPreview private constructor(
    /** Change of the city's yields per turn. Gold is after [maintenance]. */
    val change: Stats,
    /** Gold per turn, after all reductions */
    val maintenance: Int,
    val unlocks: List<Unlock>
) {
    /**
     *  @param missingTech Technology that is also needed, if any
     *  @param citiesMissing In how many of the civilization's *other* cities the building is still needed
     */
    class Unlock(val building: Building, val missingTech: String?, val citiesMissing: Int = 0)

    companion object {
        fun get(city: City, building: Building): ConstructionPreview {
            val before = Simulated(city, building, isBuilt = false)
            val after = Simulated(city, building, isBuilt = true)
            return ConstructionPreview(
                after.stats - before.stats,
                (after.maintenance - before.maintenance).roundToInt(),
                getUnlocks(city, building)
            )
        }

        /** Only the [change] of a [ConstructionPreview] */
        fun getChange(city: City, building: Building): Stats =
            Simulated(city, building, isBuilt = true).stats - Simulated(city, building, isBuilt = false).stats

        private class Simulated(original: City, building: Building, isBuilt: Boolean) {
            val stats: Stats
            val maintenance: Float

            init {
                val copy = original.clone()
                if (isBuilt && !copy.cityConstructions.isBuilt(building.name))
                    copy.cityConstructions.builtBuildings.add(building.name)
                copy.setTransients(original.civ, claimTiles = false)
                val cityStats = copy.cityStats
                // As if the building was in production: a Settler would turn food into production,
                // "produce gold" would turn production into gold, and hide what the building does
                cityStats.update(building, updateCivStats = false)
                stats = cityStats.currentCityStats.clone()
                stats[Stat.Happiness] = cityStats.happinessList.values.sum()
                maintenance = copy.cityConstructions.getMaintenanceCosts()
            }
        }

        private fun getUnlocks(city: City, building: Building): List<Unlock> {
            val civ = city.civ
            // For a unique building, others name the one it replaces
            fun Building.isMeantBy(filter: String) = name == filter || replaces == filter || matchesFilter(filter, city.state)

            return city.getRuleset().buildings.values.mapNotNull { other ->
                if (other == building || city.cityConstructions.isBuilt(other.name)) return@mapNotNull null
                if (other.uniqueTo != null && other.uniqueTo != civ.civName) return@mapNotNull null
                if (civ.getEquivalentBuilding(other) != other) return@mapNotNull null
                if (other.isWonder && civ.gameInfo.getCities().any { it.cityConstructions.isBuilt(other.name) }) return@mapNotNull null
                if (other.isNationalWonder && civ.cities.any { it.cityConstructions.isBuilt(other.name) }) return@mapNotNull null

                val neededInAllCities = other.uniqueObjects.asSequence()
                    .filter { it.type == UniqueType.OnlyAvailable || it.type == UniqueType.CanOnlyBeBuiltWhen }
                    .flatMap { it.getModifiers(UniqueType.ConditionalBuildingBuiltAll) }
                    .firstOrNull { building.isMeantBy(it.params[0]) }
                val isNeededHere = other.requiredBuilding?.let { building.isMeantBy(it) } == true
                if (neededInAllCities == null && !isNeededHere) return@mapNotNull null

                val missingTech = other.requiredTechs().firstOrNull { !civ.tech.isResearched(it) }
                val citiesMissing = if (neededInAllCities == null) 0
                    else civ.cities.count {
                        it !== city && it.matchesFilter(neededInAllCities.params[1])
                            && !it.cityConstructions.containsBuildingOrEquivalent(building.name)
                    }
                Unlock(other, missingTech, citiesMissing)
            }.sortedBy { (if (it.missingTech == null) 0 else 2) + (if (it.citiesMissing == 0) 0 else 1) }
        }
    }
}
