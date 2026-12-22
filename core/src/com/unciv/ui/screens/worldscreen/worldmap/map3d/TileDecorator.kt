package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.ui.components.tilegroups.TileSetStrings
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.CORNER_Z
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_X
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D.Companion.NEIGHBOR_Z
import com.unciv.view.CivView
import com.unciv.view.ForeignCityView
import com.unciv.view.TileView
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt
import kotlin.random.Random

/** Everything standing or lying on the ground of one chunk, except units */
internal class ChunkScenery(val props: Mesh?, val decals: Mesh?, val sprites: BillboardBatch, val shadowCasters: ShadowCasters) {
    fun dispose() {
        props?.dispose()
        decals?.dispose()
        sprites.dispose()
    }
}

/**
 *  Turns what the player knows about a tile into scenery: trees, cities, improvements, resources, roads and borders.
 *  What has no low-poly version yet is drawn with its sprite from the current tileset.
 */
internal class TileDecorator(private val grid: HexGrid3D, private val field: TerrainField) {
    private val sample = TerrainField.Sample()
    private lateinit var props: PropBuilder
    private lateinit var decals: DecalBuilder
    private lateinit var sprites: BillboardBatch
    private lateinit var random: Random
    private var tile = 0

    /** Changes whenever the tile's scenery would look different */
    fun signature(view: TileView, civView: CivView): Int {
        if (!view.isExplored() && !view.isForceVisible()) return 0
        val settings = UncivGame.Current.settings
        var hash = 1
        fun add(value: Any?) { hash = hash * 31 + value.hashCode() }
        for (feature in view.terrainFeatures) add(feature)
        add(view.naturalWonder)
        add(settings.tileSet)
        if (settings.showPixelImprovements) {
            add(view.getShownImprovement())
            add(view.improvementIsPillaged)
            add(view.getViewableResource(civView)?.name)
        }
        // Only what decides the shape of the borders: owner here and around
        val owner = view.getOwner()
        add(owner?.civName)
        if (owner != null) for (k in 0 until 6) add(ownerOf(neighborView(view, k)))
        add(view.roadStatus)
        if (view.roadStatus != RoadStatus.None) for (k in 0 until 6) add(neighborView(view, k)?.roadStatus)
        if (view.isCityCenter()) {
            val city = view.owningCity()!!
            add(city.getPopulationCount())
            add(city.owningCiv().getEraNumber())
            add(hasWalls(city))
        }
        return hash
    }

    private fun neighborView(view: TileView, k: Int): TileView? {
        val index = grid.neighbors[grid.indexOf(view) * 6 + k]
        if (index < 0) return null
        val neighbor = view.tileMapView.getTile(grid.tileMap.tileList[index])
        return if (neighbor.isExplored() || neighbor.isForceVisible()) neighbor else null
    }

    /** Typical height of the trees or houses on a tile */
    fun canopyHeight(view: TileView) = when {
        view.isCityCenter() -> 0.35f
        Constants.forest in view.terrainFeatures || Constants.jungle in view.terrainFeatures -> 0.45f
        else -> 0f
    }

    private fun ownerOf(view: TileView?) = view?.getOwner()?.civName

    fun build(views: List<TileView>, civView: CivView, strings: TileSetStrings): ChunkScenery {
        props = PropBuilder()
        decals = DecalBuilder(field, grid)
        sprites = BillboardBatch()
        sprites.begin()
        // Sprites are transparent, so they have to be drawn from back to front
        for (view in views.sortedBy { grid.z[grid.indexOf(it)] })
            if (view.isExplored() || view.isForceVisible()) decorate(view, civView, strings)
        sprites.finish()
        return ChunkScenery(props.toMesh(), decals.toMesh(), sprites, props.shadows)
    }

    private fun decorate(view: TileView, civView: CivView, strings: TileSetStrings) {
        tile = grid.indexOf(view)
        random = Random(tile)

        addBorders(view)
        addRoads(view)

        if (view.isCityCenter()) {
            addCity(view.owningCity()!!)
            return
        }
        if (view.naturalWonder != null && !field.shapesWonder(view.naturalWonder!!))
            addSprite(strings.orFallback { getTile(view.naturalWonder!!) }, scale = 1f)

        val showImprovements = UncivGame.Current.settings.showPixelImprovements
        val improvement = if (showImprovements) view.getShownImprovement() else null
        val resource = if (showImprovements) view.getViewableResource(civView)?.name else null
        addVegetation(view, hasClearing = improvement != null || resource != null)
        if (resource != null && !addResource(resource)) addSprite(strings.orFallback { getTile(resource) }, 0.8f)
        if (improvement != null && !addImprovement(improvement, view, resource)) {
            val pillaged = if (view.improvementIsPillaged) "-Pillaged" else ""
            if (!addSprite(strings.orFallback { getTile(improvement + pillaged) }, 0.8f))
                addSprite(strings.orFallback { getTile(improvement) }, 0.8f)
        }
    }

    private fun addSprite(location: String, scale: Float) =
        sprites.addTileImage(location, grid.x[tile], field.groundHeight(tile, sample), grid.z[tile], scale, up = 0.05f, towardsEye = 0.9f)

    /** Ground height at a place relative to the tile's centre */
    private fun ground(localX: Float, localZ: Float) = field.surfaceHeight(tile, grid.x[tile] + localX, grid.z[tile] + localZ, sample)

    /** Calls [action] with a position relative to the tile's centre and its world position, for places dry enough to stand on */
    private inline fun at(localX: Float, localZ: Float, action: (x: Float, y: Float, z: Float) -> Unit) {
        val x = grid.x[tile] + localX
        val z = grid.z[tile] + localZ
        field.sample(tile, x, z, sample, heightOnly = true)
        if (sample.height > 0.02f && sample.river > 0.55f) action(x, sample.height, z)
    }

    private fun angle() = random.nextFloat() * 2 * PI.toFloat()

    /** Evenly spread but irregular spots across the tile */
    private inline fun scatter(count: Int, innerRadius: Float, action: (localX: Float, localZ: Float) -> Unit) {
        val start = angle()
        for (i in 0 until count) {
            // Golden angle spiral, shaken
            val radius = mix(innerRadius, 0.92f, sqrt((i + random.nextFloat()) / count))
            val direction = start + i * 2.39996f + (random.nextFloat() - 0.5f) * 0.5f
            action(cos(direction) * radius, sin(direction) * radius)
        }
    }

    //region Nature

    private fun addVegetation(view: TileView, hasClearing: Boolean) {
        val features = view.terrainFeatures
        val clearing = if (hasClearing) 0.55f else 0.40f
        when {
            Constants.forest in features -> {
                val isCold = view.baseTerrain == Constants.tundra || view.baseTerrain == Constants.snow
                scatter(if (hasClearing) 15 else 20, clearing) { localX, localZ ->
                    at(localX, localZ) { x, y, z ->
                        val size = 0.40f + random.nextFloat() * 0.20f
                        val tone = 0.85f + random.nextFloat() * 0.35f
                        if (isCold) props.conifer(x, y, z, size, COLD_PINE.shade(tone), angle())
                        else if (random.nextFloat() < 0.4f) props.conifer(x, y, z, size * 1.1f, PINE.shade(tone), angle())
                        else props.broadleaf(x, y, z, size, OAK.shade(tone), angle())
                    }
                }
            }
            Constants.jungle in features -> scatter(if (hasClearing) 16 else 22, clearing) { localX, localZ ->
                at(localX, localZ) { x, y, z ->
                    val size = 0.44f + random.nextFloat() * 0.24f
                    if (random.nextFloat() < 0.3f) props.palm(x, y, z, size * 1.15f, angle())
                    else props.broadleaf(x, y, z, size, JUNGLE.shade(0.8f + random.nextFloat() * 0.4f), angle())
                }
            }
            TerrainField.OASIS in features -> scatter(7, 0.42f) { localX, localZ ->
                at(localX * 0.75f, localZ * 0.75f) { x, y, z -> props.palm(x, y, z, 0.42f + random.nextFloat() * 0.14f, angle()) }
            }
            TerrainField.MARSH in features -> scatter(14, 0.2f) { localX, localZ ->
                at(localX, localZ) { x, y, z -> props.cone(x, y, z, 0.035f, 0f, 0.14f + random.nextFloat() * 0.08f, 3, REED, 1f) }
            }
            TerrainField.ATOLL in features -> scatter(5, 0.5f) { localX, localZ ->
                at(localX * 0.65f, localZ * 0.65f) { x, y, z -> props.palm(x, y, z, 0.32f, angle()) }
            }
            // A few bushes and stones so open land is not bare
            view.isLand && view.baseTerrain != Constants.mountain && view.naturalWonder == null -> scatter(3, 0.55f) { localX, localZ ->
                at(localX, localZ) { x, y, z ->
                    when (view.baseTerrain) {
                        Constants.grassland, Constants.plains ->
                            if (random.nextFloat() < 0.55f) props.blob(x, y - 0.02f, z, 0.06f + random.nextFloat() * 0.04f, 0.11f, 5, OAK.shade(1.15f), angle())
                        else -> if (random.nextFloat() < 0.5f) props.boulder(x, y, z, 0.07f + random.nextFloat() * 0.06f, STONE, random)
                    }
                }
            }
        }
    }

    /** @return false if there is no low-poly version */
    private fun addResource(name: String): Boolean {
        when (name) {
            "Cattle" -> herd(3, 0.17f, Paint(0.50f, 0.31f, 0.18f), Paint(0.80f, 0.72f, 0.60f))
            "Horses" -> herd(3, 0.18f, Paint(0.42f, 0.24f, 0.13f))
            "Sheep" -> herd(4, 0.13f, Paint(0.93f, 0.91f, 0.85f), Paint(0.25f, 0.22f, 0.20f))
            "Deer" -> herd(3, 0.15f, Paint(0.62f, 0.42f, 0.24f))
            "Bison" -> herd(3, 0.20f, Paint(0.30f, 0.20f, 0.13f))
            "Ivory" -> herd(2, 0.27f, Paint(0.55f, 0.53f, 0.52f))
            "Stone" -> boulders(6, STONE)
            "Marble" -> boulders(5, Paint(0.94f, 0.93f, 0.90f))
            "Iron" -> boulders(5, Paint(0.55f, 0.32f, 0.24f))
            "Coal" -> boulders(6, Paint(0.17f, 0.17f, 0.18f))
            "Copper" -> boulders(5, Paint(0.72f, 0.42f, 0.24f))
            "Gold Ore" -> boulders(5, Paint(0.88f, 0.70f, 0.24f))
            "Silver" -> boulders(5, Paint(0.78f, 0.80f, 0.84f))
            "Gems" -> boulders(5, Paint(0.52f, 0.28f, 0.70f))
            "Salt" -> boulders(6, Paint(0.95f, 0.93f, 0.90f))
            "Aluminum" -> boulders(5, Paint(0.70f, 0.74f, 0.78f))
            "Wheat" -> crops(Paint(0.88f, 0.73f, 0.30f, 0.6f), 26)
            "Cotton" -> crops(Paint(0.95f, 0.95f, 0.93f, 0.4f), 16)
            "Sugar" -> crops(Paint(0.55f, 0.72f, 0.30f, 0.6f), 22)
            "Dyes" -> crops(Paint(0.55f, 0.25f, 0.62f, 0.4f), 16)
            "Spices" -> crops(Paint(0.80f, 0.36f, 0.16f, 0.4f), 16)
            "Wine" -> crops(Paint(0.42f, 0.24f, 0.45f, 0.3f), 18)
            "Silk", "Incense" -> crops(Paint(0.60f, 0.66f, 0.38f, 0.4f), 14)
            "Bananas", "Citrus" -> scatter(6, 0.5f) { localX, localZ ->
                at(localX, localZ) { x, y, z ->
                    if (name == "Bananas") props.palm(x, y, z, 0.36f, angle())
                    else props.broadleaf(x, y, z, 0.34f, Paint(0.86f, 0.62f, 0.16f, 0.5f), angle())
                }
            }
            "Fish" -> afloat(5) { x, z -> fish(x, z, 0.11f, Paint(0.60f, 0.70f, 0.74f)) }
            "Crab" -> afloat(4) { x, z -> props.blob(x, -0.03f, z, 0.055f, 0.07f, 6, Paint(0.80f, 0.32f, 0.18f)) }
            "Whales" -> afloat(2) { x, z -> fish(x, z, 0.32f, Paint(0.22f, 0.29f, 0.36f)) }
            "Pearls" -> afloat(5) { x, z -> props.blob(x, -0.02f, z, 0.045f, 0.06f, 6, Paint(0.96f, 0.93f, 0.92f)) }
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

    private fun herd(count: Int, size: Float, coat: Paint, head: Paint = coat) = scatter(count, 0.45f) { localX, localZ ->
        at(localX * 0.8f, localZ * 0.8f) { x, y, z -> props.animal(x, y, z, size, angle(), coat, head) }
    }

    private fun boulders(count: Int, paint: Paint) = scatter(count, 0.42f) { localX, localZ ->
        at(localX * 0.85f, localZ * 0.85f) { x, y, z -> props.boulder(x, y, z, 0.14f + random.nextFloat() * 0.12f, paint.shade(0.85f + random.nextFloat() * 0.3f), random) }
    }

    private fun crops(paint: Paint, count: Int) = scatter(count, 0.4f) { localX, localZ ->
        at(localX * 0.9f, localZ * 0.9f) { x, y, z ->
            // Tufts, with a little green at the foot of each
            props.blob(x, y - 0.02f, z, 0.075f, 0.08f, 5, OAK.shade(1.1f), angle())
            for (i in 0 until 3) props.cone(x + (random.nextFloat() - 0.5f) * 0.10f, y, z + (random.nextFloat() - 0.5f) * 0.10f, 0.012f, 0.030f, 0.13f, 4, paint, 0.8f)
        }
    }

    //endregion
    //region Improvements

    /** @return false if there is no low-poly version */
    private fun addImprovement(name: String, view: TileView, resource: String?): Boolean {
        // Pillaged improvements keep their sprite, which shows the damage
        if (view.improvementIsPillaged) return false
        val improvement = view.getRuleset().tileImprovements[name] ?: return false
        when {
            improvement.isBarbarianCampEquivalent() -> encampment()
            improvement.isAncientRuinsEquivalent() -> ruins()
            name == "Farm" -> farm(view.baseTerrain == Constants.desert)
            name == "Mine" -> at(-0.05f, -0.48f) { x, y, z ->
                props.blob(x - 0.05f, y - 0.08f, z - 0.10f, 0.38f, 0.42f, 7, STONE.shade(0.85f), 0.3f)
                props.box(x, y - 0.02f, z + 0.24f, 0.24f, 0.24f, 0.10f, 0f, Paint(0.10f, 0.08f, 0.07f))
                for (side in intArrayOf(-1, 1)) props.box(x + 0.13f * side, y - 0.02f, z + 0.27f, 0.05f, 0.28f, 0.08f, 0f, TIMBER)
                props.box(x, y + 0.23f, z + 0.27f, 0.36f, 0.05f, 0.09f, 0f, TIMBER)
                props.house(x + 0.50f, ground(0.45f, -0.35f), z + 0.13f, 0.20f, 0.5f, TIMBER, THATCH)
            }
            name == "Quarry" -> {
                scatter(8, 0.42f) { localX, localZ ->
                    at(localX * 0.8f, localZ * 0.8f) { x, y, z ->
                        val size = 0.13f + random.nextFloat() * 0.10f
                        props.box(x, y - 0.02f, z, size, size * 0.8f, size, angle(), Paint(0.84f, 0.80f, 0.70f))
                    }
                }
                at(0.35f, -0.4f) { x, y, z -> props.house(x, y, z, 0.20f, 0.4f, TIMBER, THATCH) }
            }
            name == "Pasture" -> {
                fence(0.72f)
                at(-0.32f, -0.42f) { x, y, z -> props.house(x, y, z, 0.24f, 0.3f, TIMBER, THATCH) }
            }
            name == "Camp" -> {
                at(-0.35f, -0.35f) { x, y, z -> tent(x, y, z, 0.26f, 0.6f, HIDE) }
                at(0.30f, -0.45f) { x, y, z -> tent(x, y, z, 0.22f, 2.2f, HIDE.shade(0.88f)) }
            }
            name == "Plantation" -> {
                // Rows of bushes; the resource's own plants stand among them
                if (resource == null || resource == "Silk" || resource == "Incense")
                    for (row in -2..2) for (column in -3..3) at(column * 0.2f, row * 0.26f - 0.05f) { x, y, z ->
                        if (row != 0 || column !in -1..1) props.blob(x, y - 0.01f, z, 0.06f, 0.12f, 5, OAK.shade(1.2f), 0f)
                    }
                at(0.38f, -0.46f) { x, y, z -> props.house(x, y, z, 0.24f, -0.4f, PLASTER, TILE_ROOF) }
            }
            name == "Lumber mill" -> {
                at(0f, -0.40f) { x, y, z -> props.house(x, y, z, 0.28f, 0.2f, TIMBER, TIMBER.shade(0.75f)) }
                at(0.34f, -0.22f) { x, y, z ->
                    for (log in 0..2) props.box(x, y + (if (log == 2) 0.05f else 0f), z + 0.06f * (if (log == 2) 0.5f else log.toFloat()), 0.24f, 0.05f, 0.05f, 0.2f, TIMBER.shade(1.2f))
                }
            }
            name == "Trading post" -> {
                at(-0.36f, -0.34f) { x, y, z -> props.house(x, y, z, 0.24f, 0.5f, PLASTER, TILE_ROOF) }
                at(0.05f, -0.52f) { x, y, z -> props.house(x, y, z, 0.26f, -0.1f, PLASTER, THATCH) }
                at(0.42f, -0.28f) { x, y, z -> tent(x, y, z, 0.20f, -0.5f, Paint(0.72f, 0.24f, 0.18f)) }
            }
            name == "Fort" || name == "Citadel" -> palisade(0.62f, STONE, 0.24f)
            name == "Fishing Boats" -> {
                props.boat(grid.x[tile] - 0.35f, 0f, grid.z[tile] - 0.2f, 0.30f, 0.5f)
                props.boat(grid.x[tile] + 0.40f, 0f, grid.z[tile] + 0.15f, 0.26f, 2.4f)
            }
            else -> return false
        }
        return true
    }

    private fun tent(x: Float, y: Float, z: Float, size: Float, turn: Float, paint: Paint) =
        props.run {
            cast(x, z, size * 0.4f, size * 0.6f)
            gable(x, y - 0.01f, z, size, size * 0.8f, size * 0.9f, turn, paint, paint.shade(0.55f))
        }

    private fun farm(isIrrigated: Boolean) {
        // Fields of furrows lying in different directions around the centre
        for (i in 0 until 5) {
            val direction = i * 2 * PI.toFloat() / 5 + 0.35f
            val fieldX = cos(direction) * 0.54f
            val fieldZ = sin(direction) * 0.52f
            val furrow = direction + 0.5f + random.nextFloat() * 0.5f
            val alongX = cos(furrow)
            val alongZ = sin(furrow)
            val ripe = random.nextFloat()
            for (row in -2..2) {
                val shade = if (row % 2 == 0) 1f else 0.80f
                val color = MeshWriter.packBytes(
                    mix(0.44f, 0.80f, ripe) * shade, mix(0.58f, 0.66f, ripe) * shade, mix(0.20f, 0.27f, ripe) * shade, if (isIrrigated) 1f else 0.92f
                )
                val rowX = fieldX - alongZ * row * 0.088f
                val rowZ = fieldZ + alongX * row * 0.088f
                decals.strip(tile, rowX - alongX * 0.24f, rowZ - alongZ * 0.24f, rowX + alongX * 0.24f, rowZ + alongZ * 0.24f, 0.088f, color, 3)
            }
        }
        at(0.12f, -0.12f) { x, y, z -> props.house(x, y, z, 0.18f, random.nextFloat(), PLASTER, THATCH) }
    }

    private fun fence(radius: Float) {
        for (side in 0 until 6) for (post in 0 until 3) {
            if (side == 4) continue // gate towards the viewer
            val t = post / 3f
            val localX = mix(CORNER_X[side], CORNER_X[(side + 1) % 6], t + 0.17f) * radius
            val localZ = mix(CORNER_Z[side], CORNER_Z[(side + 1) % 6], t + 0.17f) * radius
            val turn = (side + 2) * PI.toFloat() / 3
            at(localX, localZ) { x, y, z -> props.box(x, y + 0.05f, z, 0.24f, 0.025f, 0.02f, turn, TIMBER.shade(1.3f)) }
            at(localX, localZ) { x, y, z -> props.box(x, y - 0.02f, z, 0.03f, 0.13f, 0.03f, turn, TIMBER) }
        }
    }

    private fun palisade(radius: Float, paint: Paint, height: Float) {
        for (i in 0 until 20) {
            if (i == 5) continue // gate towards the viewer
            val direction = i * 2 * PI.toFloat() / 20
            at(cos(direction) * radius, sin(direction) * radius) { x, y, z ->
                props.box(x, y - 0.03f, z, 0.20f, height + (i % 2) * 0.03f, 0.05f, PI.toFloat() / 2 - direction, paint)
                props.cast(x, z, 0.08f, height)
            }
        }
    }

    private fun encampment() {
        palisade(0.66f, TIMBER, 0.20f)
        at(-0.28f, -0.22f) { x, y, z -> tent(x, y, z, 0.32f, 0.5f, Paint(0.62f, 0.20f, 0.15f)) }
        at(0.28f, -0.26f) { x, y, z -> tent(x, y, z, 0.28f, 2.4f, HIDE) }
        at(0.02f, 0.02f) { x, y, z -> props.cone(x, y, z, 0.06f, 0f, 0.14f, 5, Paint(1f, 0.55f, 0.12f, 1f)) }
    }

    private fun ruins() {
        val pale = Paint(0.80f, 0.79f, 0.70f)
        for (i in 0 until 9) {
            val direction = i * 2 * PI.toFloat() / 9 + 0.2f
            at(cos(direction) * 0.56f, sin(direction) * 0.5f) { x, y, z ->
                props.cone(x, y - 0.02f, z, 0.055f, 0.05f, 0.10f + random.nextFloat() * 0.36f, 6, pale.shade(0.85f + random.nextFloat() * 0.2f))
            }
        }
        at(0f, -0.30f) { x, y, z ->
            props.box(x, y - 0.02f, z, 0.46f, 0.08f, 0.32f, 0.1f, pale)
            props.box(x - 0.1f, y + 0.05f, z, 0.20f, 0.10f, 0.22f, 0.1f, pale.shade(0.9f))
        }
    }

    private fun hasWalls(city: ForeignCityView) = city.getCity().cityConstructions.getBuiltBuildings().any { it.cityStrength > 3 } // more than a Palace has

    private fun addCity(city: ForeignCityView) {
        val era = city.owningCiv().getEraNumber()
        val houses = min(12 + city.getPopulationCount() * 2, 44)
        val isAncient = era < 2
        val isModern = era >= 5
        val walls = if (isAncient) Paint(0.80f, 0.69f, 0.50f) else if (isModern) Paint(0.72f, 0.73f, 0.74f) else PLASTER
        val roof = if (isAncient) THATCH else if (isModern) Paint(0.42f, 0.43f, 0.46f) else TILE_ROOF

        // The heart of the city: a stepped temple, later a hall with a spire, later towers
        at(0f, -0.12f) { x, y, z ->
            props.cast(x, z, 0.22f, 0.40f)
            if (isModern) for (i in 0 until 5) {
                val towerX = x + (i - 2) * 0.17f
                val height = 0.75f - abs(i - 2) * 0.16f + random.nextFloat() * 0.12f
                props.box(towerX, y - 0.05f, z + (i % 2) * 0.16f, 0.14f, height, 0.14f, 0f, Paint(0.52f, 0.62f, 0.70f), walls)
            } else if (isAncient) {
                props.box(x, y - 0.05f, z, 0.46f, 0.17f, 0.40f, 0.12f, walls)
                props.box(x, y + 0.12f, z, 0.32f, 0.12f, 0.28f, 0.12f, walls.shade(1.06f))
                props.house(x, y + 0.24f, z, 0.20f, 0.12f, walls.shade(1.12f), roof)
            } else {
                props.house(x, y, z, 0.42f, 0.12f, walls, roof)
                props.box(x - 0.18f, y, z + 0.02f, 0.13f, 0.44f, 0.13f, 0.12f, walls)
                props.cone(x - 0.18f, y + 0.44f, z + 0.02f, 0.11f, 0f, 0.24f, 4, roof, 0.4f, 0.9f)
            }
        }
        scatter(houses, 0.36f) { localX, localZ ->
            at(localX * 0.90f, localZ * 0.90f) { x, y, z ->
                val size = 0.17f + random.nextFloat() * 0.08f
                // Streets roughly face the centre
                val turn = atan2(localX, localZ) + (random.nextFloat() - 0.5f) * 0.4f
                val tone = 0.9f + random.nextFloat() * 0.18f
                if (isModern) props.cast(x, z, size * 0.5f, size * 1.2f)
                if (isModern) props.box(x, y - 0.03f, z, size, size * (0.8f + random.nextFloat() * 1.2f), size, turn, walls.shade(tone), roof)
                else props.house(x, y, z, size, turn, walls.shade(tone), roof.shade(tone))
            }
        }
        if (hasWalls(city))
            palisade(0.88f, STONE, 0.16f)
    }

    //endregion
    //region On the ground

    private fun addRoads(view: TileView) {
        if (view.roadStatus == RoadStatus.None) return
        for (k in 0 until 6) {
            val other = neighborView(view, k)?.roadStatus ?: continue
            if (other == RoadStatus.None) continue
            val isRailroad = other == RoadStatus.Railroad && view.roadStatus == RoadStatus.Railroad
            // Each tile draws its own half. The bend is the same seen from both sides, so the halves meet.
            val edgeX = NEIGHBOR_X[k] / 2
            val edgeZ = NEIGHBOR_Z[k] / 2
            val color = if (isRailroad) RAIL else ROAD
            val width = if (isRailroad) 0.15f else 0.13f
            decals.strip(tile, 0f, 0f, edgeX, edgeZ, width, color, 6)
            if (isRailroad) {
                val length = HexGrid3D.HALF_ROW
                for (side in intArrayOf(-1, 1)) {
                    val sideX = -edgeZ / length * 0.04f * side
                    val sideZ = edgeX / length * 0.04f * side
                    decals.strip(tile, sideX, sideZ, edgeX + sideX, edgeZ + sideZ, 0.018f, STEEL, 6)
                }
            }
        }
    }

    /**
     *  A band just inside the border, in the owner's two colours. Corners are cut so that bands of neighbouring tiles join up:
     *  towards our own tile's centre if both neighbours at the corner are foreign, along the shared edge if one of them is ours.
     */
    private fun addBorders(view: TileView) {
        val owner = view.getOwner() ?: return
        val isOurs = BooleanArray(6) { k ->
            // Beyond the map there is nobody to draw a border against
            grid.neighbors[tile * 6 + k] < 0 || ownerOf(neighborView(view, k)) == owner.civName
        }
        val outer = owner.getOuterColor()
        val inner = owner.getInnerColor()
        for (k in 0 until 6) {
            if (isOurs[k] || neighborView(view, k) == null) continue
            val next = (k + 1) % 6
            val previous = (k + 5) % 6
            val afterNext = (k + 2) % 6
            val startX = (if (isOurs[previous]) CORNER_X[previous] else 0f) - CORNER_X[k]
            val startZ = (if (isOurs[previous]) CORNER_Z[previous] else 0f) - CORNER_Z[k]
            val endX = (if (isOurs[next]) CORNER_X[afterNext] else 0f) - CORNER_X[next]
            val endZ = (if (isOurs[next]) CORNER_Z[afterNext] else 0f) - CORNER_Z[next]
            fun band(from: Float, to: Float, color: Color, alphaFrom: Float, alphaTo: Float) = decals.ribbon(
                tile, 6, MeshWriter.packBytes(color.r, color.g, color.b, alphaFrom), MeshWriter.packBytes(color.r, color.g, color.b, alphaTo),
                CORNER_X[k] + startX * from, CORNER_Z[k] + startZ * from, CORNER_X[next] + endX * from, CORNER_Z[next] + endZ * from,
                CORNER_X[k] + startX * to, CORNER_Z[k] + startZ * to, CORNER_X[next] + endX * to, CORNER_Z[next] + endZ * to
            )
            band(0.10f, 0.34f, outer, 0.42f, 0f)
            band(0.02f, 0.055f, inner, 0.95f, 0.95f)
            band(0.055f, 0.12f, outer, 0.95f, 0.95f)
        }
    }

    //endregion

    companion object {
        private val PINE = Paint(0.17f, 0.30f, 0.17f, 0.8f)
        private val COLD_PINE = Paint(0.22f, 0.33f, 0.28f, 0.7f)
        private val OAK = Paint(0.31f, 0.41f, 0.17f, 0.8f)
        private val JUNGLE = Paint(0.18f, 0.37f, 0.14f, 0.8f)
        private val REED = Paint(0.48f, 0.55f, 0.24f, 1f)
        private val STONE = Paint(0.58f, 0.56f, 0.52f)
        private val TIMBER = Paint(0.42f, 0.29f, 0.17f)
        private val HIDE = Paint(0.72f, 0.58f, 0.40f)
        private val THATCH = Paint(0.66f, 0.52f, 0.27f)
        private val PLASTER = Paint(0.90f, 0.85f, 0.74f)
        private val TILE_ROOF = Paint(0.68f, 0.30f, 0.19f)
        private val ROAD = MeshWriter.packBytes(0.58f, 0.46f, 0.30f, 0.9f)
        private val RAIL = MeshWriter.packBytes(0.36f, 0.32f, 0.28f, 0.95f)
        private val STEEL = MeshWriter.packBytes(0.70f, 0.71f, 0.74f, 1f)
    }
}
