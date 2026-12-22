package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.utils.JsonReader
import com.badlogic.gdx.utils.JsonValue
import kotlin.random.Random

/** What a named city recalls of the real place, from CityTraits.json */
class CityTraits(val layout: CityCharacter.Layout?, val touches: List<Touch>) {
    /** One landmark type and the eras in which it stands. Written "name", "name@4" (from era 4 on) or "name@0-3". */
    class Touch(val name: String, val from: Int, val to: Int)

    companion object {
        fun parseTouch(text: String): Touch {
            val eras = text.substringAfter('@', "0").split('-')
            return Touch(text.substringBefore('@'), eras[0].toIntOrNull() ?: 0, if (eras.size > 1) eras[1].toIntOrNull() ?: Int.MAX_VALUE else Int.MAX_VALUE)
        }

        /** Later files win, so that mods can add cities and change ours. A file that cannot be read is left out. */
        fun load(files: List<FileHandle>): Map<String, CityTraits> {
            val all = HashMap<String, CityTraits>()
            for (file in files) if (file.exists()) try {
                all.putAll(parse(file.readString("UTF-8")))
            } catch (_: Exception) {}
            return all
        }

        fun parse(text: String): Map<String, CityTraits> {
            val all = HashMap<String, CityTraits>()
            var city: JsonValue? = JsonReader().parse(text).child
            while (city != null) {
                val layout = city.getString("layout", "")
                all[city.name] = CityTraits(CityCharacter.Layout.entries.firstOrNull { it.name.equals(layout, ignoreCase = true) }, city.get("touches")?.asStringArray()?.map(::parseTouch) ?: emptyList())
                city = city.next
            }
            return all
        }
    }
}

/**
 *  What makes one city different from the next of the same people, age and size. Follows from its name and place alone: it is the same at every
 *  load, and stays while the city grows.
 */
class CityCharacter(name: String, tile: Int, private val traits: CityTraits?) {
    enum class Layout {
        /** Straight streets */
        Grid,
        /** Streets that bend */
        Winding,
        /** Rings and spokes around the square */
        Radial,
        /** Along one street or shore */
        Strung,
        /** Clusters with gaps between them */
        Quarters
    }

    private val random = Random(name.hashCode() * 31 + tile)
    private fun between(from: Float, to: Float) = from + random.nextFloat() * (to - from)

    val layout = Layout.entries[random.nextInt(Layout.entries.size)].let { traits?.layout ?: it }
    /** Of the streets, in radians. The landmark faces that way, so not too far from the viewer. */
    val turn = (random.nextFloat() * 0.40f + 0.06f) * (if (random.nextBoolean()) 1 else -1)
    /** How far streets stray from straight lines, on top of what is usual for the culture */
    val bend = if (layout == Layout.Winding) between(0.06f, 0.10f) else 0f
    /** How much longer than wide */
    val stretch = when (layout) {
        Layout.Strung -> between(0.66f, 0.80f)
        Layout.Radial -> between(0f, 0.10f)
        else -> between(0.12f, 0.45f)
    }
    val stretchAngle = between(0f, 3.14f)
    /** How unevenly it fills up */
    val patchiness = if (layout == Layout.Quarters) between(0.24f, 0.32f) else between(0.04f, 0.13f)
    val phase = between(0f, 6f)
    /** Size of its blocks */
    val blocks = between(0.92f, 1.14f)
    /** Where the landmark stands, towards the viewer or away */
    val centreZ = between(-0.19f, -0.05f)
    /** Which of the culture's colours is the usual one */
    val mainColour = random.nextInt(100)
    /** Factors for red, green and blue of roofs and of walls */
    val roofShift = between(0.70f, 1.14f).let { floatArrayOf(it * between(0.92f, 1.08f), it * between(0.92f, 1.12f), it * between(0.78f, 1.02f)) }
    val wallShift = between(0.80f, 1.10f).let { floatArrayOf(it * between(0.95f, 1.06f), it, it * between(0.80f, 1.10f)) }
    val mainTree = random.nextInt(100)
    /** Which kind of building stands on the main square */
    val centrepiece = random.nextInt(100)
    private val notable = random.nextInt(100)
    /** One larger landmark for a city that is not known for any, out of what is usual for its people */
    fun notable(culture: String, era: Int): String? {
        val choice = (NOTABLE[culture] ?: return null).map(CityTraits.Companion::parseTouch).filter { era in it.from..it.to }
        return if (choice.isEmpty()) null else choice[notable % choice.size].name
    }
    /** Gates in the walls besides the main one */
    val sideGates = random.nextInt(3)
    /** Where in the city things go, one after the other: directions in radians from its middle */
    private val firstSpot = between(0f, 6.28f)
    fun spot(index: Int) = firstSpot + index * 2.4f

    private val small = SMALL.shuffled(random)
    /** Everyday landmarks for a city of this size. A larger one has the same and more. */
    fun everyday(population: Int, isKnown: (String) -> Boolean) = small.filter(isKnown).take(if (population < 3) 1 else if (population < 8) 2 else 3)

    /**
     *  Landmarks the real city is known for
     *  @param isPossible Whether the land allows it: no bridge without a river
     */
    fun homage(era: Int, isPossible: (String) -> Boolean) = traits?.touches?.filter { era in it.from..it.to && isPossible(it.name) }?.map { it.name } ?: emptyList()

    companion object {
        private val SMALL = listOf("graveyard", "watchtower", "fountain", "garden", "shrine", "pond", "stage", "stalls", "well", "palms")

        private val WARM = setOf("NearEast", "Egypt", "SouthAsia", "Oceania", "SubSaharan", "Mesoamerica")
        private val WITHOUT_STONE_SQUARES = setOf("Steppe", "Oceania", "SubSaharan", "NorthAmerica")
        /** Whether people of a culture have such a thing in their towns */
        fun isUsual(touch: String, culture: String) = when (touch) {
            "palms" -> culture in WARM
            "stage" -> culture == "Mediterranean"
            "fountain", "garden", "graveyard" -> culture !in WITHOUT_STONE_SQUARES
            else -> true
        }

        private val NOTABLE = mapOf(
            "Mediterranean" to listOf("stage", "arch", "colonnade", "column", "circus@0-3", "campanile@2", "dome-church@3", "garden"),
            "NearEast" to listOf("bazaar", "arcaded-court@2", "minaret-tower@2", "garden", "palms", "colonnade@0-2", "ziggurat@0-1"),
            "Egypt" to listOf("obelisks", "obelisk", "palms", "pond", "garden", "mosque@3"),
            "NorthEurope" to listOf("church@2", "belfry@2", "twin-church@2", "campanile@2", "gabled-row@3", "park@4", "column@4", "graveyard", "pond"),
            "EastEurope" to listOf("onion-church@2", "belfry@3", "pond", "park@4", "graveyard", "column@4"),
            "EastAsia" to listOf("pagoda", "drum-tower", "garden", "palace-court", "pond"),
            "SouthAsia" to listOf("stupa", "spired-stupa", "gate-tower", "pond", "garden", "bazaar@2"),
            "Oceania" to listOf("marae", "palms", "pond"),
            "Steppe" to listOf("stupa@1", "bazaar@2", "pond"),
            "SubSaharan" to listOf("clay-mosque@1", "church-round", "pond", "palms", "stelae"),
            "America" to listOf("park", "clock-tower@4", "column@4", "arch@5", "obelisk@4", "stepped-skyscraper@6"),
            "NorthAmerica" to listOf("mound", "pond", "park"),
            "Mesoamerica" to listOf("step-pyramid", "stelae", "pond", "garden"),
            "Andes" to listOf("mound", "garden", "pond", "fountain"),
        )

        /** What it takes to build something. Everything else can stand anywhere. */
        fun needsRiver(touch: String) = touch == "bridge"
        fun needsHill(touch: String) = touch == "castle" || touch == "rock-temple" || touch == "terraces"
        fun needsSea(touch: String) = touch == "mole" || touch == "causeway"
        fun needsWater(touch: String) = touch == "canal" || touch == "ghats"

        fun isPossible(touch: String, hasRiver: Boolean, hasSea: Boolean, isHill: Boolean) =
            (!needsRiver(touch) || hasRiver) && (!needsHill(touch) || isHill) && (!needsSea(touch) || hasSea) && (!needsWater(touch) || hasRiver || hasSea)

        /** If a city has the wonder, that stands for it and not a lesser model of the same */
        val WONDER_INSTEAD = mapOf(
            "clock-tower" to "Big Ben", "mosque" to "Hagia Sophia", "clay-mosque" to "Great Mosque of Djenne", "tv-tower" to "CN Tower", "castle" to "Neuschwanstein", "dome-church" to "Sistine Chapel",
            "church" to "Notre Dame", "pagoda" to "Porcelain Tower", "citadel" to "Kremlin", "arch" to "Brandenburg Gate", "step-pyramid" to "Chichen Itza", "palace-court" to "Forbidden Palace", "terraces" to "Machu Picchu"
        )
    }
}
