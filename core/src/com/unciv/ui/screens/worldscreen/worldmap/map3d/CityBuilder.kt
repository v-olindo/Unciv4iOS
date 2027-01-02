package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.utils.JsonReader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityCharacter
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityCondition
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityDetails
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityTraits
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Clearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CulturalModels
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.GroundBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefab
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Materials
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefabs
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Tints
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.TownRing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Waterfront
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Ways
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Works
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.SeaLanes
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.view.ForeignCityView
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.absoluteValue
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin

/**
 *  Cities. How one looks follows from who built it (culture), how old it is (era), how large it is (population), what has been built in it and
 *  the land it stands on. [CityPlan] says where things go; the buildings themselves are [Prefabs].
 */
internal class CityBuilder(private val site: Site, private val props: PropBuilder, private val buildings: BuildingBatch, private val ground: GroundBatch,
    private val life: CityLife? = null, private val condition: CityCondition = CityCondition.FINE,
    /** A building that is shown in any case */
    private val wish: String? = null
) {
    private val random get() = site.random

    /**
     *  @param walls,roofs Each house takes one at random; the first roof is the usual one
     *  @param bend How crooked the streets are
     */
    private class Style(
        val walls: List<Paint>, val roofs: List<Paint>, val bend: Float, val floor: String, val floorPaint: Paint, val trees: List<String>,
        /** Of the industrial age, if walls change by then */
        val brick: List<Paint> = emptyList()
    )

    /** Height of a bridge that comes in over a side of the tile, at a place that far from the middle; no number if there is none */
    var deckAt: (side: Int, distance: Float) -> Float = { _, _ -> Float.NaN }
    /** Whether a road goes through the river there instead */
    var isWaded: (side: Int) -> Boolean = { false }

    /** Where everything in a city goes, before anything is drawn. Those on the tiles around it have to know that too. */
    internal class Town(
        val plan: CityPlan, val wonderSites: List<FloatArray>, val civic: List<Pair<Prefab, FloatArray>>, val civicNames: List<List<String>>, val newCivicIndex: Int, val landmarks: Landmarks, val isWalled: Boolean
    ) {
        val ring get() = if (isWalled) plan.ring else null
    }

    /** In steps, as a large city is much work. To be called with a site of its own, as it uses up chance.
     *  @param roadSides Sides of the tile that roads or railways lead to
     *  @param railSides Those of them with a railway */
    suspend fun SequenceScope<ChunkScenery?>.layOut(city: ForeignCityView, roadSides: List<Int>, railSides: List<Int>): Town = design(city, roadSides, railSides, null)!!

    /** Draws what has been laid out */
    suspend fun SequenceScope<ChunkScenery?>.build(city: ForeignCityView, town: Town) { design(city, emptyList(), emptyList(), town) }

    /** Both begin with the same questions: how large things are, and which */
    private suspend fun SequenceScope<ChunkScenery?>.design(city: ForeignCityView, roadSides: List<Int>, railSides: List<Int>, town: Town?): Town? {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val style = STYLES.getValue(culture)
        val era = city.owningCiv().getEraNumber().coerceAtLeast(0) // -1 without any technology
        val isClassical = era == 1 && CulturalModels.hasClassical(culture)
        straw = (if (isClassical) CLASSICAL_THATCHES[culture] else null) ?: THATCHES[culture] ?: STRAW
        val population = city.getPopulationCount()
        val first = Paint(city.getNationOuterColor())
        val second = Paint(city.getCivInnerColor())
        val builtHere = city.getCity().cityConstructions.getBuiltBuildings().toList()
        val wished = builtHere.firstOrNull { it.name == wish }
        // The oldest one makes room
        val wonders = Wonders.of(city).let { if (wished == null || wish in it || Wonders.model(wish!!) == null) it else it.toMutableList().apply { this[0] = wish } }
        val owned = builtHere.flatMap { listOfNotNull(it.name, it.replaces) }.toSet()
        val set = CulturalModels(culture, era)
        val old = CulturalModels(culture, min(era, 5))

        val character = characterOf(city)
        // A real seat of power, if the culture's great building is not one already. Old ones are kept when towers rise around them.
        val palace = CulturalModels(culture, min(era, 6)).run { own("palace") ?: this["centre"]!! }
        val homage = homage(city, character, era)
        // On a hill, the top belongs to its castle or temple
        val hilltop = homage.firstOrNull { it in CityCharacter.HILLTOPS }?.let { Prefabs["touch/$it"] }
        // Capitals of nations have a palace. Elsewhere there is a square, open or with some other great building at its back.
        val hasPalace = city.isCapital() && !city.isCityState()
        val hasSquare = hilltop == null && !hasPalace
        val centrepieces = if (era == 0) FIRST_CENTREPIECES else if (era < 6) CENTREPIECES else LATER_CENTREPIECES
        val centre = hilltop ?: if (!hasSquare) palace else centrepieces[character.centrepiece % centrepieces.size].let { set[it] ?: touch(it, era, culture) } ?: palace
        // Larger than life: from afar it tells one city from another
        /** Huts, timber and mud: nothing is paved yet, and the ruler lives in a hall among the others */
        val isFirst = era == 0
        /** Houses close together, yards between them, and palaces that bring their own ground with them */
        val isEarly = isFirst || isClassical
        val houseScale = if (isEarly) FIRST_HOUSE_SCALE else HOUSE_SCALE
        val loft = if (isFirst || !isEarly && CulturalModels.isOfOneEra(palace)) 1.30f else if (isEarly) 1.20f else PALACE_LOFT
        // Some of the first palaces bring a stage of their own
        val podium = if (isFirst) Prefabs["$culture/podium@0"] else if (isEarly) null else Prefabs["common/podium"]
        val podiumHeight = if (isEarly) (podium?.height ?: 0f) * FIRST_PALACE_SCALE else PODIUM_HEIGHT
        val centreScale = when {
            hilltop != null -> 1.9f
            hasPalace -> if (isEarly) FIRST_PALACE_SCALE else PALACE_SCALE
            else -> min(character.squareWidth * 0.94f / centre.width, character.squareDepth * 0.66f / centre.depth).coerceIn(0.8f, 1.9f)
        }
        val turn = character.turn
        // Around a palace nobody may build, and before it lies its forecourt. All of it, along the city's own directions, is one place for the plan.
        val hasPrecinct = city.isCapital() && !city.isCityState()
        val palaceWidth = centre.width * centreScale
        val palaceDepth = centre.depth * centreScale
        // Among towers it needs more room around it to be seen
        val ring = if (isEarly) 0.03f else if (era < 6) PRECINCT_RING else PRECINCT_RING * 1.3f
        val forecourt = if (isEarly) 0.11f else FORECOURT
        val precinct = CityPlan.Size("precinct", palaceWidth + 2 * ring, palaceDepth + ring + forecourt)
        val centreZ = if (hasPrecinct) PRECINCT_Z else character.centreZ
        /** Of the palace itself: at the back of its precinct */
        val palaceV = if (hasPrecinct) (ring - forecourt) / 2 else 0f
        val isWalled = hasWalls(city) && era < 5
        val plan = town?.plan ?: CityPlan(
            random, population, if (hasSquare) CityPlan.Size("square", character.squareWidth, character.squareDepth) else if (hasPrecinct) precinct else CityPlan.Size("centre", palaceWidth, palaceDepth), centreZ,
            // Towers rise in the middle, among and before the houses of old
            (if (era < 6) HOUSES.map { set[it]!! } else HOUSES.take(if (population < 20) 3 else 2).map { old[it]!! } + TOWERS.map { set[it]!! })
                .map { CityPlan.Size(it.name, it.width * houseScale, it.depth * houseScale) }, max(style.bend * 0.6f, character.bend), turn, isWalled, roadSides, if (era < 6) 0f else min(0.42f, population / 80f), character, costOfLiving(), if (isFirst) 1.75f else if (isEarly) 1.6f else 1f, railSides, ::isLand
        )
        // What is being built gets the place it will have when it is finished
        val work = condition.work
        val newWonder = work?.takeIf { wonders.size < WONDER_X.size }?.let { Wonders.model(it) }
        val newCivic = work?.let { wanted -> CIVIC.firstOrNull { (_, names) -> wanted in names && names.none { it in owned } } }?.first
        if (town == null) {
            for (it in plan.rails.stations) plan.reserve(it.x, it.z, it.turn, 0.36f, 0.19f)
            val wonderSites = plan.wonderSites(wonders.size + (if (newWonder != null) 1 else 0))
            yield(null)
            val civic = ArrayList<Pair<Prefab, FloatArray>>()
            /** What each of them stands for */
            val civicNames = ArrayList<List<String>>()
            var newCivicIndex = -1
            // Those there is only one of in a nation come on top of what any city has
            val most = MAX_CIVIC + min(MAX_NATIONAL, NATIONAL.count { (_, names) -> names.any { it in owned } })
            val placedCivic = HashSet<List<String>>()
            fun placeCivic(prefab: String, names: List<String>) {
                if (names.none { it in owned } && prefab != newCivic || civic.size == most) return
                val model = (if (prefab == "grandtemple") greatTemple(culture, era) else null) ?: set[prefab] ?: Prefabs["works/$prefab"] ?: return
                // By the streets, else wherever there is room, if need be a little smaller: people want to find what they have built
                if (names in placedCivic) return
                for (size in CIVIC_SIZES) {
                    val scale = civicScale(model) * size
                    val at = plan.place(model.width * scale, model.depth * scale) ?: plan.placeNear(model.width * scale, model.depth * scale, 0f, -0.35f, step = 0.05f) ?: continue
                    if (prefab == newCivic) newCivicIndex = civic.size
                    placedCivic.add(names)
                    civic.add(model to floatArrayOf(at[0], at[1], at[2], scale))
                    // Also the one of this nation that takes its place
                    civicNames.add(names.filter { it in owned }.flatMap { name -> listOf(name) + builtHere.filter { it.replaces == name }.map { it.name } })
                    return
                }
            }
            if (wished != null) CIVIC.firstOrNull { (_, names) -> wished.name in names || wished.replaces in names }?.let { placeCivic(it.first, it.second) }
            for ((i, entry) in NATIONAL.withIndex()) {
                placeCivic(entry.first, entry.second)
                if (i % 4 == 3) yield(null)
            }
            yield(null)
            val landmarks = landmarks(city, character, homage - CityCharacter.HILLTOPS, plan, era, population)
            yield(null)
            // Finding room takes the longer the fuller the city is
            for ((i, entry) in CIVIC.withIndex()) {
                if (entry !in NATIONAL) placeCivic(entry.first, entry.second)
                if (i % 4 == 3) yield(null)
            }
            yield(null)
            plan.lineStreets()
            yield(null)
            // Work is done outside, and has its room before the last small houses are squeezed in
            val yards = if (!isEarly) emptyList() else (FIRST_YARDS[culture] ?: FIRST_YARDS.getValue("")).mapNotNull { Prefabs["touch/yard-$it@0"] }.map { CityPlan.Size(it.name, it.width * YARD_SCALE, it.depth * YARD_SCALE) }
            plan.fillUp(yards, 5 + population)
            yield(null)
            return Town(plan, wonderSites, civic, civicNames, newCivicIndex, landmarks, isWalled)
        }
        val wonderSites = town.wonderSites
        val civic = town.civic
        val civicNames = town.civicNames
        val newCivicIndex = town.newCivicIndex
        val landmarks = town.landmarks
        pave(plan, style, turn, isWalled, era, farmedReach(population), centreZ, culture)
        yield(null)
        fun shifted(paint: Paint, shift: FloatArray) = Paint(paint.r * shift[0], paint.g * shift[1], paint.b * shift[2])
        val roofs = style.roofs.indices.map { shifted(style.roofs[(it + character.mainColour) % style.roofs.size], character.roofShift) }
        val wallPaints = style.walls.indices.map { shifted(style.walls[(it + character.mainColour) % style.walls.size], character.wallShift) }
        val usualWall = style.walls[0]
        val usualRoof = style.roofs[0]
        val plain = Tints(wallPaints[0], roofs[0], first, second, usualWall = usualWall, usualRoof = usualRoof)
        // What is there already and what is on its way: x, z and height
        val tops = (wonders.map { Wonders.model(it)!! } + listOfNotNull(newWonder)).mapIndexed { i, model -> wonderSites[i].let { floatArrayOf(it[0], it[1], model.height * it[2] * Wonders.SCALE * Wonders.loft(model)) } }
        for ((model, at, scale) in landmarks.placed) put(model, at[0], at[1], at[2], plain, scale, scale * (skyline(tops, at[0], at[1]) / (model.height * scale)).coerceIn(0.6f, 1f))
        for (canal in landmarks.canals) canal(canal)
        if (hasSquare) {
            if (!isFirst) square(character, centreZ, culture, era)    // else trodden earth
            val back = centreZ - character.squareDepth / 2 + centre.depth * centreScale / 2 + 0.01f
            put(centre, back * sin(turn) - centreZ * sin(turn), centreZ + (back - centreZ) * cos(turn), turn, plain, centreScale, centreScale * 1.10f)
        } else if (hasPrecinct) {
            if (!isEarly) precinct(precinct, centreZ, turn, first, second, Materials.of(culture, era, "plaza") ?: Prefabs.strip("paving"), plan.isAvenueBent, if (isWalled) plan.ring.gates.first { it.isMain }.let { lengthOf(it.x, it.z) } - 0.03f else 0.70f)
            val x = palaceV * sin(turn)
            val z = centreZ + palaceV * cos(turn)
            val steps = if (podium == null) null else if (isFirst) put(podium, x, z, turn, plain, centreScale) else put(podium, x, z, turn, plain, (palaceWidth + PODIUM_RIM) / podium.width, PODIUM_HEIGHT / podium.height, (palaceDepth + PODIUM_RIM) / podium.depth)
            val palace = put(centre, x, z, turn, Tints(wallPaints[0], roofs[0], first, second, if (city.getNationName() == "China") IMPERIAL_YELLOW else royalColour(first, second, roofs, isEarly = era < 2)), centreScale, centreScale * loft, lift = podiumHeight * 0.94f)
            for (own in builtHere) if (own.name == BuildingNames.PALACE || own.replaces == BuildingNames.PALACE) noteplace(own.name, floatArrayOf(x, z), centre.height * centreScale * loft + podiumHeight, listOfNotNull(palace, steps))
        } else put(centre, 0f, centreZ, turn, plain, centreScale, centreScale * 1.10f)
        val founder = city.getCity().foundingCivObject?.nation?.takeIf { it.name != city.getNationName() }?.let { Tints(plain.paints[1], plain.paints[2], Paint(it.getOuterColor()), Paint(it.getInnerColor())) }
        val details = life?.let { CityDetails(site, buildings, it, condition, era, plain, founder) }
        for ((i, placed) in civic.withIndex()) {
            val (model, at) = placed
            val isNew = i == newCivicIndex
            val scale = at[3]
            val part = if (isNew && details?.isPeggedOut == true) null else put(model, at[0], at[1], at[2], plain, scale, built = if (isNew && details != null) details.builtShare else 1f)
            if (part != null) for (name in civicNames[i]) noteplace(name, at, model.height * scale, listOf(part))
            if (isNew) details?.buildingSite(at[0], at[1], at[2], model.width * scale, model.depth * scale, model.height * scale, hasCrane = true)
            else SMOKING[model.name.substringAfter('/').substringBefore('@')]?.let { details?.chimney(at[0], at[1], model.height * scale, if (era < 4) CityLife.Smoke.Hearth else CityLife.Smoke.Stack, it) }
        }
        for ((slot, wonder) in wonders.withIndex()) {
            val model = Wonders.model(wonder)!!
            val (x, z) = wonderSites[slot]
            val size = wonderSites[slot][2] * Wonders.SCALE
            quay(model, x, z, plain, size)
            noteplace(wonder, wonderSites[slot], model.height * size * Wonders.loft(model), listOf(put(model, x, z, 0f, plain, size, size * Wonders.loft(model))))
        }
        if (newWonder != null && details != null) {
            val (x, z) = wonderSites[wonders.size]
            val size = wonderSites[wonders.size][2] * Wonders.SCALE
            quay(newWonder, x, z, plain, size)
            if (!details.isPeggedOut) put(newWonder, x, z, 0f, plain, size, size * Wonders.loft(newWonder), built = details.builtShare)
            details.buildingSite(x, z, 0f, newWonder.width * size, newWonder.depth * size, newWonder.height * size * Wonders.loft(newWonder), hasCrane = true)
        }
        for ((model, at, scale) in landmarks.placed) if (model.name == "touch/chimneys") details?.chimney(at[0], at[1], model.height * scale, CityLife.Smoke.Stack)
        // Anything else is built somewhere in the town: at a house near the middle, on the side that is seen
        val houseInWork = if (work == null || newWonder != null || newCivicIndex >= 0) null else plan.lots.filter { it.rank < 0.8f && !it.house.name.startsWith("touch/") }.maxByOrNull { it.z - it.rank * 0.3f }
        val homes = ArrayList<FloatArray>()
        // In a small town as well at least one house has burnt
        val harm = if (condition.isRazed) RAZED else HARM[condition.damage]
        val worst = if (harm == 0f) 0f else max(harm, (plan.lots.minOfOrNull(::luckOf) ?: 0f) + 0.001f)
        // Without walls to breach, the row of houses in front is shot open where the attackers come in
        val opened = if (isWalled || condition.damage < 2) emptyList() else plan.lots.sortedByDescending { it.z - 0.3f * kotlin.math.abs(it.x) }.take(if (condition.damage == 2) 2 else 4)
        for ((i, lot) in plan.lots.withIndex()) {
            if (i % 8 == 7) yield(null)
            if (lot.house.name.startsWith("touch/")) {
                put(Prefabs[lot.house.name]!!, lot.x, lot.z, lot.turn, plain, YARD_SCALE)
                continue
            }
            // By its place, so that a house keeps its colours when others are built
            val own = kotlin.random.Random((lot.x * 500).toInt() * 7919 + (lot.z * 500).toInt())
            fun between(from: Float, to: Float) = from + own.nextFloat() * (to - from)
            val roof = roofs[if (own.nextFloat() < 0.80f) 0 else own.nextInt(roofs.size)]
            val isTower = lot.house.name.startsWith("common/")
            val walls = if (isTower) MODERN_WALLS else if (era in 4..5 && style.brick.isNotEmpty()) style.brick else wallPaints
            val wall = if (own.nextFloat() < 0.45f) walls[character.mainColour % walls.size] else walls.random(own)
            val tints = Tints(wall.shade(between(0.88f, 1.08f)), roof.shade(between(0.86f, 1.08f)), first, second, usualWall = usualWall, usualRoof = usualRoof)
            // Towers rise towards the middle, the higher the larger the city is
            val height = (if (isTower) between(0.62f, 0.86f) + (0.45f + min(population, 40) * 0.012f) * (1 - lot.rank) else between(0.88f, 1.06f) + 0.10f * (1 - lot.rank)) *
                // Nothing stands in the way of who looks at the palace, and nobody builds as high as the ruler
                (if (!hasPrecinct || isFirst) 1f else if (isEarly) 0.92f else if (isTower) towerShare(lot.x, lot.z) else 0.78f)
            val limit = skyline(tops, lot.x, lot.z)
            // Rather another house than a tower pressed flat
            val isTooHigh = isTower && limit < Prefabs[lot.house.name]!!.height * houseScale * height * 0.5f
            val model = if (isTooHigh) set["courtyard"]!! else Prefabs[lot.house.name]!!
            val scaleX = (if (isTooHigh) lot.house.width / model.width else houseScale) * lot.scaleX
            val scaleZ = (if (isTooHigh) lot.house.depth / model.depth else houseScale) * lot.scaleZ
            val usual = houseScale * (if (isTooHigh) min(height, 0.9f) else height)
            val scaleY = usual * (limit / (model.height * usual)).coerceIn(0.5f, 1f)
            // Fire takes some and leaves others. Always the same ones, so that a wound can heal.
            val luck = luckOf(lot)
            val isOpened = lot in opened
            if (luck < worst || isOpened) life?.burnt?.add(floatArrayOf(lot.x, lot.z))
            // At first they stand blackened, which is seen better than rubble between houses
            val isBroken = luck < worst * 0.45f && (condition.isRazed || condition.damage > 1)
            if (isOpened || isBroken && !isTower) {
                put(Prefabs["life/ruin"]!!, lot.x, lot.z, lot.turn, tints, model.width * scaleX / 0.13f, houseScale, model.depth * scaleZ / 0.10f)
                if (condition.isRazed && luck < 0.12f) details?.fire(lot.x, lot.z, 0.02f)
                continue
            }
            buildings.charring = if (luck < worst) 0.85f else 0f
            put(model, lot.x, lot.z, lot.turn, tints, scaleX, scaleY, scaleZ, standIn = if (isTower || lot.rank < 0.4f || CulturalModels.isOfOneEra(model)) null else standIn(culture),
                built = if (isBroken) 0.38f + luck else 1f)    // the top of a tower has come down
            if (luck >= worst && !isTower) homes.add(floatArrayOf(lot.x, lot.z, model.height * scaleY * 0.94f))
            if (lot === houseInWork) details?.buildingSite(lot.x, lot.z, lot.turn, model.width * scaleX, model.depth * scaleZ, model.height * scaleY, hasCrane = false)
            buildings.charring = 0f
        }
        if (character.silhouette == CityCharacter.Silhouette.Avenue && era in 1..5) avenue(plan, style, turn, centreZ + (if (hasSquare) character.squareDepth else centre.depth * centreScale) / 2 + 0.06f)
        yield(null)
        if (isWalled) walls(plan, set, plain, details)
        if (details != null && hasPrecinct) standards(details, precinct, centreZ, turn, palaceV, palaceDepth, centre.height * centreScale * loft + podiumHeight)
        if (details != null) goingsOn(details, plan, character, homes, population, isWalled, hasPrecinct)
        yield(null)
        hinterland(plan, population, set, plain, turn, isWalled)
        yield(null)
        trees(plan, Style(style.walls, style.roofs, style.bend, style.floor, style.floorPaint, listOf(style.trees[character.mainTree % style.trees.size]).let { it + it + style.trees }), town.ring)
        for (garden in plan.gardens) patch(garden.x, garden.z, garden.turn, garden.halfWidth * 2, garden.halfDepth * 2, Prefabs.strip(if (site.chance(0.6f)) "garden" else "crops"), WHITE)
        if (era in 1..3 && "Aqueduct" in owned && culture == "Mediterranean" || "aqueduct" in landmarks.names) aqueduct(plan, set, plain)
        yield(null)
        harbour(plan, town.ring, set, culture, plain, era, hasHarbor = "Harbor" in owned || "Seaport" in owned || "Lighthouse" in owned || population > 5, hasLight = "Lighthouse" in owned, hasMole = "mole" in landmarks.names, details)
        if ("bridge" in landmarks.names) bridge(plain)
        if ("ghats" in landmarks.names) bank()?.let { buildings.add(Prefabs["touch/ghats"]!!, site.x + it[0], 0.01f, site.z + it[1], it[2], plain, GHATS_SCALE) }
        if ("causeway" in landmarks.names) causeway(plain)
        return town
    }

    private fun noteplace(building: String, at: FloatArray, height: Float, parts: List<BuildingPlace.Part>) {
        val ground = site.ground(at[0], at[1])
        val place = BuildingPlace(site.x + at[0], ground + height, site.z + at[1], ground, parts)
        life?.places?.put(building, place)
        if (building == BuildingNames.PALACE || parts.size > 1) life?.palace = place
    }

    /** Smoke, banners, people, and how the city fares */
    private fun goingsOn(details: CityDetails, plan: CityPlan, character: CityCharacter, homes: List<FloatArray>, population: Int, isWalled: Boolean, isCapital: Boolean) {
        val turn = character.turn
        fun place(u: Float, v: Float) = floatArrayOf(u * cos(turn) + v * sin(turn), -u * sin(turn) + v * cos(turn))
        details.hearths(homes, population)
        val front = plan.frontOfSquare
        if (!isCapital) place(-0.115f, front + 0.05f).let { details.banner(it[0], it[1], scale = 1.25f, isMain = true) }
        if (!isCapital && !isWalled && population > 5) place(0.115f, front + 0.05f).let { details.banner(it[0], it[1], scale = 0.95f) }

        // Nobody is out when there is fighting in the streets
        if (!condition.isResisting && !condition.isRazed && condition.damage < 2) {
            val people = min(2 + population / 2, 12) * (if (condition.isFestive) 2 else 1)
            val avenue = if (plan.isAvenueBent) plan.avenue.filter { lengthOf(it[0], it[1]) < 0.82f } else (0..10).map { place(0f, mix(front + 0.02f, 0.80f, it / 10f)) }
            details.street(avenue, people / 2, carts = if (population > 3) 1 else 0)
            // To and fro in front of the square
            details.street(listOf(place(-0.16f, front + 0.02f), place(0f, front + 0.035f), place(0.16f, front + 0.02f)), people / 3, 0)
            for ((i, lane) in plan.lanes.withIndex()) if (!plan.isRailway(lane)) details.street(lane, people / 6, carts = if (i < 2 && population > 7) 1 else 0)
        }
        if (condition.isResisting) {
            place(0f, front + 0.13f).let { details.barricade(it[0], it[1], turn) }
            place(0f, front + 0.40f).takeIf { !CityPlan.isMuster(it[0], it[1], 0f) }?.let { details.barricade(it[0], it[1], turn + 0.2f) }
        }
        if (condition.isFestive) {
            life?.isFestive = true
            for (i in 0..5) place((if (i % 2 == 0) -1 else 1) * (0.13f + 0.02f * (i / 2)), front + 0.16f + (i / 2) * 0.15f).takeIf { plan.isOpen(it[0], it[1], 0.01f) && !CityPlan.isMuster(it[0], it[1], 0f) }?.let { details.festiveFlag(it[0], it[1], i) }
            // High ones all around, to be seen over the roofs
            for (i in 0 until FESTIVE_FLAGS) {
                val angle = (i + 0.5f) * 2 * PI.toFloat() / FESTIVE_FLAGS
                val distance = plan.reach(angle) + 0.02f
                val x = distance * cos(angle)
                val z = distance * sin(angle)
                if (!CityPlan.isMuster(x, z, 0.02f) && isLand(x, z)) details.festiveFlag(x, z, i, 2.1f)
            }
            for (i in 0..2) place(0f, front + 0.09f + i * 0.13f).takeIf { !CityPlan.isMuster(it[0], it[1], 0f) }?.let { details.bunting(it[0], it[1], turn) }
        }
    }

    /** Paving of the main square, in a colour of its own */
    private fun square(character: CityCharacter, centreZ: Float, culture: String, era: Int) {
        val s = sin(character.turn)
        val c = cos(character.turn)
        val half = character.squareWidth / 2
        val strip = Materials.of(culture, era, "plaza") ?: Prefabs.strip(if (character.squareColour % 2 == 0) "paving" else "cobbles")
        // In lanes side by side, as wide as the material is meant to be
        val lanes = max(2, (character.squareWidth / 0.14f + 0.5f).toInt())
        val paint = SQUARES[character.squareColour % SQUARES.size]
        for (i in 0 until lanes) {
            val u = -half + (i + 0.5f) * character.squareWidth / lanes
            val points = (0..4).map { mix(-0.5f, 0.5f, it / 4f) * character.squareDepth }.map { v -> floatArrayOf(u * c + v * s, centreZ - u * s + v * c) }
            ground.lane(site.tile, points, strip, character.squareWidth / lanes / 2, paint, 1f, 1f, 0.004f, isSoft = false)
        }
    }

    /**
     *  How high towers may be in a capital, of what is usual. The map is always seen from the south, at a slant: nothing south of the palace may hide it,
     *  what stands beside it is as low as it is, and the skyline rises behind.
     */
    private fun towerShare(x: Float, z: Float): Float {
        val aside = smoothStep(0.36f, 0.72f, kotlin.math.abs(x))
        val behind = smoothStep(-0.22f, -0.46f, z)
        return mix(TOWER_BEFORE_PALACE, 1f, max(behind, aside * 0.45f))
    }

    /**
     *  How high houses, towers and landmarks may be at a place, so that a wonder is what is seen first in its city: nothing is as high as the highest, and
     *  around each the town steps down. Before it, as seen on the map, that begins further off, as what stands there would hide it.
     *  @param tops x, z and height of each wonder
     */
    private fun skyline(tops: List<FloatArray>, x: Float, z: Float): Float {
        if (tops.isEmpty()) return Float.MAX_VALUE
        var limit = max(LEAST_SKYLINE, tops.maxOf { it[2] } * 0.75f)
        for ((topX, topZ, height) in tops) {
            val distance = lengthOf(x - topX, (z - topZ) * (if (z > topZ) 0.62f else 1f))
            limit = min(limit, mix(max(0.16f, height * 0.55f), limit, smoothStep(0.34f, 0.72f, distance)))
        }
        return limit
    }

    /** The colour of the palace's roofs: one of the nation's, unless it is grey or much like the roofs of the people. Then they are gilded. */
    /** @param isEarly Then even palaces have thatch or shingles, on which red is dark and gets lost among red tiles. A white roof will do too, as there are no grey towers yet. */
    private fun royalColour(first: Paint, second: Paint, roofs: List<Paint>, isEarly: Boolean): Paint {
        fun strength(paint: Paint) = max(paint.r, max(paint.g, paint.b)) - min(paint.r, min(paint.g, paint.b))
        fun contrast(paint: Paint) = roofs.minOf { kotlin.math.abs(it.r - paint.r) + kotlin.math.abs(it.g - paint.g) + kotlin.math.abs(it.b - paint.b) }
        // Wood, clay and sand are everywhere
        fun isEarthy(paint: Paint) = paint.r >= paint.g && paint.g >= paint.b && strength(paint) < 0.6f * paint.r
        // As bright as a painted roof in the sun
        fun lit(paint: Paint) = paint.shade(min(3f, 0.76f / max(0.1f, max(paint.r, max(paint.g, paint.b))))).towards(WEATHERED, 0.46f)
        fun isRed(paint: Paint) = paint.g < 0.35f * paint.r && paint.b < 0.35f * paint.r
        val areRoofsRed = roofs.first().let { it.g < 0.70f * it.r }
        listOf(first, second).filter { !isEarthy(it) && !(isEarly && areRoofsRed && isRed(it)) }.map { lit(it) }.firstOrNull { strength(it) > 0.24f && contrast(it) > 0.42f }?.let { return it }
        return if (isEarly && min(second.r, min(second.g, second.b)) > 0.75f && contrast(LIMED) > 0.8f) LIMED else GILDED
    }

    /** Pale stone around the palace with an edge in the nation's colours, which also run along the main street */
    private fun precinct(size: CityPlan.Size, centreZ: Float, turn: Float, first: Paint, second: Paint, stone: Prefabs.Strip, isStreetBent: Boolean, reach: Float) {
        val s = sin(turn)
        val c = cos(turn)
        fun at(u: Float, v: Float) = floatArrayOf(u * c + v * s, centreZ - u * s + v * c)
        // Trodden, bleached and full of dust
        val firstCloth = first.towards(WEATHERED, 0.30f)
        val secondCloth = second.towards(WEATHERED, 0.34f)
        val lanes = (size.width / 0.13f + 0.5f).toInt()
        for (i in 0 until lanes) {
            val u = ((i + 0.5f) / lanes - 0.5f) * size.width
            ground.lane(site.tile, (0..5).map { at(u, (it / 5f - 0.5f) * size.depth) }, stone, size.width / lanes / 2, PALE, 1f, 1f, 0.004f, isSoft = false)
        }
        val cloth = Prefabs.strip("cloth")
        val halfWidth = size.width / 2 - 0.016f
        val halfDepth = size.depth / 2 - 0.016f
        // Well above the stones, or the two would show through each other from afar
        fun band(from: FloatArray, to: FloatArray, half: Float, paint: Paint, lift: Float) =
            ground.lane(site.tile, (0..8).map { floatArrayOf(mix(from[0], to[0], it / 8f), mix(from[1], to[1], it / 8f)) }, cloth, half, paint, 1f, 1f, lift, isSoft = false)
        for (side in intArrayOf(-1, 1)) {
            // In both colours, as one of them may be that of the houses
            band(at(side * halfWidth, -halfDepth), at(side * halfWidth, halfDepth), 0.020f, firstCloth, 0.015f)
            band(at(side * halfWidth, halfDepth), at(side * 0.075f, halfDepth), 0.020f, firstCloth, 0.015f)
            band(at(side * (halfWidth - 0.032f), -halfDepth), at(side * (halfWidth - 0.032f), halfDepth - 0.032f), 0.012f, secondCloth, 0.015f)
            band(at(side * (halfWidth - 0.032f), halfDepth - 0.032f), at(side * 0.075f, halfDepth - 0.032f), 0.012f, secondCloth, 0.015f)
        }
        // From the stairs to the gate, and not out of it, or the water
        val gate = if (isStreetBent) halfDepth + 0.07f else (min(0.70f, reach) - centreZ) / c
        var end = halfDepth
        while (end < gate && at(0f, end + 0.05f).let { isLand(it[0], it[1]) }) end += 0.02f
        band(at(0f, halfDepth - FORECOURT + 0.02f), at(0f, end), 0.036f, firstCloth, 0.015f)
        band(at(0f, halfDepth - FORECOURT + 0.02f), at(0f, end), 0.015f, secondCloth, 0.019f)
    }

    /** Banners at the front corners of a palace's precinct, and a high one on its roof. Not more, or they would hide it. */
    private fun standards(details: CityDetails, size: CityPlan.Size, centreZ: Float, turn: Float, palaceV: Float, palaceDepth: Float, roof: Float) {
        fun at(u: Float, v: Float) = floatArrayOf(u * cos(turn) + v * sin(turn), centreZ - u * sin(turn) + v * cos(turn))
        for (side in intArrayOf(-1, 1))
            at(side * (size.width / 2 - 0.02f), size.depth / 2 - 0.02f).let { details.banner(it[0], it[1], scale = 1.35f, isMain = true) }
        at(0f, palaceV - palaceDepth * 0.18f).let { details.banner(it[0], it[1], onTopOf = roof * 0.80f, scale = 2.2f, isMain = true) }
    }

    /** Trees of the region in a row on both sides of the main street */
    private fun avenue(plan: CityPlan, style: Style, turn: Float, from: Float) {
        for (i in 0..4) for (side in intArrayOf(-1, 1)) {
            val v = from + i * 0.13f
            val u = side * 0.085f
            if (CityPlan.isMuster(u * cos(turn) + v * sin(turn), -u * sin(turn) + v * cos(turn), 0.05f)) continue
            if (plan.isAvenueBent && CityPlan.laneDistance(plan.avenue, u * cos(turn) + v * sin(turn), -u * sin(turn) + v * cos(turn)) < 0.07f) continue
            site.at(u * cos(turn) + v * sin(turn), -u * sin(turn) + v * cos(turn)) { x, y, z ->
                when (style.trees[0]) {
                    "palm" -> if (i % 2 == 0) props.palm(x, y, z, 0.15f, site.angle())
                    "cypress" -> props.conifer(x, y, z, 0.17f, CYPRESS, site.angle())
                    else -> props.broadleaf(x, y, z, 0.095f, Flora.OAK, site.angle(), random)
                }
            }
        }
    }

    internal class Landmarks(val names: Set<String>, val placed: List<Triple<Prefab, FloatArray, Float>>, val canals: List<List<FloatArray>>)

    /** What this city is known for, as far as the land here allows it */
    private fun homage(city: ForeignCityView, character: CityCharacter, era: Int): List<String> {
        val built = city.getCity().cityConstructions.getBuiltBuildings().map { it.name }.toSet()
        val hasSea = (0 until 6).any { side -> site.grid.neighbors[site.tile * 6 + side].let { it >= 0 && site.field.isWater(it) } }
        val hasRiver by lazy { findRiver() != null }
        return character.homage(era) { CityCharacter.isPossible(it, hasRiver, hasSea, site.field.isHill(site.tile)) && CityCharacter.WONDER_INSTEAD[it] !in built }
    }

    /** Finds room for what this city is known for, then for some of what any town has */
    private fun landmarks(city: ForeignCityView, character: CityCharacter, homage: List<String>, plan: CityPlan, era: Int, population: Int): Landmarks {
        val culture = cultureOf(city) ?: "Mediterranean"
        val built = city.getCity().cityConstructions.getBuiltBuildings().map { it.name }.toSet()
        val placed = ArrayList<Triple<Prefab, FloatArray, Float>>()
        val canals = ArrayList<List<FloatArray>>()
        var spot = 0
        fun place(name: String, distance: Float, isFamous: Boolean = false) {
            // These follow the water or the walls and are built later
            if (name == "mole" || name == "bridge" || name == "aqueduct" || name == "causeway") return
            if (name == "canal") {
                for (column in intArrayOf(2, 4)) plan.reserveStreet(column, 0.085f).let { if (it.isNotEmpty()) canals.add(it) }
                return
            }
            if (name == "ghats") {
                bank()?.let { plan.reserve(it[0], it[1], it[2], GHATS_WIDTH, 0.20f) }
                return
            }
            val model = touch(name, era, culture) ?: Prefabs["works/$name"]?.takeIf { era > 0 } ?: return
            // Small ones larger than life, or nobody would notice them
            val scale = (0.20f / max(model.width, model.depth)).coerceIn(TOUCH_SCALE, 1.6f)
            // The first ones in front, where the banner does not hide them
            val angle = character.spot(spot++).let { if (distance < 0.5f) PI.toFloat() / 2 + (if (spot % 2 == 0) 1 else -1) * (0.75f + 0.35f * kotlin.math.abs(sin(it))) else it }
            for (size in if (isFamous) FAMOUS_SIZES else ONE_SIZE) {
                val spotFound = plan.placeNear(model.width * scale * size, model.depth * scale * size, cos(angle) * distance, sin(angle) * distance) ?: continue
                placed.add(Triple(model, spotFound, scale * size))
                break
            }
        }
        for (name in homage) place(name, 0.44f, isFamous = true)
        if (homage.isEmpty() && population > 2 && era < 6 && character.silhouette == CityCharacter.Silhouette.Tower) (if (era == 0) "watchtower" else character.tower(culture, era))?.let { name ->
            val model = touch(name, era, culture)
            if (model != null && CityCharacter.WONDER_INSTEAD[name] !in built) {
                val scale = (0.30f / model.height).coerceIn(1.2f, 2.2f)
                plan.placeNear(model.width * scale, model.depth * scale, (if (character.centrepiece % 2 == 0) 1 else -1) * 0.36f, 0.12f)?.let { placed.add(Triple(model, it, scale)) }
            }
        }
        if (homage.isEmpty() && population > 2 && character.silhouette == CityCharacter.Silhouette.Green && CityCharacter.isUsual("garden", culture)) place("park", 0.42f)
        if (placed.isEmpty() && canals.isEmpty() && population > 3) character.notable(cultureOf(city) ?: "", era)?.let { if (CityCharacter.WONDER_INSTEAD[it] !in built) place(it, 0.46f) }
        for (name in character.everyday(population) { CityCharacter.isUsual(it, cultureOf(city) ?: "Mediterranean") }) place(name, 0.52f)
        return Landmarks(homage.toSet(), placed, canals)
    }

    /** Water between stone banks, crossed by small bridges */
    private fun canal(points: List<FloatArray>) {
        ground.lane(site.tile, points, Prefabs.strip("ashlar"), 0.041f, Paint(0.80f, 0.77f, 0.70f), 1f, 1f)
        ground.lane(site.tile, points, Prefabs.strip("pool"), 0.032f, Paint(0.62f, 0.80f, 0.80f), 1f, 1f, 0.003f)
        val bridge = Prefabs["touch/bridge"]!!
        for (i in 1 until points.size - 1 step 3) {
            val along = atan2(points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1])
            put(bridge, points[i][0], points[i][1], along, Tints.PLAIN, 0.27f, 0.42f, 0.62f)
        }
    }

    /** @return where a river near the city can be crossed: x and z of both banks */
    private fun findRiver(): FloatArray? {
        for (step in 0 until 24) {
            // In front first
            val angle = PI.toFloat() / 2 + (step + 1) / 2 * (if (step % 2 == 0) 1 else -1) * PI.toFloat() / 12
            var from = -1f
            var middle = 1f
            var at = 0.40f
            while (at < 1.20f) {
                site.field.sample(site.tile, site.x + cos(angle) * at, site.z + sin(angle) * at, site.sample, heightOnly = true)
                val river = site.sample.river
                if (river < 0.30f) {
                    if (from < 0f) from = at
                    middle = min(middle, river)
                } else if (from >= 0f) {
                    // Straight across, not along a bend
                    if (middle < 0.07f && at - from < 0.36f) return floatArrayOf(cos(angle) * from, sin(angle) * from, cos(angle) * at, sin(angle) * at)
                    break
                }
                at += 0.02f
            }
        }
        return null
    }

    /** Where steps can lead down to the river, or beside the harbour to the sea: x, z and the direction of the water */
    private fun bank(): FloatArray? {
        findRiver()?.let { (fromX, fromZ, toX, toZ) ->
            val length = lengthOf(toX - fromX, toZ - fromZ)
            val dx = (toX - fromX) / length
            val dz = (toZ - fromZ) / length
            return floatArrayOf(fromX - dx * 0.02f, fromZ - dz * 0.02f, atan2(dx, dz))
        }
        for (k in HARBOUR_SIDES) {
            val neighbor = site.grid.neighbors[site.tile * 6 + k]
            if (neighbor < 0 || !site.field.isWater(neighbor)) continue
            val dx = HexGrid3D.NEIGHBOR_X[k] / HexGrid3D.HALF_ROW / 2
            val dz = HexGrid3D.NEIGHBOR_Z[k] / HexGrid3D.HALF_ROW / 2
            val sideX = dz * -0.40f
            val sideZ = dx * 0.40f
            var shore = 0.3f
            while (shore < 1.15f && height(sideX + dx * shore, sideZ + dz * shore) > 0f) shore += 0.02f
            return floatArrayOf(sideX + dx * (shore - 0.03f), sideZ + dz * (shore - 0.03f), atan2(dx, dz))
        }
        return null
    }

    private fun bridge(tints: Tints) {
        val (fromX, fromZ, toX, toZ) = findRiver() ?: return
        val model = Prefabs["touch/bridge"]!!
        val length = lengthOf(toX - fromX, toZ - fromZ) + 0.20f
        buildings.add(model, site.x + (fromX + toX) / 2, 0.015f, site.z + (fromZ + toZ) / 2, atan2(-(toZ - fromZ), toX - fromX), tints, length / model.width, 1.15f, 1.25f)
    }

    /** From the shore straight out into the water */
    private fun causeway(tints: Tints) {
        val model = Prefabs["touch/bridge"]!!
        var count = 0
        for (k in intArrayOf(5, 3, 1, 2, 0, 4)) {
            val neighbor = site.grid.neighbors[site.tile * 6 + k]
            if (neighbor < 0 || !site.field.isWater(neighbor) || count == 2) continue
            val dx = HexGrid3D.NEIGHBOR_X[k] / HexGrid3D.HALF_ROW / 2
            val dz = HexGrid3D.NEIGHBOR_Z[k] / HexGrid3D.HALF_ROW / 2
            var shore = 0.5f
            while (shore < 1.15f && height(dx * shore, dz * shore) > 0f) shore += 0.02f
            for (i in 0..1) buildings.add(model, site.x + dx * (shore + 0.12f + i * 0.40f), 0.005f, site.z + dz * (shore + 0.12f + i * 0.40f), atan2(-dz, dx), tints, 1f, 0.8f, 1.1f, isCasting = false)
            count++
        }
    }

    private fun isLand(localX: Float, localZ: Float): Boolean {
        site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
        return site.sample.height > 0.03f && site.sample.river > 0.60f
    }

    /** What stands over a river or the sea gets walls down into the water, as there was no better place. On a slope it gets a base of stone, or it would float on one side. */
    private fun quay(model: Prefab, x: Float, z: Float, tints: Tints, size: Float) {
        val reachX = model.width * size / 2
        val reachZ = model.depth * size / 2
        val isDry = (-1..1).all { a -> (-1..1).all { b -> isLand(x + a * reachX, z + b * reachZ) } }
        val top = levelFor(x, z, reachX * 0.8f, reachZ * 0.8f, 0f) + 0.004f
        val foot = if (isDry) (-1..1).minOf { a -> (-1..1).minOf { b -> site.ground(x + a * reachX, z + b * reachZ) } } - 0.03f else QUAY_FOOT
        if (isDry && top - foot < STEPPED_FROM) return
        val wall = Prefabs["common/podium"]!!
        buildings.add(wall, site.x + x, foot, site.z + z, 0f, tints, (reachX * 2 + QUAY_RIM) / wall.width, (top - foot) / wall.height, (reachZ * 2 + QUAY_RIM) / wall.depth)
    }

    /** Of the culture that is being built */
    private var straw = STRAW

    private fun put(prefab: Prefab, localX: Float, localZ: Float, turn: Float, tints: Tints, scaleX: Float = 1f, scaleY: Float = scaleX, scaleZ: Float = scaleX, standIn: Prefab? = null, built: Float = 1f, lift: Float = 0f): BuildingPlace.Part {
        val level = levelFor(localX, localZ, prefab.width * scaleX * 0.4f, prefab.depth * scaleZ * 0.4f, turn)
        buildings.rise = built
        // The colours of roof tiles are none for thatch
        val chance = ((localX * 37 + localZ * 53) * 10).toInt().absoluteValue
        val under = if (CulturalModels.isOfOneEra(prefab)) tints.under(straw[chance % straw.size]) else tints
        val own = under.colored(Materials.colorOf(prefab.name, "wall", chance), Materials.colorOf(prefab.name, "roof", chance / 7))
        buildings.add(prefab, site.x + localX, level + lift, site.z + localZ, turn, own, scaleX, scaleY, scaleZ, standIn = standIn)
        buildings.rise = 1f
        return BuildingPlace.Part(prefab, site.x + localX, level + lift, site.z + localZ, turn, scaleX, scaleY, scaleZ).also { life?.solids?.add(it) }
    }

    /** Buildings stand level, on a height between that of their corners */
    private fun levelFor(localX: Float, localZ: Float, reachX: Float, reachZ: Float, turn: Float): Float {
        var low = Float.MAX_VALUE
        var high = -Float.MAX_VALUE
        for (a in intArrayOf(-1, 1)) for (b in intArrayOf(-1, 1)) {
            val height = site.ground(localX + a * reachX * cos(turn) + b * reachZ * sin(turn), localZ - a * reachX * sin(turn) + b * reachZ * cos(turn))
            low = min(low, height)
            high = max(high, height)
        }
        val level = max((low + high) / 2, high - 0.05f)
        if (max(reachX, reachZ) < LARGE_REACH) return level
        // No hump in the middle may swallow it
        var hump = level
        for (a in -1..1) for (b in -1..1) if (a == 0 || b == 0) {
            val u = a * reachX * 0.6f
            val v = b * reachZ * 0.6f
            hump = max(hump, site.ground(localX + u * cos(turn) + v * sin(turn), localZ - u * sin(turn) + v * cos(turn)) - 0.01f)
        }
        return hump
    }

    /** People like to live at the water, and not on a slope */
    private fun costOfLiving(): AmountAt {
        val shore = ArrayList<FloatArray>()
        for (k in -5..5) for (i in -5..5) if (lengthOf(i * 0.2f, k * 0.2f) < 1.1f && !isLand(i * 0.2f, k * 0.2f)) shore.add(floatArrayOf(i * 0.2f, k * 0.2f))
        return AmountAt { x, z ->
            val slope = slope(x, z)
            if (slope > MAX_SLOPE) CityPlan.NOWHERE else 0.28f * max(0f, slope - 0.20f) + (if (shore.isEmpty()) 0f else 0.55f * shore.minOf { lengthOf(it[0] - x, it[1] - z) }.coerceAtMost(0.8f))
        }
    }

    /** Asked for thousands of places while a town grows. The ground is measured once on a grid, and changes little from one point to the next. */
    private fun slope(x: Float, z: Float): Float {
        val i = (x / SLOPE_STEP + SLOPES / 2 + 0.5f).toInt().coerceIn(1, SLOPES - 2)
        val k = (z / SLOPE_STEP + SLOPES / 2 + 0.5f).toInt().coerceIn(1, SLOPES - 2)
        return lengthOf(measured(i + 1, k) - measured(i - 1, k), measured(i, k + 1) - measured(i, k - 1)) / (2 * SLOPE_STEP)
    }
    private val heights = FloatArray(SLOPES * SLOPES) { Float.NaN }
    private fun measured(i: Int, k: Int): Float {
        val known = heights[i * SLOPES + k]
        return if (known.isNaN()) height((i - SLOPES / 2) * SLOPE_STEP, (k - SLOPES / 2) * SLOPE_STEP).also { heights[i * SLOPES + k] = it } else known
    }

    /**
     *  Trodden earth around everything people use, and in the middle of older and larger places stones on top of it. It ends where the houses do,
     *  not at a line.
     */
    private suspend fun SequenceScope<ChunkScenery?>.pave(plan: CityPlan, style: Style, turn: Float, isWalled: Boolean, era: Int, farmed: Float, centreZ: Float, culture: String) {
        val walls = if (isWalled) plan.wallCorners() else emptyList()
        val c = cos(turn)
        val s = sin(turn)
        // Darker than the walls, so that houses stand out from it
        val isClassical = era == 1 && CulturalModels.hasClassical(culture)
        val dust = ((if (isClassical) CLASSICAL_GROUND[culture] else null) ?: FIRST_GROUND[culture]?.takeIf { era == 0 || isClassical } ?: if (style.floor == "dirt") style.floorPaint else EARTH).shade(0.90f)
        // Trunks side by side, where the ground is mud for half of the year
        val hasLogStreets = (era == 0 || isClassical) && culture == "EastEurope"
        // Every pixel of this is drawn on top of the ground, so it must not reach further than it can be seen, nor lie under stones
        val hasStones = style.floor != "dirt" && era > 0 && (!isClassical || culture in EARLY_STONES)
        val areLanesTrodden = era == 0 || isClassical && !hasStones
        fun stones(near: Float, distance: Float) = if (!hasStones) 0f else smoothStep(0.045f, 0f, near) * (if (isWalled || era > 3) 1f else smoothStep(0.72f, 0.38f, distance))
        val reach = min(farmed, 1.24f)
        // Gardens and grass between the houses, where it rains
        val isGreen = isClassical && culture in GREEN_TOWNS
        layer(turn, 24, 1.32f, Prefabs.strip("dirt"), dust, 0f, { x, z ->
            val distance = lengthOf(x, z)
            val noise = Noise3D.value((site.x + x) * 5f, (site.z + z) * 5f, 52)
            val near = if (distance > 1.05f) 1f else (if (isWalled) insideDistance(walls, x, z) else plan.awayFromPeople(x, z))
            if (stones(near + 0.03f, distance) > 0.99f) UNDER_STONES
            else max(smoothStep(0.125f, 0.015f, near + 0.05f * (noise - 0.5f)) * (if (isGreen) 0.10f + 0.42f * smoothStep(0.40f, 0.70f, noise) else 0.94f), (0.40f + 0.44f * noise) * smoothStep(reach, 0.72f, distance) - 0.07f)
        })
        yield(null)
        if (hasStones) layer(turn, PAVING_COLUMNS, 1f, Materials.of(culture, era, "street") ?: Prefabs.strip(style.floor), style.floorPaint.shade(0.84f).towards(COBBLES.shade(0.84f), 0.35f), 0.002f) { x, z ->
            val distance = lengthOf(x, z)
            if (distance > 0.99f) 0f
            else stones((if (isWalled) insideDistance(walls, x, z) else plan.awayFromPeople(x, z)) + 0.05f * (Noise3D.value((site.x + x) * 9f, (site.z + z) * 9f, 51) - 0.5f), distance)
        }
        yield(null)
        // The avenue, and the road beyond the gate
        val isTrack = era == 0 || isClassical && culture in SIMPLE_TOWNS
        // Early streets are trodden earth or logs, whatever there is later
        fun strip(isTrodden: Boolean, role: String, old: String) = if (hasLogStreets) Prefabs.strip("planks") else if (isTrodden) Prefabs.strip("dirt") else Materials.of(culture, era, role) ?: Prefabs.strip(old)
        val street = strip(isTrack, "street", if (hasStones) style.floor else "paving")
        // Of the stones around it, but worn bright
        val worn = if (hasLogStreets) LOGS else if (isTrack) dust.shade(0.84f) else if (hasStones) style.floorPaint.shade(0.92f).towards(COBBLES.shade(0.92f), 0.35f) else WHITE
        // Without a road that goes on from there it is lost in the grass before the houses end, or right behind the gate
        val gate = if (isWalled) plan.ring.gates.first { it.isMain } else null
        val to = if (gate != null) lengthOf(gate.x, gate.z) + (if (gate.side >= 0) 0.02f else 0.16f) else min(plan.reach(PI.toFloat() / 2 - turn) + 0.12f, 0.98f)
        ground.lane(site.tile, plan.avenue.filterIndexed { i, it -> i == 0 || lengthOf(it[0], it[1]) < to }.let { it + listOf(it.last().let { last -> (to / lengthOf(last[0], last[1]).coerceAtLeast(0.01f)).let { far -> floatArrayOf(last[0] * far, last[1] * far) } }) }, street, 0.056f, worn, 1f, if (gate != null && gate.side >= 0) 1f else 0f)
        // From the other gates to the square
        if (isWalled) for (other in plan.ring.gates) if (!other.isMain && other.side !in plan.railSides) {
            val length = lengthOf(other.x, other.z)
            val near = plan.squareEdge(atan2(other.z, other.x)) / length
            val far = if (other.side >= 0) 1f + 0.02f / length else 1f + 0.14f / length
            if (near < 0.95f) ground.lane(site.tile, (0..5).map { mix(near, far, it / 5f).let { at -> floatArrayOf(other.x * at, other.z * at) } }, street, if (other.side >= 0) 0.056f else 0.036f, worn, if (other.side >= 0) 1f else 0f, if (other.side >= 0) 1f else 0f)
        }
        // To the stations
        for (lane in plan.stationStreets) ground.lane(site.tile, lane, street, 0.056f, worn, 1f, 1f)
        for (side in plan.rails.ends) {
            val near = plan.squareEdge(atan2(HexGrid3D.NEIGHBOR_Z[side], HexGrid3D.NEIGHBOR_X[side]))
            if (near < Ways.RAIL_END - 0.05f) ground.lane(site.tile, listOf(near, Ways.RAIL_END - 0.01f).map { floatArrayOf(HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.SQRT3 * it, HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.SQRT3 * it) }, street, 0.056f, worn, 1f, 0.3f)
        }
        if (isWalled) beforeTheWalls(plan.ring, if (era == 0 || isClassical) dust.shade(0.90f) else TRODDEN)
        for (lane in plan.paths) ground.lane(site.tile, lane, strip(areLanesTrodden, "road", "road"), CityPlan.LANE / 2, if (hasLogStreets) LOGS else if (areLanesTrodden) dust.shade(0.84f) else WHITE, 0f, if (lane.size == 9) 0.6f else 0f)
    }

    /** Nobody builds or sows right before a wall, so that is where people walk around the town: a path that joins all gates, and whatever comes from the fields */
    private fun beforeTheWalls(ring: TownRing, paint: Paint) {
        val corners = ring.corners
        val points = ArrayList<FloatArray>()
        for (i in corners.indices) for (n in 0..2) {
            // Around the corners in a curve
            points.add(ring.along(i, 0.14f + 0.36f * n, PATH_BEFORE_WALL))
        }
        points.add(points[0])
        val size = points.size
        if (!ground.hasRoomFor(size * 4)) return
        val strip = Prefabs.strip("dirt")
        var u = 0f
        var first = -1
        for ((i, point) in points.withIndex()) {
            val before = points[if (i == 0) size - 2 else i - 1]
            val after = points[if (i == size - 1) 1 else i + 1]
            val length = lengthOf(after[0] - before[0], after[1] - before[1]).coerceAtLeast(0.001f)
            val outX = (after[1] - before[1]) / length
            val outZ = -(after[0] - before[0]) / length
            if (i > 0) u += lengthOf(point[0] - before[0], point[1] - before[1]) * GroundBatch.repeatsPerUnit(0.24f)
            for ((c, across) in PATH_ACROSS.withIndex()) {
                val id = ground.vertexAnywhere(site.tile, point[0] + outX * across, point[1] + outZ * across, strip, u, 0.2f + c * 0.15f, paint, if (c == 0 || c == PATH_ACROSS.size - 1) 0f else 0.72f, 0.0025f)
                if (first < 0) first = id
            }
        }
        for (i in 0 until size - 1) for (c in 0 until PATH_ACROSS.size - 1) {
            val a = first + i * PATH_ACROSS.size + c
            val b = a + PATH_ACROSS.size
            ground.nearTriangle(a, a + 1, b)
            ground.nearTriangle(a + 1, b + 1, b)
        }
    }

    /** How far outside of the walls a place is, negative inside */
    private fun insideDistance(corners: List<FloatArray>, x: Float, z: Float): Float {
        var most = -1f
        for (i in corners.indices) {
            val a = corners[i]
            val b = corners[(i + 1) % corners.size]
            val length = lengthOf(b[0] - a[0], b[1] - a[1])
            var normalX = (b[1] - a[1]) / length
            var normalZ = -(b[0] - a[0]) / length
            if (normalX * a[0] + normalZ * a[1] < 0) {
                normalX = -normalX
                normalZ = -normalZ
            }
            most = max(most, normalX * (x - a[0]) + normalZ * (z - a[1]))
        }
        return most
    }

    /** @param columns Of points, along each side
     *  @param half How far it reaches from the middle; may go beyond the tile
     *  @param alphaAt How opaque it is, by place. Nothing is drawn where all around is [UNDER_STONES]. */
    private fun layer(turn: Float, columns: Int, half: Float, strip: Prefabs.Strip, paint: Paint, lift: Float, alphaAt: AmountAt) {
        val size = columns + 1
        if (!ground.hasRoomFor(size * size)) return
        val step = 2 * half / columns
        // Of the strip's width: a quarter, so that it turns around on a line of points
        val repeats = GroundBatch.repeatsPerUnit(step * 4)
        val shift = random.nextFloat()
        val c = cos(turn)
        val s = sin(turn)
        fun x(i: Int) = (-half + i % size * step) * c + (-half + i / size * step) * s
        fun z(i: Int) = -(-half + i % size * step) * s + (-half + i / size * step) * c
        val alphas = FloatArray(size * size) { alphaAt(x(it), z(it)) }
        val ids = IntArray(size * size) { -1 }
        fun id(i: Int): Int {
            if (ids[i] < 0) {
                // Every other row is mirrored, so that the strip carries on without a seam
                val across = (i / size / 4f) % 2f
                ids[i] = ground.vertexAnywhere(site.tile, x(i), z(i), strip, i % size * step * repeats + shift, if (across > 1f) 2f - across else across, paint, alphas[i].coerceIn(0f, 1f), lift)
            }
            return ids[i]
        }
        // From high above in steps twice as large
        for (k in 0 until columns step 2) for (i in 0 until columns step 2) {
            val right = min(2, columns - i)
            val a = k * size + i
            val b = a + size * min(2, columns - k)
            if (max(max(alphas[a], alphas[a + right]), max(alphas[b], alphas[b + right])) <= 0.02f) continue
            if (min(min(alphas[a], alphas[a + right]), min(alphas[b], alphas[b + right])) == UNDER_STONES) continue
            ground.farTriangle(id(a), id(b), id(a + right))
            ground.farTriangle(id(a + right), id(b), id(b + right))
        }
        for (k in 0 until columns) for (i in 0 until columns) {
            val a = k * size + i
            val b = a + size
            if (max(max(alphas[a], alphas[a + 1]), max(alphas[b], alphas[b + 1])) <= 0.02f) continue
            if (min(min(alphas[a], alphas[a + 1]), min(alphas[b], alphas[b + 1])) == UNDER_STONES) continue
            ground.nearTriangle(id(a), id(b), id(a + 1))
            ground.nearTriangle(id(a + 1), id(b), id(b + 1))
        }
    }

    /**
     *  Houses of a large city on a tile next to it, in line with its streets.
     *  @param side Which neighbour of the city's tile this is
     *  @param isFree Whether nothing else is within a distance of a place
     */
    fun suburb(city: ForeignCityView, cityTile: Int, side: Int, isFree: (Float, Float, Float) -> Boolean, reserve: (CityPlan.Box) -> Unit) {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val style = STYLES.getValue(culture)
        val era = city.owningCiv().getEraNumber().coerceAtLeast(0) // -1 without any technology
        val isClassical = era == 1 && CulturalModels.hasClassical(culture)
        straw = (if (isClassical) CLASSICAL_THATCHES[culture] else null) ?: THATCHES[culture] ?: STRAW
        val set = CulturalModels(culture, min(era, 5))
        val tints = Paint(city.getNationOuterColor()) to Paint(city.getCivInnerColor())
        val character = characterOf(city)
        val turn = character.turn
        val mainRoof = style.roofs[character.mainColour % style.roofs.size].let { Paint(it.r * character.roofShift[0], it.g * character.roofShift[1], it.b * character.roofShift[2]) }
        val c = cos(turn)
        val s = sin(turn)
        val offsetX = HexGrid3D.NEIGHBOR_X[side]
        val offsetZ = HexGrid3D.NEIGHBOR_Z[side]
        val houses = listOf("cottage", "house", "house", "row").map { set[it]!! }
        // Blocks of flats between the towers of the middle and the houses further out
        val blocks = if (era < 6) houses else CulturalModels("", era).let { modern -> listOf("house", "row", "courtyard").map { modern[it]!! } }
        val road = Prefabs.strip("road")
        val random = random
        for (row in -5..5) {
            // Streets lie two rows of houses apart
            val v = row * 0.30f + 0.06f
            val lane = ArrayList<FloatArray>()
            var firstHouse = -1
            var lastHouse = -1
            fun close() {
                // As far as people live along it
                if (firstHouse >= 0) ground.lane(site.tile, ArrayList(lane.subList(max(0, firstHouse - 1), min(lane.size, lastHouse + 2))), road, 0.030f, WHITE, 0.5f, 0.5f)
                lane.clear()
                firstHouse = -1
            }
            var u = -1.6f
            while (u < 1.6f) {
                val width = 0.155f
                u += width
                val x = u * c + v * s - offsetX
                val z = -u * s + v * c - offsetZ
                val distance = lengthOf(u, v)
                val isHere = max(kotlin.math.abs(z), kotlin.math.abs(x) * HexGrid3D.HALF_ROW + kotlin.math.abs(z) / 2) < 0.90f
                if (!isHere || distance > suburbReach(city) || !isLand(x, z) || !isFree(x, z, 0.03f)) {
                    close()
                    continue
                }
                lane.add(floatArrayOf(x, z))
                for (face in intArrayOf(-1, 1)) {
                    // Thins out
                    if (random.nextFloat() < smoothStep(0.90f, suburbReach(city) + 0.05f, distance) * 0.65f + 0.07f) continue
                    val house = (if (random.nextFloat() < smoothStep(1.25f, 0.95f, distance)) blocks else houses).random(random)
                    val scale = HOUSE_SCALE * site.between(0.86f, 0.98f)
                    val out = (0.036f + house.depth * scale / 2) * face
                    val houseX = x + out * s
                    val houseZ = z + out * c
                    val radius = house.depth * scale / 2
                    if (!CityPlan.isOnTile(houseX, houseZ) || lengthOf(houseX, houseZ) < 0.32f || CityPlan.isMuster(houseX + offsetX, houseZ + offsetZ, radius) || !isLand(houseX, houseZ) || !isFree(houseX, houseZ, radius)) continue
                    val walls = if (era in 4..8 && style.brick.isNotEmpty()) style.brick else style.walls
                    put(house, houseX, houseZ, (if (face > 0) turn + PI.toFloat() else turn) + site.between(-0.07f, 0.07f), Tints(walls.random(random).shade(site.between(0.9f, 1.08f)), (if (site.chance(0.72f)) mainRoof else style.roofs.random(random)).shade(site.between(0.88f, 1.06f)), tints.first, tints.second), scale * min(1f, width / (house.width * scale)), scale, scale, standIn(culture))
                    reserve(CityPlan.Box(houseX, houseZ, turn, house.width * scale / 2, house.depth * scale / 2))
                    if (firstHouse < 0) firstHouse = lane.size - 1
                    lastHouse = lane.size - 1
                    if (site.chance(0.30f)) site.at(houseX + 0.10f * s * face, houseZ + 0.10f * c * face) { atX, y, atZ -> tree(style, atX, y, atZ, site.between(0.09f, 0.14f)) }
                }
            }
            close()
        }
    }

    private fun walls(plan: CityPlan, set: CulturalModels, tints: Tints, details: CityDetails?) {
        val wall = set["wall"] ?: return
        // Thatch on the towers of the first eras, as on their houses
        @Suppress("NAME_SHADOWING")
        val tints = if (CulturalModels.isOfOneEra(wall)) tints.under(straw[0]) else tints
        val tower = set["tower"] ?: return
        val gate = set["gate"] ?: return
        val ring = plan.ring
        val corners = ring.corners
        val halfGate = (gate.width / 2 - 0.02f) * WALL_SCALE
        fun stretch(x0: Float, z0: Float, x1: Float, z1: Float, isBreached: Boolean = false) {
            val length = lengthOf(x1 - x0, z1 - z0)
            if (length < 0.02f) return
            val pieces = max(1, (length / 0.22f + 0.5f).toInt())
            // Outside is on the far side from the middle
            var normalX = (z1 - z0) / length
            var normalZ = -(x1 - x0) / length
            if (normalX * (x0 + x1) + normalZ * (z0 + z1) < 0) {
                normalX = -normalX
                normalZ = -normalZ
            }
            for (i in 0 until pieces) {
                val fromX = mix(x0, x1, i / pieces.toFloat())
                val fromZ = mix(z0, z1, i / pieces.toFloat())
                val toX = mix(x0, x1, (i + 1f) / pieces)
                val toZ = mix(z0, z1, (i + 1f) / pieces)
                val y = (site.ground(fromX, fromZ) + site.ground(toX, toZ)) / 2
                val piece = if (isBreached && i == pieces / 2) Prefabs["life/breach"]!! else wall
                buildings.add(piece, site.x + (fromX + toX) / 2, max(y, 0.01f), site.z + (fromZ + toZ) / 2, atan2(normalX, normalZ), tints, length / pieces / piece.width, WALL_SCALE, WALL_SCALE)
            }
        }
        fun end(i: Int) = corners[(i + 1) % corners.size]
        // The gates have towers of their own
        fun hasTower(corner: FloatArray) = ring.gates.none { lengthOf(corner[0] - it.x, corner[1] - it.z) < halfGate + tower.width * WALL_SCALE * 0.5f + 0.085f }
        fun length(i: Int) = lengthOf(end(i)[0] - corners[i][0], end(i)[1] - corners[i][1])
        // Where the enemy came through: long stretches on the side that is seen
        val breached = corners.indices.filter { i -> ring.gates.none { it.stretch == i } }.sortedByDescending { length(it) + (corners[it][1] + end(it)[1]) * 0.6f }.take(max(0, condition.damage - 1))
        for (i in corners.indices) {
            val (x0, z0) = corners[i]
            val (x1, z1) = end(i)
            var from = if (hasTower(corners[i])) 0f else -wall.depth * WALL_SCALE * 0.30f / length(i)
            for (opening in ring.gates.filter { it.stretch == i }.sortedBy { it.share }) {
                val share = halfGate / length(i)
                val until = max(from, opening.share - share)
                stretch(mix(x0, x1, from), mix(z0, z1, from), mix(x0, x1, until), mix(z0, z1, until))
                from = min(1f, opening.share + share)
            }
            // A corner beside a gate has no tower to hide it: there the next stretch begins behind the end of this one, or one could look through between them
            val over = if (hasTower(end(i))) 1f else 1f + wall.depth * WALL_SCALE * 0.30f / length(i)
            stretch(mix(x0, x1, from), mix(z0, z1, from), mix(x0, x1, over), mix(z0, z1, over), isBreached = i in breached)
        }
        fun putTower(x: Float, z: Float, turn: Float) = buildings.add(tower, site.x + x, max(site.ground(x, z), 0.01f), site.z + z, turn, tints, WALL_SCALE)
        for (corner in corners) if (hasTower(corner)) putTower(corner[0], corner[1], atan2(corner[0], corner[1]))
        for (opening in ring.gates) {
            val turn = atan2(opening.dx, opening.dz)
            val alongX = opening.dz * halfGate
            val alongZ = -opening.dx * halfGate
            if (opening.side in plan.railSides) {
                // For the railway the wall has been cut
                for (way in intArrayOf(-1, 1)) putTower(opening.x + alongX * way, opening.z + alongZ * way, turn)
                continue
            }
            if (opening.isMain) for (way in intArrayOf(-1, 1)) details?.banner(opening.x + alongX * 0.86f * way, opening.z + alongZ * 0.86f * way, onTopOf = gate.height * WALL_SCALE * 0.86f, scale = 0.72f)
            // Right at the end of a bridge it is as high as that
            val deck = if (opening.side < 0) Float.NaN else deckAt(opening.side, lengthOf(opening.x, opening.z))
            val foot = max(site.ground(opening.x, opening.z), 0.01f)
            buildings.add(gate, site.x + opening.x, if (deck.isNaN()) foot else max(foot, deck - 0.006f), site.z + opening.z, turn, tints, WALL_SCALE)
        }
    }

    private fun tree(style: Style, x: Float, y: Float, z: Float, size: Float) = when (style.trees.random(random)) {
        "cypress" -> props.conifer(x, y, z, size * 1.15f, CYPRESS, site.angle())
        "pine" -> props.umbrellaPine(x, y, z, size * 1.2f, Flora.PINE.shade(1.25f), site.angle(), random)
        "palm" -> props.palm(x, y, z, size * 1.3f, site.angle())
        else -> props.broadleaf(x, y, z, size, Flora.OAK.shade(site.between(0.8f, 1.1f)), site.angle(), random)
    }

    /** In yards and squares, and outside the walls */
    private fun trees(plan: CityPlan, style: Style, walls: TownRing?) {
        site.scatter(70, 0.10f, 0.97f) { localX, localZ ->
            val edge = plan.reach(atan2(localZ, localX))
            val distance = lengthOf(localX, localZ)
            if (distance > edge - 0.05f && distance < edge + 0.11f) return@scatter
            if (walls != null && walls.outside(localX, localZ).let { it > -0.07f && it < Clearing.WALL + 0.06f }) return@scatter
            if (!plan.isOffRoad(localX, localZ, 0.05f)) return@scatter
            if (CityPlan.isMuster(localX, localZ, 0.05f) || !plan.isOpen(localX, localZ, 0.035f)) return@scatter
            // The gate stays in view
            if (localZ > edge && kotlin.math.abs(localX) < 0.30f) return@scatter
            if (distance > edge && site.chance(0.55f)) return@scatter
            site.at(localX, localZ) { x, y, z -> tree(style, x, y, z, site.between(0.11f, 0.17f)) }
        }
    }

    /** Gardens, orchards, paddocks and sheds on the rest of the city's own tile, and shrubs on slopes too steep for houses */
    private suspend fun SequenceScope<ChunkScenery?>.hinterland(plan: CityPlan, population: Int, set: CulturalModels, tints: Tints, turn: Float, isWalled: Boolean) {
        val walls = if (isWalled) plan.wallCorners() else emptyList()
        site.scatter(130, 0.30f, 0.95f) { x, z ->
            if (slope(x, z) > 0.80f && plan.isOpen(x, z, 0.02f) && plan.isOffRoad(x, z, 0.02f)) site.at(x, z) { atX, y, atZ -> props.bush(atX, y, atZ, site.between(0.030f, 0.060f), Flora.OAK.shade(site.between(0.8f, 1.15f)), random) }
        }
        plots(0f, 0f, farmedReach(population), set, tints, turn, { x, z, radius ->
            // The way to the gate stays free
            (z < 0f || kotlin.math.abs(x * cos(turn) - z * sin(turn)) > 0.10f + radius) && plan.isOpen(x, z, radius) && plan.isOffRoad(x, z, radius) && (!isWalled || insideDistance(walls, x, z) > Clearing.FIELD + radius)
        }) { plan.reserve(it.x, it.z, it.turn, it.halfWidth * 2, it.halfDepth * 2) }
    }

    /** The same on a tile next to the city's
     *  @param side Which neighbour of the city's tile this is */
    suspend fun SequenceScope<ChunkScenery?>.surroundings(city: ForeignCityView, cityTile: Int, side: Int, isFree: (Float, Float, Float) -> Boolean, reserve: (CityPlan.Box) -> Unit) {
        val culture = cultureOf(city).takeIf { it in STYLES } ?: "Mediterranean"
        val tints = usualTints(culture, Paint(city.getNationOuterColor()), Paint(city.getCivInnerColor()))
        plots(HexGrid3D.NEIGHBOR_X[side], HexGrid3D.NEIGHBOR_Z[side], farmedReach(city.getPopulationCount()), CulturalModels(culture, city.owningCiv().getEraNumber().coerceAtLeast(0)), tints, characterOf(city).turn, isFree, reserve)
    }

    /** @param offsetX,offsetZ From the city to this tile
     *  @param reach How far from the city's middle people till the land */
    private suspend fun SequenceScope<ChunkScenery?>.plots(offsetX: Float, offsetZ: Float, reach: Float, set: CulturalModels, tints: Tints, turn: Float, isFree: (Float, Float, Float) -> Boolean, reserve: (CityPlan.Box) -> Unit) {
        // As the farms out in the country have them, by culture and era
        fun work(name: String) = Works.MODELS.find(name, set.culture, set.era)?.let { Prefabs[it] } ?: Prefabs["works/$name"]!!
        val orchard = work("orchard")
        val fence = work("fence")
        val barn = work("barn")
        val leaves = Tints(WHITE, Paint(0.92f, 0.46f, 0.26f), WHITE, WHITE)
        var orchards = 0
        var sheds = 0
        var tried = 0
        site.scatter(150, 0.08f, 0.98f) { x, z ->
            if (++tried % 25 == 0) yield(null)
            val distance = lengthOf(x + offsetX, z + offsetZ)
            // Fewer the further out
            if (distance > reach || random.nextFloat() < smoothStep(1.0f, reach + 0.1f, distance) * 0.85f || slope(x, z) > 0.6f) return@scatter
            // Large ones first, small ones in what is left
            val size = site.between(0.65f, 1.15f)
            val width = 0.32f * size
            val depth = 0.19f * size
            val direction = turn + site.between(-0.25f, 0.25f) + (if (site.chance(0.35f)) PI.toFloat() / 2 else 0f)
            val c = cos(direction)
            val s = sin(direction)
            for (a in -1..1) for (b in -1..1) {
                val px = x + a * width / 2 * c + b * depth / 2 * s
                val pz = z - a * width / 2 * s + b * depth / 2 * c
                if (!CityPlan.isOnTile(px, pz, 0.86f) || !isLand(px, pz) || !isFree(px, pz, 0.014f)) return@scatter
            }
            reserve(CityPlan.Box(x, z, direction, width / 2, depth / 2))
            val kind = random.nextInt(10)
            val isClear = CityPlan.isMuster(x + offsetX, z + offsetZ, depth / 2)
            when (if (isClear && kind in 0..4) 9 else kind) {
                0, 1 -> if (orchards++ < 3) {
                    patch(x, z, direction, width, depth, Prefabs.strip("garden"), Paint(0.92f, 0.92f, 0.86f))
                    for (row in intArrayOf(-1, 1)) put(orchard, x + row * depth * 0.24f * s, z + row * depth * 0.24f * c, direction, leaves, width / orchard.width * 0.9f, 0.9f, 0.7f)
                }
                2, 3 -> for (side in 0..3) {
                    // A paddock
                    val isLong = side % 2 == 0
                    val out = (if (isLong) depth else width) / 2 * (if (side < 2) 1 else -1)
                    val px = x + (if (isLong) out * s else out * c)
                    val pz = z + (if (isLong) out * c else -out * s)
                    buildings.add(fence, site.x + px, site.ground(px, pz), site.z + pz, if (isLong) direction else direction + PI.toFloat() / 2, tints, (if (isLong) width else depth) / fence.width, 1.1f, 1.1f, isSmall = true, isCasting = false)
                }
                4 -> if (sheds++ < 2) put(if (site.chance(0.5f) && set.era > 0) barn else set["cottage"]!!, x, z, direction, tints, HOUSE_SCALE * 0.85f)
                else -> field(x, z, direction, width, depth, FIELDS.random(random))
            }
        }
    }

    /** Tilled earth with rows of what grows on it, each row at the height of the ground under it. Where that is uneven only the picture of a field, which bends with it. */
    private fun field(x: Float, z: Float, turn: Float, width: Float, depth: Float, strip: String) {
        val c = cos(turn)
        val s = sin(turn)
        val shade = site.between(0.78f, 0.96f)
        val rows = ROWS.getValue(strip).mapNotNull { Prefabs["works/row-$it"] }
        val isEven = (-1..1).all { abs(site.ground(x + width / 2 * c + it * depth / 2 * s, z - width / 2 * s + it * depth / 2 * c) - site.ground(x - width / 2 * c + it * depth / 2 * s, z + width / 2 * s + it * depth / 2 * c)) < 0.022f }
        if (rows.isEmpty() || !isEven) return patch(x, z, turn, width, depth, Prefabs.strip(strip), (if (strip == "soil") TILLED else WHITE).shade(shade))
        patch(x, z, turn, width, depth, Prefabs.strip("soil"), TILLED.shade(shade))
        val count = (depth / 0.036f).roundToInt().coerceAtLeast(3)
        val first = random.nextInt(rows.size)
        for (row in 0 until count) {
            val off = ((row + 0.5f) / count - 0.5f) * depth
            val px = x + off * s
            val pz = z + off * c
            // Gardens have something else in every other row
            val plant = rows[if (strip == "garden") (first + row) % rows.size else first]
            buildings.add(plant, site.x + px, site.ground(px, pz), site.z + pz, turn + if (row % 2 == 0) 0f else PI.toFloat(), PLAIN_LAND, width / plant.width * site.between(0.90f, 1f), 1f, depth / count / 0.036f, isSmall = strip == "soil", isCasting = false)
        }
    }

    /** What to draw instead of an ordinary house from afar, where only its size and colours are left. Tents and huts keep their shape. */
    private fun standIn(culture: String) = when (culture) {
        "NearEast", "Egypt" -> Prefabs["common/far-flat"]
        "Steppe", "SubSaharan", "Oceania", "NorthAmerica" -> null
        else -> Prefabs["common/far-gabled"]
    }

    /** A field: one strip of the atlas, following the ground */
    private fun patch(x: Float, z: Float, turn: Float, width: Float, depth: Float, strip: Prefabs.Strip, paint: Paint) {
        if (!ground.hasRoomFor(20)) return
        val c = cos(turn)
        val s = sin(turn)
        val shift = random.nextFloat()
        // Nobody ploughs along a ruler: it runs out into the grass, at some corners sooner than at others
        val rim = min(width, depth) * 0.16f
        val across = floatArrayOf(-width / 2 - rim * 0.7f, -width / 2 + rim, 0f, width / 2 - rim, width / 2 + rim * 0.7f)
        val along = floatArrayOf(depth / 2 + rim * 0.7f, depth / 2 - rim, -depth / 2 + rim, -depth / 2 - rim * 0.7f)
        var first = -1
        for (row in 0..3) for (column in 0..4) {
            val isRim = row == 0 || row == 3 || column == 0 || column == 4
            val u = across[column] + site.between(-0.5f, 0.5f) * rim
            val v = along[row] + site.between(-0.4f, 0.4f) * rim
            val id = ground.vertex(
                site.tile, x + u * c + v * s, z - u * s + v * c, strip,
                shift + (u / width + 0.5f) * width * GroundBatch.repeatsPerUnit(depth), (0.5f - v / depth / 1.4f).coerceIn(0f, 1f), paint, if (isRim) 0f else 1f
            )
            if (first < 0) first = id
        }
        for (row in 0..2) for (column in 0..3) {
            val a = first + row * 5 + column
            ground.nearTriangle(a, a + 1, a + 5)
            ground.nearTriangle(a + 1, a + 6, a + 5)
        }
        ground.farTriangle(first + 6, first + 8, first + 11)
        ground.farTriangle(first + 8, first + 13, first + 11)
    }

    /** Comes in from the country at the back */
    private fun aqueduct(plan: CityPlan, set: CulturalModels, tints: Tints) {
        val piece = set["aqueduct"] ?: return
        for (degrees in intArrayOf(205, 335, 180, 0)) {
            val angle = degrees * PI.toFloat() / 180
            val from = plan.reach(angle) - 0.10f
            val length = 1.02f - from
            if (length < 0.10f || !isLand(cos(angle) * 0.95f, sin(angle) * 0.95f)) continue
            val count = max(1, (length / 0.30f + 0.5f).toInt())
            for (i in 0 until count) {
                val at = from + (i + 0.5f) * length / count
                buildings.add(piece, site.x + cos(angle) * at, max(site.ground(0f, 0f), site.ground(cos(angle) * at, sin(angle) * at)), site.z + sin(angle) * at, -angle, tints, length / count / piece.width, WALL_SCALE, WALL_SCALE)
            }
            return
        }
    }

    /** Where the town meets the water, see [Waterfront]. @return null if it does not */
    private fun waterfront(plan: CityPlan, ring: TownRing?, era: Int, harbourSides: List<Int>): Waterfront? {
        val nearWater = site.field.hasRiver(site.tile) || (0 until 6).any { k -> site.grid.neighbors[site.tile * 6 + k].let { it >= 0 && site.field.isWater(it) } }
        if (!nearWater) return null
        fun edge(angle: Float): Float {
            if (ring == null) return plan.reach(angle)
            // Out from the middle until the wall is crossed
            var at = 0.2f
            while (at < 1.1f && ring.outside(cos(angle) * at, sin(angle) * at) < 0f) at += 0.01f
            return at
        }
        fun isCrossed(x: Float, z: Float): Boolean = (0 until 6).any { side ->
            if (deckAt(side, HexGrid3D.HALF_ROW).isNaN() && !isWaded(side)) return@any false
            val dx = HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.SQRT3
            val dz = HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.SQRT3
            x * dx + z * dz > 0f && kotlin.math.abs(x * dz - z * dx) < BRIDGE_ROOM
        }
        val front = Waterfront(::edge, { x, z ->
            site.field.sample(site.tile, site.x + x, site.z + z, site.sample, heightOnly = true)
            if (site.sample.river < Ways.WET && site.sample.height > 0f) (if (era == 0) Waterfront.Water.None else Waterfront.Water.River) else if (site.sample.height < 0.012f) Waterfront.Water.Sea else Waterfront.Water.None
        }, ::isCrossed, harbourSides.map { atan2(HexGrid3D.NEIGHBOR_Z[it], HexGrid3D.NEIGHBOR_X[it]) }, isOpen = ring == null)
        return front.takeIf { it.quays.isNotEmpty() }
    }

    private fun isLake(tile: Int) = site.grid.tileMap.tileList[tile].baseTerrain == TerrainField.LAKES

    /** Quays and walls along the water, a mole with a light at its end, ships and what they bring */
    private fun harbour(plan: CityPlan, ring: TownRing?, set: CulturalModels, culture: String, tints: Tints, era: Int, hasHarbor: Boolean, hasLight: Boolean, hasMole: Boolean, details: CityDetails?) {
        val side = HARBOUR_SIDES.firstOrNull { k -> site.grid.neighbors[site.tile * 6 + k].let { it >= 0 && site.field.isWater(it) } }
        // No ships for the high seas on a pond
        val isPort = side != null && !isLake(site.grid.neighbors[site.tile * 6 + side])
        val front = waterfront(plan, ring, era, if (side != null && (isPort && hasHarbor || !isPort)) listOf(side) else emptyList())
        life?.waterfront = front
        fun piece(name: String) = Works.MODELS.find(name, culture, era)?.let { Prefabs[it] }
        fun lay(name: String, x: Float, z: Float, y: Float, outX: Float, outZ: Float, stretch: Float = 1f, isTurned: Boolean = false, scale: Float = 1f) {
            // The water is on the side of +z of the piece
            val model = piece(name) ?: return
            buildings.add(model, site.x + x, y, site.z + z, atan2(outX, outZ) + if (isTurned) PI.toFloat() else 0f, tints, stretch * scale, scale, scale, isCasting = false)
        }
        for (quay in front?.quays ?: emptyList()) {
            pave(quay, culture, era, ring != null)
            for (i in 1 until quay.size) {
                val x = (quay.x(i - 1) + quay.x(i)) / 2
                val z = (quay.z(i - 1) + quay.z(i)) / 2
                val dx = quay.x(i) - quay.x(i - 1)
                val dz = quay.z(i) - quay.z(i - 1)
                val length = lengthOf(dx, dz)
                val isMoored = quay.isHarbour[i] && quay.isHarbour[i - 1]
                val name = if (era == 0) "quay" else if (quay.isRiver) "bank" else if (!isMoored) (if (i % 2 == 0) "seawall" else "seawall-b") else if (era < 5 && i % 6 == 3) "quay-steps" else "quay"
                // A hair longer than the gap it fills, as it goes around a bend
                lay(name, x, z, quay.level, dz / length, -dx / length, length / Waterfront.PITCH * 1.05f)
            }
            for (end in intArrayOf(0, quay.size - 1)) {
                // Back into the land: along x of the piece, away from the quay
                val way = if (end == 0) -1f else 1f
                val alongX = -quay.outZ(end) * way
                val alongZ = quay.outX(end) * way
                val model = piece("quay-end") ?: continue
                // Modelled for the end that lies towards its +x
                buildings.add(model, site.x + quay.x(end), quay.level, site.z + quay.z(end), atan2(-alongZ, alongX), tints, 1f, 1f, if (end == 0) 1f else -1f, isCasting = false)
            }
        }
        if (side == null) return
        val quay = front?.quays?.filter { !it.isRiver }?.maxByOrNull { it.isHarbour.count { it } }?.takeIf { it.isHarbour.any { it } }
        val dx = HexGrid3D.NEIGHBOR_X[side] / HexGrid3D.HALF_ROW / 2
        val dz = HexGrid3D.NEIGHBOR_Z[side] / HexGrid3D.HALF_ROW / 2
        if (quay == null) {
            // Without a harbour only a jetty and a boat
            var shore = 0.5f
            while (shore < 1.15f && height(dx * shore, dz * shore) > 0f) shore += 0.02f
            buildings.add(set["jetty"]!!, site.x + dx * (shore - 0.02f), 0.01f, site.z + dz * (shore - 0.02f), atan2(dx, dz), tints, HARBOUR_SCALE, isCasting = false)
            if (isPort) buildings.add(set["merchantman"]!!, site.x + dx * (shore + 0.16f) + dz * 0.07f, 0f, site.z + dz * (shore + 0.16f) - dx * 0.07f, atan2(dx, dz), tints, HARBOUR_SCALE, isCasting = false)
            else details?.boat(dx * shore, dz * shore, dx, dz)
            return
        }
        val moored = (0 until quay.size).filter { quay.isHarbour[it] }
        val middle = moored.minByOrNull { lengthOf(quay.x(it) - dx, quay.z(it) - dz) }!!
        fun beside(i: Int, out: Float) = floatArrayOf(quay.x(i) + quay.outX(i) * out, quay.z(i) + quay.outZ(i) * out)
        fun isAfloat(x: Float, z: Float) = height(x, z) < 0f
        beside(middle, 0f).let { (x, z) -> buildings.add(set["jetty"]!!, site.x + x, 0.022f, site.z + z, atan2(quay.outX(middle), quay.outZ(middle)), tints, HARBOUR_SCALE, isCasting = false) }
        details?.boat(quay.x(middle), quay.z(middle), quay.outX(middle), quay.outZ(middle))
        // Ships lie alongside; on a lake there are none
        if (isPort) for ((n, at) in intArrayOf(middle - 2, middle + 2, middle + 4, middle - 4).filter { it in moored }.take(if (hasLight || era >= 2) 3 else 2).withIndex()) {
            val (x, z) = beside(at, if (era >= 5) 0.075f else 0.062f)
            if (isAfloat(x, z)) buildings.add(set["merchantman"]!!, site.x + x, 0f, site.z + z, atan2(quay.outX(at), quay.outZ(at)) + (if (n % 2 == 0) 1 else -1) * PI.toFloat() / 2, tints, HARBOUR_SCALE, isCasting = false)
        }
        if (!isPort) return
        // What is waiting there. Cranes stand where the ships are.
        if (era >= 2) for (at in listOf(middle + 2, middle - 3).filter { it in moored }.take(if (era >= 5) 2 else 1)) beside(at, -0.030f).let { (x, z) -> lay("quaycrane", x, z, quay.level + 0.004f, quay.outX(at), quay.outZ(at)) }
        if (era >= 1) for (at in listOf(middle - 1, middle + 1, middle + 3, middle - 4).filter { it in moored && quay.depth(it) > 0.10f }) beside(at, -0.052f).let { (x, z) -> lay("goods", x, z, quay.level + 0.004f, quay.outX(at), quay.outZ(at), isTurned = at % 2 == 0) }
        // Stores stand back from the water, where houses, walls and roads leave room for them
        val store = set["warehouse"]
        if (era >= 1 && hasHarbor && store != null) for (at in listOf(middle + 2, middle - 3, middle + 5).filter { it in moored }.take(2)) {
            val (x, z) = beside(at, -0.155f)
            if (plan.isOpen(x, z, 0.085f) && plan.isOffRoad(x, z, 0.07f) && (ring == null || abs(ring.outside(x, z)) > 0.10f) && isLand(x, z) && slope(x, z) < 0.35f) {
                plan.reserve(x, z, atan2(quay.outX(at), quay.outZ(at)), 0.18f, 0.12f)
                put(store, x, z, atan2(quay.outX(at), quay.outZ(at)), tints, HARBOUR_SCALE)
            }
        }
        val light = mole(quay, culture, era, tints)
        if (hasLight) {
            val (x, z) = light ?: beside(moored.last(), -0.05f)
            buildings.add(set["lighthouse"]!!, site.x + x, quay.level + if (light != null) 0.004f else 0f, site.z + z, 0f, tints, LIGHTHOUSE_SCALE)
        }
    }

    /** From one end of the quay out into the sea and around the ships. @return the middle of its head, if there was room for one */
    private fun mole(quay: Waterfront.Quay, culture: String, era: Int, tints: Tints): FloatArray? {
        val moored = (0 until quay.size).filter { quay.isHarbour[it] }
        var best = emptyList<FloatArray>()
        var isMirrored = false
        // The far end first, so that it does not hide the harbour
        for (end in listOf(moored.first(), moored.last()).sortedBy { quay.z(it) }) {
            val turnsBack = if (end == moored.first()) 1f else -1f
            var x = quay.x(end)
            var z = quay.z(end)
            var angle = atan2(quay.outZ(end), quay.outX(end)) - turnsBack * 0.25f
            val way = ArrayList<FloatArray>()
            way.add(floatArrayOf(x, z))
            for (n in 1..MOLE_LENGTH) {
                angle += turnsBack * if (n < 3) 0.06f else 0.26f
                x += cos(angle) * Waterfront.PITCH
                z += sin(angle) * Waterfront.PITCH
                if (lengthOf(x, z) > 1.55f || n > 1 && height(x, z) > -0.02f) break
                way.add(floatArrayOf(x, z))
            }
            if (way.size > best.size) { best = way; isMirrored = turnsBack < 0f }
        }
        if (best.size < 5) return null
        val model = Works.MODELS.find("mole", culture, era)?.let { Prefabs[it] } ?: return null
        for ((a, b) in best.zipWithNext()) {
            val length = lengthOf(b[0] - a[0], b[1] - a[1])
            // Its wall stands on the side of the open sea
            buildings.add(model, site.x + (a[0] + b[0]) / 2, quay.level, site.z + (a[1] + b[1]) / 2, atan2(-(b[1] - a[1]), b[0] - a[0]), tints, length / Waterfront.PITCH * 1.10f, 1f, if (isMirrored) -1f else 1f, isCasting = false)
        }
        val last = best.last()
        val head = (if (era == 0) null else Works.MODELS.find("mole-head", culture, era)?.let { Prefabs[it] }) ?: return floatArrayOf(last[0], last[1])
        val before = best[best.size - 2]
        val x = last[0] + (last[0] - before[0]) * 0.5f
        val z = last[1] + (last[1] - before[1]) * 0.5f
        buildings.add(head, site.x + x, quay.level, site.z + z, 0f, tints, 1f, isCasting = false)
        return floatArrayOf(x, z)
    }

    /** The ground between the town and its quay: filled up and paved, or trodden in the first age */
    private fun pave(quay: Waterfront.Quay, culture: String, era: Int, isWalled: Boolean) {
        val strip = (if (era == 0) null else if (era >= 5) Prefabs.strip("concrete") else Materials.of(culture, era, "road_paved") ?: Prefabs.strip("paving")) ?: Prefabs.strip("dirt")
        val paint = if (era == 0) TRODDEN else if (era >= 5) Paint(0.80f, 0.79f, 0.76f) else Paint(0.92f, 0.90f, 0.86f)
        fun at(i: Int, share: Float): FloatArray {
            val inside = quay.depth(i) * share - 0.004f
            // Up to the foot of the wall it rises as the land does
            val x = quay.x(i) - quay.outX(i) * inside
            val z = quay.z(i) - quay.outZ(i) * inside
            return floatArrayOf(x, z, if (isWalled) max(quay.level, mix(quay.level, site.ground(x, z), share * share)) else max(mix(quay.level, site.ground(x, z), share * share * share), site.ground(x, z)))
        }
        for (i in 1 until quay.size) for (row in 0 until PAVED_ROWS) {
            val a = at(i - 1, row / PAVED_ROWS.toFloat())
            val b = at(i, row / PAVED_ROWS.toFloat())
            val c = at(i, (row + 1) / PAVED_ROWS.toFloat())
            val d = at(i - 1, (row + 1) / PAVED_ROWS.toFloat())
            ground.area(site.tile, floatArrayOf(a[0], b[0], c[0]), floatArrayOf(a[1], b[1], c[1]), floatArrayOf(a[2], b[2], c[2]), strip, 0.23f, paint, 0.006f)
            ground.area(site.tile, floatArrayOf(a[0], c[0], d[0]), floatArrayOf(a[1], c[1], d[1]), floatArrayOf(a[2], c[2], d[2]), strip, 0.23f, paint, 0.006f)
        }
        // From high above
        for (i in 1 until quay.size) {
            if (!ground.hasRoomFor(4)) return
            val corners = listOf(at(i - 1, 0f), at(i, 0f), at(i, 1f), at(i - 1, 1f)).mapIndexed { n, p ->
                ground.vertex(site.tile, p[0], p[1], strip, if (n == 0 || n == 3) 0f else 0.04f, if (n < 2) 0.1f else 0.9f, paint, 1f, max(0f, p[2] - site.ground(p[0], p[1])) + 0.006f)
            }
            ground.farTriangle(corners[0], corners[1], corners[2])
            ground.farTriangle(corners[0], corners[2], corners[3])
        }
    }

    private fun height(localX: Float, localZ: Float): Float {
        site.field.sample(site.tile, site.x + localX, site.z + localZ, site.sample, heightOnly = true)
        return site.sample.height
    }

    companion object {
        /** More than opaque */
        private const val UNDER_STONES = 2f
        /** Points of the pavement of a city, along each side */
        private const val PAVING_COLUMNS = 32
        /** From the line of a wall to the middle of the path along it, and the columns of points across that */
        const val PATH_BEFORE_WALL = 0.105f
        private val PATH_ACROSS = floatArrayOf(-0.050f, -0.022f, 0.018f, 0.048f)
        private val TRODDEN = Paint(0.92f, 0.84f, 0.70f)
        /** Nobody builds where it is steeper */
        private const val MAX_SLOPE = 1.4f
        private const val SLOPES = 45
        private const val SLOPE_STEP = 0.06f

        /** How far from its middle a city's people till the land */
        fun farmedReach(population: Int) = 1.02f + 0.48f * min(1f, population / 12f)

        private var traits: Map<String, CityTraits>? = null
        private var traitsFor: Any? = null
        /** Ours, then those of the mods in play: jsons/CityTraits.json in the same format */
        private fun traitsOf(city: ForeignCityView): CityTraits? {
            val ruleset = city.getCity().getRuleset()
            if (traitsFor !== ruleset) {
                traitsFor = ruleset
                traits = CityTraits.load(CityTraits.filesOf(ruleset.mods))
            }
            return traits!![city.name]
        }
        fun characterOf(city: ForeignCityView) = CityCharacter(city.name, city.getCity().getCenterTile().zeroBasedIndex, traitsOf(city))

        /** How large a city is beyond its own tile, 0 to 1 */
        private fun sprawl(city: ForeignCityView): Float {
            val era = city.owningCiv().getEraNumber().coerceAtLeast(0) // -1 without any technology
            if (era < 4 || city.getPopulationCount() < 13 || era < 5 && hasWalls(city)) return 0f
            return ((city.getPopulationCount() - 10) / 20f + (era - 4) * 0.08f).coerceIn(0.1f, 1f)
        }
        /** On how many of the tiles around it houses of the city stand */
        fun suburbCount(city: ForeignCityView) = kotlin.math.ceil(sprawl(city) * 6).toInt()
        private fun suburbReach(city: ForeignCityView) = 1.26f + 0.14f * sprawl(city)
        /** Whether a place, relative to a city, is among its suburbs */
        fun isSuburban(city: ForeignCityView, x: Float, z: Float) = lengthOf(x, z) < suburbReach(city)

        /** More than a Palace has */
        fun hasWalls(city: ForeignCityView) = city.getCity().cityConstructions.getBuiltBuildings().any { it.cityStrength > 3 }

        /** Later eras have pulled their walls down */
        fun isWalled(city: ForeignCityView) = hasWalls(city) && city.owningCiv().getEraNumber() < 5

        /** Everything that decides how a city looks */
        fun signature(city: ForeignCityView): Int {
            var hash = city.getPopulationCount()
            hash = hash * 31 + city.owningCiv().getEraNumber()
            hash = hash * 31 + city.getNationName().hashCode()
            hash = hash * 31 + city.name.hashCode()
            hash = hash * 31 + (if (city.isCapital()) 1 else 0)
            hash = hash * 31 + (if (hasWalls(city)) 1 else 0)
            for (building in city.getCity().cityConstructions.getBuiltBuildings()) hash = hash * 31 + building.name.hashCode()
            return hash
        }

        private val cultures: Map<String, String> by lazy {
            val map = HashMap(CITY_STATES)
            val file = Gdx.files.internal("${UnitModels.FOLDER}/Cultures.json")
            if (file.exists()) for (culture in JsonReader().parse(file)) for (nation in culture) map[nation.asString()] = culture.name
            map
        }

        /** Of those who live around here, for what they build outside of their cities */
        fun cultureOf(nation: String?) = cultures[nation].takeIf { it in STYLES } ?: "Mediterranean"

        fun usualTints(culture: String, first: Paint, second: Paint) = STYLES.getValue(culture).run { Tints(walls[0], roofs[0], first, second) }

        /** The founder's, so that a conquered city keeps its character */
        private fun cultureOf(city: ForeignCityView): String? {
            val style = city.owningCiv().getStyle()
            val founder = city.getCity().foundingCivObject?.nation?.name
            return cultures[founder] ?: if (style.isNotEmpty()) style else cultures[city.getNationName()]
        }

        /** 0 to 1: the lower, the sooner the house burns when the city is hurt */
        private fun luckOf(lot: CityPlan.Lot) = kotlin.random.Random((lot.z * 700).toInt() * 31 + (lot.x * 700).toInt()).nextFloat()
        /** Share of the houses that burnt, by [CityCondition.damage] */
        private val HARM = floatArrayOf(0f, 0.16f, 0.36f, 0.62f)
        private const val RAZED = 0.55f
        /** Public buildings with a chimney, and how much comes out of it */
        private val SMOKING = mapOf("factory" to 1.15f, "ironworks" to 1.3f, "workshop" to 0.7f, "power" to 1.1f)

        /** Larger than life, to be told apart on a phone */
        private const val HOUSE_SCALE = 1.34f
        /** Of huts, which would be lost next to trees and a palace otherwise */
        private const val FIRST_HOUSE_SCALE = 1.34f
        private const val FIRST_PALACE_SCALE = 1.5f
        private const val YARD_SCALE = 1.3f
        /** What is done between the houses of the first towns, by culture: models `touch/yard-...` */
        private val FIRST_YARDS = mapOf(
            "" to listOf("kiln", "loom", "goats", "racks", "oven", "wood", "hay"),
            "Mediterranean" to listOf("kiln", "loom", "goats", "oven", "wood", "carts", "pigs"),
            "NorthEurope" to listOf("pits", "hay", "pigs", "smith", "pits", "loom", "hay", "goats"),
            "EastEurope" to listOf("wood", "pigs", "racks", "loom", "wood", "hay", "smith"),
            "Egypt" to listOf("oven", "loom", "kiln", "goats", "carts", "oven"),
            "NearEast" to listOf("kiln", "oven", "loom", "goats", "smith", "carts"),
            "EastAsia" to listOf("smith", "pits", "kiln", "pigs", "loom", "wood"),
            "SouthAsia" to listOf("loom", "kiln", "carts", "oven", "goats", "hay"),
            "Steppe" to listOf("goats", "racks", "carts", "goats", "loom", "smith"),
            "SubSaharan" to listOf("goats", "oven", "racks", "kiln", "loom", "smith"),
            "America" to listOf("wood", "hay", "carts", "pigs", "smith", "racks"),
            "NorthAmerica" to listOf("racks", "pits", "racks", "loom", "wood"),
            "Mesoamerica" to listOf("loom", "kiln", "oven", "pits", "loom", "racks"),
            "Andes" to listOf("loom", "goats", "pits", "loom", "kiln"),
            "Oceania" to listOf("racks", "wood", "pigs", "oven", "racks", "loom"),
        )
        /** Straw is not the same everywhere: reed goes grey in the rain, rush under a skin of clay is dark */
        private val THATCHES = mapOf(
            "NorthEurope" to shades(Paint(0.76f, 0.66f, 0.49f), Paint(0.66f, 0.59f, 0.46f), Paint(0.70f, 0.66f, 0.46f)),
            "EastAsia" to shades(Paint(0.58f, 0.47f, 0.36f), Paint(0.50f, 0.42f, 0.34f), Paint(0.64f, 0.52f, 0.38f)),
            "EastEurope" to shades(Paint(0.66f, 0.56f, 0.42f), Paint(0.58f, 0.50f, 0.40f)),
            "Andes" to shades(Paint(0.78f, 0.64f, 0.42f), Paint(0.66f, 0.56f, 0.40f)),
        )
        /** On green ground it has to be fresh to be seen */
        private val CLASSICAL_THATCHES = mapOf("NorthEurope" to shades(Paint(1.08f, 0.86f, 0.54f), Paint(0.96f, 0.74f, 0.46f), Paint(1.00f, 0.84f, 0.58f)))
        /** What a town of the first era stands on. Lies in the sun, so it is what roofs are seen against: paler than dark ones by a good step, as PBR-materials.md asks. */
        private val FIRST_GROUND = mapOf(
            "NorthEurope" to Paint(1.16f, 1.10f, 0.92f), "EastEurope" to Paint(1.10f, 0.93f, 0.70f), "EastAsia" to Paint(1.10f, 0.94f, 0.66f), "Mediterranean" to Paint(0.98f, 0.84f, 0.64f),
            "America" to Paint(1.04f, 0.94f, 0.72f), "NorthAmerica" to Paint(1.04f, 0.92f, 0.70f), "Andes" to Paint(0.86f, 0.80f, 0.70f), "Mesoamerica" to Paint(1.06f, 1.00f, 0.86f),
        )
        /** Who lays stones in the streets before the Middle Ages */
        private val EARLY_STONES = setOf("Mediterranean")
        private val GREEN_TOWNS = setOf("NorthEurope", "America", "NorthAmerica", "Oceania")
        /** Neither paved avenues nor fountains in the Classical era */
        private val SIMPLE_TOWNS = setOf("NorthEurope", "EastEurope", "America", "NorthAmerica", "Oceania", "Steppe", "SubSaharan")
        /** Where it is not that of the first era: red earth below white walls */
        private val CLASSICAL_GROUND = mapOf("Egypt" to Paint(0.84f, 0.70f, 0.50f), "NorthEurope" to Paint(0.84f, 0.72f, 0.52f), "Mesoamerica" to Paint(0.96f, 0.72f, 0.54f), "Andes" to Paint(0.98f, 0.88f, 0.72f), "America" to Paint(1.10f, 0.98f, 0.76f))
        /** Towers may be this high even if no wonder of the city is */
        private const val LEAST_SKYLINE = 0.44f
        private const val CIVIC_SCALE = 1.22f
        private const val PALACE_SCALE = 1.30f
        /** How much higher than wide palaces are drawn, so that they are seen above the roofs */
        private const val PALACE_LOFT = 1.75f
        private const val PODIUM_HEIGHT = 0.060f
        private const val PODIUM_RIM = 0.06f
        /** On each side of the middle of a bridge, free of quays */
        private const val BRIDGE_ROOM = 0.15f
        private const val MOLE_LENGTH = 7
        private const val PAVED_ROWS = 3
        /** Below the water */
        /** Half of its longer side, from which on the ground within the outline of a building counts, not only that at its corners */
        private const val LARGE_REACH = 0.08f
        /** A drop in the ground that asks for a base below a wonder */
        private const val STEPPED_FROM = 0.09f
        private const val QUAY_FOOT = -0.12f
        private const val QUAY_RIM = 0.03f
        /** Free ground to the sides of a palace and behind it, and before it */
        private const val PRECINCT_RING = 0.06f
        private const val FORECOURT = 0.17f
        private const val PRECINCT_Z = -0.02f
        /** Great temples are made to stand in the middle of a city */
        private fun civicScale(model: Prefab) = min(CIVIC_SCALE, 0.40f / model.width)
        private const val GHATS_SCALE = 1.25f
        private const val GHATS_WIDTH = 0.36f * GHATS_SCALE
        private const val TOUCH_SCALE = 1.15f
        /** What a city is known for is to be seen at a glance, if there is room */
        private val FAMOUS_SIZES = floatArrayOf(1.35f, 1f)
        private val ONE_SIZE = floatArrayOf(1f)
        private const val WALL_SCALE = 1.35f
        private const val HARBOUR_SCALE = 1.25f
        private const val LIGHTHOUSE_SCALE = 1.9f
        private val HARBOUR_SIDES = SeaLanes.QUAY_SIDES
        /** The corners at the front come first: a banner covers those at the back */
        val WONDER_X = floatArrayOf(0.62f, -0.62f, -0.58f, 0.58f)
        val WONDER_Z = floatArrayOf(0.22f, 0.22f, -0.34f, -0.34f)

        /** What may stand on the main square of a town that is no capital */
        private val CENTREPIECES = listOf("fountain", "library", "column", "market", "courtyard", "monument", "shrine", "temple", "garden")
        private val FIRST_CENTREPIECES = listOf("well", "stage", "stalls", "monument", "well", "garden")
        /** Of the landmarks of later times these would have been possible from the start */
        private val FIRST_TOUCHES = setOf("pond", "palms", "mound", "stelae", "marae", "ziggurat", "step-pyramid", "obelisk", "obelisks", "terraces")
        /** What a people has of its own goes before what all have: a shrine is not a Roman temple everywhere */
        private fun touch(name: String, era: Int, culture: String) = (if (era == 1 && name == "fountain" && culture in SIMPLE_TOWNS && CulturalModels.hasClassical(culture)) Prefabs["touch/well@0"] else if (era == 0) Prefabs["touch/$name@0"] else null) ?: (Prefabs["touch/$culture/$name"] ?: Prefabs["touch/$name"])?.takeIf { era > 0 || name in FIRST_TOUCHES }
        private val LATER_CENTREPIECES = listOf("fountain", "theatre", "column", "park", "library", "pond", "temple", "garden", "stadium")
        private val SQUARES = listOf(Paint(1.04f, 1.02f, 0.98f), Paint(1.02f, 0.78f, 0.62f), Paint(0.72f, 0.72f, 0.74f), Paint(1.04f, 0.92f, 0.66f), Paint(0.86f, 0.90f, 0.96f))

        /** From the edge of the city to its middle */
        private val HOUSES = listOf("cottage", "house", "courtyard", "villa", "row", "tenement")
        /** Later, from the edge to the middle */
        private val TOWERS = listOf("house", "courtyard", "row", "villa", "tenement", "tenement")
        private val FIELDS = listOf("crops", "crops", "wheat", "soil", "garden")
        /** What stands on them, by the models works/row-... */
        private val ROWS = mapOf("crops" to listOf("green", "cabbage", "beans"), "wheat" to listOf("grain"), "soil" to listOf("soil"), "garden" to listOf("cabbage", "beans", "green"))
        /** Brings the picture of tilled earth to the colour of the modelled rows on it */
        private val TILLED = Paint(0.60f, 0.58f, 0.56f)
        private val PLAIN_LAND by lazy { Tints(WHITE, WHITE, WHITE, WHITE) }
        /** National wonders */
        private val NATIONAL = listOf(
            "apollo" to listOf("Apollo Program"), "grandtemple" to listOf("Grand Temple"), "hermitage" to listOf("Hermitage"), "oxford" to listOf("Oxford University"), "circus" to listOf("Circus Maximus"),
            "manhattan" to listOf("Manhattan Project"), "ironworks" to listOf("Ironworks"), "intelligence" to listOf("National Intelligence Agency"), "treasury" to listOf("National Treasury"),
            "heroic" to listOf("Heroic Epic"), "college" to listOf("National College"), "epic" to listOf("National Epic"),
        )
        /** Since when the great building of a culture is a temple, a church or a mosque. Others get a Pantheon. */
        private val GREAT_TEMPLES = mapOf(
            "Mediterranean" to 3, "NearEast" to 0, "Egypt" to 0, "NorthEurope" to 2, "EastEurope" to 2, "SouthAsia" to 0, "SubSaharan" to 0, "America" to 2, "Mesoamerica" to 0, "Andes" to 0, "Oceania" to 0
        )
        private fun greatTemple(culture: String, era: Int) = if (era >= (GREAT_TEMPLES[culture] ?: Int.MAX_VALUE)) CulturalModels(culture, era)["centre"] else null

        /** What is shown of a city's buildings: model, and the buildings it stands for. The first in the list get the best places. */
        private val CIVIC = NATIONAL + listOf(
            "keep" to listOf("Castle"), "arena" to listOf("Colosseum"), "university" to listOf("University"), "factory" to listOf("Factory"), "temple" to listOf("Temple", "Cathedral", "Mosque", "Pagoda", "Monastery"),
            "market" to listOf("Market"), "stadium" to listOf("Stadium"), "theatre" to listOf("Theatre", "Opera House", "Museum"), "library" to listOf("Library", "Public School"),
            "bank" to listOf("Bank", "Stock Exchange"), "power" to listOf("Nuclear Plant"), "airport" to listOf("Military Base"), "lab" to listOf("Research Lab"), "hospital" to listOf("Hospital", "Medical Lab"),
            "granary" to listOf("Granary"), "workshop" to listOf("Workshop", "Forge"), "baths" to listOf("Aqueduct"), "windmill" to listOf("Windmill"), "mast" to listOf("Broadcast Tower"), "solar" to listOf("Solar Plant"), "monument" to listOf("Monument", "Shrine"),
        )
        fun modelNamesOf(building: String) = CIVIC.filter { (_, names) -> building in names }.map { it.first }

        /** More would leave no room for people */
        private const val MAX_CIVIC = 8
        private val CIVIC_SIZES = floatArrayOf(1f, 0.8f)
        private const val MAX_NATIONAL = 4
        private const val FESTIVE_FLAGS = 12

        private fun shades(vararg paints: Paint) = paints.toList()
        private val CYPRESS = Paint(0.17f, 0.27f, 0.13f)
        private val WHITE = Paint(1f, 1f, 1f)
        private val LOGS = Paint(0.74f, 0.60f, 0.45f)
        private val PALE = Paint(1.10f, 1.06f, 0.96f)
        /** Share of their usual height */
        private const val TOWER_BEFORE_PALACE = 0.16f
        val MARBLE = Paint(0.90f, 0.88f, 0.83f)
        val TERRACOTTA = Paint(0.66f, 0.33f, 0.21f)
        val GOLD = Paint(0.86f, 0.66f, 0.24f)
        private val GILDED = Paint(1.16f, 0.86f, 0.30f)
        /** Glazed tiles in the emperor's colour, which nobody else might use */
        private val IMPERIAL_YELLOW = Paint(1.16f, 0.80f, 0.24f)
        private val LIMED = Paint(1.16f, 1.14f, 1.06f)
        private val WEATHERED = Paint(0.62f, 0.58f, 0.52f)
        val MUDBRICK = Paint(0.70f, 0.54f, 0.37f)
        val VERMILION = Paint(0.66f, 0.19f, 0.13f)
        val TIMBER = Paint(0.42f, 0.29f, 0.17f)
        val THATCH = Paint(0.62f, 0.50f, 0.29f)

        private val MODERN_WALLS = shades(Paint(1.02f, 1.04f, 1.06f), Paint(0.86f, 0.98f, 1.10f), Paint(0.98f, 0.92f, 0.82f), Paint(0.80f, 0.90f, 0.94f), Paint(1.0f, 0.86f, 0.72f))
        private val RED_BRICK = shades(Paint(0.96f, 0.60f, 0.48f), Paint(1.0f, 0.72f, 0.56f), Paint(0.86f, 0.52f, 0.42f), Paint(1.02f, 0.88f, 0.72f))
        private val STUCCO = shades(Paint(1.02f, 0.92f, 0.76f), Paint(0.98f, 0.80f, 0.60f), Paint(1.0f, 0.97f, 0.92f), Paint(0.94f, 0.84f, 0.80f))
        private val TILES = shades(Paint(0.90f, 0.52f, 0.36f), Paint(0.98f, 0.68f, 0.48f), Paint(0.78f, 0.42f, 0.30f), Paint(0.92f, 0.74f, 0.55f))
        private val STRAW = shades(Paint(0.96f, 0.80f, 0.54f), Paint(0.84f, 0.70f, 0.48f), Paint(0.74f, 0.64f, 0.48f))
        private val CLAY = shades(Paint(0.98f, 0.82f, 0.60f), Paint(0.92f, 0.74f, 0.52f), Paint(1.0f, 0.90f, 0.74f), Paint(0.86f, 0.68f, 0.48f))
        private val EARTH = Paint(1.02f, 0.94f, 0.80f)
        private val COBBLES = Paint(0.92f, 0.90f, 0.86f)

        private val STYLES = hashMapOf(
            "Mediterranean" to Style(
                shades(Paint(0.96f, 0.88f, 0.74f), Paint(0.95f, 0.80f, 0.58f), Paint(0.92f, 0.70f, 0.52f), Paint(0.98f, 0.94f, 0.87f), Paint(0.88f, 0.78f, 0.62f)),
                TILES + shades(Paint(1.0f, 0.82f, 0.68f), Paint(0.58f, 0.36f, 0.30f)), 0f, "cobbles", Paint(1.02f, 0.95f, 0.82f), listOf("cypress", "cypress", "pine", "olive")
            ),
            "NearEast" to Style(CLAY, shades(Paint(1f, 1f, 1f)), 0.055f, "dirt", EARTH, listOf("palm", "palm", "cypress"), STUCCO),
            "Egypt" to Style(CLAY + shades(Paint(1.04f, 1.0f, 0.92f)), shades(Paint(1f, 1f, 1f)), 0.02f, "dirt", Paint(1.10f, 1.02f, 0.86f), listOf("palm"), STUCCO),
            "NorthEurope" to Style(
                shades(Paint(1.02f, 0.97f, 0.86f), Paint(1.0f, 0.90f, 0.72f), Paint(1.04f, 1.02f, 0.98f), Paint(0.96f, 0.80f, 0.66f)),
                shades(Paint(0.80f, 0.50f, 0.38f), Paint(0.66f, 0.42f, 0.34f), Paint(0.58f, 0.60f, 0.66f), Paint(0.88f, 0.62f, 0.46f)), 0.06f, "cobbles", COBBLES, listOf("oak"), RED_BRICK
            ),
            "EastEurope" to Style(
                shades(Paint(0.84f, 0.66f, 0.47f), Paint(0.72f, 0.56f, 0.42f), Paint(0.94f, 0.78f, 0.56f)),
                shades(Paint(0.64f, 0.54f, 0.46f), Paint(0.52f, 0.62f, 0.54f), Paint(0.70f, 0.44f, 0.36f)), 0.03f, "dirt", Paint(0.94f, 0.90f, 0.82f), listOf("cypress", "oak"), STUCCO
            ),
            "EastAsia" to Style(
                shades(Paint(1.02f, 0.99f, 0.93f), Paint(0.98f, 0.92f, 0.80f), Paint(0.92f, 0.84f, 0.74f)),
                shades(Paint(0.50f, 0.54f, 0.60f), Paint(0.58f, 0.60f, 0.64f), Paint(0.40f, 0.46f, 0.52f), Paint(0.44f, 0.60f, 0.54f)), 0f, "paving", Paint(0.90f, 0.87f, 0.80f), listOf("pine", "oak"), RED_BRICK
            ),
            "SouthAsia" to Style(
                shades(Paint(1.02f, 0.86f, 0.62f), Paint(0.98f, 0.72f, 0.56f), Paint(1.04f, 0.98f, 0.88f), Paint(0.94f, 0.80f, 0.60f)),
                TILES.map { it.shade(0.92f) }, 0.045f, "dirt", Paint(1.02f, 0.86f, 0.70f), listOf("palm", "oak"), STUCCO
            ),
            "Oceania" to Style(shades(Paint(0.96f, 0.82f, 0.60f), Paint(0.84f, 0.70f, 0.50f)), STRAW, 0.07f, "dirt", Paint(1.06f, 1.0f, 0.84f), listOf("palm"), STUCCO),
            "Steppe" to Style(
                shades(Paint(1.04f, 1.01f, 0.94f), Paint(0.96f, 0.91f, 0.82f)), shades(Paint(1.02f, 0.97f, 0.86f), Paint(0.90f, 0.82f, 0.70f), Paint(0.98f, 0.94f, 0.90f)),
                0.08f, "dirt", Paint(0.92f, 0.88f, 0.72f), listOf("oak"), RED_BRICK
            ),
            "SubSaharan" to Style(CLAY.map { it.towards(Paint(0.90f, 0.62f, 0.42f), 0.5f) }, STRAW, 0.07f, "dirt", Paint(1.08f, 0.88f, 0.66f), listOf("oak", "palm"), STUCCO),
            "America" to Style(
                shades(Paint(0.96f, 0.60f, 0.48f), Paint(1.0f, 0.70f, 0.54f), Paint(1.06f, 1.04f, 1.0f), Paint(0.90f, 0.80f, 0.66f)),
                shades(Paint(0.62f, 0.56f, 0.52f), Paint(0.54f, 0.58f, 0.64f), Paint(0.70f, 0.52f, 0.42f)), 0f, "cobbles", COBBLES, listOf("oak"), RED_BRICK
            ),
            "NorthAmerica" to Style(
                shades(Paint(0.80f, 0.64f, 0.48f), Paint(0.70f, 0.56f, 0.42f)), shades(Paint(0.76f, 0.62f, 0.48f), Paint(0.66f, 0.54f, 0.42f)), 0.07f, "dirt", Paint(0.94f, 0.88f, 0.74f), listOf("oak", "cypress"), RED_BRICK
            ),
            "Mesoamerica" to Style(
                shades(Paint(1.06f, 1.02f, 0.94f), Paint(1.0f, 0.86f, 0.68f), Paint(0.96f, 0.62f, 0.48f)), STRAW, 0.03f, "paving", Paint(1.04f, 0.99f, 0.88f), listOf("palm", "oak"), STUCCO
            ),
            "Andes" to Style(shades(Paint(0.94f, 0.88f, 0.78f), Paint(0.86f, 0.80f, 0.72f)), STRAW, 0.03f, "cobbles", Paint(0.96f, 0.92f, 0.82f), listOf("oak"), STUCCO),
        )

        /** City-states have no entry in Cultures.json, which is about units */
        private val CITY_STATES = mapOf(
            "Antwerp" to "NorthEurope", "Belgrade" to "EastEurope", "Bratislava" to "EastEurope", "Brussels" to "NorthEurope", "Bucharest" to "EastEurope", "Budapest" to "EastEurope",
            "Byblos" to "NearEast", "Cahokia" to "NorthAmerica", "Cape Town" to "NorthEurope", "Colombo" to "SouthAsia", "Copenhagen" to "NorthEurope", "Dublin" to "NorthEurope",
            "Edinburgh" to "NorthEurope", "Florence" to "Mediterranean", "Geneva" to "NorthEurope", "Genoa" to "Mediterranean", "Hanoi" to "EastAsia", "Helsinki" to "NorthEurope",
            "Jakarta" to "SouthAsia", "Jerusalem" to "NearEast", "Kabul" to "NearEast", "Kathmandu" to "SouthAsia", "Kiev" to "EastEurope", "Kuala Lumpur" to "SouthAsia", "Kyzyl" to "Steppe",
            "La Venta" to "Mesoamerica", "Lhasa" to "EastAsia", "Lisbon" to "Mediterranean", "Lourenço Marques" to "SubSaharan", "Malacca" to "SouthAsia", "Manila" to "SouthAsia",
            "Marrakech" to "NearEast", "Milan" to "Mediterranean", "Mogadishu" to "SubSaharan", "Mombasa" to "SubSaharan", "Monaco" to "Mediterranean", "Oslo" to "NorthEurope", "Panama City" to "Mesoamerica",
            "Prague" to "NorthEurope", "Quebec City" to "NorthEurope", "Ragusa" to "Mediterranean", "Riga" to "EastEurope", "Rio de Janeiro" to "Mediterranean", "Samarkand" to "NearEast", "Hong Kong" to "EastAsia",
            "Sidon" to "NearEast", "Singapore" to "SouthAsia", "Sofia" to "EastEurope", "Stockholm" to "NorthEurope", "Sydney" to "NorthEurope", "Tyre" to "NearEast", "Ur" to "NearEast",
            "Valletta" to "Mediterranean", "Vancouver" to "NorthAmerica", "Vatican City" to "Mediterranean", "Venice" to "Mediterranean", "Vilnius" to "EastEurope", "Warsaw" to "EastEurope", "Wellington" to "Oceania",
            "Wittenberg" to "NorthEurope", "Yerevan" to "NearEast", "Zanzibar" to "SubSaharan", "Zurich" to "NorthEurope", "Almaty" to "Steppe", "Ormus" to "NearEast", "M'Banza-Kongo" to "SubSaharan",
        )
    }
}
