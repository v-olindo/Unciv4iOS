package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.models.metadata.GameSettings
import com.unciv.ui.components.tilegroups.TileSetStrings
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Ground
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.TrackModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WayPieces
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Eras
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityCondition
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Clearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityPlan
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Countryside
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.GroundBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Fume
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Moving
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.RoadPaths
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WayKind
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Ways
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Roads
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Tracks
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Waterfront
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Works
import com.unciv.view.CivView
import com.unciv.view.TileView
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

/** Everything standing or lying on the ground of one chunk, except units */
/** @param details Small things that can be left out when seen from afar */
internal class ChunkScenery(
    val props: List<PropMesh>, details: List<PropMesh>,
    /** Textured buildings, drawn with a shader of their own; [buildingsFar] replaces them when seen from afar */
    buildings: List<Mesh>, buildingsFar: List<Mesh>,
    /** Instead of both from high above, see [FarMeshes] */
    buildingsDistant: List<Mesh>,
    /** Streets, roads and fields: textured and blended into the ground */
    val pavements: PropMesh?,
    val decals: PropMesh?,
    /** The borders come last in [decals], so that they can be left out */
    val decalIndicesWithoutBorders: Int,
    val farDecalIndicesWithoutBorders: Int,
    val sprites: BillboardBatch, val shadowCasters: ShadowCasters, val herds: List<Herd>, val stirrings: List<Stirring>,
    /** Sails and pumps, banners, people and carts, drawn by [Movers][com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Movers] */
    val movers: List<Moving>,
    /** Drawn by [Fumes][com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Fumes] */
    val fumes: List<Fume>,
    val cities: List<CityLife>,
    /** Made for the view from afar: [details], [buildings] and all that moves are missing */
    val isFar: Boolean
) {
    /** Without the few sprites */
    var bytes: Long = ((props + details).map { it.mesh } + buildings + buildingsFar + buildingsDistant + listOfNotNull(pavements, decals).map { it.mesh }).sumOf { it.bytes }
        private set
    var buildings = buildings
        private set
    var details = details
        private set
    /** Whether [details] have been given up */
    var isUndergrowthGone = false
        private set
    private var far = buildingsFar
    private var distant = buildingsDistant
    /** [buildingsFar] and [buildingsDistant] have been given up. The detailed ones stand in for them until it is built again. */
    var areSimpleGone = false
        private set
    val buildingsFar get() = if (areSimpleGone) buildings else far
    val buildingsDistant get() = if (areSimpleGone) buildings else distant

    /** For close views of large cities: a quarter of their meshes are only for looking from farther away */
    fun giveUpSimpleBuildings() {
        if (areSimpleGone || areDetailsGone || isFar || isOnlyDistant || buildings.isEmpty()) return
        areSimpleGone = true
        bytes -= (far + distant).sumOf { it.bytes }
        for (mesh in far + distant) mesh.dispose()
        far = emptyList()
        distant = emptyList()
    }

    /** Its [buildingsFar] have been given up too, and it has to be built again before it is seen from nearer than high above */
    var isOnlyDistant = false
        private set
    fun giveUpFarBuildings() {
        if (isOnlyDistant || isFar || areSimpleGone || far.isEmpty()) return
        isOnlyDistant = true
        bytes -= far.sumOf { it.bytes }
        for (mesh in far) mesh.dispose()
        far = emptyList()
    }
    /** Its [buildings] have been given up. [buildingsFar] stand in for them until it is built again. */
    var areDetailsGone = false
        private set

    /** Buildings as seen from nearby take more memory than all else in a city. Needed only when the map is seen from there. */
    fun giveUpDetails() {
        if (areDetailsGone || areSimpleGone || buildings.isEmpty()) return
        areDetailsGone = true
        bytes -= buildings.sumOf { it.bytes }
        for (mesh in buildings) mesh.dispose()
        buildings = emptyList()
        // [detailedTriangles] stays: so many it will have again
    }

    /** Of its [buildings] */
    val detailedTriangles = buildings.sumOf { it.numIndices } / 3

    /** Grass and other small things, not drawn from afar */
    fun giveUpUndergrowth() {
        if (isUndergrowthGone || details.isEmpty()) return
        isUndergrowthGone = true
        bytes -= details.sumOf { it.mesh.bytes }
        for (part in details) part.mesh.dispose()
        details = emptyList()
    }

    fun dispose() {
        for (mesh in (props + details).map { it.mesh } + buildings + far + distant) mesh.dispose()
        decals?.mesh?.dispose()
        sprites.dispose()
        pavements?.mesh?.dispose()
    }
}

/**
 *  Turns what the player knows about a tile into scenery: trees, cities, improvements, resources, roads and borders.
 *  What has no low-poly version yet is drawn with its sprite from the current tileset.
 */
internal class TileDecorator(private val grid: HexGrid3D, private val field: TerrainField, private val ways: Ways) {
    private val sample = TerrainField.Sample()
    private val site = Site(grid, field)
    private val country = Countryside(grid, field)
    /** Roads are laid over fields, so they come last */
    private val roadworks = ArrayList<() -> Unit>()
    private lateinit var props: PropBuilder
    private lateinit var details: PropBuilder
    private lateinit var flora: Flora
    private lateinit var decals: DecalBuilder
    private lateinit var sprites: BillboardBatch
    private lateinit var herds: ArrayList<Herd>
    private lateinit var stirrings: ArrayList<Stirring>
    private lateinit var movers: ArrayList<Moving>
    private lateinit var fumes: ArrayList<Fume>
    private lateinit var cities: ArrayList<CityLife>
    /** How the city on a tile fares */
    var conditionOf: (tile: Int) -> CityCondition = { CityCondition.FINE }
    /** A building that has to be among those shown in this city */
    var wishOf: (tile: Int) -> String? = { null }
    private lateinit var buildings: BuildingBatch
    private lateinit var ground: GroundBatch
    private val random get() = site.random
    private val tile get() = site.tile

    private fun tileOf(view: TileView) = grid.tileMap.tileList[grid.indexOf(view)]
    private fun features(view: TileView) = field.held.features(tileOf(view))
    private fun isPillaged(view: TileView) = field.held.isPillaged(tileOf(view))

    /** Changes whenever the tile's scenery would look different */
    fun signature(view: TileView, civView: CivView): Int {
        if (!view.isExplored() && !view.isForceVisible()) return 0
        val settings = UncivGame.Current.settings
        var hash = 1
        fun add(value: Any?) { hash = hash * 31 + value.hashCode() }
        for (feature in features(view)) add(feature)
        add(view.naturalWonder)
        if (TerrainField.FALLOUT in features(view)) add(field.isGroundZero(grid.indexOf(view)))
        add(settings.tileSet)
        if (settings.showPixelImprovements) {
            add(view.getShownImprovement())
            add(isPillaged(view))
            if (isPillaged(view)) add(isBurning(view))
            // Built in steps, so that not every turn asks for a new look
            add(projectOn(view)?.let { it.first to (it.second * STEPS).toInt() })
            if (view.getShownImprovement() == "Farm") add(isWorked(view, civView))
            add(view.getViewableResource(civView)?.name)
        }
        // Only what decides the shape of the borders: owner here and around
        val owner = view.getOwner()
        add(owner?.civName)
        // Farms and mines, bridges and stations look different in later times
        if (owner != null && (view.getShownImprovement() != null || view.roadStatus != RoadStatus.None)) add(owner.getEraNumber())
        if (owner == null && view.roadStatus != RoadStatus.None) add(grid.tileMap.tileList[grid.indexOf(view)].getRoadOwner()?.getEraNumber())
        // Fields run on into the neighbour's, tracks lead to it
        if (settings.showPixelImprovements && view.getShownImprovement() != null) for (k in 0 until 6) neighborView(view, k)?.let {
            add(it.getShownImprovement())
            add(isRoad(it))
            if (it.getShownImprovement() != null) add(tracks.isServed(grid.indexOf(it)))
            add(it.isCityCenter())
        }
        if (owner != null) {
            anyView = view
            add(borders.signature(grid.indexOf(view)))
        }
        add(view.roadStatus)
        if (view.roadStatus != RoadStatus.None || view.isCityCenter()) for (k in 0 until 6) neighborView(view, k).let { add(it?.roadStatus); add(it?.isCityCenter()); if (it != null && (isRoad(it) || it.isCityCenter())) add(roadEra(it)) }
        if (isRoad(view) || view.isCityCenter()) {
            // Whether two tiles are joined depends on others around them
            anyView = view
            // Not refreshed here, as Map3DScene.update does it once for all tiles
            val index = grid.indexOf(view)
            val links = ways.links(index)
            add(links)
            // Curves of a railway begin on the next tile
            add(ways.keyOf(index))
            add(field.held.isRoadPillaged(tileOf(view)))
            if (links == 0 && isRoad(view)) add(ways.beginning(index))
        }
        if (view.isCityCenter()) {
            add(CityBuilder.signature(view.owningCity()!!))
            add(conditionOf(grid.indexOf(view)))
            add(field.isBesideFallout(grid.indexOf(view)))
        }
        else {
            (suburbOf(view) ?: cityBeside(view))?.let { add(CityBuilder.signature(neighborView(view, it)!!.owningCity()!!)) }
            // Its walls may reach up to here, and nothing may come under them
            if (view.isLand) for (k in 0 until 6) neighborView(view, k)?.let { if (it.isCityCenter() && CityBuilder.isWalled(it.owningCity()!!)) { add(CityBuilder.signature(it.owningCity()!!)); add(ways.links(grid.indexOf(it))) } }
        }
        return hash
    }

    /** How much longer or shorter work takes at the speed of the game */
    var workLength = 1f
    private var turn = -1
    /** By tile, the turn in which we first saw it pillaged */
    private val pillagedSince = HashMap<Int, Int>()

    /** To be called before each look at the map. @param isFirstLook What is pillaged now has been so for long, as far as we know: it burns no more. */
    fun notePillaged(views: List<TileView>, turn: Int, isFirstLook: Boolean) {
        this.turn = turn
        for ((i, view) in views.withIndex())
            if (!isPillaged(view)) { if (pillagedSince.isNotEmpty()) pillagedSince.remove(i) }
            else if (i !in pillagedSince) pillagedSince[i] = if (isFirstLook) turn - 9 else turn
    }

    private fun isBurning(view: TileView) = turn - (pillagedSince[grid.indexOf(view)] ?: turn) < 2

    /** Whether citizens work on a tile. Of others we do not know, and think that they do. */
    private fun isWorked(view: TileView, civView: CivView) = view.getOwner()?.civName != civView.civName || view.isWorked()

    /** What is being built on a tile and how much of it is done, 0 to 1, if we can see it */
    private fun projectOn(view: TileView): Pair<String, Float>? {
        val name = view.improvementInProgress ?: return null
        if (!view.isVisible() && !view.isForceVisible()) return null
        val improvement = view.getRuleset().tileImprovements[name] ?: return null
        val turns = (if (improvement.turnsToBuild > 0) improvement.turnsToBuild else 3) * workLength
        return name to (1f - view.turnsToImprovement / turns.coerceAtLeast(1f)).coerceIn(0.02f, 0.98f)
    }

    /** Which of its neighbours is the city whose suburbs stand on this tile, if any */
    private fun suburbOf(view: TileView): Int? {
        if (!canBeBuiltOver(view)) return null
        val index = grid.indexOf(view)
        for (k in 0 until 6) {
            val center = neighborView(view, k) ?: continue
            if (!center.isCityCenter() || ownerOf(center) != ownerOf(view)) continue
            val count = CityBuilder.suburbCount(center.owningCity()!!)
            if (count == 0) continue
            // Cultivated land first: that is where people already work
            val sides = (0 until 6).mapNotNull { side -> neighborView(center, side)?.takeIf { canBeBuiltOver(it) && ownerOf(it) == ownerOf(center) } }
                .sortedBy { (if (it.getShownImprovement() == null) 1000 else 0) + (grid.indexOf(it) * 7919 + 13) % 997 }
            if (sides.take(count).any { grid.indexOf(it) == index }) return k
        }
        return null
    }

    /** Which of its neighbours is a city of the same owner, if people could work on this tile */
    private fun cityBeside(view: TileView): Int? {
        if (!canBeBuiltOver(view)) return null
        return (0 until 6).firstOrNull { k -> neighborView(view, k)?.let { it.isCityCenter() && ownerOf(it) == ownerOf(view) } == true }
    }

    private fun canBeBuiltOver(view: TileView) = view.isLand && !view.isCityCenter() && view.naturalWonder == null && view.baseTerrain != Constants.mountain &&
        !isPillaged(view) && features(view).all { it == Constants.hill || it == TerrainField.FLOOD_PLAINS }

    private val borders = Borders(grid, field) { index -> viewOf(index)?.let { ownerOf(it) ?: "" } }
    private lateinit var anyView: TileView
    private fun viewOf(index: Int): TileView? {
        val view = anyView.tileMapView.getTile(grid.tileMap.tileList[index])
        return if (view.isExplored() || view.isForceVisible()) view else null
    }

    private fun neighborView(view: TileView, k: Int): TileView? {
        val index = grid.neighbors[grid.indexOf(view) * 6 + k]
        if (index < 0) return null
        val neighbor = view.tileMapView.getTile(grid.tileMap.tileList[index])
        return if (neighbor.isExplored() || neighbor.isForceVisible()) neighbor else null
    }

    private val tracks = Tracks(grid, field, ways) { tile ->
        val view = anyView.tileMapView.getTile(grid.tileMap.tileList[tile])
        (view.isExplored() || view.isForceVisible()) && view.isLand && !view.isCityCenter() && view.getShownImprovement() != null
    }.also { it.ringOf = { tile -> towns[tile]?.second?.ring } }

    /** Places on the roads of a tile, relative to its middle */
    private fun roadsThrough(view: TileView): List<FloatArray> {
        val index = grid.indexOf(view)
        val station = ways.station(index)?.let { s -> listOf(-0.12f, 0f, 0.12f).map { floatArrayOf(s.x + cos(s.turn) * it, s.z - sin(s.turn) * it) } } ?: emptyList()
        // Those of the next tiles too, as fields and rows reach over the edge
        val nearby = (0 until 6).flatMap { k ->
            val beside = grid.neighbors[index * 6 + k]
            if (beside < 0 || ways.kind(beside) == WayKind.City) emptyList() else lanesThrough(beside).flatten().map { floatArrayOf(it[0] + HexGrid3D.NEIGHBOR_X[k], it[1] + HexGrid3D.NEIGHBOR_Z[k]) }.filter { hypot(it[0], it[1]) < 1.2f }
        }
        // Room to turn where a road ends
        val ends = ways.strands(index).flatMap { strand -> listOf(0, strand.size - 1).filter { ways.endsAlone(strand, it) }.flatMap { end ->
            (0 until 10).map { floatArrayOf(strand.x(end) + cos(it * PI.toFloat() / 5) * Ways.TURNING, strand.z(end) + sin(it * PI.toFloat() / 5) * Ways.TURNING) }
        } }
        return lanesThrough(index).flatten() + station + nearby + ends
    }

    /** Towards the city if it is next to us, or else a road, or else others who work the land */
    private fun wayOut(view: TileView): FloatArray? {
        fun rank(k: Int): Int {
            val neighbor = neighborView(view, k) ?: return 0
            return if (neighbor.isCityCenter()) 3 else if (isRoad(neighbor)) 2 else if (neighbor.getShownImprovement() != null) 1 else 0
        }
        val side = (0 until 6).maxByOrNull { rank(it) }!!
        return if (rank(side) == 0) null else floatArrayOf(HexGrid3D.NEIGHBOR_X[side] * 0.52f, HexGrid3D.NEIGHBOR_Z[side] * 0.52f)
    }

    /** Typical height of the trees or houses on a tile */
    fun canopyHeight(view: TileView) = when {
        view.isCityCenter() -> 0.35f
        view.naturalWonder != null && view.isLand -> 0.45f
        Constants.forest in view.terrainFeatures || Constants.jungle in view.terrainFeatures -> 0.45f
        else -> 0f
    }

    private fun ownerOf(view: TileView?) = view?.getOwner()?.civName

    /**
     *  Begins to build a chunk. Each step gives null, the last one the scenery. Only one chunk at a time, and nothing it looks at may change
     *  meanwhile: else [abandon] it.
     *  @param isFar Leaves out what can only be seen from near
     *  @param mask For the shadows of this chunk's scenery, entered before it is itself darkened by them; [chunk] is its number there
     */
    fun work(views: List<TileView>, civView: CivView, strings: TileSetStrings, isFar: Boolean, mask: ShadowMask, chunk: Int): Iterator<ChunkScenery?> = iterator {
        tracks.forgetHeights()
        props = PropBuilder(hasFarView = true, isStill = true)
        decals = DecalBuilder(field, grid)
        details = PropBuilder(props.shadows, isStill = true)
        flora = Flora(site, props, details)
        buildings = BuildingBatch(props.shadows, hasDetails = !isSparing, isDistant = isFar)
        ground = GroundBatch(field, grid)
        sprites = BillboardBatch()
        unfinished = sprites
        herds = ArrayList()
        stirrings = ArrayList()
        movers = ArrayList()
        cities = ArrayList()
        fumes = ArrayList()
        roadworks.clear()
        sprites.begin()
        // Sprites are transparent, so they have to be drawn from back to front
        for (view in views.sortedBy { grid.z[grid.indexOf(it)] })
            if (view.isExplored() || view.isForceVisible()) {
                // For each of them the neighbours' land has to be searched for a way
                anyView = view
                if (!view.isCityCenter()) for (tile in tracks.unexplored(grid.indexOf(view))) {
                    tracks.explore(tile)
                    yield(null)
                }
                decorate(view, civView, strings)
                yield(null)
            }
        for (work in roadworks) {
            work()
            yield(null)
        }
        roadworks.clear()
        val farDecalIndicesWithoutBorders = decals.farIndexCount
        val decalIndicesWithoutBorders = if (isFar) farDecalIndicesWithoutBorders else decals.indexCount
        for ((i, view) in views.withIndex()) if (view.isExplored() || view.isForceVisible()) {
            site.moveTo(grid.indexOf(view))
            addBorders(view)
            if (i % 16 == 15) yield(null)
        }
        sprites.finish()
        yield(null)
        for (step in mask.set(chunk, props.shadows)) yield(null)
        yield(null)
        fun groundAt(x: Float, z: Float): Float {
            val tile = grid.tileAt(x, z)
            return if (tile < 0) 0f else field.surfaceHeight(tile, grid.wrapNear(x, grid.x[tile]), z, sample)
        }
        if (isFar) {
            props.keepFarOnly()
            decals.keepFarOnly()
            ground.keepFarOnly()
        }
        props.shade(mask, ::groundAt)
        yield(null)
        if (!isFar) details.shade(mask, ::groundAt)
        yield(null)
        for (step in buildings.shade(mask, ::groundAt, isFarOnly = isFar)) yield(null)
        yield(null)
        // One after the other, as handing over all of a large city at once takes longer than a frame
        fun List<PropMesh>.noted() = onEach { made.add(it.mesh) }
        val propMeshes = props.toMeshes().noted()
        yield(null)
        val detailMeshes = if (isFar) emptyList() else details.toMeshes().noted()
        yield(null)
        val near = ArrayList<Mesh>()
        if (!isFar) for (mesh in buildings.detailedMeshes()) {
            near.add(mesh)
            made.add(mesh)
            yield(null)
        }
        val far = buildings.toFarMeshes().also { made.addAll(it) }
        yield(null)
        val distant = buildings.toDistantMeshes().also { made.addAll(it) }
        yield(null)
        val pavements = ground.toMesh()?.also { made.add(it.mesh) }
        yield(null)
        val marks = decals.toMesh()?.also { made.add(it.mesh) }
        yield(null)
        unfinished = null
        made.clear()
        yield(ChunkScenery(
            propMeshes, detailMeshes, near, far, distant, pavements, marks, decalIndicesWithoutBorders, farDecalIndicesWithoutBorders,
            sprites, props.shadows, if (isFar) emptyList() else herds, stirrings, if (isFar) emptyList() else movers, if (isFar) emptyList() else fumes, cities, isFar
        ))
    }

    /** What [build] has begun will not be finished */
    fun abandon() {
        roadworks.clear()
        if (unfinished != null) {
            props.release()
            details.release()
            decals.release()
            buildings.release()
            ground.release()
        }
        unfinished?.dispose()
        unfinished = null
        for (mesh in made) mesh.dispose()
        made.clear()
    }
    /** Meshes of a chunk that is not finished */
    private val made = ArrayList<Mesh>()
    private var unfinished: BillboardBatch? = null

    private val isSparing get() = UncivGame.Current.settings.map3dQuality == GameSettings.Map3DQuality.Economy

    private suspend fun SequenceScope<ChunkScenery?>.decorate(view: TileView, civView: CivView, strings: TileSetStrings) {
        site.moveTo(grid.indexOf(view))
        anyView = view

        if (view.isCityCenter()) {
            val life = CityLife(tile)
            val city = CityBuilder(site, props, buildings, ground, life, conditionOf(tile), wishOf(tile), decals)
            // Among burnt land its gardens do not stay green
            val isScorched = field.isBesideFallout(tile)
            if (isScorched) {
                ground.scorch = 1f
                props.charring = 0.85f
            }
            val town = townOn(view)
            city.deckAt = { side, distance -> ways.bridge(tile, side)?.height(distance - HexGrid3D.HALF_ROW) ?: Float.NaN }
            city.isWaded = { side -> ways.isFord(tile, side) }
            site.moveTo(grid.indexOf(view))
            with(city) { build(view.owningCity()!!, town) }
            ground.scorch = 0f
            props.charring = 0f
            for (part in life.parts) part.tile = tile
            life.waterfront.let { if (it == null) waterfronts.remove(tile) else waterfronts[tile] = it }
            movers.addAll(life.parts)
            cities.add(life)
            roadworks.add { roads(view).addToCity(grid.indexOf(view), town.plan, town.ring) }
            return
        }
        if (isRoad(view)) roadworks.add { roads(view).add(grid.indexOf(view)) }
        if (view.naturalWonder != null && !NaturalWonders(site, props, details, decals).build(view.naturalWonder!!))
            addSprite(strings.orFallback { getTile(view.naturalWonder!!) }, scale = 1f)

        val showImprovements = UncivGame.Current.settings.showPixelImprovements
        val improvement = if (showImprovements) view.getShownImprovement() else null
        val resource = if (showImprovements) view.getViewableResource(civView)?.name else null
        stir(view, improvement, resource)
        val clearing = clearingOn(view)
        site.moveTo(grid.indexOf(view))
        site.clearing = clearing
        val suburbSide = suburbOf(view)
        val works = Works(site, buildings, ground, country)
        works.improvementOf = { viewOf(it)?.getShownImprovement() }
        works.isOpen = { index -> viewOf(index)?.let { it.isLand && !it.isCityCenter() && it.naturalWonder == null && it.baseTerrain != Constants.mountain && (it.getShownImprovement() ?: "Farm") in FIELDS } == true }
        works.movers = movers
        works.fumes = fumes
        works.isWorked = isWorked(view, civView)
        works.isSparing = isSparing
        works.roads = roadsThrough(view)
        works.clearing = clearing
        works.tracksFrom = { x, z -> tracks.from(grid.indexOf(view), x, z) }
        works.loadingPlace = { x, z -> tracks.loadingPlace(grid.indexOf(view), x, z) }
        works.wayOut = wayOut(view)
        if (suburbSide != null) {
            val city = neighborView(view, suburbSide)!!.owningCity()!!
            works.isKeptOut = { x, z -> CityBuilder.isSuburban(city, x - HexGrid3D.NEIGHBOR_X[suburbSide], z - HexGrid3D.NEIGHBOR_Z[suburbSide]) }
        }
        val isBurnt = TerrainField.FALLOUT in features(view)
        ground.scorch = if (isBurnt) 1f else 0f
        if (isBurnt) ashes(field.isGroundZero(grid.indexOf(view)))
        // Nothing grows wild between crops, and landmarks bring their own
        if (view.naturalWonder?.let { Landmark.of(it) } == null && (improvement !in TILLED || !UncivGame.Current.settings.showPixelImprovements || features(view).any { it != Constants.hill && it != TerrainField.FLOOD_PLAINS })) flora.plant(view, hasClearing = improvement != null || resource != null || suburbSide != null || cityBeside(view) != null)
        if (isBurnt) {
            props.charring = 0.85f
            details.charring = 0.85f
        }
        // No herd is left there
        if (resource != null && !Works.drawsResource(improvement, resource) && !(isBurnt && Species.of(resource) != null) && !addResource(resource)) addSprite(strings.orFallback { getTile(resource) }, 0.8f)
        props.charring = 0f
        details.charring = 0f
        val firstMover = movers.size
        val project = if (showImprovements) projectOn(view) else null
        if (project != null && (improvement == null || project.first == Constants.repair)) addProject(works, project.first, project.second, improvement, view, resource)
        else if (improvement != null && !addImprovement(works, improvement, view, resource)) {
            val pillaged = if (isPillaged(view)) "-Pillaged" else ""
            if (!addSprite(strings.orFallback { getTile(improvement + pillaged) }, 0.8f))
                addSprite(strings.orFallback { getTile(improvement) }, 0.8f)
        }
        for (i in firstMover until movers.size) movers[i].tile = tile
        yield(null)
        // Where a city is next door, its houses and gardens
        val citySide = suburbSide ?: if (improvement == null && resource == null) cityBeside(view) else null
        if (citySide == null) return
        val city = neighborView(view, citySide)!!.owningCity()!!
        val roads = lanesThrough(grid.indexOf(view))
        fun isFree(x: Float, z: Float, distance: Float) = clearing.isClearOfWalls(x, z, distance) && clearing.fromWays(x, z) > distance && works.taken.none { it.touches(x, z, distance) } && roads.none { CityPlan.laneDistance(it, x, z) < RoadPaths.HALF_WIDTH * 0.8f + distance }
        val builder = CityBuilder(site, props, buildings, ground)
        if (suburbSide != null) builder.suburb(city, grid.neighbors[tile * 6 + citySide], (citySide + 3) % 6, ::isFree) { works.taken.add(it) }
        if (builder.outskirts.size != (suburbs[tile]?.size ?: 0)) {
            suburbs[tile] = builder.outskirts
            val center = grid.neighbors[tile * 6 + citySide]
            layouts[center] = layoutOf(center) * 31 + builder.outskirts.size + 1
        }
        yield(null)
        with(builder) { surroundings(city, grid.neighbors[tile * 6 + citySide], (citySide + 3) % 6, ::isFree) { works.taken.add(it) } }
    }

    /** By tile, the quays of its city */
    private val waterfronts = HashMap<Int, Waterfront>()
    /** Whether a place, from the middle of a town, is within its walls or in them, or among its houses if it has none. Not known, and so not, before the town has been built. */
    fun isInTown(tile: Int, localX: Float, localZ: Float): Boolean {
        val town = towns[tile]?.second ?: return false
        town.ring?.let { return it.outside(localX, localZ) < 0.065f }
        for (k in -1 until 6) {
            val there = if (k < 0) tile else grid.neighbors[tile * 6 + k]
            val houses = suburbs[there] ?: continue
            val x = localX + grid.x[tile] - grid.wrapNear(grid.x[there], grid.x[tile])
            val z = localZ + grid.z[tile] - grid.z[there]
            if (houses.any { kotlin.math.hypot(it[0] - x, it[1] - z) < 0.115f }) return true
        }
        return kotlin.math.hypot(localX, localZ) < town.plan.reach(kotlin.math.atan2(localZ, localX)) + 0.02f || town.plan.lots.any { it.box.touches(localX, localZ, 0.05f) }
    }

    /** How far a town without walls reaches from its middle in a direction, as an angle from x to z. Nothing if it has walls or has not been built. */
    fun reachOf(tile: Int, angle: Float): Float? = towns[tile]?.second?.let { if (it.isWalled) null else it.plan.reach(angle) }

    /** Height of the quay at a place, or no number if there is none. They reach over the edge of the city's own tile. */
    fun quayAt(tile: Int, x: Float, z: Float): Float {
        if (waterfronts.isEmpty() || tile < 0) return Float.NaN
        for (k in -1 until 6) {
            val city = if (k < 0) tile else grid.neighbors[tile * 6 + k]
            val front = waterfronts[city] ?: continue
            val height = front.heightAt(grid.wrapNear(x, grid.x[city]) - grid.x[city], z - grid.z[city])
            if (!height.isNaN()) return height
        }
        return Float.NaN
    }

    /** By tile, a number that changes whenever its city is laid out anew. Unlike [towns] it is never given up. */
    private val layouts = HashMap<Int, Int>()
    /** By tile, houses of a town next to it that stand there, see [CityBuilder.outskirts] */
    private val suburbs = HashMap<Int, List<FloatArray>>()
    fun layoutOf(tile: Int) = layouts[tile] ?: 0

    /** By tile, how its city is laid out. The one used longest ago comes first. */
    private val towns = LinkedHashMap<Int, Pair<Int, CityBuilder.Town>>(16, 0.75f, true)

    /** How the city on a tile is laid out. Worked out by whoever comes first, the city itself or those who live around it. */
    private suspend fun SequenceScope<ChunkScenery?>.townOn(view: TileView): CityBuilder.Town {
        val center = grid.indexOf(view)
        val city = view.owningCity()!!
        val railSides = (0 until 6).filter { ways.isRail(center, it) }
        val key = (((CityBuilder.signature(city) * 31 + ways.links(center)) * 31 + conditionOf(center).hashCode()) * 31 + wishOf(center).hashCode()) * 31 + field.versionAt(center)
        towns[center]?.let { (last, town) -> if (last == key) return town }
        // With a place and chances of its own, so that it is the same whoever asks
        val place = Site(grid, field).also { it.moveTo(center) }
        val town = with(CityBuilder(place, props, buildings, ground, null, conditionOf(center), wishOf(center))) { layOut(city, (0 until 6).filter { ways.isRoad(center, it) || it in railSides }, railSides) }
        towns[center] = key to town
        layouts[center] = key
        if (towns.size > MOST_TOWNS) towns.remove(towns.keys.first())
        return town
    }

    /** What stands alone on a tile with ground of its own, such as a wonder outside of its city: trees, fields and roads keep off it, see [Ground]. To be set before anything is built. */
    var groundOf: (tile: Int) -> Ground?
        get() = ways.groundOf
        set(value) { ways.groundOf = value }

    /** What is to be kept free on a tile: the walls of a town next to it, and the ways through this tile and those around it */
    private suspend fun SequenceScope<ChunkScenery?>.clearingOn(view: TileView): Clearing {
        val index = grid.indexOf(view)
        val clearing = Clearing()
        for (strand in ways.strands(index)) clearing.add(strand, 0f, 0f)
        groundOf(index)?.let { clearing.add(it.x, it.z, it.radius) }
        ways.station(index)?.let { s -> for (i in -1..1) clearing.add(s.x + cos(s.turn) * 0.11f * i, s.z - sin(s.turn) * 0.11f * i, 0.10f) }
        for (k in 0 until 6) {
            val beside = neighborView(view, k) ?: continue
            val there = grid.indexOf(beside)
            groundOf(there)?.let { clearing.add(it.x + HexGrid3D.NEIGHBOR_X[k], it.z + HexGrid3D.NEIGHBOR_Z[k], it.radius) }
            if (beside.isCityCenter()) {
                for (strand in ways.beds(there)) clearing.add(strand, HexGrid3D.NEIGHBOR_X[k], HexGrid3D.NEIGHBOR_Z[k])
                if (CityBuilder.isWalled(beside.owningCity()!!)) townOn(beside).ring?.let { clearing.add(it, HexGrid3D.NEIGHBOR_X[k], HexGrid3D.NEIGHBOR_Z[k]) }
            }
            else for (strand in ways.strands(there)) clearing.add(strand, HexGrid3D.NEIGHBOR_X[k], HexGrid3D.NEIGHBOR_Z[k])
        }
        return clearing
    }

    /** What goes on here by itself, see [Atmosphere]. Not everywhere, or it would be a show. */
    private fun stir(view: TileView, improvement: String?, resource: String?) {
        if (view.naturalWonder != null) {
            when (view.naturalWonder) {
                "Old Faithful" -> Stirring.Kind.Geyser
                "Krakatoa" -> Stirring.Kind.Volcano
                "Sri Pada" -> Stirring.Kind.Mist
                "Fountain of Youth" -> Stirring.Kind.Spring
                "Great Barrier Reef" -> Stirring.Kind.Reef
                else -> null
            }?.let { stirrings.add(Stirring(tile, it)) }
            return
        }
        val chance = Noise3D.hash(tile, 3, 790)
        val features = features(view)
        val kind = when {
            TerrainField.FALLOUT in features -> if (field.isGroundZero(grid.indexOf(view))) Stirring.Kind.GroundZero else Stirring.Kind.Fallout
            resource == "Fish" -> Stirring.Kind.Fish
            resource == "Whales" -> Stirring.Kind.Whale
            !view.isLand -> if (chance < 0.14f && !field.isOpenSea(tile) && Constants.ice !in features) Stirring.Kind.Gulls else null
            TerrainField.MARSH in features -> Stirring.Kind.Mist
            Constants.jungle in features -> if (chance < 0.6f) Stirring.Kind.HighMist else null
            Constants.forest in features -> if (chance < 0.16f) Stirring.Kind.Songbirds else null
            view.baseTerrain == Constants.snow -> if (chance < 0.6f) Stirring.Kind.Snow else null
            view.baseTerrain == Constants.tundra -> if (chance < 0.25f) Stirring.Kind.Snow else null
            view.baseTerrain == Constants.desert && features.isEmpty() && improvement == null -> if (chance < 0.16f) Stirring.Kind.DustDevil else null
            else -> null
        }
        if (kind != null) stirrings.add(Stirring(tile, kind))
        if (improvement == null && resource == null && view.roadStatus == RoadStatus.None) coldLife(view)?.let { herds.add(Herd(tile, it)) }
    }

    /** Who lives in the snow, here and there */
    private fun coldLife(view: TileView): Species? {
        val chance = Noise3D.hash(tile, 5, 791)
        val features = features(view)
        return when {
            TerrainField.FALLOUT in features -> null
            Constants.ice in features -> if (chance < 0.22f) Species.Seals else null
            Constants.forest in features || Constants.hill in features -> null
            view.baseTerrain == Constants.tundra -> if (chance < 0.13f) Species.Reindeer else if (chance > 0.95f) Species.ArcticFox else null
            view.baseTerrain == Constants.snow -> if (chance < 0.10f) Species.ArcticFox else if (chance > 0.95f) Species.Reindeer else null
            else -> null
        }
    }

    private fun addSprite(location: String, scale: Float) =
        sprites.addTileImage(location, grid.x[tile], field.groundHeight(tile, sample), grid.z[tile], scale, up = 0.05f, towardsEye = 0.9f)

    private fun ground(localX: Float, localZ: Float) = site.ground(localX, localZ)
    private inline fun at(localX: Float, localZ: Float, action: (x: Float, y: Float, z: Float) -> Unit) = site.at(localX, localZ, action = action)
    private fun angle() = site.angle()
    private inline fun scatter(count: Int, innerRadius: Float, action: (localX: Float, localZ: Float) -> Unit) = site.scatter(count, innerRadius, action = action)

    //region Nature

    /** @return false if there is no low-poly version */
    private fun addResource(name: String): Boolean {
        Species.of(name)?.let {
            herds.add(Herd(tile, it))
            return true
        }
        when (name) {
            "Stone" -> outcrop(6, Flora.STONE, null)
            "Marble" -> marble()
            "Iron" -> outcrop(5, Paint(0.42f, 0.36f, 0.33f), Paint(0.62f, 0.31f, 0.20f))
            "Coal" -> outcrop(6, Paint(0.34f, 0.33f, 0.32f), Paint(0.09f, 0.09f, 0.10f))
            "Copper" -> outcrop(5, Paint(0.50f, 0.45f, 0.40f), Paint(0.36f, 0.52f, 0.42f), Paint(0.80f, 0.45f, 0.25f))
            "Gold Ore" -> outcrop(5, Paint(0.58f, 0.55f, 0.51f), Paint(0.95f, 0.74f, 0.22f), Paint(1f, 0.80f, 0.26f))
            "Silver" -> outcrop(5, Paint(0.44f, 0.44f, 0.46f), Paint(0.86f, 0.89f, 0.94f), Paint(0.90f, 0.93f, 0.97f))
            "Gems" -> gems()
            "Salt" -> salt()
            "Aluminum" -> outcrop(5, Paint(0.66f, 0.42f, 0.30f), Paint(0.80f, 0.62f, 0.50f))
            "Wheat" -> wildCorn()
            "Sugar" -> canes()
            "Cotton" -> shrubs(16, Paint(0.30f, 0.40f, 0.18f, 0.7f, isLeafy = true), Paint(0.96f, 0.95f, 0.92f))
            "Dyes" -> shrubs(16, Paint(0.27f, 0.41f, 0.20f, 0.7f, isLeafy = true), Paint(0.50f, 0.22f, 0.66f))
            "Spices" -> shrubs(16, Paint(0.24f, 0.40f, 0.16f, 0.7f, isLeafy = true), Paint(0.84f, 0.26f, 0.12f))
            "Wine" -> shrubs(18, Paint(0.36f, 0.46f, 0.18f, 0.7f, isLeafy = true), Paint(0.36f, 0.16f, 0.38f))
            "Silk" -> shrubs(12, Paint(0.40f, 0.55f, 0.22f, 0.7f, isLeafy = true), Paint(0.95f, 0.92f, 0.80f), size = 0.100f)
            "Incense" -> shrubs(11, Paint(0.46f, 0.50f, 0.30f, 0.7f, isLeafy = true), Paint(0.88f, 0.66f, 0.30f), size = 0.100f)
            "Bananas", "Citrus" -> scatter(6, 0.5f) { localX, localZ ->
                at(localX, localZ) { x, y, z ->
                    if (name == "Bananas") props.palm(x, y, z, 0.36f, angle())
                    else props.broadleaf(x, y, z, 0.30f, Paint(0.80f, 0.56f, 0.16f, 0.5f, isLeafy = true), angle(), random)
                }
            }
            "Fish" -> afloat(5) { x, z -> fish(x, z, 0.11f, Paint(0.60f, 0.70f, 0.74f)) }
            "Crab" -> afloat(4) { x, z -> props.blob(x, -0.03f, z, 0.055f, 0.07f, 6, Paint(0.80f, 0.32f, 0.18f)) }
            "Whales" -> afloat(2) { x, z -> props.whale(x, z, site.between(0.46f, 0.60f), site.between(-0.6f, 0.6f), Paint(0.20f, 0.26f, 0.33f)) }
            "Pearls" -> afloat(5) { x, z -> props.blob(x, -0.02f, z, 0.045f, 0.06f, 6, Paint(0.96f, 0.93f, 0.92f)) }
            "Cocoa" -> scatter(7, 0.5f) { localX, localZ ->
                at(localX, localZ) { x, y, z ->
                    props.broadleaf(x, y, z, 0.28f, Flora.JUNGLE_LIGHT, angle(), random)
                    for (i in 0..2) details.blob(x + cos(i * 2.1f) * 0.06f, y + 0.07f, z + 0.03f + sin(i * 2.1f) * 0.05f, 0.016f, 0.045f, 5, Paint(0.66f, 0.34f, 0.14f))
                }
            }
            "Oil" -> oilSeep()
            "Uranium" -> {
                outcrop(4, Paint(0.36f, 0.38f, 0.34f), null)
                scatter(7, 0.42f) { localX, localZ ->
                    at(localX * 0.85f, localZ * 0.85f) { x, y, z ->
                        for (i in 0..1) props.cone(x + i * 0.04f, y - 0.01f, z, 0.026f, 0.006f, site.between(0.08f, 0.15f), 5, Paint(0.52f, 0.92f, 0.28f), 0.3f, i.toFloat())
                    }
                }
            }
            else -> return false
        }
        return true
    }

    private inline fun afloat(count: Int, action: (x: Float, z: Float) -> Unit) = scatter(count, 0.3f) { localX, localZ ->
        action(grid.x[tile] + localX * 0.7f, grid.z[tile] + localZ * 0.7f)
    }

    /** A back and a tail fin breaking the surface */
    private fun fish(x: Float, z: Float, size: Float, paint: Paint) {
        val turn = random.nextFloat() - 0.5f
        props.blob(x, -size * 0.25f, z, size * 0.42f, size * 0.55f, 6, paint)
        props.blob(x - cos(turn) * size * 0.45f, -size * 0.25f, z + sin(turn) * size * 0.45f, size * 0.24f, size * 0.42f, 5, paint.shade(0.95f))
        props.cone(x - cos(turn) * size * 0.95f, -0.01f, z + sin(turn) * size * 0.95f, size * 0.05f, size * 0.17f, size * 0.36f, 3, paint.shade(0.85f), 0.3f, turn)
    }

    /** Rock coming to the surface: large pieces with smaller ones broken off them
     *  @param veins What people come for, in some of the faces
     *  @param nuggets The same, lying about in lumps */
    private fun outcrop(count: Int, paint: Paint, veins: Paint?, nuggets: Paint? = null) = scatter(count, 0.42f) { localX, localZ ->
        at(localX * 0.85f, localZ * 0.85f) { x, y, z ->
            val size = site.between(0.13f, 0.24f)
            props.rock(x, y, z, size, size * site.between(0.45f, 0.95f), paint.shade(site.between(0.88f, 1.12f)), random, veins)
            for (i in 0..1) {
                val turn = angle()
                val away = size * site.between(0.55f, 0.85f)
                details.rock(x + cos(turn) * away, y, z + sin(turn) * away, size * site.between(0.25f, 0.42f), size * 0.25f, if (nuggets != null && i == 0) nuggets else paint, random)
            }
        }
    }

    /** Pale blocks, some of them already squared */
    private fun marble() {
        val paint = Paint(0.94f, 0.93f, 0.90f)
        outcrop(3, paint, Paint(0.80f, 0.80f, 0.80f))
        scatter(4, 0.45f) { localX, localZ ->
            at(localX * 0.8f, localZ * 0.8f) { x, y, z ->
                val turn = angle()
                props.box(x, y - 0.02f, z, 0.15f, 0.09f, 0.09f, turn, paint.shade(0.92f), paint)
                if (site.chance(0.5f)) props.box(x + 0.02f, y + 0.07f, z, 0.11f, 0.06f, 0.08f, turn + 0.3f, paint.shade(0.95f), paint)
            }
        }
    }

    /** Clusters of crystals growing out of dark rock, each cluster in the colour of one stone */
    private fun gems() {
        var next = random.nextInt(GEMS.size)
        scatter(5, 0.42f) { localX, localZ ->
            at(localX * 0.85f, localZ * 0.85f) { x, y, z ->
                props.rock(x, y, z, site.between(0.15f, 0.20f), 0.055f, Paint(0.34f, 0.32f, 0.33f), random)
                val paint = GEMS[next++ % GEMS.size]
                val turn = angle()
                for (i in 0 until 4) {
                    val direction = turn + i * 1.9f
                    val lean = if (i == 0) 0.06f else site.between(0.35f, 0.65f)
                    val away = if (i == 0) 0f else 0.028f
                    props.crystal(x + cos(direction) * away, y + 0.02f, z + sin(direction) * away, site.between(0.017f, 0.027f), if (i == 0) 0.17f else site.between(0.08f, 0.13f), cos(direction) * lean, sin(direction) * lean, paint)
                }
            }
        }
    }

    /** A white crust on the ground, and what has been raked into heaps */
    private fun salt() {
        val white = Paint(0.95f, 0.94f, 0.92f)
        // One pan with a rim of mud: loose white patches would be taken for frost
        val pans = if (field.isWater(tile)) 0 else 3
        for (i in 0 until pans) {
            val turn = i * 2.1f + tile
            val panX = cos(turn) * 0.24f
            val panZ = sin(turn) * 0.20f + 0.05f
            stain(panX, panZ, 0.40f, 0.44f, 0.35f, 0.25f, 0.55f)
        }
        for (i in 0 until pans) {
            val turn = i * 2.1f + tile
            stain(cos(turn) * 0.24f, sin(turn) * 0.20f + 0.05f, 0.29f, 0.90f, 0.87f, 0.83f, 0.80f)
        }
        scatter(7, 0.12f) { localX, localZ ->
            at(localX * 0.42f, localZ * 0.38f + 0.05f) { x, y, z ->
                val radius = site.between(0.045f, 0.07f)
                props.cast(x, z, radius, radius)
                props.cone(x, y - 0.01f, z, radius, radius * 0.12f, radius * 1.15f, 7, white, 0.6f, angle())
            }
        }
        scatter(8, 0.62f) { localX, localZ -> at(localX * 0.62f, localZ * 0.58f) { x, y, z -> details.rock(x, y, z, site.between(0.04f, 0.08f), 0.03f, Paint(0.62f, 0.55f, 0.46f), random) } }
    }

    /** What a nuclear strike leaves on the ground: soot, drifts of pale ash, and here and there something that should not be touched */
    private fun ashes(isGroundZero: Boolean) {
        scatter(9, 0f) { localX, localZ -> stain(localX, localZ, site.between(0.16f, 0.34f), 0.07f, 0.06f, 0.055f, 0.62f) }
        scatter(8, 0.15f) { localX, localZ -> stain(localX, localZ, site.between(0.10f, 0.24f), 0.50f, 0.49f, 0.46f, 0.42f) }
        scatter(5, 0.2f) { localX, localZ -> stain(localX, localZ, site.between(0.06f, 0.11f), 0.66f, 0.66f, 0.20f, 0.45f) }
        if (!isGroundZero) return
        stain(0f, 0f, 0.44f, 0.03f, 0.03f, 0.03f, 1f)
        stain(0f, 0.02f, 0.13f, 0.62f, 0.66f, 0.22f, 0.55f)
        for (i in 0 until 26) {
            val angle = i * 0.2417f + site.between(-0.08f, 0.08f)
            val away = site.between(0.52f, 0.70f)
            at(cos(angle) * away, sin(angle) * away) { x, y, z -> props.rock(x, y - 0.02f, z, site.between(0.06f, 0.14f), site.between(0.05f, 0.12f), Paint(0.34f, 0.32f, 0.29f).shade(site.between(0.7f, 1.3f)), random) }
        }
    }

    /** An irregular patch on the ground, soft at its edges */
    private fun stain(localX: Float, localZ: Float, radius: Float, r: Float, g: Float, b: Float, alpha: Float) {
        for (i in 0 until 3) {
            val turn = i * 2.1f + localX * 9f
            decals.blot(
                tile, localX + cos(turn) * radius * 0.28f, localZ + sin(turn) * radius * 0.22f, radius * (0.80f - 0.12f * i),
                MeshWriter.packBytes(r, g, b, alpha * 0.7f), MeshWriter.packBytes(r, g, b, 0f), random
            )
        }
    }

    /** Oil that has found its way up by itself: a dark pool with a shine on it, tar around it, stained ground, dead brush */
    private fun oilSeep() {
        if (field.isWater(tile)) {
            // A film on the sea, in all colours
            stain(0.05f, 0f, 0.55f, 0.10f, 0.09f, 0.14f, 0.40f)
            stain(-0.10f, 0.08f, 0.34f, 0.36f, 0.24f, 0.46f, 0.26f)
            stain(0.18f, -0.06f, 0.26f, 0.20f, 0.42f, 0.44f, 0.24f)
            stain(0.02f, 0.02f, 0.16f, 0.03f, 0.03f, 0.05f, 0.80f)
            return
        }
        val tar = Paint(0.075f, 0.065f, 0.07f)
        for (i in 0 until 3) {
            val turn = i * 2.2f + tile * 1.3f
            val away = if (i == 0) 0.10f else 0.42f
            val localX = cos(turn) * away
            val localZ = sin(turn) * away * 0.85f
            val radius = if (i == 0) 0.21f else site.between(0.09f, 0.13f)
            stain(localX, localZ, radius * 2.1f, 0.24f, 0.17f, 0.11f, 0.75f)
            stain(localX, localZ, radius * 1.35f, 0.10f, 0.08f, 0.07f, 0.90f)
            // The pool lies level in its hollow
            at(localX, localZ) { x, y, z ->
                val points = 11
                for (k in 0 until points) {
                    val around = 6.2832f * k / points + 0.3f * random.nextFloat()
                    val reach = radius * site.between(0.92f, 1.16f)
                    details.rock(x + cos(around) * reach, y - 0.004f, z + sin(around) * reach * 0.8f, site.between(0.028f, 0.055f), site.between(0.012f, 0.026f), if (k % 3 == 0) tar.shade(2.2f) else Paint(0.40f, 0.34f, 0.28f), random)
                }
                props.slick(x, y + 0.012f, z, radius, radius * 0.8f, random)
                // Gas comes up in slow bubbles
                for (k in 0 until 3) details.blob(x + site.between(-0.5f, 0.5f) * radius, y + 0.008f, z + site.between(-0.4f, 0.4f) * radius, 0.017f, 0.020f, 7, tar.shade(1.8f))
            }
        }
        scatter(7, 0.60f) { localX, localZ ->
            at(localX * 0.9f, localZ * 0.9f) { x, y, z ->
                for (k in 0 until 4) details.stem(x + site.between(-0.02f, 0.02f), y, z, site.between(0.05f, 0.09f), 0.007f, site.between(-0.05f, 0.05f), site.between(-0.03f, 0.03f), DEAD_BRUSH, DEAD_BRUSH.shade(1.2f))
            }
        }
    }

    /** Dry stalks or fallen leaves among plants. From afar they are what shows that something grows there. */
    private fun litter(localX: Float, localZ: Float, radius: Float, r: Float, g: Float, b: Float) {
        // Economy has paler ground, on which this would be a ring
        if (!isSparing) decals.blot(tile, localX, localZ, radius * 1.15f, MeshWriter.packBytes(r, g, b, 0.36f), MeshWriter.packBytes(r, g, b, 0f), random)
    }

    /** Near the middle plants sink out of the way of a unit, like the trees of a wood */
    private fun makesWay(localX: Float, localZ: Float, y: Float) = details.partFrom(y, sqrt(localX * localX + localZ * localZ) < Flora.PARTING_RADIUS)

    /** Ripe ears nodding on thin stems, in dense clumps */
    private fun wildCorn() = scatter(if (isSparing) 26 else 46, 0.05f) { localX, localZ ->
        val clumpX = localX * 0.9f
        val clumpZ = localZ * 0.9f
        at(clumpX, clumpZ) { x, y, z ->
            litter(clumpX, clumpZ, 0.13f, 0.72f, 0.60f, 0.28f)
            val gold = Paint(0.88f, 0.71f, 0.30f, 0.8f).shade(site.between(0.90f, 1.10f))
            val stems = if (isSparing) 9 else 13
            makesWay(clumpX, clumpZ, y)
            for (i in 0 until stems) {
                val turn = i * 2.4f + random.nextFloat()
                val away = 0.082f * sqrt((i + 0.5f) / stems)
                val lean = site.between(0.008f, 0.024f)
                details.stem(
                    x + cos(turn) * away, y, z + sin(turn) * away, site.between(0.062f, 0.090f), 0.009f, cos(turn) * lean, sin(turn) * lean * 0.6f,
                    WILD_FOOT, gold.shade(0.9f), gold.shade(1.08f), 0.040f, 0.023f
                )
            }
            details.partFrom(y, false)
        }
    }

    /** Thickets of tall jointed canes with long leaves hanging over */
    private fun canes() = scatter(if (isSparing) 18 else 32, 0.05f) { localX, localZ ->
        val clumpX = localX * 0.9f
        val clumpZ = localZ * 0.9f
        at(clumpX, clumpZ) { x, y, z ->
            litter(clumpX, clumpZ, 0.15f, 0.46f, 0.44f, 0.22f)
            props.cast(x, z, 0.08f, 0.15f)
            makesWay(clumpX, clumpZ, y)
            val leaf = Paint(0.50f, 0.68f, 0.28f, 1f).shade(site.between(0.88f, 1.12f))
            for (i in 0 until 7) {
                val turn = i * 2.4f + random.nextFloat() * 0.6f
                val away = 0.075f * sqrt((i + 0.5f) / 7)
                val atX = x + cos(turn) * away
                val atZ = z + sin(turn) * away
                val height = site.between(0.125f, 0.175f)
                details.stem(atX, y, atZ, height, 0.013f, cos(turn) * 0.012f, sin(turn) * 0.012f, CANE, CANE.towards(leaf, 0.3f))
                for (k in 0 until 4) {
                    val side = turn + k * 1.6f + random.nextFloat() * 0.5f
                    details.stem(
                        atX, y + height * (0.46f + 0.15f * k), atZ, site.between(0.036f, 0.056f), 0.015f, cos(side) * 0.062f, sin(side) * 0.045f,
                        leaf.shade(0.66f), leaf
                    )
                }
            }
            details.partFrom(y, false)
        }
    }

    /** Low bushes with flowers, bolls or berries on them */
    private fun shrubs(count: Int, leaves: Paint, fruit: Paint, size: Float = 0.078f) = scatter(if (isSparing) count else count * 3 / 2, 0.38f) { localX, localZ ->
        at(localX * 0.9f, localZ * 0.9f) { x, y, z ->
            val radius = size * site.between(0.8f, 1.2f)
            details.fruitBush(x, y, z, radius, leaves.shade(site.between(0.85f, 1.15f)), fruit)
        }
    }

    //endregion
    //region Improvements

    /** @return false if there is no model */
    private fun addImprovement(works: Works, name: String, view: TileView, resource: String?): Boolean {
        val improvement = view.getRuleset().tileImprovements[name] ?: return false
        if (improvement.isBarbarianCampEquivalent()) {
            works.encampment(landOf(view), shoreBeside())
            return true
        }
        if (improvement.isAncientRuinsEquivalent()) {
            works.ancientRuins(landOf(view), plantTree(view, ""))
            return true
        }
        val owner = view.getOwner()
        val culture = CityBuilder.cultureOf(owner?.civName)
        val tints = CityBuilder.usualTints(culture, owner?.let { Paint(it.getOuterColor()) } ?: Paint(0.8f, 0.8f, 0.8f), owner?.let { Paint(it.getInnerColor()) } ?: Paint(0.5f, 0.5f, 0.5f))
        // Burnt, and still smoking. As it is repaired, less and less of that is seen.
        val isInRepair = works.progress < 1f && isPillaged(view)
        if (isPillaged(view)) buildings.charring = if (isInRepair) 0.70f * (1 - works.progress) else 0.80f
        val isBuilt = works.build(name, resource, culture, Eras.shown(owner?.getEraNumber()), tints, view.baseTerrain == Constants.desert, isPillaged(view) && !isInRepair, plantTree(view, culture))
        buildings.charring = 0f
        if (works.paddocks.isNotEmpty() && works.progress >= 1f) Species.of(resource ?: "")?.let { herds.add(Herd(tile, it, works.paddocks)) }
        if (isBuilt && isPillaged(view) && !isInRepair) works.smolder(isBurning(view))
        return isBuilt
    }

    /** Something that is being built or repaired */
    private fun addProject(works: Works, name: String, progress: Float, before: String?, view: TileView, resource: String?) {
        works.progress = progress
        when {
            // What is left of it stands already
            name == Constants.repair -> if (before != null) {
                works.progress = 0.45f + 0.5f * progress
                addImprovement(works, before, view, resource)
            }
            name == RoadStatus.Road.name || name == RoadStatus.Railroad.name -> works.roadworks()
            name.startsWith(Constants.remove) -> return
            else -> addImprovement(works, name, view, resource)
        }
    }

    private fun plantTree(view: TileView, culture: String): (Float, Float, Float, Float) -> Unit = { x, y, z, size ->
        if (view.baseTerrain == Constants.desert || culture in PALM_COUNTRIES || Constants.jungle in view.terrainFeatures) props.palm(x, y, z, size * 1.3f, angle())
        else props.broadleaf(x, y, z, size, if (culture == "Mediterranean") Flora.OLIVE else Flora.OAK, angle(), random)
    }

    private fun landOf(view: TileView) = when {
        view.baseTerrain == Constants.desert -> Works.Land.Desert
        view.baseTerrain == Constants.tundra || view.baseTerrain == Constants.snow -> Works.Land.Cold
        Constants.jungle in view.terrainFeatures -> Works.Land.Jungle
        else -> Works.Land.Mild
    }

    /** The side on which this tile touches the sea, or -1. The viewer's side first: a boat behind a camp would not be seen. */
    private fun shoreBeside() = intArrayOf(4, 5, 3, 0, 2, 1).firstOrNull { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && field.isWater(it) } } ?: -1

    //endregion
    //region On the ground

    private fun isRoad(view: TileView?) = view != null && view.roadStatus != RoadStatus.None

    /** The middle of each road and track on a tile */
    private fun lanesThrough(index: Int): List<List<FloatArray>> = ways.strands(index).map { strand -> List(strand.size) { floatArrayOf(strand.x(it), strand.z(it)) } }

    private fun roads(view: TileView): Roads {
        anyView = view
        // As good as those who own the land could build it, or on nobody's land those who built it
        return Roads(ground, buildings, grid, ways, roadEra(view), roadCulture(view)).also {
            it.eraOf = { tile -> viewOf(tile)?.let(::roadEra) }
            it.cultureOf = { tile -> viewOf(tile)?.let(::roadCulture) }
        }
    }

    private fun roadCulture(view: TileView) = CityBuilder.cultureOf(view.getOwner()?.civName ?: grid.tileMap.tileList[grid.indexOf(view)].getRoadOwner()?.civName)

    /** See [CloseWays]: 0 if there are no ways on a tile, or nobody knows of them */
    fun waysKey(tile: Int): Int {
        val view = viewOf(tile) ?: return 0
        if (!view.isExplored() && !view.isForceVisible() || ways.links(tile) == 0 || ways.isBroken(tile)) return 0
        anyView = view
        val town = if (view.isCityCenter()) towns[tile]?.first ?: return 0 else 0
        // Whoever is on the other side of a bridge has a say in what its deck is like
        val bridges = (0 until 6).sumOf { k -> if (ways.bridge(tile, k) == null) 0 else (viewOf(grid.neighbors[tile * 6 + k])?.let { roadEra(it) * 31 + roadCulture(it).hashCode() } ?: 0) * (k + 7) }
        return (((((bridges * 31 + ways.keyOf(tile).hashCode()) * 31 + field.versionAt(tile)) * 31 + roadEra(view)) * 31 + town) * 31 + (0 until 6).sumOf { if (ways.isBroken(grid.neighbors[tile * 6 + it])) 1 shl it else 0 }) or 1
    }

    /** The ways of a tile as they are modelled for close views */
    fun modelWays(tile: Int, isSimple: Boolean): Pair<WayPieces, Sequence<Unit>>? {
        val view = viewOf(tile) ?: return null
        anyView = view
        val town = if (view.isCityCenter()) (towns[tile]?.second ?: return null) else null
        val pieces = WayPieces(grid.x[tile], grid.z[tile], isSimple)
        return pieces to roads(view).model(tile, TrackModel(pieces, roadEra(view)), pieces, town?.plan, town?.ring)
    }

    private fun roadEra(view: TileView) = roadEra(view, grid)

    private fun addBorders(view: TileView) {
        val owner = view.getOwner() ?: return
        borders.add(tile, owner.getOuterColor(), owner.getInnerColor(), decals)
    }

    //endregion

    companion object {
        /** Their plans are small, but a late game has a hundred */
        private const val MOST_TOWNS = 24

        /** Of those who keep the road on a tile */
        fun roadEra(view: TileView, grid: HexGrid3D): Int {
            view.getOwner()?.let { return Eras.shown(it.getEraNumber()) }
            return grid.tileMap.tileList[grid.indexOf(view)].getRoadOwner()?.let { Eras.shown(it.getEraNumber()) } ?: 4
        }

        /** Null: nobody has been there */
        fun kindOf(view: TileView?) = when {
            view == null || !view.isExplored() && !view.isForceVisible() -> WayKind.None
            view.isCityCenter() -> WayKind.City
            view.roadStatus == RoadStatus.Railroad -> WayKind.Rail
            view.roadStatus == RoadStatus.Road -> WayKind.Road
            else -> WayKind.None
        }

        /** In which a building site is seen to grow */
        private const val STEPS = 6
        private val DEAD_BRUSH = Paint(0.40f, 0.33f, 0.24f)
        private val WILD_FOOT = Paint(0.52f, 0.54f, 0.24f)
        private val CANE = Paint(0.62f, 0.60f, 0.34f, 0.4f)
        /** Ruby, sapphire, emerald, amethyst */
        private val GEMS = arrayOf(Paint(0.80f, 0.14f, 0.22f), Paint(0.18f, 0.36f, 0.86f), Paint(0.12f, 0.66f, 0.36f), Paint(0.58f, 0.28f, 0.82f))
        /** Improvements on whose edges the fields of a neighbour may lie */
        private val PALM_COUNTRIES = setOf("Egypt", "NearEast", "Oceania")
        private val TILLED = setOf("Farm", "Plantation", "Terrace farm", "Polder")
        private val FIELDS = setOf("Farm", "Pasture", "Plantation", "Camp")
    }
}
