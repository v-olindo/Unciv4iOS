package com.unciv.ui.screens.worldscreen.worker

import com.unciv.Constants
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.ImprovementBuildingProblem
import com.unciv.logic.map.tile.Tile
import com.unciv.models.ruleset.tile.TileImprovement
import com.unciv.models.ruleset.unique.GameContext
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.stats.Stat
import com.unciv.models.stats.Stats
import com.unciv.ui.components.extensions.toPercent
import kotlin.math.roundToInt

/**
 *  What [ImprovementSheet] offers: everything the upstream ImprovementPickerScreen lists for this unit and tile,
 *  with the same rules for what is shown, what is locked and why, but as data.
 *
 *  The rules are a copy of the private ones in that screen: when they change there, change them here.
 */
class ImprovementChoices(val tile: Tile, val unit: MapUnit) {
    enum class Section { Improvement, Terrain, Road }

    /** One stat of the tile before and after */
    data class Change(val stat: Stat, val before: Float, val after: Float)

    class Choice(
        val improvement: TileImprovement,
        val section: Section,
        /** Until it is finished, including a removal that has to come first */
        val turns: Int,
        val changes: List<Change>,
        /** Name of the resource this improvement would get at */
        val provides: String?,
        /** Name of the resource that would no longer be had */
        val loses: String?,
        /** The improvement that would be gone */
        val replaces: String?,
        /** Has to be built first, and is queued before this one */
        val removalFirst: TileImprovement?,
        /** Why not now: text and Civilopedia link. Empty for what can be started. */
        val problems: List<Pair<String, String?>>,
        val isOutOfCityRange: Boolean,
        val shortcutKey: Char?
    ) {
        val isAvailable get() = problems.isEmpty()
    }

    private val ruleset = tile.tileMap.gameInfo.ruleset
    private val civ = tile.tileMap.gameInfo.getCurrentPlayerCivilization()
    private val maxErasForward = ruleset.modOptions.constants.maxImprovementTechErasForward.takeUnless { it < 0 } ?: Int.MAX_VALUE
    private val tileWithoutLastTerrain: Tile? = run {
        if (Constants.remove + tile.lastTerrain.name !in ruleset.tileImprovements) return@run null
        val clone = tile.clone(addUnits = false)
        clone.setTerrainTransients()
        clone.removeTerrainFeature(clone.lastTerrain.name)
        clone
    }

    /** The tile is reserved for a wonder's improvement: nothing else may be ordered */
    val isReserved = tile.isMarkedForCreatesOneImprovement()

    /** What the tile yields now */
    val currentStats: Stats = tile.stats.getTileStats(tile.getCity(), civ)

    /** What is being built here, even if this unit cannot help */
    val inProgress: String? = tile.improvementInProgress

    val choices: List<Choice> = ruleset.tileImprovements.values.mapNotNull { choiceFor(it) }

    /** The one to put forward, with why, if there is a clear one */
    val recommended: Pair<String, Reason>? = recommend()

    enum class Reason { Resource, ClearsTheWay, Automation }

    private fun recommend(): Pair<String, Reason>? {
        if (inProgress != null || isReserved) return null
        val available = choices.filter { it.isAvailable }
        val resource = available.filter { it.provides != null && it.section == Section.Improvement }
        val automated = civ.getWorkerAutomation().chooseImprovement(unit, tile)?.name
        resource.firstOrNull { it.improvement.name == automated }?.let { return it.improvement.name to Reason.Resource }
        resource.singleOrNull()?.let { return it.improvement.name to Reason.Resource }
        val choice = available.firstOrNull { it.improvement.name == automated } ?: return null
        val reason = if (choice.section == Section.Terrain) Reason.ClearsTheWay else Reason.Automation
        return choice.improvement.name to reason
    }

    /** Turns of work for this unit, or what is left if it is underway */
    fun turnsFor(improvement: TileImprovement): Int =
        if (tile.improvementInProgress == improvement.name) tile.turnsToImprovement
        else if (tile.tileMap.gameInfo.gameParameters.godMode) 1
        else improvement.getTurnsToBuild(civ, unit)

    private fun choiceFor(improvement: TileImprovement): Choice? {
        // canBuildImprovement() would allow e.g. great improvements thus they are excluded. Cancel and Repair have places of their own.
        if (improvement.turnsToBuild == -1) return null
        if (improvement.name == Constants.cancelImprovementOrder || improvement.name == Constants.repair) return null
        if (improvement.name == tile.improvement) return null
        if (!unit.canBuildImprovement(improvement)) return null
        val (problems, removal) = problemsOf(improvement) ?: return null
        // Only the removal in the way: it can be queued, and is offered as one choice
        val removalFirst = removal?.takeIf { problems.size == 1 }

        val section = when {
            improvement.isRoad() -> Section.Road
            improvement.name.startsWith(Constants.remove) -> Section.Terrain
            else -> Section.Improvement
        }
        val replacesImprovement = section == Section.Improvement
        val resource = tile.tileResource?.takeIf { civ.canSeeResource(it) }
        val provides = resource?.takeIf { it.isImprovedBy(improvement.name) }?.name
        val loses = tile.improvement
            ?.takeIf { replacesImprovement && provides == null && resource?.isImprovedBy(it) == true }
            ?.let { resource!!.name }

        val cleared = if (removalFirst != null) tileWithoutLastTerrain else null
        val diff = (cleared ?: tile).stats.getStatDiffForImprovement(improvement, civ, tile.getCity())
        val after = (cleared?.stats?.getTileStats(tile.getCity(), civ) ?: currentStats).clone()
        after.add(diff)
        after.add(maintenanceOf(improvement))

        val isOutOfRange = tile.owningCity != null && section == Section.Improvement
            && Stat.entries.any { after[it] > currentStats[it] }
            && !tile.getTilesInDistance(civ.modConstants.cityWorkRange)
                .any { it.isCityCenter() && it.getCity()!!.civ == civ }

        val turns = turnsFor(improvement) + (if (removalFirst != null) turnsFor(removalFirst) else 0)
        return Choice(improvement, section, turns, changesBetween(currentStats, after), provides, loses,
            tile.improvement?.takeIf { replacesImprovement }, removalFirst,
            if (removalFirst != null) emptyList() else problems, isOutOfRange, shortcutKeyFor(improvement))
    }

    private fun changesBetween(before: Stats, after: Stats) = Stat.entries.mapNotNull {
        val from = (before[it] * 10).roundToInt() / 10f
        val to = (after[it] * 10).roundToInt() / 10f
        if (from == to) null else Change(it, from, to)
    }

    /** `null`: not to be listed at all. The second value is the removal that would have to come first. */
    private fun problemsOf(improvement: TileImprovement): Pair<List<Pair<String, String?>>, TileImprovement?>? {
        var problems = tile.improvementFunctions.getImprovementBuildingProblems(improvement, unit.cache.state).toSet()
        var suggestRemoval = false
        if (!problems.all { it.reportable } && tileWithoutLastTerrain != null) {
            // Try after pretending to have removed the top terrain layer.
            problems = tileWithoutLastTerrain.improvementFunctions.getImprovementBuildingProblems(improvement, unit.cache.state).toSet()
            suggestRemoval = true
        }
        if (!problems.all { it.reportable }) return null

        val solutions = LinkedHashMap<String, String?>()
        var removal: TileImprovement? = null
        if (suggestRemoval) {
            val removalName = Constants.remove + tile.lastTerrain.name
            removal = ruleset.tileImprovements[removalName]
            if (removal != null) {
                // Check for removals that need a tech that's not yet researched
                val missing = tile.improvementFunctions.getImprovementBuildingProblems(removal, unit.cache.state).toSet()
                if (missing.all { it.reportable }) addSolutions(removal, missing, solutions)
                solutions["${Constants.remove}[${tile.lastTerrain.name}] first"] = removal.makeLink()
            }
        }
        if (!addSolutions(improvement, problems, solutions)) return null
        return solutions.toList() to removal
    }

    /** `false` if it needs a tech too far ahead to be shown */
    private fun addSolutions(improvement: TileImprovement, problems: Set<ImprovementBuildingProblem>,
                             solutions: LinkedHashMap<String, String?>): Boolean {
        if (ImprovementBuildingProblem.MissingTech in problems) {
            val maxEra = if (maxErasForward == Int.MAX_VALUE) Int.MAX_VALUE else civ.getEraNumber()
            for (tech in improvement.requiredTechnologies(ruleset)) {
                val era = tech?.era(ruleset) ?: continue
                if (unit.civ.tech.isResearched(tech.name)) continue
                if (era.eraNumber > maxEra) return false
                solutions["Research [${tech.name}] first"] = tech.makeLink()
            }
        }
        if (ImprovementBuildingProblem.NotJustOutsideBorders in problems)
            solutions["Have this tile close to your borders"] = null
        if (ImprovementBuildingProblem.OutsideBorders in problems)
            solutions["Have this tile inside your empire"] = null
        if (ImprovementBuildingProblem.MissingResources in problems)
            for (unique in improvement.getMatchingUniques(UniqueType.ConsumesResources))
                if (civ.getResourceAmount(unique.params[1]) < unique.params[0].toInt())
                    solutions["Acquire more [${unique.params[1]}]"] = ruleset.tileResources[unique.params[1]]?.makeLink()
        return true
    }

    /** As negative stats, matching CivInfoStatsForNextTurn.getTransportationUpkeep */
    private fun maintenanceOf(improvement: TileImprovement): Stats {
        val maintenance = Stats()
        if (civ.getMatchingUniques(UniqueType.NoImprovementMaintenanceInSpecificTiles)
                .any { tile.matchesFilter(it.params[0], civ) }
        ) return maintenance
        val context = GameContext(civ, tile = tile)
        val uniques = improvement.getMatchingUniques(UniqueType.ImprovementAllMaintenance, context) +
            (if (tile.getOwner() == civ) improvement.getMatchingUniques(UniqueType.ImprovementMaintenance, context) else emptySequence())
        for (unique in uniques) {
            val stat = Stat.safeValueOf(unique.params[1]) ?: continue
            maintenance.add(stat, -unique.params[0].toFloat())
        }
        civ.forEachMatchingUnique(UniqueType.RoadMaintenance) { unique ->
            maintenance.timesInPlace(unique.params[0].toPercent())
        }
        return maintenance
    }

    /** Several improvements may share a key and supersede each other with technology */
    private fun shortcutKeyFor(improvement: TileImprovement): Char? {
        val key = improvement.shortcutKey ?: return null
        fun column(it: TileImprovement) = ruleset.technologies[it.techRequired]?.column?.columnNumber ?: -1
        val level = column(improvement)
        val isSuperseded = ruleset.tileImprovements.values.asSequence()
            .filter { it.shortcutKey == key && it != improvement }
            .filter { tile.improvementFunctions.canBuildImprovement(it, unit.cache.state) }
            .any { column(it) > level || column(it) == level && it.name < improvement.name }
        return key.takeUnless { isSuperseded }
    }

    /** Orders [choice]: the same as the upstream screen's `accept` */
    fun start(choice: Choice) {
        if (isReserved) return
        unit.automated = false // automation would replace the order, or walk away from it
        val first = choice.removalFirst ?: choice.improvement
        if (first.name != tile.improvementInProgress) {
            tile.startWorkingOnImprovement(first, civ, unit)
            if (choice.removalFirst != null) tile.queueImprovement(choice.improvement, civ, unit)
        }
        unit.action = null // this is to "wake up" the worker if it's sleeping
    }

    /** Gives up what is underway. The work done on it is lost. */
    fun stop() {
        unit.automated = false
        tile.stopWorkingOnImprovement()
    }

    /** How much of the work in progress is done, 0 to 1 */
    fun progress(): Float {
        val improvement = tile.getTileImprovementInProgress() ?: return 0f
        return progressOf(improvement, tile, unit)
    }

    companion object {
        fun progressOf(improvement: TileImprovement, tile: Tile, unit: MapUnit): Float {
            if (improvement.turnsToBuild <= 0) return 0f // Repairs and wonders' improvements have no fixed length
            val total = improvement.getTurnsToBuild(unit.civ, unit).coerceAtLeast(1)
            return (1f - tile.turnsToImprovement.toFloat() / total).coerceIn(0f, 1f)
        }
    }
}
