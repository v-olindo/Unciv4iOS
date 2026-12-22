package com.unciv.ui.screens.pickerscreens.techtree

import com.unciv.GUI
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.tech.Technology
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import kotlin.math.ceil
import kotlin.math.max

/** State of a civilization's research as the tech tree shows it, and the ways to change it */
class TechTreeModel(val civ: Civilization) {
    enum class State(val title: String) {
        Researched("Researched"),
        Researching("Researching"),
        Queued("Queued"),
        Available("Available"),
        Locked("Locked")
    }

    val ruleset = civ.gameInfo.ruleset
    val techs: Collection<Technology> = ruleset.technologies.values
    val unlocks = TechUnlocks(civ)
    val isFreePick = civ.tech.freeTechs != 0
    val canChange = GUI.isMyTurn() && GUI.isAllowedChangeState()

    private val manager = civ.tech
    private val science = civ.stats.statsForNextTurn.science

    // These ask for every tech, and each answer looks at all civilizations
    private var available: Set<String> = findAvailable()
    private val turns = HashMap<String, String>()
    private var order = TechQueue.order(manager.techsToResearch)

    private fun findAvailable() = techs.filter { manager.canBeResearched(it.name) }.mapTo(HashSet()) { it.name }

    val queue: List<String> get() = manager.techsToResearch
    /** 1-based position in the queue */
    fun orderOf(tech: String): Int? = order[tech]
    val current: Technology? get() = manager.currentTechnology()

    fun isDone(tech: String) = manager.isResearched(tech) && ruleset.technologies[tech]?.isContinuallyResearchable() != true

    fun stateOf(tech: String): State = when {
        isDone(tech) -> State.Researched
        // Here everything that can be picked should look the same
        isFreePick -> if (tech in available) State.Available else State.Locked
        order[tech] == 1 -> State.Researching
        tech in order -> State.Queued
        tech in available -> State.Available
        else -> State.Locked
    }

    /** Turns until [tech] is known: in the queue with everything before it, otherwise for itself alone */
    fun turnsText(tech: String): String {
        val order = order[tech]
        return if (order == null || isFreePick) turns.getOrPut(tech) { manager.turnsToTech(tech) + Fonts.turn }
            else turnsFor(queue.take(order))
    }

    fun cost(tech: String) = manager.costOfTech(tech)
    fun progress(tech: String): Int = (cost(tech) - manager.remainingScienceToTech(tech)).coerceIn(0, cost(tech))

    /** Techs still needed for [tech] including itself, in research order. Empty if it cannot be reached or is known. */
    fun pathTo(tech: String): List<String> {
        if (isDone(tech)) return emptyList()
        return manager.getRequiredTechsToDestination(ruleset.technologies[tech]!!).map { it.name }
    }

    /** Turns to research all of [path] one after the other */
    fun turnsFor(path: List<String>): String {
        val missing = path.sumOf { cost(it) - manager.researchOfTech(it) } - manager.getOverflowScience()
        return when {
            missing <= 0 -> 0.tr()
            science <= 0f -> Fonts.infinity.toString()
            else -> max(1, ceil(missing / science).toInt()).tr()
        } + Fonts.turn
    }

    /** Why [tech] can never be researched, `null` if it can */
    fun blockedReason(tech: String): String? {
        val seen = HashSet<String>()
        val open = ArrayDeque(listOf(tech))
        while (open.isNotEmpty()) {
            val name = open.removeFirst()
            if (!seen.add(name) || isDone(name)) continue
            val technology = ruleset.technologies[name] ?: continue
            technology.uniqueObjects.firstOrNull {
                it.type == UniqueType.OnlyAvailable && !it.conditionalsApply(civ.state) ||
                    it.type == UniqueType.Unavailable && it.conditionalsApply(civ.state)
            }?.let { return it.getDisplayText().tr() }
            open += technology.prerequisites
        }
        return null
    }

    fun leadsTo(tech: String): List<String> = techs.filter { tech in it.prerequisites }.map { it.name }

    //region Changes

    /** @return whether something changed */
    private fun setQueue(new: List<String>): Boolean {
        if (!canChange || new == queue) return false
        manager.techsToResearch = ArrayList(new)
        order = TechQueue.order(new)
        return true
    }

    fun research(tech: String) = pathTo(tech).let { it.isNotEmpty() && setQueue(it) }
    fun addToQueue(tech: String) = setQueue(TechQueue.append(queue, pathTo(tech)))
    fun removeFromQueue(tech: String) =
        setQueue(TechQueue.remove(queue, tech) { ruleset.technologies[it]?.prerequisites.orEmpty() })

    fun canTakeFree(tech: String) = isFreePick && canChange && tech in available

    fun takeFree(tech: String): Boolean {
        // Fast repeated taps must not give several techs - #4977
        if (!canTakeFree(tech) || manager.freeTechs == 0) return false
        manager.getFreeTechnology(tech)
        available = findAvailable()
        return true
    }

    /** God mode only */
    fun grant(tech: String) {
        manager.addTechnology(tech)
        available = findAvailable()
        order = TechQueue.order(queue)
        turns.clear()
    }

    /** Science left over from the last tech may already pay for the new one */
    fun applyOverflow() = manager.updateResearchProgress()

    //endregion
}
