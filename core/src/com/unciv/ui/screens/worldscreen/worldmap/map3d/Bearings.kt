package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Bearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModel

/** Who moves in which way. The skeleton of the model says what kind of thing it is; for people on foot their trade says the rest. */
internal object Bearings {
    private val byName = HashMap<String, Bearing>().apply {
        for (name in listOf("Warrior", "Maori Warrior", "Jaguar", "Brute", "Pictish Warrior", "Marauder", "Mohawk Warrior", "Berserker")) put(name, Bearing.Warband)
        for (name in listOf("Spearman", "Swordsman", "Longswordsman", "Samurai")) put(name, Bearing.Heavy)
        for (name in listOf("Hoplite", "Persian Immortal", "Legion", "Pikeman", "Landsknecht", "Tercio", "Musketman", "Musketeer", "Janissary", "Carolean", "Rifleman",
            "Mehal Sefari", "Foreign Legion", "Great War Infantry")) put(name, Bearing.Drilled)
        for (name in listOf("Scout", "Archer", "Bowman", "Slinger", "Atlatlist", "Skirmisher", "Composite Bowman", "Crossbowman", "Chu-Ko-Nu", "Longbowman", "Minuteman")) put(name, Bearing.Skirmisher)
        for (name in listOf("Infantry", "Marine", "Paratrooper")) put(name, Bearing.Modern)
        put("Norwegian Ski Infantry", Bearing.Skier)
        for (name in listOf("Settler", "Worker")) put(name, Bearing.Burdened)
        for (name in listOf("Great Artist", "Great Scientist", "Great Merchant", "Great Engineer", "Great Prophet", "Great General", "Khan", "Missionary", "Inquisitor")) put(name, Bearing.Dignified)
    }

    /** `null` for models of mods with a skeleton nobody knows: their walk clip is played by the way they cover */
    fun of(unit: BaseUnit, model: UnitModel): Bearing? {
        val usual = model.gaits()?.usual ?: return null
        if (!usual.isOnFoot || usual == Bearing.Robot) return usual
        return byName[unit.name] ?: byName[unit.replaces] ?: when {
            unit.isCivilian() -> Bearing.Burdened
            usual == Bearing.Modern -> usual // has a long gun
            unit.isRanged() -> Bearing.Skirmisher
            else -> usual
        }
    }

    /** World units until it is at full speed */
    fun rampOf(bearing: Bearing) = when {
        bearing == Bearing.Ship -> 0.9f
        bearing == Bearing.Tracked || bearing.isRidden -> 0.55f
        bearing == Bearing.Crew -> 0.40f
        else -> 0.32f
    }

    /** How much a slope of 1 slows it down, up and down */
    fun uphill(bearing: Bearing) = when {
        bearing == Bearing.Crew -> 2.8f
        bearing == Bearing.Ship || bearing == Bearing.Aircraft -> 0f
        bearing == Bearing.Tracked -> 0.7f
        bearing.isRidden -> 1.0f
        else -> 1.4f
    }
    fun downhill(bearing: Bearing) = when {
        bearing == Bearing.Crew -> 1.3f
        bearing == Bearing.Ship || bearing == Bearing.Aircraft -> 0f
        else -> 0.25f
    }
}
