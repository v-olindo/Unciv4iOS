package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefab
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefabs
import com.unciv.view.ForeignCityView

/**
 *  World wonders standing in the city that built them.
 *
 *  To add one, write a function for it in tools/buildings3d/wonders.py under its name in the ruleset. A city has room for [MAX_PER_CITY]; the
 *  ones built last are shown.
 */
object Wonders {
    private const val MAX_PER_CITY = 4
    private const val PREFIX = "wonder/"

    /** Those that can be shown */
    val names: Set<String> get() = Prefabs.names().filter { it.startsWith(PREFIX) && '#' !in it }.map { it.removePrefix(PREFIX) }.toSet()

    /** Whether a national wonder or other public building can be seen in the city that has it */
    fun isShownInCity(building: String) = CityBuilder.modelNamesOf(building).any { Prefabs["common/$it"] != null || Prefabs["Mediterranean/$it"] != null }

    /** Of its model */
    fun vertexCount(name: String) = model(name)!!.near.x.size

    /** How much larger they stand in a city than they are made, and how much higher than wide: they are looked down on, among towers */
    private const val SCALE = 1.15f
    /** Those of tools/wonders3d have their true proportions, and ground of their own that runs out into that of the city */
    internal const val MONUMENT_SCALE = 1.25f
    internal fun scaleOf(model: Prefab) = if (isMonument(model)) MONUMENT_SCALE else SCALE
    internal fun isMonument(model: Prefab) = Monument.exists(model.name.removePrefix(PREFIX).substringBefore('#'))
    internal fun loft(model: Prefab) = if (isMonument(model)) 1f else if (model.height > TOWER_HEIGHT) 1.45f else 1.2f
    /** Of those that were built to be the highest */
    private const val TOWER_HEIGHT = 0.5f
    /** As it stands in a city, in world units */
    fun heightOf(name: String) = model(name)?.let { it.height * scaleOf(it) * loft(it) }
    /** The same where it stands by itself */
    fun heightAt(place: WonderPlace, name: String) = (model(name)?.height ?: 0.4f) * place.scale
    fun widthAt(place: WonderPlace, name: String) = (model(name)?.width ?: 0.4f) * place.scale

    internal fun model(name: String): Prefab? = Prefabs[PREFIX + name]

    /** What stands of it after so many quarters of the work, if it has models for that */
    internal fun unfinished(name: String, quarters: Int): Prefab? = Prefabs["$PREFIX$name#$quarters"]

    /** Whether there is a model of it, for a city to show */
    fun canBeShown(building: String) = model(building) != null || isShownInCity(building)

    fun of(city: ForeignCityView): List<String> = allOf(city).takeLast(MAX_PER_CITY)

    /** All that can be shown, in the order in which they were built */
    internal fun allOf(city: ForeignCityView): List<String> = city.getCity().cityConstructions.getBuiltBuildings().filter { it.isWonder && model(it.name) != null }.map { it.name }.toList()
    internal fun shownInTown(city: ForeignCityView, outside: List<WonderSites.Place>) = allOf(city).filter { name -> outside.none { it.wonder == name } }.takeLast(MAX_PER_CITY)
}

/** A world wonder on a tile of its own. [scale]: of its model */
class WonderPlace(val tile: Int, val x: Float, val z: Float, val scale: Float)
