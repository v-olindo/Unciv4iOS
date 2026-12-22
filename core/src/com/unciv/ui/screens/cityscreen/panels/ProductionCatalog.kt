package com.unciv.ui.screens.cityscreen.panels

import com.unciv.logic.city.City
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.IConstruction
import com.unciv.models.ruleset.INonPerpetualConstruction
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.ruleset.RejectionReason
import com.unciv.models.ruleset.RejectionReasonType
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.stats.Stats

/** The groups a player chooses from in the production panel */
enum class ProductionTab(val label: String) {
    Units("Units"),
    Buildings("Buildings"),
    Wonders("Wonders"),
    Other("Other")
}

/** Everything a row of the production panel shows */
class BuildOption(
    val construction: IConstruction,
    /** `null` for perpetual constructions and for those that can only be bought */
    val turns: Int?,
    val cost: Int,
    val workDone: Int,
    /** What the building itself yields in this city, without knock-on effects. For those see [ConstructionPreview]. */
    val stats: Stats,
    val percentages: Stats,
    /** Resource name to amount, both per turn and one-time */
    val resources: Map<String, Int>,
    val rejection: RejectionReason?,
    val timesQueued: Int
) {
    val name get() = construction.name
    /** Whether something other than having to wait for resources is in the way */
    val isBlocked get() = rejection != null && rejection.type != RejectionReasonType.ConsumesResources

    /** For showing the new state before everything is recalculated */
    fun queuedOnceMore() =
        BuildOption(construction, turns, cost, workDone, stats, percentages, resources, rejection, timesQueued + 1)
}

/** A headed part of a [ProductionTab] */
class ProductionSection(val title: String, val options: List<BuildOption>)

/**
 *  What a city can build, grouped for display. No UI in here.
 *
 *  Buildings that are already queued stay in the list, so that rows don't move away from under a tapping finger.
 */
object ProductionCatalog {

    fun getTab(construction: IConstruction): ProductionTab = when (construction) {
        is BaseUnit -> ProductionTab.Units
        is Building -> if (isShownAsWonder(construction)) ProductionTab.Wonders else ProductionTab.Buildings
        else -> ProductionTab.Other
    }

    /** The rules make the Palace a national wonder, but it is no achievement */
    fun isShownAsWonder(building: Building) =
        building.isAnyWonder() && !building.hasUnique(UniqueType.IndicatesCapital)

    /** Heavy: calculates the city's stats once per entry. Not for the GL thread. */
    fun getOptions(city: City): List<BuildOption> {
        val constructions = city.cityConstructions
        val ruleset = city.getRuleset()
        city.cityStats.updateTileStats() // Once for all entries

        val candidates = (ruleset.units.values.asSequence() + ruleset.buildings.values.asSequence())
            .filter { it.shouldBeDisplayed(constructions) || it is Building && constructions.isBeingConstructedOrEnqueued(it.name) }
            .map { getOption(city, it) }
            .toList()
        val perpetual = PerpetualConstruction.perpetualConstructionsMap.values
            .filter { it.shouldBeDisplayed(constructions) || constructions.isBeingConstructedOrEnqueued(it.name) }
            .map {
                BuildOption(it, null, 0, 0, Stats(), Stats(), emptyMap(), null, constructions.constructionQueue.count { name -> name == it.name })
            }
        return candidates.filterNot { isWaitingForListedBuilding(it, candidates) } + perpetual
    }

    private fun getOption(city: City, construction: INonPerpetualConstruction): BuildOption {
        val constructions = city.cityConstructions
        val isBuilding = construction is Building
        val timesQueued = constructions.constructionQueue.count { it == construction.name }
        val useStoredProduction = isBuilding || timesQueued == 0
        val canBeProduced = construction.getMatchingUniques(UniqueType.Unbuildable).none { it.conditionalsApply(city.state) }
        val resources = LinkedHashMap<String, Int>()
        val perTurn =
            if (construction is BaseUnit) construction.getResourceRequirementsPerTurn(city.civ.state)
            else construction.getResourceRequirementsPerTurn(city.state)
        for ((name, amount) in perTurn) resources[name] = amount
        for ((name, amount) in construction.getStockpiledResourceRequirements(city.state))
            resources[name] = (resources[name] ?: 0) + amount
        return BuildOption(
            construction,
            turns = if (canBeProduced) constructions.turnsToConstruction(construction.name, useStoredProduction) else null,
            cost = construction.getProductionCost(city.civ, city),
            workDone = if (useStoredProduction) constructions.getWorkDone(construction.name) else 0,
            stats = if (construction is Building) construction.getStats(city) else Stats(),
            percentages = if (construction is Building) construction.getStatPercentageBonuses(city) else Stats(),
            resources = resources,
            // A queued building is rejected for being queued, which is no news
            rejection = if (isBuilding && timesQueued > 0) null
                else construction.getRejectionReasons(constructions)
                    .filter { it.isImportantRejection() }
                    .minByOrNull { it.getRejectionPrecedence() },
            timesQueued = timesQueued
        )
    }

    /** Hides a University while the Library it needs is itself in the list. It can't be queued before the Library stands. */
    private fun isWaitingForListedBuilding(option: BuildOption, all: List<BuildOption>): Boolean {
        val building = option.construction as? Building ?: return false
        if (option.rejection?.type != RejectionReasonType.RequiresBuildingInThisCity) return false
        val required = building.requiredBuilding ?: return false
        return all.any {
            val other = it.construction
            other is Building && (other.name == required || other.replaces == required || other.hasTagUnique(required))
        }
    }

    /** Splits the options of one tab. Headings are only useful if there is more than one. */
    fun getSections(options: List<BuildOption>, tab: ProductionTab, disabled: Set<String>): List<ProductionSection> {
        if (tab == ProductionTab.Other) {
            val (disabledOptions, enabled) = options.partition { it.name in disabled }
            return sections(
                "Other" to enabled.filter { getTab(it.construction) == ProductionTab.Other },
                "Disabled" to disabledOptions
            )
        }
        val ofTab = options.filter { it.name !in disabled && getTab(it.construction) == tab }
        return when (tab) {
            ProductionTab.Units -> {
                val (civilian, military) = ofTab.partition { (it.construction as BaseUnit).isCivilian() }
                sections(
                    "Civilian" to civilian,
                    "Land" to military.filter { (it.construction as BaseUnit).isLandUnit },
                    "Water" to military.filter { (it.construction as BaseUnit).isWaterUnit },
                    "Air" to military.filter { (it.construction as BaseUnit).isAirUnit() }
                )
            }
            ProductionTab.Wonders -> {
                val (world, national) = ofTab.partition { (it.construction as Building).isWonder }
                sections("Wonders" to world, "National Wonders" to national)
            }
            else -> sections("Buildings" to ofTab)
        }
    }

    private fun sections(vararg sections: Pair<String, List<BuildOption>>) =
        sections.filter { it.second.isNotEmpty() }.map { ProductionSection(it.first, it.second) }
}

/** Groups what a city has already built, for display */
object BuiltBuildings {
    fun getSections(buildings: Sequence<Building>): List<Pair<String, List<Building>>> {
        val sorted = buildings.sortedBy { it.name }.toList()
        val (wonders, ordinary) = sorted.partition { ProductionCatalog.isShownAsWonder(it) }
        val (withSpecialists, other) = ordinary.partition { it.newSpecialists().isNotEmpty() }
        return listOf(
            "Wonders" to wonders.filter { it.isWonder },
            "National Wonders" to wonders.filterNot { it.isWonder },
            "Specialist Buildings" to withSpecialists,
            "Buildings" to other
        ).filter { it.second.isNotEmpty() }
    }
}

/** Keeps pointing at the same queue entry while the queue changes. -1 means that none is selected. */
object QueueSelection {
    fun afterSwap(selected: Int, index: Int, otherIndex: Int) = when (selected) {
        index -> otherIndex
        otherIndex -> index
        else -> selected
    }

    fun afterRemoval(selected: Int, removed: Int) = when {
        selected == removed -> -1
        selected > removed -> selected - 1
        else -> selected
    }
}
