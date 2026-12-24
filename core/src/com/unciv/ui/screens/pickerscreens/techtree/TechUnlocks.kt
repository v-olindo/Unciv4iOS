package com.unciv.ui.screens.pickerscreens.techtree

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.Building
import com.unciv.models.ruleset.tech.Technology
import com.unciv.models.ruleset.tile.TileImprovement
import com.unciv.models.ruleset.tile.TileResource
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.center
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.PortraitUnavailableWonderForTechTree
import com.unciv.ui.objectdescriptions.TechnologyDescriptions

/** One thing a technology gives, or takes away if [kind] is [Kind.Obsolete] */
class TechUnlock(
    val kind: Kind,
    val name: String,
    /** Civilopedia link, empty if there is no page */
    val link: String,
    /** Other names someone may search for, like the unit this one replaces */
    val aliases: List<String> = emptyList(),
    private val describe: () -> String,
    private val icon: (Float) -> Actor
) {
    /** Declared in display order. [title] is a translation key. */
    enum class Kind(val title: String) {
        Unit("Units enabled"),
        Building("Buildings enabled"),
        Wonder("Wonders enabled"),
        Improvement("Tile improvements enabled"),
        Resource("Resources"),
        Ability("Abilities"),
        Obsolete("Obsolete")
    }

    /** Already translated */
    val description by lazy(LazyThreadSafetyMode.NONE, describe)

    fun createIcon(size: Float): Actor = icon(size)
}

/** What each technology unlocks for [civ]. The one source for the tree's icons, the detail panel and the search. */
class TechUnlocks(private val civ: Civilization) {
    private val ruleset = civ.gameInfo.ruleset
    private val index = TechnologyDescriptions.buildTechIconsIndex(ruleset, civ)
    private val cache = HashMap<String, List<TechUnlock>>()

    private val wondersBuiltByOthers by lazy(LazyThreadSafetyMode.NONE) {
        civ.gameInfo.getCities().filter { it.civ != civ }
            .flatMap { it.cityConstructions.getBuiltBuildings() }
            .filter { it.isWonder }.mapTo(HashSet()) { it.name }
    }

    operator fun get(techName: String): List<TechUnlock> = cache.getOrPut(techName) {
        val tech = ruleset.technologies[techName] ?: return@getOrPut emptyList()
        collect(tech).sortedBy { it.kind.ordinal }.toList()
    }

    private fun collect(tech: Technology) = sequence {
        // What this game's settings rule out, like a shrine without religion, is not on offer
        for (unit in index.enabledUnitsByTech[tech.name].orEmpty().filterNot { it.isUnavailableBySettings(civ.gameInfo) })
            yield(TechUnlock(TechUnlock.Kind.Unit, unit.name, unit.makeLink(), listOfNotNull(unit.replaces),
                { unit.getShortDescription(uniqueExclusionFilter = tech::uniqueIsRequirementForThisTech).tr() },
                { ImageGetter.getConstructionPortrait(unit.name, it) }))

        for (building in index.enabledBuildingsByTech[tech.name].orEmpty().filterNot { it.isUnavailableBySettings(civ.gameInfo) }) {
            val isTaken = building.isWonder && !civ.tech.isResearched(tech.name) && building.name in wondersBuiltByOthers
            yield(TechUnlock(if (building.isAnyWonder()) TechUnlock.Kind.Wonder else TechUnlock.Kind.Building,
                building.name, building.makeLink(), listOfNotNull(building.replaces),
                {
                    val text = building.getShortDescription(uniqueInclusionFilter = tech::uniqueIsNotRequirementForThisTech).tr()
                    if (isTaken) "Already built".tr() + ". " + text else text
                },
                {
                    if (isTaken) PortraitUnavailableWonderForTechTree(building.name, it)
                    else ImageGetter.getConstructionPortrait(building.name, it)
                }))
        }

        val improvements = index.improvementsByTechRequired[tech.name].orEmpty()
        for (improvement in improvements) yield(improvement(improvement, "Can be built by workers"))

        // Better yields of known improvements, and improvements needing this tech by a unique
        val bonuses = TechnologyDescriptions.getAffectedImprovements(tech.name, ruleset)
            .groupBy({ it.improvement.name }, { it.getText() })
        for (improvement in index.improvementsByUniqueTechParam[tech.name].orEmpty()) {
            if (improvement in improvements) continue
            val texts = bonuses[improvement.name]
                ?: improvement.uniqueObjects.filter { tech.name in it.allParams && !it.isHiddenToUsers() }.map { it.getDisplayText() }
            if (texts.isNotEmpty()) yield(improvement(improvement, *texts.toTypedArray()))
        }

        for (resource in index.resourcesByRevealedTech[tech.name].orEmpty())
            yield(TechUnlock(TechUnlock.Kind.Resource, resource.name, resource.makeLink(),
                describe = { "Reveals [${resource.name}] on the map".tr() },
                icon = { ImageGetter.getResourcePortrait(resource.name, it) }))

        for (unique in tech.uniqueObjects) {
            if (unique.isHiddenToUsers()) continue
            yield(TechUnlock(TechUnlock.Kind.Ability, unique.getDisplayText(), "",
                describe = { "" },
                icon = {
                    if (unique.type == UniqueType.EnablesStatProduction) ImageGetter.getConstructionPortrait(unique.params[0], it)
                    else ImageGetter.getUniquePortrait(unique.text, it)
                }))
        }

        for (obsolete in index.obsoletedObjectsByTech[tech.name].orEmpty()) {
            val portrait: (Float) -> Group = when (obsolete) {
                is Building -> { size -> ImageGetter.getConstructionPortrait(obsolete.name, size) }
                is TileResource -> { size -> ImageGetter.getResourcePortrait(obsolete.name, size) }
                is TileImprovement -> { size -> ImageGetter.getImprovementPortrait(obsolete.name, size) }
                else -> continue
            }
            yield(TechUnlock(TechUnlock.Kind.Obsolete, obsolete.name, obsolete.makeLink(),
                describe = { "[${obsolete.name}] obsoleted".tr() },
                icon = { size ->
                    portrait(size).apply {
                        val cross = ImageGetter.getRedCross(size / 2, 1f)
                        cross.center(this)
                        addActor(cross)
                    }
                }))
        }
    }

    private fun improvement(improvement: TileImprovement, vararg texts: String) =
        TechUnlock(TechUnlock.Kind.Improvement, improvement.name, improvement.makeLink(), listOfNotNull(improvement.replaces),
            { texts.joinToString("\n") { it.tr() } },
            { ImageGetter.getImprovementPortrait(improvement.name, it) })
}
