package com.unciv.logic.city.managers

import com.unciv.logic.city.City
import com.unciv.logic.city.CityFlags
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.tile.ResourceType
import kotlin.math.roundToInt

/** What taking or annexing a city does to happiness. Changes nothing. */
object OccupationForecast {
    /**
     *  The happiness of [civ] once [city] is its puppet, or a full part of its empire. The city can still belong to its previous owner.
     *
     *  Almost all of the change is in the city's own list: unhappiness for the city and its citizens, more of it if annexed without a courthouse.
     *  A captured city also loses citizens and buildings, and can bring new luxuries.
     */
    fun getHappiness(civ: Civilization, city: City, isPuppet: Boolean): Int {
        val isCapture = city.civ != civ
        val copy = city.clone()
        copy.isPuppet = isPuppet
        copy.setTransients(civ, claimTiles = false)
        if (isCapture) {
            val conquest = CityConquestFunctions(city)
            for (building in conquest.getBuildingsDestroyedOnCapture()) copy.cityConstructions.builtBuildings.remove(building.name)
            for (building in city.cityConstructions.getBuiltBuildings())
                if (building.isNationalWonder) copy.cityConstructions.builtBuildings.remove(building.name)
            copy.setTransients(civ, claimTiles = false) // For the buildings that are left
            copy.population.addPopulation(-conquest.getPopulationLostOnCapture())
            if (city.foundingCivObject != civ) copy.setFlag(CityFlags.Resistance, copy.population.population)
        }
        copy.cityStats.update(updateCivStats = false)

        val breakdown = civ.stats.getHappinessBreakdown()
        val withoutCity = breakdown.values.sum() - if (isCapture) 0f else city.cityStats.happinessList.values.sum()
        val luxuries = if (isCapture) getHappinessFromNewLuxuries(civ, copy, breakdown["Luxury resources"] ?: 0f) else 0f
        return (withoutCity + copy.cityStats.happinessList.values.sum() + luxuries).roundToInt()
    }

    private fun getHappinessFromNewLuxuries(civ: Civilization, city: City, fromPresentOnes: Float): Float {
        val present = civ.getCivResourceSupply().map { it.resource }.filter { it.resourceType == ResourceType.Luxury }.toSet()
        if (present.isEmpty()) return 0f // Too early in the game to know what one is worth
        val new = city.getResourcesGeneratedByCity()
            .filter { it.amount > 0 && it.resource.resourceType == ResourceType.Luxury }
            .map { it.resource }.toSet() - present
        return new.size * fromPresentOnes / present.size
    }
}
