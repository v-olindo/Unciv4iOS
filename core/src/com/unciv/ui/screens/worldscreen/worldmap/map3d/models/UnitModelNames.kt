package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.JsonReader

/** Names of the model files of units, each looked up once. For one thread. */
internal class UnitModelNames {
    private val cultures = HashMap<String, String>()
    private val lookup = UnitModelLookup({ fileOf(it).exists() }, cultures::get)
    private val names = HashMap<String, String?>()

    init {
        val cultureFile = Gdx.files.internal("${UnitModels.FOLDER}/Cultures.json")
        if (cultureFile.exists())
            for (culture in JsonReader().parse(cultureFile))
                for (nation in culture) cultures[nation.asString()] = culture.name
    }

    fun find(unit: String, replaces: String?, nation: String, style: String, era: Int, isEmbarked: Boolean, isCivilian: Boolean): String? {
        if (!isEmbarked) return find(unit, replaces, nation, style, era)
        val base = if (isCivilian) "EmbarkedUnit-Civilian" else "EmbarkedUnit-Military"
        return find(if (era <= UnitModels.LAST_ERA_OF_OARS) base else if (era <= UnitModels.LAST_ERA_OF_SAIL) "$base-Sail" else "$base-Steam", null, nation, style, era)
    }

    private fun find(base: String, replaces: String?, nation: String, style: String, era: Int): String? {
        val key = "$base-$nation-$era"
        // Remembers what is not there, too: getOrPut would look for it again every time
        if (key !in names) names[key] = lookup.find(base, nation, style, replaces, era)
        return names[key]
    }

    companion object {
        fun fileOf(name: String) = Gdx.files.internal("${UnitModels.FOLDER}/Units/$name.${PackedModel.EXTENSION}")
    }
}
