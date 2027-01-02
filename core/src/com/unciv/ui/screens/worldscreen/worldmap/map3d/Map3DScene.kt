package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.DrawStages.Stage
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.graphics.glutils.FrameBuffer
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.utils.Disposable
import com.unciv.Constants
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.logic.trade.TradeOfferType
import com.unciv.models.metadata.GameSettings
import com.unciv.ui.components.tilegroups.TileSetStrings
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Eras
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityCondition
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CloseWays
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Fumes
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Movers
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Earthworks
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Materials
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefabs
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Tints
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Traffic
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.WayKind
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Ways
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.BuildingBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Crowd
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.utils.Log
import com.unciv.view.CivView
import com.unciv.view.TileView
import kotlin.math.min
import kotlin.math.abs
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.PI
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.round
import kotlin.math.sign
import kotlin.math.sqrt

/**
 *  The 3D world of one game, with everything it holds on the GPU.
 *
 *  A new WorldScreen is created every turn. The scene is kept across them through [obtain], so only what changed is rebuilt.
 */
internal class Map3DScene private constructor(
    private val key: String, gameInfo: GameInfo,
    /** Everything on the GPU that lives as long as the scene. Given from outside so that it can be freed if the constructor fails halfway. */
    private val owned: ArrayList<Disposable>
) : Disposable {
    private fun <T : Disposable> own(resource: T): T = resource.also { owned.add(it) }


    private class Chunk(val block: Int, val tiles: IntArray, val centerX: Float, val centerZ: Float, val halfWidth: Float, val halfDepth: Float) {
        /** How far beyond its edges its cities have built world wonders */
        var reach = 0f
        var ground: Mesh? = null
        /** How many hexagons of each kind are in it, see [TerrainChunkBuilder.Result] */
        var hexagons = IntArray(0)
        var mixedStart = IntArray(0)
        var scenery: ChunkScenery? = null
        var isGroundStale = true
        var isSceneryStale = true
        /** Its scenery has given up what is now to be seen again, for want of memory */
        var isIncomplete = false
        fun lacks() {
            isSceneryStale = true
            isIncomplete = true
        }
        /** So far behind the centre of the view that its buildings are no larger than all are from high above */
        var isDistant = false
        /** No larger than everything is in a coarse view: then its simple shapes will do, while the land before it still has all of them */
        var isSmall = false
        /** Its buildings are shown with all their details, see [chooseDetailed] */
        var isDetailed = false
        var wasDetailed = false
        /** How much of its buildings is drawn with details: 0 or 1, and between them for the moment one kind takes the other's place */
        var detail = 0f
        /** Number of the frame [detail] is from */
        var lastFaded = -2L
        val isFading get() = detail > 0f && detail < 1f
        /** The same for what grows on the ground, which can be made out a little longer */
        var isBare = false
        /** Without anything explored in or next to it, the blank paper of the backdrop looks the same */
        var isKnown = false
        /** Something new is being made for it. What is there is drawn until then. */
        var isInWork = false
        /** What is there stays, if there is anything, until the player has seen what destroys it */
        var isHeld = false
        val isStale get() = isUnchecked || isGroundStale || isSceneryStale || isInWork
        /** Of its [ground]: made for the view from afar */
        var isGroundFar = false
        /** The game has changed since it was last compared with what is shown here. That is done when it comes into view. */
        var isUnchecked = true
        /** 0 when its scenery has just been built for the first time, 1 half a second later. See u_rise in the shaders. */
        var rise = 1f
        /** Size of its meshes */
        var bytes = 0L
        /** Number of the last frame it was in view */
        var lastVisible = 0L

        fun free() {
            ground?.dispose()
            ground = null
            scenery?.dispose()
            scenery = null
            isGroundStale = true
            isSceneryStale = true
            bytes = 0L
        }
    }

    /** Whose triangles are being drawn */
    enum class Part(val label: String) {
        Ground("ground"), Plants("trees, wonders and other scenery"), Details("small things"), Animals("animals"), Roads("roads and fields"), Borders("borders and other marks on the ground"),
        Buildings("buildings"), Units("units"), Shadows("all of these again for the shadow map")
    }

    /** What the last frame cost */
    class Stats {
        var part = Part.Ground
        val trianglesOf = IntArray(Part.entries.size)
        val callsOf = IntArray(Part.entries.size)
        fun describe() = Part.entries.filter { trianglesOf[it.ordinal] > 0 }.joinToString { "${it.label} ${trianglesOf[it.ordinal]} in ${callsOf[it.ordinal]}" }
        var drawCalls = 0
        var triangles = 0
        var vertices = 0
        var chunks = 0
        var staleChunks = 0
        /** Time the last frame has spent on building */
        var buildNanos = 0L
        override fun toString() = "$drawCalls draw calls, $triangles triangles, $vertices vertices, $chunks chunks ($staleChunks to build)"
    }

    val grid = HexGrid3D(gameInfo.tileMap)
    val field = TerrainField(grid)
    val stats = Stats()
    val models = own(UnitModels())
    /** Units seen from farther away; refilled by the view */
    val crowd = own(Crowd())
    /** Units and markers; refilled by the view */
    val sprites = own(BillboardBatch(isRefilled = true))
    /** Of the chosen tile and unit, targets and paths; refilled with the sprites */
    val outlines = own(Outlines())
    val shadows = own(BillboardBatch(isRefilled = true))
    /** Filled by the view */
    val markers = own(MapMarkers(grid, field))
    /** Filled by the view */
    val yields = own(MapYields(grid, field))
    /** While weapons fly, the map is about them */
    var isRangeHidden = false
    val ranges = own(RangeRings(grid, field))
    private val fauna = own(Fauna(grid, field))
    val fieldWorks = own(FieldWorks(grid, field))
    private val movers = own(Movers())
    private val atmosphere = own(Atmosphere(grid, field))
    private val fumes = own(Fumes())
    private val landmarks = own(Landmarks(grid, field))
    private val monuments = own(Monuments())
    private val ways = Ways(grid, field, { field.held.isRoadPillaged(grid.tileMap.tileList[it]) }, { TileDecorator.roadEra(tileViews[it], grid) == 0 },
        { tile -> tileViews[tile].owningCity()?.let { CityBuilder.isWalled(it) } == true }) { if (fog.isExplored(it)) TileDecorator.kindOf(tileViews[it]) else WayKind.None }
    private val earthworks = Earthworks(grid)
    private val traffic = Traffic(grid)
    val hasShadowMap get() = shadowMap != null
    private val visibleHerds = ArrayList<Herd>()
    private val herdOffsets = com.badlogic.gdx.utils.FloatArray()

    // Before all that depends on it
    private var quality = UncivGame.Current.settings.map3dQuality
    // Before anything is built, and only once the quality is known
    init { Monument.switch(!isEconomical()) }
    private var groundBuilder = createGroundBuilder()
    /** A quarter of the points, the same as [groundBuilder] uses for coarse views */
    private val farGroundBuilder = TerrainChunkBuilder(grid, field, detail = 4, isPlain = true)
    private fun createGroundBuilder() = TerrainChunkBuilder(grid, field, detail = if (isEconomical()) 6 else 8)
    /** Which world wonders stand outside of their cities */
    private val wonderSites = WonderSites(grid)
    private val decorator = TileDecorator(grid, field, ways).apply {
        conditionOf = { conditions[it] ?: CityCondition.FINE }
        wishOf = { wishes[it] }
        wonderSites = this@Map3DScene.wonderSites
        groundOf = { wonderSites.on(it)?.ground }
    }
    private var shadowMap: ShadowMap? = (if (quality == GameSettings.Map3DQuality.Full) ShadowMap.createOrNull() else null)?.let { own(it) }
    /** Base colours and relief of buildings, if they are drawn with physical materials */
    private var materials: List<Texture>? = null
    /** Before any building is made or any shader of one. */
    private fun loadMaterials() {
        Materials.update()
        if (Materials.isOn) materials = Materials.loadTextures()?.onEach { own(it) }
        if (materials == null) Materials.update() // They were refused: everything as before
    }
    init { loadMaterials() }
    private var shaders = own(Map3DShaders(isEconomical(), shadowMap != null, materials != null))
    private val fog = own(FogTexture(grid))
    val paint = own(TilePaintTexture(grid))
    private val landPicture = own(LandPicture(field, grid, fog))
    /** 0 to 1, how much of the nations' colours lies on their land while [TilePaintTexture.isPolitical] */
    var politicalStrength = 0f
    private val shadowMask = own(ShadowMask(grid)).apply { isContactOnly = shadowMap != null }
    /** Movement and attack arrows; refilled by the view */
    val arrows = own(ArrowBuilder(field, grid))
    private val detail = own(GeneratedTextures.createDetail())
    /** Made by tools/terrain3d. Not needed in Economy quality. */
    private var groundTextures: List<Texture> = emptyList()
    private fun loadGround() = listOf(MapPreloader.GROUND, MapPreloader.WATER).map { name ->
        own(MapPreloader.texture(name)).apply {
            setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
            setWrap(Texture.TextureWrap.Repeat, Texture.TextureWrap.Repeat)
        }
    }
    private val trees = own(MapPreloader.texture(MapPreloader.TREES)).apply {
        setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
        setWrap(Texture.TextureWrap.Repeat, Texture.TextureWrap.Repeat)
    }
    private var buildingAtlas: Texture? = null
    init { loadBuildingAtlas() }
    /** Base colours of the materials, or the old atlas: never both */
    private fun loadBuildingAtlas() {
        buildingAtlas = materials?.get(0) ?: if (!Gdx.files.internal(BuildingShader.ATLAS).exists()) null else own(MapPreloader.texture(BuildingShader.ATLAS)).apply {
            setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
            setWrap(Texture.TextureWrap.Repeat, Texture.TextureWrap.ClampToEdge)
        }
    }
    /** For shadows and dust */
    private val effects = own(GeneratedTextures.createEffects())
    val softSpot = effects.dot
    /** For smoke, fire and the dust of explosions */
    val puff = effects.puff
    val shell = effects.shell
    val flames = effects.flames
    val tread = effects.tread
    private val detailScaleX = GeneratedTextures.detailScaleX(grid.wrapWidth)

    /** Where each visible unit was last seen, by unit id, to notice when it moves */
    val unitTiles = HashMap<Int, Int>()

    /** Which way each unit faces, by unit id, in degrees */
    val headings = com.badlogic.gdx.utils.IntFloatMap()
    /** Where each unit looks at the moment, and how much white water is behind each ship */
    val facings = com.badlogic.gdx.utils.IntFloatMap()
    val wakes = com.badlogic.gdx.utils.IntFloatMap()
    /** How often each unit in view had been promoted when last seen, and which tiles had a city */
    val promotions = HashMap<Int, Int>()
    val cityTiles = HashSet<Int>()
    /** Left on the ground by fights and marches, oldest first */
    val traces = ArrayDeque<Trace>()

    private var lastViewer: String? = null
    private var lastTurn = 0

    private val chunks = ArrayList<Chunk>()
    private val chunkOfTile = IntArray(grid.size)
    private val scenerySignatures = IntArray(grid.size)
    private val backdrop = own(Mesh(false, 4, 6, MeshWriter.position())).apply { setIndices(shortArrayOf(0, 1, 2, 0, 2, 3)) }
    private val backdropVertices = FloatArray(12)
    private val screen = own(Mesh(true, 4, 6, MeshWriter.position())).apply {
        setVertices(floatArrayOf(-1f, -1f, 0f, 1f, -1f, 0f, 1f, 1f, 0f, -1f, 1f, 0f))
        setIndices(shortArrayOf(0, 1, 2, 0, 2, 3))
    }

    /** Fills the current viewport with what was drawn into a buffer of the same size, smoothing its edges */
    fun present(image: FrameBuffer) {
        val gl = Gdx.gl
        gl.glDisable(GL20.GL_BLEND)
        gl.glDisable(GL20.GL_DEPTH_TEST)
        image.colorBufferTexture.bind(0)
        val shader = if (DrawStages.skips(Stage.Smoothing)) shaders.copying else shaders.smoothing
        shader.bind()
        shader.set("u_texture", 0)
        shader.set("u_pixel", 1f / image.width, 1f / image.height)
        render(screen, shader, 0, 6)
    }

    private lateinit var tileViews: List<TileView>
    private lateinit var civView: CivView
    private lateinit var strings: TileSetStrings

    init {
        val groups = LinkedHashMap<Int, ArrayList<Int>>()
        for (i in 0 until grid.size)
            groups.getOrPut(grid.column[i] / CHUNK_TILES * 1000 + grid.row[i] / CHUNK_TILES) { ArrayList() }.add(i)
        for ((key, group) in groups) {
            val tiles = group.toIntArray()
            val centerX = (tiles.minOf { grid.x[it] } + tiles.maxOf { grid.x[it] }) / 2
            val centerZ = (tiles.minOf { grid.z[it] } + tiles.maxOf { grid.z[it] }) / 2
            for (tile in tiles) chunkOfTile[tile] = chunks.size
            chunks.add(Chunk(key / 1000 / BLOCK_CHUNKS * 1000 + key % 1000 / BLOCK_CHUNKS, tiles, centerX, centerZ, tiles.maxOf { grid.x[it] } - centerX + 1f + HexGrid3D.APRON, tiles.maxOf { grid.z[it] } - centerZ + 1f + HexGrid3D.APRON))
        }
    }

    /** Fits a whole number of times around a wrapping world */
    private val cloudFrequency = if (grid.wrapWidth == 0f) 0.36f else 2 * PI.toFloat() * max(1f, round(grid.wrapWidth * 0.36f / (2 * PI.toFloat()))) / grid.wrapWidth

    private fun isEconomical() = quality == GameSettings.Map3DQuality.Economy

    /** Brings the scene up to date with the game as [civView] knows it
     *  @param struck Tiles hit by strikes that the player has yet to see. They stay as they were.
     *  @param razed Those where the game no longer knows how it was. There nothing is built anew until then.
     *  @param sight Those the player has lost sight of in a way they have yet to see
     *  @param isRevealHeld What has come into sight is not to be seen yet either */
    fun update(gameInfo: GameInfo, tileViews: List<TileView>, civView: CivView, strings: TileSetStrings, heldHealth: (tile: Int) -> Int? = { null }, struck: Set<Int> = emptySet(), razed: Set<Int> = emptySet(), sight: Set<Int> = emptySet(), isRevealHeld: Boolean = false) {
        works.abandon()
        this.tileViews = tileViews
        this.civView = civView
        this.strings = strings
        val isOtherCopy = grid.tileMap !== gameInfo.tileMap
        grid.tileMap = gameInfo.tileMap
        // Seen by someone else, or in another save of the same game: then nobody has walked from where they were before
        val viewer = civView.getCiv().civID
        if (viewer != lastViewer || gameInfo.turns !in lastTurn..lastTurn + 1 || isOtherCopy && gameInfo.turns == lastTurn) {
            unitTiles.clear()
            headings.clear()
            facings.clear()
            wakes.clear()
            chronicle.forget()
            promotions.clear()
            cityTiles.clear()
            traces.clear()
        }
        val before = lastViewer
        lastViewer = viewer
        lastTurn = gameInfo.turns

        field.held.update(gameInfo.tileMap.tileList, struck)
        findWonderSites()
        field.refresh(gameInfo.tileMap.tileList, isFarmed = { tileViews[it.zeroBasedIndex].getShownImprovement() in FARMED }, ::markLandChanged) // The change also reaches into the neighbours
        refreshCities(heldHealth)
        news += chronicle.update(tileViews, civView, grid::indexOf)
        for (chunk in chunks) {
            chunk.isUnchecked = true
            chunk.isHeld = razed.isNotEmpty() && chunk.tiles.any { it in razed }
        }
        for (tile in field.held.released) chunks[chunkOfTile[tile]].let { if (it.scenery != null) it.lacks() }
        decorator.notePillaged(tileViews, gameInfo.turns, isFirstLook = viewer != before)
        decorator.workLength = gameInfo.speed.improvementBuildLengthModifier
        // Whoever plays now has not seen what the one before saw
        heldSight = if (viewer == before) sight else emptySet()
        this.isRevealHeld = isRevealHeld && viewer == before
        if (updateFog()) for (chunk in chunks) chunk.isKnown = chunk.tiles.any { tile ->
            fog.isExplored(tile) || (0 until 6).any { k -> grid.neighbors[tile * 6 + k].let { it >= 0 && fog.isExplored(it) } }
        }
        landmarks.update(tileViews, fog::isExplored)
        closeWays.refresh()
        ways.refresh()
        earthworks.update(ways, field, ::markStaleAround)
        fauna.forgetGround()
        updateTraffic()
    }

    /** As far as the player knows of the cities */
    private fun findWonderSites() {
        field.isLandform = wonderSites::isLandform
        wonderSites.update(grid.tileMap.tileList) { tile ->
            val view = tileViews[tile]
            val city = if (view.isExplored() || view.isForceVisible()) view.owningCity() else null
            if (city == null) emptyList()
            else {
                val isSeen = civView.isSpectator() || view.isForceVisible() || civView.canSeeTile(view)
                Wonders.allOf(city) + listOfNotNull(if (isSeen) CityCondition.of(city, city.getHealth()).work else conditions[tile]?.work)
            }
        }
        for (chunk in chunks) chunk.reach = chunk.tiles.maxOfOrNull { tile ->
            wonderSites.of(tile).maxOfOrNull { max(abs(grid.x[tile] + it.dx - chunk.centerX) - chunk.halfWidth, abs(grid.z[tile] + it.dz - chunk.centerZ) - chunk.halfDepth) + 1f } ?: 0f
        }?.coerceAtLeast(0f) ?: 0f
    }

    /** The city to which the world wonder on this tile belongs */
    fun cityOfWonderOn(tile: Int): Int? = wonderSites.on(tile)?.city

    /** Where a world wonder stands that is not in the city on this tile itself */
    fun wonderOutside(city: Int, wonder: String): WonderPlace? = wonderSites.of(city).firstOrNull { it.wonder == wonder }?.let { WonderPlace(it.tile, grid.x[city] + it.dx, grid.z[city] + it.dz, it.scale) }

    private var heldSight = emptySet<Int>()
    var isRevealHeld = false
        private set

    /** Lets the fog close over what is no longer in [sight]. See [update]. @return whether it did */
    fun holdSight(sight: Set<Int>): Boolean {
        if (sight == heldSight) return false
        heldSight = sight
        return updateFog()
    }

    private fun updateFog(): Boolean {
        val seesEverything = civView.isSpectator()
        return fog.update(
            isExplored = { tileViews[it].isForceVisible() || civView.hasExplored(tileViews[it]) },
            isVisible = { seesEverything || tileViews[it].isForceVisible() || civView.canSeeTile(tileViews[it]) },
            heldSight, isRevealHeld
        )
    }

    private fun markLandChanged(tile: Int) {
        landPicture.isStale = true
        markStaleAround(tile)
    }

    private fun markStaleAround(tile: Int) {
        markStale(tile)
        for (k in 0 until 6) grid.neighbors[tile * 6 + k].let { if (it >= 0) markStale(it) }
    }

    private val conditions = HashMap<Int, CityCondition>()
    private val chronicle = CityChronicle()
    /** What the player's cities have achieved, for the view to celebrate and remove */
    val news = ArrayList<CityNews>()

    /** How cities fare. Those out of sight stay as they were last seen. @param heldHealth That to show for now, while a blow has not landed yet */
    fun refreshCities(heldHealth: (tile: Int) -> Int?) {
        for ((tile, view) in tileViews.withIndex()) {
            if (field.held.isHeld(tile) && tile in conditions) continue
            if (!view.isCityCenter()) {
                if (conditions.isNotEmpty()) conditions.remove(tile)
                continue
            }
            if (!civView.isSpectator() && !view.isForceVisible() && !civView.canSeeTile(view)) continue
            val city = view.owningCity() ?: continue
            val known = CityCondition.of(city, heldHealth(tile) ?: city.getHealth())
            // Its people patch up the walls long before the land is clean again
            val condition = if (known.damage < AFTER_NUKE && field.isBesideFallout(tile)) known.copy(damage = AFTER_NUKE) else known
            if (conditions.put(tile, condition) != condition) chunks[chunkOfTile[tile]].isUnchecked = true
        }
    }

    /** What goes on in the cities in view: [action] gets each with the offset of the copy of the world it is in */
    fun forEachCityInView(action: (CityLife, Float) -> Unit) {
        for (i in visibleChunks.indices) visibleChunks[i].scenery?.cities?.let { cities -> for (k in cities.indices) action(cities[k], visibleOffsets[i]) }
    }

    /** Null if it has not been built yet */
    /** By the tile of the city: a building the player wants to see there, though it is not among those usually shown */
    private val wishes = HashMap<Int, String>()
    /** Has a building shown in its city from now on, at the cost of another one. @return `false` if there is nothing to be built anew */
    fun wish(tile: Int, building: String): Boolean {
        if (isDisposed || buildingPlaces(tile)?.containsKey(building) != false || !Wonders.canBeShown(building)) return false
        wishes[tile] = building
        chunks[chunkOfTile[tile]].isSceneryStale = true
        return true
    }

    /** Where buildings of the city that is drawn now stand, even if a new look for it is on its way */
    fun buildingPlaces(tile: Int) = lifeIn(tile)?.places
    /** See [CityLife.everything] */
    fun allThatStandsAt(tile: Int) = lifeIn(tile)?.everything
    /** Of a capital, once it has been built */
    fun palaceAt(tile: Int) = lifeIn(tile)?.palace
    private fun lifeIn(tile: Int) = chunks[chunkOfTile[tile]].scenery?.cities?.firstOrNull { it.tile == tile }
    fun cityAt(tile: Int) = tileViews[tile].takeIf { it.isCityCenter() }?.owningCity()
    fun cityLifeAt(tile: Int) = chunks[chunkOfTile[tile]].takeUnless { it.isUnchecked || it.isSceneryStale || it.isInWork }?.scenery?.cities?.firstOrNull { it.tile == tile }

    /** Also while the city is being rebuilt, or its smoke would jump */
    fun burntHousesAt(tile: Int): List<FloatArray> = chunks[chunkOfTile[tile]].scenery?.cities?.firstOrNull { it.tile == tile }?.burnt ?: emptyList()

    fun isInView(tile: Int) = fog.isInView(tile)

    /** Finds out whether anything on its tiles looks different now */
    private fun check(chunk: Chunk) {
        chunk.isUnchecked = false
        for (tile in chunk.tiles) {
            val signature = decorator.signature(tileViews[tile], civView)
            if (signature == scenerySignatures[tile]) continue
            scenerySignatures[tile] = signature
            chunk.isSceneryStale = true
        }
    }

    private fun markStale(tile: Int) {
        val chunk = chunks[chunkOfTile[tile]]
        chunk.isGroundStale = true
        chunk.isSceneryStale = true
    }

    fun isExplored(tile: Int) = fog.isExplored(tile)

    /** Height of the visible ground at a tile's centre. Unexplored land is flat. */
    fun groundHeight(tile: Int, sample: TerrainField.Sample) = if (fog.isExplored(tile)) field.groundHeight(tile, sample) else 0f

    private fun updateFauna(camera: Map3DCamera, time: Float, isCoarse: Boolean) {
        visibleHerds.clear()
        herdOffsets.clear()
        // Then the mesh stays while the map moves, and holds more than can be seen
        val isStanding = isCoarse || shaders.isEconomical
        // A few points each from there
        if (!isFarAway) for (i in visibleChunks.indices) visibleChunks[i].scenery?.herds?.let { herds ->
            for (k in herds.indices) {
                // A chunk is eight tiles wide, and much of one at the edge is out of view. Each animal is made anew in every frame.
                val herd = herds[k]
                if (!isStanding && !camera.isVisible(grid.x[herd.tile] + visibleOffsets[i], grid.z[herd.tile], 1.6f)) continue
                visibleHerds.add(herd)
                herdOffsets.add(visibleOffsets[i])
            }
        }
        fauna.update(visibleHerds, herdOffsets, time, isCalm = isCoarse || shaders.isEconomical, softSpot, fog)
    }

    /** The city whose wonder is looked at from close by, or -1. Its flags for a festival make way then. */
    var wonderTile = -1

    private fun updateMovers(camera: Map3DCamera, time: Float, isCoarse: Boolean, isFar: Boolean) {
        val isCalm = isCoarse || shaders.isEconomical
        movers.begin()
        // First what is large, in case there is no room for all: of people in the streets nobody misses a few
        traffic.advance(milliseconds = 3)
        if (!isCoarse && UncivGame.Current.settings.showPixelImprovements) traffic.show(movers, if (isCalm) 0f else time, camera.targetX, fog) { x, z, margin -> camera.isVisible(x, z, margin) }
        for (i in visibleChunks.indices) visibleChunks[i].scenery?.let { scenery ->
            for (k in scenery.movers.indices) scenery.movers[k].let { if (!(it.isFestive && it.tile == wonderTile) && camera.isVisible(grid.x[it.tile] + visibleOffsets[i], grid.z[it.tile], 1.6f)) movers.add(it, visibleOffsets[i]) }
        }
        movers.finish(time, isCalm, isFar, fog)
    }

    private fun updateFumes(time: Float, isCoarse: Boolean, isFar: Boolean) {
        fumes.begin()
        for (i in visibleChunks.indices) visibleChunks[i].scenery?.let { fumes.add(it.fumes, visibleOffsets[i]) }
        fumes.finish(time, isCoarse || shaders.isEconomical, isFar, fog, puff, softSpot, traffic)
    }

    /** Height of the roadway of a bridge at a place on a tile, for whoever goes over it, or no number if there is none */
    fun bridgeAt(tile: Int, x: Float, z: Float): Float {
        if (tile < 0 || !field.hasRiver(tile) || ways.kind(tile) == WayKind.None) return Float.NaN
        val localX = grid.wrapNear(x, grid.x[tile]) - grid.x[tile]
        val localZ = z - grid.z[tile]
        val strands = ways.strands(tile)
        var nearest = BRIDGE_REACH * BRIDGE_REACH
        var height = Float.NaN
        for (n in strands.indices) {
            val strand = strands[n]
            for (i in 1 until strand.size) {
                if (!strand.isOnBridge(i) || !strand.isOnBridge(i - 1)) continue
                val ax = strand.x(i - 1)
                val az = strand.z(i - 1)
                val dx = strand.x(i) - ax
                val dz = strand.z(i) - az
                val t = (((localX - ax) * dx + (localZ - az) * dz) / (dx * dx + dz * dz).coerceAtLeast(1e-6f)).coerceIn(0f, 1f)
                val awayX = localX - ax - dx * t
                val awayZ = localZ - az - dz * t
                val away = awayX * awayX + awayZ * awayZ
                if (away >= nearest) continue
                nearest = away
                height = mix(strand.y(i - 1), strand.y(i), t)
            }
        }
        // On the boards, not on the line they were measured along
        return height + DECK_LIFT
    }

    private fun updateTraffic() = traffic.update(ways, ::isNavigable, isBusy = { tileViews[it].getShownImprovement() != null }, trade = tradeOverseas()) { tile ->
        val view = tileViews[tile]
        val owner = view.getOwner()
        val city = view.owningCity()?.getCity()
        val canLand = city != null && city.isCoastal() && !city.isBlockaded()
        Traffic.Town(CityBuilder.cultureOf(owner?.civName), Eras.shown(owner?.getEraNumber()),
            port = if (canLand && city!!.containsBuildingUnique(UniqueType.ConnectTradeRoutes)) owner?.civID else null,
            roads = if (canLand && city!!.isCapital()) owner?.civID else null,
            flag = if (owner == null) Tints.PLAIN else Paint(1f, 1f, 1f).let { Tints(it, it, Paint(owner.getOuterColor()), Paint(owner.getInnerColor())) })
    }

    /** Whom the viewer sends goods to or gets some from. What others trade with each other is none of their business. */
    private fun tradeOverseas(): Traffic.Trade? {
        if (civView.isSpectator()) return null
        val viewer = civView.getCiv()
        val partners = viewer.diplomacy.values.filter { it.trades.any { trade -> (trade.ourOffers + trade.theirOffers).any { offer -> offer.type in GOODS } } }.map { it.otherCiv.civID }
        return if (partners.isEmpty()) null else Traffic.Trade(viewer.civID, partners.sorted())
    }

    /** Sea that we know of, without ice or reefs */
    private fun isNavigable(tile: Int) = field.isWater(tile) && fog.isExplored(tile) &&
        tileViews[tile].let { it.naturalWonder == null && Constants.ice !in it.terrainFeatures && TerrainField.ATOLL !in it.terrainFeatures }

    private fun updateAtmosphere(time: Float, isCalm: Boolean) {
        atmosphere.begin()
        for (i in visibleChunks.indices) visibleChunks[i].scenery?.let { atmosphere.add(it.stirrings, visibleOffsets[i]) }
        atmosphere.finish(time, isCalm || shaders.isEconomical, fog, softSpot)
    }

    private val partings = FloatArray(grid.size)
    /** Lets woods make way where units stand, and close again behind them.
     *  @param step How much of the change to make now, 1 for all of it
     *  @return whether there is more to do */
    fun partWoods(isOccupied: BooleanArray, step: Float): Boolean {
        var isMoving = false
        for (i in partings.indices) {
            val wanted = if (isOccupied[i]) 1f else 0f
            if (partings[i] == wanted) continue
            partings[i] = if (wanted > partings[i]) minOf(wanted, partings[i] + step) else maxOf(wanted, partings[i] - step)
            if (partings[i] != wanted) isMoving = true
            paint.setParting(i, partings[i])
        }
        return isMoving
    }

    /** How high whatever stands on a tile reaches at this place, for finding out what a finger points at */
    fun sceneryHeight(tile: Int, worldX: Float, worldZ: Float): Float {
        if (!fog.isExplored(tile)) return 0f
        val dx = grid.wrapNear(worldX, grid.x[tile]) - grid.x[tile]
        val dz = worldZ - grid.z[tile]
        return decorator.canopyHeight(tileViews[tile]) * smoothStep(1.0f, 0.8f, sqrt(dx * dx + dz * dz))
    }

    /** How much something above the ground is in the shadow of scenery */
    fun shadeAt(x: Float, above: Float, z: Float) = shadowMask.shadeAt(x, above, z)

    /** Everything the map is built of. */
    val works = BuildQueue()
    private var isWorkFar = false

    /** What was built for a closer look is good enough from afar too. If there is no room for it, see [makeRoom]; and the ground, of which only every
     *  other point is drawn in a coarse view, makes way for one that has no more than those. */
    private fun isGroundWanted(chunk: Chunk) = if (chunk.isHeld) chunk.ground == null else chunk.isGroundStale || (if (isCoarse) isCrowded && !chunk.isGroundFar else chunk.isGroundFar)
    /** Then the ground of those built for a closer look is made simpler too */
    private var isCrowded = false
    private fun isAnythingWanted(chunk: Chunk, isFarAway: Boolean) =
        if (isBuildingPaused || chunk.isHeld) chunk.ground == null || chunk.scenery == null else chunk.isStale || isGroundWanted(chunk) || (if (isFarAway) isCrowded && isLeftover(chunk) else chunk.scenery?.isFar == true)

    /** It has to be built again before it is seen from near, so the rest of what can only be seen from there is of no use */
    private fun isLeftover(chunk: Chunk) = chunk.scenery?.isOnlyDistant == true

    /** What this chunk needs next */
    private fun jobFor(chunk: Chunk, isFarAway: Boolean): BuildQueue.Job {
        if (chunk.isUnchecked) return CheckJob(chunk)
        isWorkFar = isFarAway
        return if (isGroundWanted(chunk)) GroundJob(chunk, isFar = isFarAway || isCoarse && isCrowded) else SceneryJob(chunk, isFarAway)
    }

    private inner class CheckJob(private val chunk: Chunk) : BuildQueue.Job {
        override fun step(): Boolean {
            check(chunk)
            return false
        }
        override fun abandon() {}
    }

    private inner class GroundJob(private val chunk: Chunk, private val isFar: Boolean) : BuildQueue.Job {
        private val steps = (if (isFar) farGroundBuilder else groundBuilder).work(chunk.tiles, isRough)

        init {
            chunk.isGroundStale = false
            chunk.isInWork = true
        }

        override fun step(): Boolean {
            val built = steps.next() ?: return true
            chunk.ground?.dispose()
            chunk.ground = built.mesh
            chunk.hexagons = built.hexagons
            chunk.mixedStart = built.mixedStart
            chunk.isGroundFar = isFar
            chunk.isInWork = false
            finish(chunk)
            return false
        }

        override fun abandon() {
            chunk.isInWork = false
            chunk.isGroundStale = true
        }
    }

    private inner class SceneryJob(private val chunk: Chunk, isFar: Boolean) : BuildQueue.Job {
        private val steps = decorator.work(chunk.tiles.map { tileViews[it] }, civView, strings, isFar, shadowMask, chunks.indexOf(chunk))

        init {
            // Whatever changes from now on asks for another one
            chunk.isSceneryStale = false
            chunk.isInWork = true
        }

        override fun step(): Boolean {
            val scenery = steps.next() ?: return true
            // Only what the player sees for the first time makes an entrance
            if (chunk.scenery == null) chunk.rise = 0f
            chunk.scenery?.dispose()
            chunk.scenery = scenery
            chunk.isIncomplete = false
            chunk.isInWork = false
            finish(chunk)
            return false
        }

        override fun abandon() {
            decorator.abandon()
            chunk.isInWork = false
            chunk.isSceneryStale = true
        }
    }

    /** Railways and roads with rails, sleepers and stones, for the tiles that are close by */
    private val closeWays = own(CloseWays(decorator::waysKey, decorator::modelWays))
    private val closeTiles = ArrayList<FloatArray>()

    /** Whether nobody should stand at a place in a city because trains pass or stop there */
    fun isOnRailway(city: Int, x: Float, z: Float) = ways.isOnRailway(city, x, z, 0.10f)

    /** @return whether there is more to come */
    private fun updateCloseWays(camera: Map3DCamera, zoom: Float, isOff: Boolean): Boolean {
        if (isOff || zoom * camera.sizeAt(camera.targetZ + camera.groundNear) < CLOSE_WAYS_FROM_ZOOM) {
            if (closeWays.bytes > 0L && (isCoarse || isFarAway || isEconomical())) closeWays.clear()
            closeWays.begin()
            return false
        }
        closeWays.begin()
        closeTiles.clear()
        for (i in visibleChunks.indices) {
            val chunk = visibleChunks[i]
            val offset = visibleOffsets[i]
            if (chunk.scenery == null || chunk.rise < 1f) continue
            for (tile in chunk.tiles) {
                val size = zoom * camera.sizeAt(grid.z[tile])
                if (size < CLOSE_WAYS_FROM_ZOOM || !camera.isVisible(grid.x[tile] + offset, grid.z[tile], 1f)) continue
                closeTiles.add(floatArrayOf(tile.toFloat(), offset, size, hypot(grid.x[tile] + offset - camera.targetX, grid.z[tile] - camera.targetZ)))
            }
        }
        closeTiles.sortBy { it[3] }
        val isFull = quality == GameSettings.Map3DQuality.Full
        var left = if (isFull) CLOSE_WAYS_TRIANGLES_FULL else CLOSE_WAYS_TRIANGLES
        for (it in closeTiles) left -= closeWays.want(it[0].toInt(), it[1], isFarther = !isFull || it[2] < CLOSEST_WAYS_FROM_ZOOM, left)
        // Whatever is missing altogether comes first
        return closeWays.update(System.nanoTime() + if (works.isBusy) 0L else if (isStill) BuildBudget.FILLING / 2 else BuildBudget.USUAL, Gdx.graphics.deltaTime)
    }

    private fun drawCloseWays(camera: Map3DCamera, time: Float) {
        if (closeWays.visible.isEmpty()) return
        stats.part = Part.Roads
        for (isFading in booleanArrayOf(false, true)) {
            if (closeWays.visible.none { it.shown < 1f == isFading }) continue
            val shader = begin(if (isFading) shaders.buildingFading ?: shaders.building else shaders.building, camera, time)
            shader.set("u_atlas", 5)
            shader.set("u_relief", 7)
            for (near in closeWays.visible) if (near.shown < 1f == isFading) {
                shader.set("u_offsetX", near.offset)
                shader.set("u_shadowShift", near.offset)
                if (isFading) shader.set("u_part", 0f, near.shown)
                for (mesh in near.meshes) render(mesh, shader, 0, mesh.numIndices)
            }
        }
    }

    private var hasNewLook = false
    private fun finish(chunk: Chunk) {
        hasNewLook = true
        fauna.forgetGround()
        chunk.bytes = (chunk.ground?.bytes ?: 0L) + (chunk.scenery?.bytes ?: 0L)
        makeRoom()
    }

    /** Chunks out of view are kept for when the player comes back, the longest unseen are given up first */
    private fun makeRoom() {
        if (meshBytes > MESH_BUDGET_BYTES) if (isFarAway) farMeshes.freeUnseen() else farMeshes.clear()
        // From near nobody sees how things look from afar
        if (!isCoarse) giveUpWhileFull({ !it.isDetailed }) { it.giveUpSimpleBuildings() }
        var total = meshBytes
        while (total > MESH_BUDGET_BYTES) {
            val oldest = chunks.filter { it.bytes > 0L && it.lastVisible < frame }.minByOrNull { it.lastVisible } ?: break
            total -= oldest.bytes
            oldest.free()
        }
        // All that is left is in view: a large map from high above. From there nobody sees details. No more than needed is given up, as it has to be built again on the way down.
        if (!isSeenFromAfar) return
        giveUpWhileFull({ it.isDetailed }) { it.giveUpDetails() }
        if (isCoarse) giveUpWhileFull { it.giveUpUndergrowth() }
        // The farthest first, as they are the last to be needed again
        for (chunk in chunks.filter { it.isDistant && it.lastVisible == frame }.sortedBy { it.centerZ }) {
            if (meshBytes <= MESH_BUDGET_BYTES) return
            giveUp(chunk) { it.giveUpFarBuildings() }
        }
        if (isFarAway) giveUpWhileFull { it.giveUpFarBuildings() }
    }

    private inline fun giveUpWhileFull(isKept: (Chunk) -> Boolean = { false }, action: (ChunkScenery) -> Unit) {
        if (meshBytes <= MESH_BUDGET_BYTES) return
        for (chunk in chunks) if (!isKept(chunk)) giveUp(chunk, action)
    }

    private inline fun giveUp(chunk: Chunk, action: (ChunkScenery) -> Unit) {
        val scenery = chunk.scenery ?: return
        action(scenery)
        chunk.bytes = (chunk.ground?.bytes ?: 0L) + scenery.bytes
    }

    private var isSeenFromAfar = false
    /** Whether something in view has turned out to be too simple for it, or gone, and has to be built again */
    val isAnythingLacking get() = visibleChunks.any { it.isSceneryStale || it.isGroundStale }
    private var isRoomDue = false

    /** Memory taken by all chunks on the GPU. libGDX keeps a copy of it outside of the GPU. */
    val meshBytes get() = chunks.sumOf { it.bytes } + farMeshes.bytes + landmarks.bytes + closeWays.bytes + monuments.meshBytes

    /** What [meshBytes] consists of, for the camera tool and for reports */
    fun describeMemory(): String {
        val scenery = chunks.mapNotNull { it.scenery }
        val parts = listOf(
            "ground" to chunks.sumOf { it.ground?.bytes ?: 0L }, "plants" to scenery.sumOf { it.props.sumOf { part -> part.mesh.bytes } }, "small things" to scenery.sumOf { it.details.sumOf { part -> part.mesh.bytes } },
            "roads and fields" to scenery.sumOf { it.pavements?.mesh?.bytes ?: 0L }, "borders" to scenery.sumOf { it.decals?.mesh?.bytes ?: 0L },
            "buildings from near" to scenery.sumOf { it.buildings.sumOf { mesh -> mesh.bytes } }, "from afar" to scenery.sumOf { if (it.areSimpleGone) 0L else it.buildingsFar.sumOf { mesh -> mesh.bytes } },
            "from high above" to scenery.sumOf { if (it.areSimpleGone) 0L else it.buildingsDistant.sumOf { mesh -> mesh.bytes } }, "blocks" to farMeshes.bytes, "modelled ways" to closeWays.bytes
        )
        return "${meshBytes / 1024} KB in ${chunks.count { it.bytes > 0L }} chunks, ${chunks.count { it.scenery?.isFar == true }} of them for the far view: " + parts.joinToString { "${it.first} ${it.second / 1024}" }
    }

    private val farMeshes = FarMeshes()

    /** @param aheadX,aheadZ Which way whoever sees them looks */
    private fun turnSheets(shader: ShaderProgram, aheadX: Float, aheadZ: Float) {
        val length = kotlin.math.sqrt(aheadX * aheadX + aheadZ * aheadZ)
        shader.set("u_sheetRight", -aheadZ / length, 0f, aheadX / length)
        shader.set("u_sheetUp", aheadX / length * PropBuilder.LEAN_BACK, PropBuilder.LEAN_UP, aheadZ / length * PropBuilder.LEAN_BACK)
    }

    /** Everything of one layer that is in view from high above */
    private fun renderFar(layer: FarMeshes.Layer, shader: ShaderProgram) {
        for (block in farMeshes.visibleBlocks) {
            fun shift(offset: Float) {
                shader.set("u_offsetX", offset)
                shader.set("u_shadowShift", offset)
            }
            if (block.isCurrent) for (offset in block.offsets) {
                shift(offset)
                block.meshes[layer.ordinal].forEachPart { render(it, shader, 0, it.numIndices) }
            } else for (i in block.visible.indices) {
                shift(block.visibleOffsets[i])
                FarMeshes.forEachPart(block.visible[i], layer) { mesh, first, count -> render(mesh, shader, first, count) }
            }
        }
    }

    /** With the next frame, as if something had moved */
    fun redrawShadows() { shadowMap?.invalidate() }

    private var isTrimmed = false

    /** Gives up what can be made again, for when another screen is shown for a while */
    private fun trim() {
        if (isDisposed || isTrimmed) return
        isTrimmed = true
        works.abandon()
        isOpening = true
        field.groundworks = null
        isSettling = true
        // The ArrayPool is kept: the next game needs it at once, and what RoboVM has taken for its heap it does not give back
        for (chunk in chunks) chunk.free()
        farMeshes.clear()
        closeWays.clear()
        landmarks.trim()
        monuments.trim()
        smallBuffer?.dispose()
        smallBuffer = null
        freeSpareBuffer()
        shadowMap?.free()
    }

    /** Nothing is marked on any tile */
    private val noPaint by lazy {
        val pixmap = Pixmap(1, 1, Pixmap.Format.RGBA8888) // Starts out with zeros
        isNoPaintUsed = true
        Texture(pixmap).also { pixmap.dispose() }
    }
    private var isNoPaintUsed = false

    private var smallBuffer: FrameBuffer? = null
    /** Buffer to draw the scene into at reduced resolution */
    fun obtainSmallBuffer(width: Int, height: Int): FrameBuffer {
        smallBuffer?.let { if (it.width == width && it.height == height) return it }
        val old = smallBuffer
        // If this fails, the old one is still there and freed with the scene
        return FrameBuffer(Pixmap.Format.RGBA8888, max(1, width), max(1, height), true).also {
            it.colorBufferTexture.setFilter(TextureFilter.Linear, TextureFilter.Linear)
            smallBuffer = it
            old?.dispose()
        }
    }

    private var spareBuffer: FrameBuffer? = null
    /** Another one like [obtainSmallBuffer], for [DrawStages.repeats] */
    fun obtainSpareBuffer(width: Int, height: Int): FrameBuffer {
        spareBuffer?.let { if (it.width == width && it.height == height) return it }
        freeSpareBuffer()
        return FrameBuffer(Pixmap.Format.RGBA8888, width, height, false).also { spareBuffer = it }
    }
    fun freeSpareBuffer() {
        spareBuffer?.dispose()
        spareBuffer = null
    }

    /** About how much graphics memory the textures and buffers of the 3D map take, without those the 2D map uses too */
    val textureBytes: Long get() {
        fun Texture.bytes(hasMipmaps: Boolean) = width * height * 4L * (if (hasMipmaps) 4 else 3) / 3
        fun buffer(width: Int, height: Int) = width * height * 8L // colour and depth
        return listOf(fog.texture, paint.texture, shadowMask.texture, effects.texture).sumOf { it.bytes(false) } +
            (groundTextures + listOfNotNull(buildingAtlas.takeIf { materials == null }, detail, trees)).sumOf { it.bytes(true) } + (if (materials != null) Materials.bytes else 0L) + monuments.textureBytes +
            (smallBuffer?.let { buffer(it.width, it.height) } ?: 0L) +
            (shadowMap?.takeIf { !it.isFreed }?.let { buffer(it.width.toInt(), it.height.toInt()) } ?: 0L)
    }

    /** As given to [prepare] */
    private var isFarAway = false
    private var isCoarse = false
    private var viewX = 0f
    private var viewY = 0f
    private var viewWidth = 1f
    private var viewHeight = 1f

    private val visibleChunks = ArrayList<Chunk>()
    private val visibleOffsets = ArrayList<Float>()

    /** Set by the camera tool in tests, for pictures of the land alone */
    internal var hidesBorders = false

    /**
     *  Draws into the current viewport, whose place in pixels must be given too.
     *  @param time Drives ambient animation; may stand still
     *  @param isBare Only the land and what is built on it: no borders, units, arrows, highlights or lens colours
     *  @param drawModels Draws the unit models with the given shader. `null` for a picture without units: then the [crowd] is left out, too, which is still there from the map
     */
    fun draw(camera: Map3DCamera, viewX: Float, viewY: Float, viewWidth: Float, viewHeight: Float, time: Float, isCoarse: Boolean, drawModels: ((ShaderProgram) -> Unit)?, isBare: Boolean = false, hasBorders: Boolean = !isBare, zoom: Float = 1f,
             /** What burns there, over all else, for a picture that is [isBare] */ fires: BillboardBatch? = null, soot: BillboardBatch? = null) {
        this.viewX = viewX
        this.viewY = viewY
        this.viewWidth = viewWidth
        this.viewHeight = viewHeight
        pixelAtOne = 2f / (camera.gdxCamera.projection.`val`[Matrix4.M11] * viewHeight)
        downwards = -camera.gdxCamera.direction.y
        // As for Map3DCamera.pointsPerUnit, a phone's points; not quite so many on a tablet, where they would be large
        pixelsPerPoint = (min(viewWidth, viewHeight) / PHONE_POINTS_ACROSS).coerceIn(1f, 3f)
        val gl = Gdx.gl
        gl.glDepthMask(true)
        gl.glClearDepthf(1f)
        gl.glClear(GL20.GL_DEPTH_BUFFER_BIT)
        gl.glEnable(GL20.GL_DEPTH_TEST)
        gl.glDepthFunc(GL20.GL_LEQUAL)
        gl.glDisable(GL20.GL_CULL_FACE)
        gl.glDisable(GL20.GL_BLEND)
        shadowMap?.texture?.bind(6)
        shadowMask.texture.bind(4)
        (if (isBare) noPaint else paint.texture).bind(3)
        detail.bind(2)
        fog.texture.bind(1)
        gl.glActiveTexture(GL20.GL_TEXTURE0)

        if (!shaders.isEconomical) {
            if (groundTextures.isEmpty()) groundTextures = loadGround()
            groundTextures[0].bind(7)
            groundTextures[1].bind(5)
            gl.glActiveTexture(GL20.GL_TEXTURE0)
        }
        MapPreloader.forget()
        stats.part = Part.Ground
        val nearness = smoothStep(12.6f, 7f, camera.detailFar)
        fun beginGround(shader: ShaderProgram) = begin(shader, camera, time).also { grounds ->
            grounds.set("u_latitude", (grid.minZ + grid.maxZ) / 2, 2 / max(1f, grid.maxZ - grid.minZ))
            grounds.set("u_ground", 7)
            grounds.set("u_water", 5)
            grounds.set("u_detail", 2)
            setTileUniforms(grounds)
            grounds.set("u_detailScale", detailScaleX, GeneratedTextures.DETAIL_SCALE)
            grounds.set("u_lap", cloudFrequency)
            grounds.set("u_grid", GRID_STRENGTH)
            grounds.set("u_near", nearness)
        }
        val isFlat = DrawStages.skips(Stage.GroundShading)
        if (isFarAway) beginGround(if (isFlat) shaders.flatTerrain else shaders.farTerrain).let { grounds ->
            forEachVisible(grounds) { chunk ->
                val mesh = chunk.ground ?: return@forEachVisible
                val all = chunk.hexagons.sum()
                if (chunk.isGroundFar) render(mesh, grounds, 0, mesh.numIndices)
                else render(mesh, grounds, all * groundBuilder.indicesPerTile, all * groundBuilder.coarseIndicesPerTile)
            }
        } else for (kind in TerrainField.Ground.entries) {
            if (visibleChunks.none { it.ground != null && it.hexagons[kind.ordinal] > 0 }) continue
            val grounds = beginGround(if (isFlat) shaders.flatTerrain else shaders.terrain(kind, isFar = nearness == 0f))
            forEachVisible(grounds) { chunk ->
                val mesh = chunk.ground ?: return@forEachVisible
                val count = chunk.hexagons[kind.ordinal]
                if (count == 0) return@forEachVisible
                var before = 0
                for (other in 0 until kind.ordinal) before += chunk.hexagons[other]
                val each = groundBuilder.indicesPerTile
                val all = chunk.hexagons.sum()
                val coarse = groundBuilder.coarseIndicesPerTile
                if (chunk.isGroundFar) chunk.mixedStart.let { render(mesh, grounds, it[kind.ordinal], it[kind.ordinal + 1] - it[kind.ordinal]) }
                else when {
                    // Open water is flat, so few points will do
                    isCoarse || kind == TerrainField.Ground.Water -> render(mesh, grounds, all * each + before * coarse, count * coarse)
                    isEconomical() || nearness < 0.8f || chunk.isSmall -> chunk.mixedStart.let { render(mesh, grounds, it[kind.ordinal], it[kind.ordinal + 1] - it[kind.ordinal]) }
                    else -> render(mesh, grounds, before * each, count * each)
                }
            }
        }

        // After the ground, so that hidden paper costs nothing
        drawBackdrop(camera)

        // Too small to be missed
        val areDetailsLost = isCoarse || isEconomical() && nearness == 0f
        stats.part = Part.Roads
        // Before what stands on the ground, so that roads and fields cannot cover its feet
        gl.glEnable(GL20.GL_BLEND)
        gl.glBlendFunc(GL20.GL_SRC_ALPHA, GL20.GL_ONE_MINUS_SRC_ALPHA)
        gl.glDepthMask(false)
        // From high above relief is smaller than a pixel
        val isPlain = isFarAway || DrawStages.skips(Stage.Materials)
        val hasDecals = !DrawStages.skips(Stage.Decals)
        val hasScenery = !DrawStages.skips(Stage.Scenery)
        if (hasDecals) buildingAtlas?.let { atlas ->
            atlas.bind(5)
            gl.glActiveTexture(GL20.GL_TEXTURE0)
            materials?.get(1)?.bind(7)
            gl.glActiveTexture(GL20.GL_TEXTURE0)
            val pavements = begin(if (isPlain) shaders.plainPavement else shaders.pavement, camera, time)
            pavements.set("u_atlas", 5)
            pavements.set("u_relief", 7)
            setTileUniforms(pavements)
            pavements.set("u_grid", GRID_STRENGTH)
            val asphalt = Prefabs.strip("asphalt")
            pavements.set("u_asphalt", (asphalt.top + asphalt.bottom) / 2, abs(asphalt.bottom - asphalt.top) * 0.37f, smoothStep(LINES_FROM, LINES_WHOLE, viewHeight / camera.detailDepth))
            if (isFarAway) renderFar(FarMeshes.Layer.Pavements, pavements)
            else forEachVisible(pavements) { chunk -> chunk.scenery?.pavements?.let { render(it.mesh, pavements, it.first(chunk.isSmall), it.count(chunk.isSmall)) } }
        }
        stats.part = Part.Borders
        val decals = begin(shaders.decal, camera, time)
        decals.set("u_shading", 1f)
        val areBordersShown = hasBorders && !hidesBorders && !paint.isBlank
        if (isFarAway && areBordersShown && hasDecals) renderFar(FarMeshes.Layer.Decals, decals)
        else if (hasDecals) forEachVisible(decals) { chunk ->
            val scenery = chunk.scenery ?: return@forEachVisible
            val lines = scenery.decals ?: return@forEachVisible
            // Of chunks built for a view from afar, the far ones are all there are
            val first = lines.first(chunk.isSmall)
            val count = if (areBordersShown) lines.count(chunk.isSmall) else if (first > 0) scenery.farDecalIndicesWithoutBorders else scenery.decalIndicesWithoutBorders
            if (count > 0) render(lines.mesh, decals, first, count)
        }
        if (!isBare && !paint.isBlank && !isRangeHidden) drawRanges(camera, time, zoom)

        gl.glDepthMask(true)
        gl.glDisable(GL20.GL_BLEND)
        // First what has no holes: a phone need not work out what it covers
        if (hasScenery) buildingAtlas?.let { atlas ->
            atlas.bind(5)
            gl.glActiveTexture(GL20.GL_TEXTURE0)
            stats.part = Part.Buildings
            materials?.get(1)?.bind(7)
            gl.glActiveTexture(GL20.GL_TEXTURE0)
            val buildings = begin(if (isPlain) shaders.plainBuilding else shaders.building, camera, time)
            buildings.set("u_atlas", 5)
            buildings.set("u_relief", 7)
            // Awnings, flags and sails are modelled with two sides
            gl.glEnable(GL20.GL_CULL_FACE)
            if (isFarAway) renderFar(FarMeshes.Layer.Buildings, buildings)
            else forEachVisible(buildings, isNearestFirst = true) { chunk ->
                val scenery = chunk.scenery ?: return@forEachVisible
                if (chunk.isFading) return@forEachVisible
                if (scenery.areDetailsGone && chunk.isDetailed || scenery.isOnlyDistant && !chunk.isDistant || scenery.areSimpleGone && !chunk.isDetailed) chunk.lacks()
                (if (scenery.isFar || scenery.isOnlyDistant || chunk.isDistant) scenery.buildingsDistant else if (!chunk.isDetailed || scenery.areDetailsGone) scenery.buildingsFar else scenery.buildings).forEachPart { mesh -> render(mesh, buildings, 0, mesh.numIndices) }
            }
            updateMovers(camera, time, isCoarse, isFar = !isNearView)
            movers.mesh?.let {
                buildings.set("u_offsetX", 0f)
                buildings.set("u_shadowShift", 0f)
                render(it, buildings, 0, it.numIndices)
            }
            shaders.buildingFading?.let { if (!isFarAway && visibleChunks.any { chunk -> chunk.isFading }) drawFading(begin(it, camera, time)) }
            drawCloseWays(camera, time)
            gl.glDisable(GL20.GL_CULL_FACE)
        }

        if (hasScenery && landmarks.placed.isNotEmpty()) drawLandmarks(camera, time)
        if (hasScenery && !isFarAway) drawMonuments(camera, time)

        val props = begin(shaders.prop, camera, time)
        setTileUniforms(props)
        // The ground has been drawn, so its place is free
        trees.bind(7)
        gl.glActiveTexture(GL20.GL_TEXTURE0)
        props.set("u_trees", 7)
        // The sheets with trees on them look at the camera, whichever way it looks, and lean back
        val direction = camera.gdxCamera.direction
        turnSheets(props, direction.x, direction.z)
        props.set("u_meadow", smoothStep(MEADOWS_FROM_POINTS, MEADOWS_WHOLE_POINTS, camera.pointsPerUnit))
        // The camera goes around a city now and then. Only then the sides of things that face away from the player are needed.
        val isTurned = abs(camera.gdxCamera.direction.x) > 0.001f
        if (isFarAway) {
            stats.part = Part.Plants
            if (hasScenery) renderFar(FarMeshes.Layer.Props, props)
        } else if (hasScenery) forEachVisible(props, isNearestFirst = true) { chunk ->
            val scenery = chunk.scenery ?: return@forEachVisible
            stats.part = Part.Plants
            scenery.props.forEachPart { part ->
                val isSimple = areDetailsLost || chunk.isSmall && !isTurned
                render(part.mesh, props, part.first(isSimple), part.count(isSimple, isTurned))
            }
            stats.part = Part.Details
            if (!areDetailsLost && !chunk.isBare && scenery.isUndergrowthGone) chunk.lacks()
            if (!areDetailsLost && !chunk.isBare) scenery.details.forEachPart { part -> render(part.mesh, props, 0, part.count(false, isTurned)) }
        }

        stats.part = Part.Animals
        updateFauna(camera, time, isCoarse)
        fauna.mesh?.let {
            props.set("u_offsetX", 0f)
            props.set("u_shadowShift", 0f)
            render(it, props, 0, it.numIndices)
        }
        updateAtmosphere(time, isCoarse || isBare)
        atmosphere.mesh?.let {
            props.set("u_offsetX", 0f)
            props.set("u_shadowShift", 0f)
            render(it, props, 0, it.numIndices)
        }
        stats.part = Part.Units
        if (!isBare) fieldWorks.mesh?.let {
            props.set("u_offsetX", 0f)
            props.set("u_shadowShift", 0f)
            render(it, props, 0, it.numIndices)
        }

        gl.glEnable(GL20.GL_BLEND)
        gl.glDepthMask(false)
        if (!isBare) arrows.mesh?.let {
            decals.bind()
            decals.set("u_shading", 0f)
            decals.set("u_offsetX", 0f)
            decals.set("u_shadowShift", 0f)
            render(it, decals, 0, it.numIndices)
        }

        val images = begin(shaders.billboard, camera, time)
        images.set("u_texture", 0)
        images.set("u_up", camera.gdxCamera.up.x, camera.gdxCamera.up.y, camera.gdxCamera.up.z)
        images.set("u_toEye", -camera.gdxCamera.direction.x, -camera.gdxCamera.direction.y, -camera.gdxCamera.direction.z)
        images.set("u_offsetX", 0f)
        images.set("u_size", 1f)
        images.set("u_alpha", 1f)
        if (!isBare) stats.drawCalls += shadows.draw(images)
        soot?.let { stats.drawCalls += it.draw(images) }
        stats.drawCalls += fauna.shadows.draw(images)
        forEachVisible(images) { chunk -> chunk.scenery?.let { stats.drawCalls += it.sprites.draw(images) } }

        gl.glDepthMask(true)
        gl.glDisable(GL20.GL_BLEND)
        stats.part = Part.Units
        if (drawModels != null) drawModels(begin(shaders.model, camera, time))
        if (drawModels != null && !crowd.isEmpty) {
            if (crowd.hasTransparent) gl.glEnable(GL20.GL_BLEND)
            drawCrowd(begin(shaders.crowd, camera, time))
            gl.glDisable(GL20.GL_BLEND)
        }

        gl.glEnable(GL20.GL_BLEND)
        gl.glDepthMask(false)
        if (!isBare && !paint.isBlank) drawOutlines(camera, time, zoom)
        images.bind()
        images.set("u_offsetX", 0f)
        stats.drawCalls += atmosphere.soft.draw(images)
        if (!isBare && !paint.isBlank) {
            stats.drawCalls += markers.draw(images, camera, zoom)
            stats.drawCalls += yields.draw(images, camera, zoom)
        }
        if (!isCoarse) {
            updateFumes(time, isCoarse, isFar = !isNearView)
            stats.drawCalls += fumes.draw(images)
        }
        if (!isBare) stats.drawCalls += sprites.draw(images)
        fires?.let { stats.drawCalls += it.draw(images) }

        if (warm !== shaders) warmUp()

        // Leave things as Scene2D expects them
        gl.glDepthMask(true)
        gl.glDisable(GL20.GL_DEPTH_TEST)
        gl.glActiveTexture(GL20.GL_TEXTURE0)
    }

    /** Which shaders are ready to be drawn with at once */
    private var warm: Map3DShaders? = null

    /**
     *  Has every shader compiled and drawn with once, a triangle without any size, while there is still the loading picture. Else the first look from nearby, the
     *  first bomber or the first crowd would each stop the game: the compiler takes tens of milliseconds, and Metal only makes its own version when something is drawn,
     *  one for each kind of vertices and of blending.
     */
    private fun warmUp() {
        warm = shaders
        val start = System.nanoTime()
        val gl = Gdx.gl
        fun touch(shader: ShaderProgram, attributes: Array<com.badlogic.gdx.graphics.VertexAttribute>, isBlended: Boolean) {
            val mesh = Mesh(true, 3, 3, *attributes)
            try {
                mesh.setVertices(FloatArray(3 * mesh.vertexSize / 4))
                mesh.setIndices(shortArrayOf(0, 1, 2))
                if (isBlended) gl.glEnable(GL20.GL_BLEND) else gl.glDisable(GL20.GL_BLEND)
                shader.bind()
                mesh.render(shader, GL20.GL_TRIANGLES)
            } finally {
                mesh.dispose()
            }
        }
        shaders.compileAll()
        for (kind in TerrainField.Ground.entries) for (isFar in booleanArrayOf(false, true)) touch(shaders.terrain(kind, isFar), TerrainChunkBuilder.attributes(), isBlended = false)
        touch(shaders.farTerrain, TerrainChunkBuilder.attributes(), isBlended = false)
        shaders.buildingFading?.let { touch(it, BuildingBatch.attributes(), isBlended = false) }
        touch(shaders.building, BuildingBatch.attributes(), isBlended = false)
        touch(shaders.prop, PropBuilder.attributes(), isBlended = false)
        // The shadow map draws both with it
        shaders.propDepth?.let {
            touch(it, PropBuilder.attributes(), isBlended = false)
            touch(it, BuildingBatch.attributes(), isBlended = false)
        }
        touch(shaders.pavement, BuildingBatch.attributes(), isBlended = true)
        touch(shaders.range, RangeRings.attributes(), isBlended = true)
        touch(shaders.outline, Outlines.attributes(), isBlended = true)
        for (isBlended in booleanArrayOf(false, true)) {
            touch(shaders.model, com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel.attributes(), isBlended)
            touch(shaders.crowd, Crowd.attributes(), isBlended)
        }
        gl.glDisable(GL20.GL_BLEND)
        Gdx.app.log("3D map", "All shaders made ready in ${(System.nanoTime() - start) / 1_000_000} ms")
    }

    /**
     *  Everything that must happen before [draw], and before its viewport is set
     *  @param isMoving Whether anything that casts a shadow has moved since the last frame
     *  @param isBare As for [draw]
     *  @param isFarAway So much is in view that what is new is built without what can only be seen from near
     *  @param zoom That of the map. With it, what is far behind the centre is drawn as simple as from high above.
     *  @return whether chunks are left to build, so another frame is needed
     */
    fun prepare(camera: Map3DCamera, isCoarse: Boolean, isMoving: Boolean, isBare: Boolean = false, isFarAway: Boolean = false, zoom: Float = Float.MAX_VALUE, drawModels: ((ShaderProgram) -> Unit)?): Boolean {
        // One kind of view has shadows of units and gaps in the woods, the other has not
        if (isBare != wasBare) shadowMap?.invalidate()
        wasBare = isBare
        stats.drawCalls = 0
        stats.triangles = 0
        stats.vertices = 0
        stats.trianglesOf.fill(0)
        stats.callsOf.fill(0)
        isTrimmed = false
        this.isFarAway = isFarAway
        this.isCoarse = isCoarse
        if (quality != UncivGame.Current.settings.map3dQuality || Materials.isChanging()) changeQuality()
        paint.uploadIfChanged()
        // Every other frame will do for what moves
        if (isMoving || wasMoving) isShadowDue = !isShadowDue
        if (isMoving && isShadowDue || wasMoving && !isMoving) shadowMap?.invalidate()
        wasMoving = isMoving
        collectVisible(camera)
        for (chunk in visibleChunks) {
            val size = zoom * camera.sizeAt(chunk.centerZ)
            chunk.isDistant = size < Map3DView.FAR_CHUNKS_BELOW_ZOOM
            chunk.isSmall = isCoarse || size < SMALL_BELOW_ZOOM
            chunk.isBare = isCoarse || size < BARE_BELOW_ZOOM
        }
        chooseDetailed(camera, isBare)
        val isFading = fadeDetails(isBare)
        // Only once there is something new to cast shadows
        val hasNewLook = buildVisible(camera, isFarAway)
        val isRising = advanceRise()
        if (hasNewLook || isRising) shadowMap?.invalidate()
        var isUnfinished = stats.staleChunks > 0 || works.isBusy || isRising || isFading
        if (updateCloseWays(camera, if (zoom == Float.MAX_VALUE) 0f else zoom, isOff = isCoarse || isFarAway || isEconomical() || isBare)) isUnfinished = true
        if (isFarAway) {
            farMeshes.begin()
            for (chunk in visibleChunks) if (chunk.scenery?.areSimpleGone == true) chunk.lacks()
            for (i in visibleChunks.indices) visibleChunks[i].let { farMeshes.add(it.block, it.scenery, visibleOffsets[i], it.scenery == null || (it.isSceneryStale || it.scenery!!.areSimpleGone) && !isBuildingPaused && !it.isHeld) }
            // While nothing moves this may take as long as building does. A few of them a frame would take a slow device many frames.
            val budget = BuildBudget.of((Gdx.graphics.deltaTime * 1e9f).toLong(), stats.buildNanos, isSettling, isStill, isFilling = isStill) - stats.buildNanos
            if (farMeshes.update(System.nanoTime() + max(BuildBudget.USUAL, budget))) isUnfinished = true
        }
        // Also where nothing had to be built, once for each view
        if (isUnfinished || isViewNew) isRoomDue = true
        else if (isRoomDue) {
            isRoomDue = false
            makeRoom()
            // What is still too much is made simpler from the next frame on
            if (isCoarse && !isCrowded && meshBytes > MESH_BUDGET_BYTES) isUnfinished = true
        }
        shadowMap?.let { if (it.fit(camera)) drawShadowMap(it, isCoarse, camera.detailFar < DETAILED_SHADOWS_BELOW, drawModels) }
        return isUnfinished
    }

    /** Near enough for buildings with all their details */
    private var isNearView = false

    /**
     *  Buildings have four times as many triangles with their details as without. So only the chunks nearest to where the player looks get them, from where
     *  they can be made out, and only as many as the quality allows.
     */
    private fun chooseDetailed(camera: Map3DCamera, isBare: Boolean) {
        // With some room to spare, or it would change to and fro at the limit
        isNearView = !isEconomical() && !isCoarse && !isFarAway && camera.pointsPerUnit >= (if (quality == GameSettings.Map3DQuality.Full) DETAILED_FROM_POINTS_FULL else DETAILED_FROM_POINTS) * (if (isNearView) 0.95f else 1f)
        for (chunk in chunks) {
            chunk.wasDetailed = chunk.isDetailed
            chunk.isDetailed = false
        }
        isSeenFromAfar = !isNearView
        if (!isNearView) return
        // Pictures that are taken once may have all of them
        var left = if (isBare) Int.MAX_VALUE else if (quality == GameSettings.Map3DQuality.Full) DETAILED_TRIANGLES_FULL else DETAILED_TRIANGLES
        var isFirst = true
        while (true) {
            var next: Chunk? = null
            var least = Float.MAX_VALUE
            for (i in visibleChunks.indices) {
                val chunk = visibleChunks[i]
                if (chunk.isDetailed || chunk.isDistant || (chunk.scenery?.detailedTriangles ?: 0) == 0) continue
                val x = abs(chunk.centerX + visibleOffsets[i] - camera.targetX)
                val z = abs(chunk.centerZ - camera.targetZ)
                // From its edge. Of those that begin equally near the one with the nearer middle.
                val away = (hypot(max(0f, x - chunk.halfWidth), max(0f, z - chunk.halfDepth)) + 0.2f * hypot(x, z)) * if (chunk.wasDetailed) 0.8f else 1f
                if (away >= least) continue
                least = away
                next = chunk
            }
            val chunk = next ?: break
            val triangles = chunk.scenery!!.detailedTriangles
            // What is looked at has them in any case
            if (triangles > left && !isFirst) break
            left -= triangles
            isFirst = false
            chunk.isDetailed = true
        }
        isSeenFromAfar = visibleChunks.any { !it.isDetailed }
    }

    private var wereAllDetailed = false
    /** One kind of buildings comes through the other, instead of all houses of a city changing at once. @return whether that is still going on */
    private fun fadeDetails(isBare: Boolean): Boolean {
        val step = min(Gdx.graphics.deltaTime, 0.05f) / DETAIL_SECONDS
        val isAtOnce = isBare || wereAllDetailed || isOpening || shaders.buildingFading == null
        wereAllDetailed = isBare
        var isFading = false
        for (chunk in visibleChunks) {
            if (chunk.lastFaded == frame) continue // in view twice
            val scenery = chunk.scenery
            val aim = if (chunk.isDetailed) 1f else 0f
            // Not where one of the two is missing, or nobody has seen the other
            if (isAtOnce || scenery == null || scenery.isFar || scenery.isOnlyDistant || scenery.areDetailsGone || scenery.areSimpleGone || chunk.isDistant || chunk.lastFaded < frame - 1) chunk.detail = aim
            else if (chunk.detail < aim) chunk.detail = min(aim, chunk.detail + step)
            else if (chunk.detail > aim) chunk.detail = max(aim, chunk.detail - step)
            chunk.lastFaded = frame
            if (chunk.isFading) isFading = true
        }
        return isFading
    }

    /** Until the first picture. The loading screen can still be seen then. */
    var isOpening = true
        private set
    /** The land without the beds of roads and the like, and without shade. Good enough for the first picture, and there in half the time. */
    private val isRough get() = field.groundworks == null
    /** To be called before each picture. @return whether the land is no longer what it was, so what stands on it may have to move */
    fun finishGround(): Boolean {
        if (isOpening || !isRough) return false
        field.groundworks = earthworks
        fauna.forgetGround()
        for (chunk in chunks) {
            if (chunk.ground != null) chunk.isGroundStale = true
            if (chunk.scenery != null) chunk.isSceneryStale = true
        }
        return true
    }
    /** From then on until all that is in view has been built */
    private var isSettling = true
    /** Something in view is missing yet, see [isMissing]. That matters more than smooth movement, as long as nothing moves anyway. */
    private var isFilling = false
    /** Set where nothing is shown before all of it has been built */
    var isAwaited = false
    private var wasBare = false
    private var isShadowDue = false

    /** @return whether something is still coming out of the ground */
    private fun advanceRise(): Boolean {
        val step = Gdx.graphics.deltaTime.coerceAtMost(0.2f) / RISE_SECONDS
        var isRising = false
        for (i in visibleChunks.indices) {
            val chunk = visibleChunks[i]
            if (chunk.rise >= 1f) continue
            // From high above nobody sees it grow
            if (isFarAway) {
                chunk.rise = 1f
                continue
            }
            // Built in this very frame
            if (chunk.rise == 0f) chunk.rise = 0.001f else chunk.rise = min(1f, chunk.rise + step)
            isRising = true
        }
        return isRising
    }
    private var wasMoving = false

    private fun changeQuality() {
        works.abandon()
        quality = UncivGame.Current.settings.map3dQuality
        // First the new, then away with the old: if one cannot be made, the scene is still whole and can be freed
        val newShadowMap = (if (quality == GameSettings.Map3DQuality.Full) ShadowMap.createOrNull() else null)?.let { own(it) }
        val oldAtlases = materials ?: listOfNotNull(buildingAtlas)
        materials = null
        loadMaterials()
        val newShaders = own(Map3DShaders(isEconomical(), newShadowMap != null, materials != null))
        loadBuildingAtlas()
        val old = listOfNotNull(shadowMap, shaders) + oldAtlases
        shadowMap = newShadowMap
        shaders = newShaders
        owned.removeAll(old)
        for (resource in old) resource.dispose()
        // Scenery has some of the shadows in its colours
        shadowMask.isContactOnly = shadowMap != null
        groundBuilder = createGroundBuilder()
        Monument.switch(!isEconomical())
        works.abandon()
        for (chunk in chunks) {
            chunk.isSceneryStale = true
            // Its size tells how it was built, so the old one must not be drawn
            chunk.isGroundStale = true
            chunk.ground?.dispose()
            chunk.ground = null
        }
    }

    private fun drawShadowMap(map: ShadowMap, isCoarse: Boolean, isNear: Boolean, drawModels: ((ShaderProgram) -> Unit)?) {
        stats.part = Part.Shadows
        map.begin()
        try {
            drawCasters(map, isCoarse, isNear, drawModels)
        } finally {
            map.end() // Or all that follows would be drawn into it
        }
    }

    private fun drawCasters(map: ShadowMap, isCoarse: Boolean, isNear: Boolean, drawModels: ((ShaderProgram) -> Unit)?) {
        (if (wasBare) noPaint else paint.texture).bind(3)
        fog.texture.bind(1)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        fun begin(shader: ShaderProgram): ShaderProgram {
            shader.bind()
            shader.setUniformMatrix("u_projView", map.view)
            shader.set("u_rise", 1f)
            shader.set("u_fog", 1)
            shader.set("u_fogRect", fog.originX, fog.originZ, fog.scaleX, fog.scaleZ)
            setTileUniforms(shader)
            return shader
        }
        val grounds = begin(shaders.groundDepth!!)
        forEachVisible(grounds) { chunk ->
            val mesh = chunk.ground ?: return@forEachVisible
            if (chunk.isGroundFar) return@forEachVisible render(mesh, grounds, 0, mesh.numIndices)
            val fine = mesh.numVertices / groundBuilder.verticesPerTile * groundBuilder.indicesPerTile
            render(mesh, grounds, fine, fine / 4)
        }
        val props = begin(shaders.propDepth!!)
        trees.bind(7)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        props.set("u_trees", 7)
        turnSheets(props, ShadowCasters.DIRECTION_X, ShadowCasters.DIRECTION_Z)
        if (isFarAway) {
            renderFar(FarMeshes.Layer.Props, props)
            renderFar(FarMeshes.Layer.Buildings, props)
        } else forEachVisible(props) { chunk ->
            val scenery = chunk.scenery ?: return@forEachVisible
            scenery.props.forEachPart { part -> render(part.mesh, props, 0, part.count(false, isTurned = true)) }
            if (isNear) scenery.details.forEachPart { part -> render(part.mesh, props, 0, part.count(false, isTurned = true)) }
            (if (scenery.isFar || scenery.isOnlyDistant || chunk.isDistant) scenery.buildingsDistant else if (!chunk.isDetailed || scenery.areDetailsGone) scenery.buildingsFar else scenery.buildings).forEachPart { mesh -> render(mesh, props, 0, mesh.numIndices) }
        }
        if (landmarks.placed.isNotEmpty()) forEachVisible(props) { chunk ->
            for (it in landmarks.placed) if (chunks[chunkOfTile[it.tile]] === chunk && chunk.scenery != null) landmarks.mesh(it, SHADOW_LANDMARK_POINTS).let { mesh -> render(mesh, props, 0, mesh.numIndices) }
        }
        if (!isFarAway) forEachVisible(props) { chunk ->
            forEachMonument(chunk) { site -> monuments.forEachPart(site, 0f) { mesh, first, count -> render(mesh, props, first, count) } }
        }
        if (drawModels == null) return
        drawModels(begin(shaders.modelDepth!!))
        if (!crowd.isEmpty) drawCrowd(begin(shaders.crowdDepth!!))
    }

    /** Natural wonders, before the plants that stand on them */
    private fun drawLandmarks(camera: Map3DCamera, time: Float) {
        stats.part = Part.Plants
        // The relief of buildings was there
        if (materials != null) groundTextures.firstOrNull()?.let {
            it.bind(7)
            Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        }
        val shader = begin(shaders.landmark, camera, time)
        landmarks.begin(shader)
        forEachVisible(shader, isNearestFirst = true) { chunk ->
            for (it in landmarks.placed) if (chunks[chunkOfTile[it.tile]] === chunk && chunk.scenery != null) {
                shader.set("u_wall", it.model.wallAlong, it.model.wallUp)
                val mesh = landmarks.mesh(it, camera.pointsPerUnit)
                render(mesh, shader, 0, mesh.numIndices)
            }
        }
        landmarks.end()
    }

    private inline fun forEachMonument(chunk: Chunk, action: (MonumentSite) -> Unit) {
        val scenery = chunk.scenery ?: return
        // Buildings as from high above include the simple versions of wonders
        if (scenery.isFar || scenery.isOnlyDistant || chunk.isDistant) return
        for (city in scenery.cities) for (site in city.monuments) action(site)
    }

    /** World wonders with pictures of their own */
    private fun drawMonuments(camera: Map3DCamera, time: Float) {
        monuments.tidy()
        var shader: ShaderProgram? = null
        for (i in visibleChunks.indices) forEachMonument(visibleChunks[nearestFirst[i]]) { site ->
            val k = nearestFirst[i]
            // Each has large pictures of its own: not for those of a chunk that are off the screen
            if (!camera.isVisible(site.x + visibleOffsets[k], site.z, 0.6f * max(1f, site.scale / 1.5f))) return@forEachMonument
            // What stands there twice as large is seen twice as well
            val points = camera.pointsPerUnit * site.scale / Wonders.MONUMENT_SCALE
            val now = shader ?: begin(shaders.monument, camera, time).also {
                shader = it
                stats.part = Part.Buildings
                it.set("u_detail", 2)
                Gdx.gl.glEnable(GL20.GL_CULL_FACE)
                // Only for where their ground ends
                Gdx.gl.glEnable(GL20.GL_BLEND)
                Gdx.gl.glBlendFunc(GL20.GL_SRC_ALPHA, GL20.GL_ONE_MINUS_SRC_ALPHA)
            }
            now.set("u_offsetX", visibleOffsets[k])
            now.set("u_shadowShift", visibleOffsets[k])
            now.set("u_rise", smoothStep(0f, 1f, visibleChunks[k].rise))
            if (monuments.prepare(now, site, points, camera.pointsPerUnit < Monuments.USUAL_BELOW_POINTS)) monuments.forEachPart(site, points) { mesh, first, count -> render(mesh, now, first, count) }
        }
        if (shader == null) return
        Gdx.gl.glDisable(GL20.GL_CULL_FACE)
        Gdx.gl.glDisable(GL20.GL_BLEND)
    }

    /** Both kinds of buildings of a chunk, each only in the pixels where the other is not */
    private fun drawFading(shader: ShaderProgram) {
        shader.set("u_atlas", 5)
        shader.set("u_relief", 7)
        forEachVisible(shader) { chunk ->
            val scenery = chunk.scenery ?: return@forEachVisible
            if (!chunk.isFading) return@forEachVisible
            shader.set("u_part", 0f, chunk.detail)
            scenery.buildings.forEachPart { mesh -> render(mesh, shader, 0, mesh.numIndices) }
            shader.set("u_part", chunk.detail, 1f)
            scenery.buildingsFar.forEachPart { mesh -> render(mesh, shader, 0, mesh.numIndices) }
        }
    }

    private fun drawCrowd(shader: ShaderProgram) {
        models.bindSurface(shader)
        val calls = crowd.draw(shader)
        countDraw(crowd.triangles, crowd.vertices)
        stats.drawCalls += calls - 1
    }

    private fun begin(shader: ShaderProgram, camera: Map3DCamera, time: Float): ShaderProgram {
        shader.bind()
        shader.setUniformMatrix("u_projView", camera.gdxCamera.combined)
        shader.set("u_rise", 1f)
        shader.set("u_fog", 1)
        shader.set("u_fogRect", fog.originX, fog.originZ, fog.scaleX, fog.scaleZ)
        shader.set("u_shadow", 4)
        shader.set("u_shadowRect", shadowMask.originX, shadowMask.originZ, shadowMask.scaleX, shadowMask.scaleZ)
        shader.set("u_clouds", cloudFrequency, time * 0.030f)
        shader.set("u_shadowShift", 0f)
        shader.set("u_toEye", -camera.gdxCamera.direction.x, -camera.gdxCamera.direction.y, -camera.gdxCamera.direction.z)
        shadowMap?.let {
            shader.set("u_shadowMap", 6)
            if (shader.hasUniform("u_shadowView")) shader.setUniformMatrix("u_shadowView", it.view)
            shader.set("u_shadowSize", it.width, it.height)
        }
        shader.set("u_view", viewX, viewY, 1f / viewWidth, 1f / viewHeight)
        shader.set("u_time", time)
        shader.set("u_wind", cloudFrequency, time)
        return shader
    }

    /** For shaders that look things up by tile */
    private fun setTileUniforms(shader: ShaderProgram) {
        shader.set("u_tiles", 3)
        shader.set("u_pixel", pixelAtOne, downwards, pixelsPerPoint)
        shader.set("u_wash", if (paint.isPolitical) -politicalStrength else 1f)
        shader.set("u_tilesSize", paint.sizeX, paint.sizeY)
        shader.set("u_tilesOrigin", grid.minLongitude * HexGrid3D.COLUMN_ADVANCE, grid.minLatitude.toFloat(), (grid.minLongitude - grid.minLatitude).mod(2).toFloat())
    }

    /** Numbers of [visibleChunks], nearest to the player first. What is drawn in this order hides what comes later, which then costs less. */
    private var nearestFirst = IntArray(64)

    private fun sortVisible() {
        if (nearestFirst.size < visibleChunks.size) nearestFirst = IntArray(visibleChunks.size * 2)
        // They come nearly sorted, and are few
        for (i in visibleChunks.indices) {
            var at = i
            while (at > 0 && visibleChunks[nearestFirst[at - 1]].centerZ < visibleChunks[i].centerZ) {
                nearestFirst[at] = nearestFirst[at - 1]
                at--
            }
            nearestFirst[at] = i
        }
    }

    private inline fun forEachVisible(shader: ShaderProgram, isNearestFirst: Boolean = false, action: (Chunk) -> Unit) {
        for (k in visibleChunks.indices) {
            val i = if (isNearestFirst) nearestFirst[k] else k
            shader.set("u_offsetX", visibleOffsets[i])
            shader.set("u_shadowShift", visibleOffsets[i])
            shader.set("u_rise", smoothStep(0f, 1f, visibleChunks[i].rise))
            action(visibleChunks[i])
        }
        shader.set("u_rise", 1f)
    }

    private fun render(mesh: Mesh, shader: ShaderProgram, firstIndex: Int, indexCount: Int) {
        mesh.render(shader, GL20.GL_TRIANGLES, firstIndex, indexCount)
        countDraw(indexCount / 3, mesh.numVertices)
    }

    fun countDraw(triangles: Int, vertices: Int) {
        stats.drawCalls++
        stats.callsOf[stats.part.ordinal]++
        stats.triangles += triangles
        stats.trianglesOf[stats.part.ordinal] += triangles
        stats.vertices += vertices
    }

    private var pixelAtOne = 0.001f
    private var downwards = 0.8f
    private var pixelsPerPoint = 2f

    private fun drawOutlines(camera: Map3DCamera, time: Float, zoom: Float) {
        if (outlines.isEmpty) return
        val shader = begin(shaders.outline, camera, time)
        shader.set("u_offsetX", 0f)
        shader.set("u_halfView", viewWidth / 2, viewHeight / 2)
        // A little finer from afar, where tiles get small
        shader.set("u_points", pixelsPerPoint * zoom.pow(0.2f).coerceIn(0.8f, 1.15f))
        shader.set("u_reach", (zoom / 1.6f).coerceIn(0.5f, 1f))
        shader.set("u_live", if (isOutlineLive) 1f else 0f)
        outlines.draw(shader, countOutline)
    }
    private val countOutline = Outlines.Counter { triangles, vertices -> countDraw(triangles, vertices) }
    /** Whether the marks may glint and breathe */
    var isOutlineLive = false

    private fun drawRanges(camera: Map3DCamera, time: Float, zoom: Float) {
        for (kind in RangeRings.Kind.entries) {
            val mesh = ranges.mesh(kind) ?: continue
            val shader = begin(shaders.range, camera, time)
            // On the screen they grow more slowly than the land. From afar the dashes are about as wide as they are long, so they get fewer gaps.
            val halfWidth = RangeRings.HALF_WIDTH * kind.width * zoom.pow(-0.75f)
            shader.set("u_halfWidth", halfWidth)
            val march = time * RangeRings.PACE
            shader.set("u_dash", 0.70f, halfWidth, march - floor(march), 0f)
            shader.set("u_pixel", pixelAtOne, downwards, pixelsPerPoint)
            shader.set("u_paint", kind.color.r, kind.color.g, kind.color.b)
            shader.set("u_rim", kind.rim.r, kind.rim.g, kind.rim.b)
            // Where the world wraps around, a second copy may be in view
            for (copy in -1..1) {
                if (copy != 0 && grid.wrapWidth == 0f) continue
                shader.set("u_offsetX", copy * grid.wrapWidth)
                render(mesh, shader, 0, mesh.numIndices)
            }
        }
    }

    private fun drawBackdrop(camera: Map3DCamera) {
        // While all that is in view has its ground, only paper is left to be seen
        if (visibleChunks.any { it.ground == null }) landPicture.refresh()
        landPicture.texture.bind(5)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        val shader = begin(shaders.backdrop, camera, 0f)
        setTileUniforms(shader)
        shader.set("u_grid", GRID_STRENGTH)
        shader.set("u_land", 5)
        shader.set("u_around", grid.minX, grid.wrapWidth)
        shader.set("u_detail", 2)
        shader.set("u_detailScale", detailScaleX, GeneratedTextures.DETAIL_SCALE)
        shader.set("u_lap", cloudFrequency)
        val halfWidth = max(camera.groundHalfWidthFar, camera.groundHalfWidthNear) + 2f
        val left = camera.targetX - halfWidth
        val right = camera.targetX + halfWidth
        val far = camera.targetZ - camera.groundFar - 2f
        val near = camera.targetZ + camera.groundNear + 2f
        fun corner(i: Int, x: Float, z: Float) {
            backdropVertices[i * 3] = x
            backdropVertices[i * 3 + 1] = BACKDROP_HEIGHT
            backdropVertices[i * 3 + 2] = z
        }
        corner(0, left, near)
        corner(1, right, near)
        corner(2, right, far)
        corner(3, left, far)
        backdrop.setVertices(backdropVertices)
        render(backdrop, shader, 0, 6)
    }

    private var frame = 0L

    /** Whether other parts of the map are in view than in the frame before */
    var isViewNew = false
        private set

    private fun collectVisible(camera: Map3DCamera) {
        frame++
        val before = visibleChunks.sumOf { (it.centerX * 31 + it.centerZ).toDouble() }
        visibleChunks.clear()
        visibleOffsets.clear()
        for (chunk in chunks) {
            if (!chunk.isKnown) continue
            val copies = if (grid.wrapWidth == 0f) 0 else 1
            for (copy in -copies..copies) {
                val offset = copy * grid.wrapWidth
                if (!camera.isVisible(chunk.centerX + offset, chunk.centerZ, chunk.halfWidth + chunk.reach, chunk.halfDepth + chunk.reach)) continue
                chunk.lastVisible = frame
                visibleChunks.add(chunk)
                visibleOffsets.add(offset)
            }
        }
        sortVisible()
        stats.chunks = visibleChunks.size
        isViewNew = visibleChunks.sumOf { (it.centerX * 31 + it.centerZ).toDouble() } != before
    }

    /** Builds what is in view, nearest first, but only for as long as a frame can spare. @return whether anything looks different now */
    private fun buildVisible(camera: Map3DCamera, isFarAway: Boolean): Boolean {
        fun distance(i: Int) = hypot(visibleChunks[i].centerX + visibleOffsets[i] - camera.targetX, visibleChunks[i].centerZ - camera.targetZ)
        val start = System.nanoTime()
        hasNewLook = false
        // On the way out much of what is there can only be seen from near. Giving that up is quicker than building everything else simpler.
        if (isFarAway && !isCrowded && meshBytes > MESH_BUDGET_BYTES) {
            isSeenFromAfar = true
            makeRoom()
        }
        // With some room to spare, or a chunk more or less would start it all over
        isCrowded = isCoarse && meshBytes > MESH_BUDGET_BYTES * (if (isCrowded) 9 else 10) / 10
        // Too coarse by now. The other way round it may well be finished.
        if (isWorkFar && !isFarAway) works.abandon()
        // First the bare land of all that is in view, as simple as from afar. That takes a moment only, and names and units have something to stand on.
        if (isOpening) works.work(Long.MAX_VALUE / 2) { visibleChunks.firstOrNull { it.ground == null }?.let { GroundJob(it, isFar = true) } }
        // Then what stands on it, as simple as from afar too, with the loading picture still there: nobody wants to see a bare land being furnished
        if (isOpening) {
            works.work(FIRST_SCENERY_NANOS) { visibleChunks.indices.filter { visibleChunks[it].scenery == null }.minByOrNull { distance(it) }?.let { visibleChunks[it] }?.let { if (it.isUnchecked) CheckJob(it) else SceneryJob(it, isFar = true) } }
            for (chunk in visibleChunks) if (chunk.scenery != null) chunk.rise = 1f
        }
        val isFirstPicture = isOpening
        isOpening = false
        isStill = lastX == camera.targetX && lastZ == camera.targetZ && lastWidth == camera.groundHalfWidthFar
        lastWidth = camera.groundHalfWidthFar
        // After a leap to somewhere else, or all the way out or in again
        isFilling = visibleChunks.any { isMissing(it, isFarAway) }
        val flight = flight
        // The first picture does not have to wait for anything else
        if (!isFirstPicture) works.work(BuildBudget.of((Gdx.graphics.deltaTime * 1e9f).toLong(), stats.buildNanos, isSettling || isAwaited, isStill, isFlying = flight != null, isFilling = isFilling && isStill)) {
            // On the way to somewhere else, what can be seen there comes first: what lies on the way is out of sight again in no time
            if (flight != null) nextAt(flight, isFarAway)?.let { return@work jobFor(it, isFarAway) }
            (visibleChunks.indices.filter { isAnythingWanted(visibleChunks[it], isFarAway) }.minByOrNull { distance(it) }?.let { visibleChunks[it] } ?: nextAhead(camera, isFarAway).takeUnless { isBuildingPaused })
                ?.let { jobFor(it, isFarAway) }
        }
        lastX = camera.targetX
        lastZ = camera.targetZ
        stats.buildNanos = System.nanoTime() - start
        stats.staleChunks = visibleChunks.count { isAnythingWanted(it, isFarAway) }
        // The view may be on its way to the first unit without orders
        if (stats.staleChunks == 0 && isStill) isSettling = false
        return hasNewLook
    }

    /** The view from where the map is moving to by itself, null while it is not */
    var flight: Map3DCamera? = null

    /** What is still to be built for the view from there, from its middle outwards */
    private fun nextAt(there: Map3DCamera, isFarAway: Boolean): Chunk? {
        var next: Chunk? = null
        var least = Float.MAX_VALUE
        for (chunk in chunks) {
            if (!chunk.isKnown) continue
            val x = grid.wrapNear(chunk.centerX, there.targetX)
            if (!there.isVisible(x, chunk.centerZ, chunk.halfWidth, chunk.halfDepth)) continue
            if (chunk.lastVisible < frame - 1) chunk.lastVisible = frame - 1 // Or it would be the first to go
            val distance = hypot(x - there.targetX, chunk.centerZ - there.targetZ)
            if (distance >= least || !isAnythingWanted(chunk, isFarAway)) continue
            least = distance
            next = chunk
        }
        return next
    }

    /**
     *  Builds the view from [there] without drawing anything, for as long as the last picture stays on the screen instead: first the land of all of it, then
     *  what stands on it, both from the middle outwards. It is as simple as from afar, which takes about half the time. The rest follows once it is shown.
     *  @return how much of it is still bare, 0 to 1
     */
    fun buildAhead(there: Map3DCamera, isCoarse: Boolean, isFarAway: Boolean): Float {
        val start = System.nanoTime()
        isTrimmed = false
        this.isCoarse = isCoarse
        this.isFarAway = isFarAway
        collectVisible(there)
        if (isWorkFar && !isFarAway) works.abandon()
        fun distance(i: Int) = hypot(visibleChunks[i].centerX + visibleOffsets[i] - there.targetX, visibleChunks[i].centerZ - there.targetZ)
        fun nearest(isWanted: (Chunk) -> Boolean) = visibleChunks.indices.filter { isWanted(visibleChunks[it]) }.minByOrNull { distance(it) }?.let { visibleChunks[it] }
        works.work(BuildBudget.of((Gdx.graphics.deltaTime * 1e9f).toLong(), stats.buildNanos, isSettling = true)) {
            nearest { it.ground == null && !it.isInWork }?.let { GroundJob(it, isFar = true) }
                ?: nearest { it.scenery == null && !it.isInWork }?.let { if (it.isUnchecked) CheckJob(it) else SceneryJob(it, isFar = true) }
        }
        // It is all there when the picture changes, and does not have to grow
        for (chunk in visibleChunks) if (chunk.scenery != null) chunk.rise = 1f
        stats.buildNanos = System.nanoTime() - start
        return bareness(there)
    }

    /** 0 if all that is to be seen from [there] has been built, 1 if nothing has. Bare land counts half. */
    fun bareness(there: Map3DCamera): Float {
        var all = 0f
        var bare = 0f
        for (chunk in chunks) {
            if (!chunk.isKnown) continue
            val x = grid.wrapNear(chunk.centerX, there.targetX)
            if (!there.isVisible(x, chunk.centerZ, chunk.halfWidth, chunk.halfDepth)) continue
            // What is in the middle is what one looks at
            val weight = 1f / (4f + hypot(x - there.targetX, chunk.centerZ - there.targetZ))
            all += weight
            if (chunk.ground == null) bare += weight else if (chunk.scenery == null) bare += weight / 2
        }
        return if (all == 0f) 0f else bare / all
    }

    /** Not only out of date: what can be seen there is much less than what belongs there */
    private fun isMissing(chunk: Chunk, isFarAway: Boolean) =
        chunk.ground == null || chunk.scenery == null || chunk.isIncomplete || !isFarAway && chunk.scenery?.isFar == true || !isCoarse && chunk.isGroundFar

    private var lastX = 0f
    private var lastWidth = 0f
    /** Neither moved nor zoomed since the last frame */
    private var isStill = false
    private var lastZ = 0f

    /** Set while the computer plays: it needs all the time there is, and at the end of the turn everything is compared once more anyway.
     *  Only where nothing has been built yet something will be, for a player who looks around meanwhile. */
    var isBuildingPaused = false

    /** Not a function type of Kotlin, which would make an object of each number */
    fun interface TileAction { fun at(tile: Int) }

    /** All tiles of the chunks that may be in view, and some around them */
    fun forEachTileNear(camera: Map3DCamera, action: TileAction) {
        for (i in chunks.indices) {
            val chunk = chunks[i]
            var isNear = camera.isVisible(chunk.centerX, chunk.centerZ, chunk.halfWidth + 1f, chunk.halfDepth + 1f)
            if (grid.wrapWidth > 0f) for (copy in -1..1 step 2) isNear = isNear || camera.isVisible(chunk.centerX + copy * grid.wrapWidth, chunk.centerZ, chunk.halfWidth + 1f, chunk.halfDepth + 1f)
            if (isNear) for (tile in chunk.tiles) action.at(tile)
        }
    }

    /** While the map is moving and all that is in view is there: what will come into view next, if there is room for it */
    private fun nextAhead(camera: Map3DCamera, isFarAway: Boolean): Chunk? {
        val aheadX = sign(camera.targetX - lastX)
        val aheadZ = sign(camera.targetZ - lastZ)
        if (aheadX == 0f && aheadZ == 0f || meshBytes > MESH_BUDGET_BYTES * 3 / 4) return null
        val next = chunks.filter { it.isKnown && it.lastVisible != frame && isAnythingWanted(it, isFarAway) }.minByOrNull {
            val dx = grid.wrapNear(it.centerX, camera.targetX) - camera.targetX
            val dz = it.centerZ - camera.targetZ
            hypot(dx, dz) - (aheadX * dx + aheadZ * dz) * 0.5f
        } ?: return null
        if (!camera.isVisible(grid.wrapNear(next.centerX, camera.targetX), next.centerZ, next.halfWidth + AHEAD, next.halfDepth + AHEAD)) return null
        next.lastVisible = frame - 1 // Or it would be the first to go
        return next
    }

    /** The screen this scene was made for may be asked to draw once more after its successor took over */
    var isDisposed = false
        private set

    override fun dispose() {
        if (isDisposed) return
        isDisposed = true
        works.abandon()
        if (isNoPaintUsed) owned.add(noPaint)
        smallBuffer?.let { owned.add(it) }
        owned.add(Disposable { farMeshes.clear() })
        for (chunk in chunks) {
            chunk.ground?.let { owned.add(it) }
            chunk.scenery?.let { owned.add(Disposable { it.dispose() }) }
        }
        disposeAll(owned)
    }

    companion object {
        /** From the middle of a bridge to its rail, and a little more for whoever leans on that */
        private const val BRIDGE_REACH = 0.15f
        private const val DECK_LIFT = 0.012f
        private const val CHUNK_TILES = 8
        /** So many chunks wide and deep is what is drawn at once from high above, see [FarMeshes] */
        private const val BLOCK_CHUNKS = 2
        /** Of the stages of a city's damage, while there is fallout around it */
        private const val AFTER_NUKE = 2
        private const val GRID_STRENGTH = 0.20f
        /** For their shadows natural wonders are as detailed as from the usual distance */
        private const val SHADOW_LANDMARK_POINTS = 24f
        private const val PHONE_POINTS_ACROSS = 393f
        /** Whoever has these levels the ground for them */
        private val FARMED = setOf("Farm", "Plantation", "Pasture", "Polder")
        /** Every frame and for every chunk, so without an iterator */
        private inline fun <T> List<T>.forEachPart(action: (T) -> Unit) {
            for (i in indices) action(this[i])
        }

        /** Grass and flowers cast shadows when this much of the land is in view, or less. World units. */
        private const val DETAILED_SHADOWS_BELOW = 10f
        /** [Map3DCamera.pointsPerUnit] from which on buildings get all their details. A house is 0.4 units wide: 17 points here, 50 pixels on an iPhone 16.
         *  Compared there, windows begin to show at 13 points and nobody misses them; at 17 they do. It is also so near that less land is in view than where
         *  the details begin to cost more than anything else in the game. */
        private const val DETAILED_FROM_POINTS = 42f
        /** The same for tufts of grass: from where on they begin to grow, and are as large as they get. That is at zooms of 1.4 and 2.1. */
        private const val MEADOWS_FROM_POINTS = 23f
        private const val MEADOWS_WHOLE_POINTS = 35f
        private const val DETAILED_FROM_POINTS_FULL = 37f
        /** What all of the detailed buildings in view may have. The chunk of a large city in a late game has up to 121,000. */
        private const val DETAILED_TRIANGLES = 250_000
        private const val DETAILED_TRIANGLES_FULL = 360_000
        /** Real pixels per unit, as that decides whether they flicker, from which on the lines on roads are seen, and are seen in full */
        private const val LINES_FROM = 32f
        private const val LINES_WHOLE = 60f
        /** The most that is ever in view is about half of this */
        /** What needs ships to get there. Treaties and open borders do not. */
        private val GOODS = setOf(TradeOfferType.Luxury_Resource, TradeOfferType.Strategic_Resource, TradeOfferType.Gold_Per_Turn)
        /** From this size on rails are as wide as two pixels, and on with bolts and bevels; and how many triangles all of them may have */
        private const val CLOSE_WAYS_FROM_ZOOM = 2.3f
        private const val CLOSEST_WAYS_FROM_ZOOM = 4.2f
        private const val CLOSE_WAYS_TRIANGLES = 90_000
        private const val CLOSE_WAYS_TRIANGLES_FULL = 150_000
        private const val MESH_BUDGET_BYTES = 48L * 1024 * 1024
        /** Enough for all that is in view. In a hurry it goes on after the first picture. */
        private const val FIRST_SCENERY_NANOS = 3_000_000_000L
        private const val RISE_SECONDS = 0.45f
        /** For buildings to get their details, or lose them */
        private const val DETAIL_SECONDS = 0.35f
        /** How far beyond the edge of the view chunks are built while it moves, in world units */
        private const val AHEAD = 7f
        private const val SMALL_BELOW_ZOOM = 0.85f
        private const val BARE_BELOW_ZOOM = 0.75f
        /** Barely below the paper drawn by the ground itself */
        private const val BACKDROP_HEIGHT = -0.02f

        private var current: Map3DScene? = null
        /** Then everything has been read already */
        val isThere get() = current != null

        /** The scene for this game and viewer. Must be called on the GL thread. */
        fun obtain(gameInfo: GameInfo): Map3DScene {
            val size = gameInfo.tileMap.mapParameters.mapSize
            val key = "${gameInfo.gameId} ${gameInfo.tileMap.tileList.size} ${size.width} ${size.height} ${gameInfo.tileMap.mapParameters.shape}"
            current?.let { if (it.key == key) return it }
            release()
            DeviceNeeds.ofThisDevice().check()
            val start = System.nanoTime()
            val owned = ArrayList<Disposable>()
            return try {
                Map3DScene(key, gameInfo, owned).also {
                    current = it
                    Log.debug("3D map scene created in %s ms", (System.nanoTime() - start) / 1_000_000)
                }
            } catch (ex: Throwable) {
                disposeAll(owned)
                throw ex
            }
        }

        /** Goes on if one of them fails, as may happen when the graphics context is in trouble */
        private fun disposeAll(resources: MutableList<Disposable>) {
            for (resource in resources) try {
                resource.dispose()
            } catch (ex: Throwable) {
                Log.error("Cannot free a part of the 3D map", ex)
            }
            resources.clear()
        }

        /** The scene of this game if there is one, without making it */
        fun peek(gameInfo: GameInfo): Map3DScene? = current?.takeIf { it.grid.tileMap === gameInfo.tileMap }

        /** Call when the world is out of sight for longer than a glance at another screen */
        fun trimMemory() {
            current?.trim()
        }

        fun release() {
            val old = current
            current = null
            old?.dispose()
        }
    }
}

/** Size on the GPU */
internal val Mesh.bytes get() = numVertices * vertexSize.toLong() + numIndices * 2L
