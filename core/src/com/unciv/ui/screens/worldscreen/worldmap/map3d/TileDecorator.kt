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
import com.unciv.view.TileView
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

/** Everything standing or lying on the ground of one chunk, except units */
/** @param details Small things that can be left out when seen from afar */
internal class ChunkScenery(
    val props: List<Mesh>, val details: List<Mesh>,
    /** Textured buildings, drawn with a shader of their own; [buildingsFar] replaces them when seen from afar */
    val buildings: List<Mesh>, val buildingsFar: List<Mesh>,
    val decals: Mesh?, val sprites: BillboardBatch, val shadowCasters: ShadowCasters, val herds: List<Herd>
) {
    fun dispose() {
        for (mesh in props + details + buildings + buildingsFar) mesh.dispose()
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
    private val site = Site(grid, field)
    private lateinit var props: PropBuilder
    private lateinit var details: PropBuilder
    private lateinit var flora: Flora
    private lateinit var improvements: Improvements
    private lateinit var decals: DecalBuilder
    private lateinit var sprites: BillboardBatch
    private lateinit var herds: ArrayList<Herd>
    private val random get() = site.random
    private val tile get() = site.tile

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
            add(CityBuilder.signature(city))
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
        view.naturalWonder != null && view.isLand -> 0.45f
        Constants.forest in view.terrainFeatures || Constants.jungle in view.terrainFeatures -> 0.45f
        else -> 0f
    }

    private fun ownerOf(view: TileView?) = view?.getOwner()?.civName

    /** @param castShadows Enters the shadows of this chunk's scenery, before it is itself darkened by them */
    fun build(views: List<TileView>, civView: CivView, strings: TileSetStrings, castShadows: (ShadowCasters) -> ShadowMask): ChunkScenery {
        props = PropBuilder()
        decals = DecalBuilder(field, grid)
        details = PropBuilder(props.shadows)
        flora = Flora(site, props, details)
        improvements = Improvements(site, props, details, decals)
        sprites = BillboardBatch()
        herds = ArrayList()
        sprites.begin()
        // Sprites are transparent, so they have to be drawn from back to front
        for (view in views.sortedBy { grid.z[grid.indexOf(it)] })
            if (view.isExplored() || view.isForceVisible()) decorate(view, civView, strings)
        sprites.finish()
        val mask = castShadows(props.shadows)
        fun groundAt(x: Float, z: Float): Float {
            val tile = grid.tileAt(x, z)
            return if (tile < 0) 0f else field.surfaceHeight(tile, grid.wrapNear(x, grid.x[tile]), z, sample)
        }
        props.shade(mask, ::groundAt)
        details.shade(mask, ::groundAt)
        return ChunkScenery(props.toMeshes(), details.toMeshes(), emptyList(), emptyList(), decals.toMesh(), sprites, props.shadows, herds)
    }

    private fun decorate(view: TileView, civView: CivView, strings: TileSetStrings) {
        site.moveTo(grid.indexOf(view))

        addBorders(view)
        addRoads(view)

        if (view.isCityCenter()) {
            CityBuilder(site, props, details, decals).build(view.owningCity()!!)
            return
        }
        if (view.naturalWonder != null && !NaturalWonders(site, props, details).build(view.naturalWonder!!))
            addSprite(strings.orFallback { getTile(view.naturalWonder!!) }, scale = 1f)

        val showImprovements = UncivGame.Current.settings.showPixelImprovements
        val improvement = if (showImprovements) view.getShownImprovement() else null
        val resource = if (showImprovements) view.getViewableResource(civView)?.name else null
        flora.plant(view, hasClearing = improvement != null || resource != null)
        if (resource != null && !addResource(resource)) addSprite(strings.orFallback { getTile(resource) }, 0.8f)
        if (improvement != null && !addImprovement(improvement, view, resource)) {
            val pillaged = if (view.improvementIsPillaged) "-Pillaged" else ""
            if (!addSprite(strings.orFallback { getTile(improvement + pillaged) }, 0.8f))
                addSprite(strings.orFallback { getTile(improvement) }, 0.8f)
        }
    }

    private fun addSprite(location: String, scale: Float) =
        sprites.addTileImage(location, grid.x[tile], field.groundHeight(tile, sample), grid.z[tile], scale, up = 0.05f, towardsEye = 0.9f)

    private fun ground(localX: Float, localZ: Float) = site.ground(localX, localZ)
    private inline fun at(localX: Float, localZ: Float, action: (x: Float, y: Float, z: Float) -> Unit) = site.at(localX, localZ, action)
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
            "Stone" -> boulders(6, Flora.STONE)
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
                    else props.broadleaf(x, y, z, 0.30f, Paint(0.80f, 0.56f, 0.16f, 0.5f, isLeafy = true), angle(), random)
                }
            }
            "Fish" -> afloat(5) { x, z -> fish(x, z, 0.11f, Paint(0.60f, 0.70f, 0.74f)) }
            "Crab" -> afloat(4) { x, z -> props.blob(x, -0.03f, z, 0.055f, 0.07f, 6, Paint(0.80f, 0.32f, 0.18f)) }
            "Whales" -> afloat(2) { x, z -> fish(x, z, 0.32f, Paint(0.22f, 0.29f, 0.36f)) }
            "Pearls" -> afloat(5) { x, z -> props.blob(x, -0.02f, z, 0.045f, 0.06f, 6, Paint(0.96f, 0.93f, 0.92f)) }
            "Cocoa" -> scatter(7, 0.5f) { localX, localZ ->
                at(localX, localZ) { x, y, z ->
                    props.broadleaf(x, y, z, 0.28f, Flora.JUNGLE_LIGHT, angle(), random)
                    for (i in 0..2) details.blob(x + cos(i * 2.1f) * 0.06f, y + 0.07f, z + 0.03f + sin(i * 2.1f) * 0.05f, 0.016f, 0.045f, 5, Paint(0.66f, 0.34f, 0.14f))
                }
            }
            "Oil" -> {
                val slick = MeshWriter.packBytes(0.06f, 0.05f, 0.06f, 0.92f)
                scatter(4, 0.40f) { localX, localZ ->
                    decals.disc(tile, localX * 0.8f, localZ * 0.8f, site.between(0.09f, 0.17f), slick, MeshWriter.packBytes(0.10f, 0.08f, 0.09f, 0f))
                    if (!field.isWater(tile)) at(localX * 0.8f, localZ * 0.8f) { x, y, z -> details.blob(x, y - 0.01f, z, 0.035f, 0.03f, 7, Paint(0.12f, 0.11f, 0.12f)) }
                }
            }
            "Uranium" -> {
                boulders(4, Paint(0.36f, 0.38f, 0.34f))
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

    private fun boulders(count: Int, paint: Paint) = scatter(count, 0.42f) { localX, localZ ->
        at(localX * 0.85f, localZ * 0.85f) { x, y, z -> props.boulder(x, y, z, 0.14f + random.nextFloat() * 0.12f, paint.shade(0.85f + random.nextFloat() * 0.3f), random) }
    }

    private fun crops(paint: Paint, count: Int) = scatter(count, 0.4f) { localX, localZ ->
        at(localX * 0.9f, localZ * 0.9f) { x, y, z ->
            // Tufts, with a little green at the foot of each
            details.bush(x, y, z, 0.05f, Flora.OAK, random)
            for (i in 0 until 3) details.cone(x + (random.nextFloat() - 0.5f) * 0.10f, y, z + (random.nextFloat() - 0.5f) * 0.10f, 0.012f, 0.030f, 0.13f, 4, paint, 0.8f)
        }
    }

    //endregion
    //region Improvements

    /** @return false if there is no low-poly version */
    private fun addImprovement(name: String, view: TileView, resource: String?): Boolean {
        if (view.improvementIsPillaged) {
            // The same, but burnt, and still smoking
            props.charring = 0.72f
            details.charring = 0.72f
            val isBuilt = buildImprovement(name, view, resource)
            props.charring = 0f
            details.charring = 0f
            if (isBuilt) for (i in 0..1) at(-0.25f + i * 0.52f, -0.34f + i * 0.12f) { x, y, z -> improvements.smoke(x, y + 0.05f, z, 5, Paint(0.30f, 0.28f, 0.27f)) }
            return isBuilt
        }
        return buildImprovement(name, view, resource)
    }

    private fun buildImprovement(name: String, view: TileView, resource: String?): Boolean {
        val improvement = view.getRuleset().tileImprovements[name] ?: return false
        when {
            improvement.isBarbarianCampEquivalent() -> encampment()
            improvement.isAncientRuinsEquivalent() -> ruins()
            improvements.build(name) -> {}
            name == "Farm" -> farm(view.baseTerrain == Constants.desert, view.improvementIsPillaged)
            name == "Mine" -> at(-0.05f, -0.48f) { x, y, z ->
                // The hill it goes into, broken and craggy
                for (i in 0..5) props.boulder(
                    x - 0.05f + cos(i * 1.05f) * 0.20f, y + (if (i % 2 == 0) 0.02f else 0f), z - 0.10f + sin(i * 1.05f) * 0.13f, 0.36f + (i % 3) * 0.07f,
                    Flora.STONE.shade(site.between(0.70f, 0.95f)), random
                )
                props.boulder(x - 0.05f, y + 0.12f, z - 0.10f, 0.42f, Flora.STONE.shade(0.88f), random)
                // Headframe with its wheel over the shaft
                for (leg in 0..3) props.tube(
                    x - 0.42f + (if (leg % 2 == 0) -0.075f else 0.075f), y - 0.03f, z + 0.20f + (if (leg < 2) -0.06f else 0.06f), 0.011f,
                    x - 0.42f + (if (leg % 2 == 0) -0.022f else 0.022f), y + 0.36f, z + 0.20f, 0.009f, 4, TIMBER
                )
                props.cast(x - 0.42f, z + 0.20f, 0.05f, 0.36f)
                for (spoke in 0 until 8) {
                    val from = spoke * PI.toFloat() / 4
                    val to = from + PI.toFloat() / 4
                    props.tube(
                        x - 0.42f + cos(from) * 0.055f, y + 0.36f + sin(from) * 0.055f, z + 0.215f, 0.008f,
                        x - 0.42f + cos(to) * 0.055f, y + 0.36f + sin(to) * 0.055f, z + 0.215f, 0.008f, 3, TIMBER.shade(0.7f)
                    )
                }
                // Track with a full cart, and what was dug out
                val trackX = x - grid.x[tile]
                val trackZ = z - grid.z[tile]
                for (side in intArrayOf(-1, 1)) decals.strip(tile, trackX + side * 0.034f, trackZ + 0.28f, trackX + 0.12f + side * 0.034f, trackZ + 0.72f, 0.014f, STEEL, 4)
                for (sleeper in 0..7) {
                    val at = sleeper / 7f
                    decals.strip(tile, trackX + 0.12f * at - 0.055f, trackZ + 0.29f + 0.42f * at, trackX + 0.12f * at + 0.055f, trackZ + 0.29f + 0.42f * at, 0.020f, SLEEPER, 1)
                }
                at(trackX + 0.075f, trackZ + 0.54f) { cartX, cartY, cartZ ->
                    props.box(cartX, cartY + 0.02f, cartZ, 0.085f, 0.055f, 0.11f, 0.26f, TIMBER.shade(0.8f), Paint(0.22f, 0.20f, 0.19f))
                    props.blob(cartX, cartY + 0.05f, cartZ, 0.045f, 0.055f, 6, Flora.STONE.shade(0.7f))
                }
                for (i in 0..2) at(trackX + 0.30f + i * 0.10f, trackZ + 0.46f - (i % 2) * 0.09f) { heapX, heapY, heapZ ->
                    props.cone(heapX, heapY - 0.02f, heapZ, 0.10f, 0.012f, 0.10f, 8, Paint(0.44f, 0.39f, 0.34f).shade(0.9f + i * 0.08f), 0.8f)
                }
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
                        if (row != 0 || column !in -1..1) props.blob(x, y - 0.01f, z, 0.06f, 0.12f, 5, Flora.OAK.shade(1.2f), 0f)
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
            name == "Fort" || name == "Citadel" -> palisade(0.62f, Flora.STONE, 0.24f)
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

    private fun farm(isIrrigated: Boolean, isBurnt: Boolean) {
        // A patchwork of fields side by side, each ploughed along or across, with hedges between them and the farmyard in the middle
        val turn = site.between(-0.5f, 0.5f)
        val c = cos(turn)
        val s = sin(turn)
        fun mapX(u: Float, v: Float) = u * c - v * s
        fun mapZ(u: Float, v: Float) = u * s + v * c
        for (column in -1..1) for (line in -1..1) {
            val u = column * FIELD_WIDTH + line * 0.05f
            val v = line * FIELD_DEPTH
            val isYard = column == 0 && line == 0
            if (!isYard) {
                val kind = random.nextInt(FIELD_COLORS.size)
                val base = FIELD_COLORS[if (kind == 0 && isIrrigated) 1 else kind].shade(site.between(0.92f, 1.08f) * (if (isBurnt) 0.36f else 1f))
                val isAlong = site.chance(0.5f)
                val length = (if (isAlong) FIELD_WIDTH else FIELD_DEPTH) / 2 - 0.022f
                val across = (if (isAlong) FIELD_DEPTH else FIELD_WIDTH) - 0.045f
                val rows = if (isAlong) 7 else 9
                for (row in 0 until rows) {
                    val offset = ((row + 0.5f) / rows - 0.5f) * across
                    val furrow = base.shade(if (row % 2 == 0) 1f else 0.78f)
                    val color = MeshWriter.packBytes(furrow.r, furrow.g, furrow.b, 0.95f)
                    val fromU = u + (if (isAlong) -length else offset)
                    val fromV = v + (if (isAlong) offset else -length)
                    val toU = u + (if (isAlong) length else offset)
                    val toV = v + (if (isAlong) offset else length)
                    decals.strip(tile, mapX(fromU, fromV), mapZ(fromU, fromV), mapX(toU, toV), mapZ(toU, toV), across / rows, color, 2)
                }
            }
            // Hedges on two sides of each field, with gaps
            for (side in 0..1) {
                if (isBurnt || site.chance(0.2f)) continue
                val length = (if (side == 0) FIELD_WIDTH else FIELD_DEPTH) * site.between(0.6f, 0.95f)
                at(mapX(u + side * FIELD_WIDTH / 2, v + (1 - side) * FIELD_DEPTH / 2), mapZ(u + side * FIELD_WIDTH / 2, v + (1 - side) * FIELD_DEPTH / 2)) { x, y, z ->
                    details.gable(x, y - 0.02f, z, length, 0.085f, 0.075f, -turn - side * PI.toFloat() / 2, HEDGE, HEDGE)
                    if (site.chance(0.12f)) props.broadleaf(x, y, z, 0.22f, Flora.OAK, angle(), random)
                }
            }
        }
        // House, barn and ricks around a yard
        val earth = Paint(0.60f, 0.50f, 0.34f)
        decals.disc(tile, 0f, 0f, 0.24f, MeshWriter.packBytes(earth.r, earth.g, earth.b, 0.8f), MeshWriter.packBytes(earth.r, earth.g, earth.b, 0f))
        at(mapX(-0.09f, -0.05f), mapZ(-0.09f, -0.05f)) { x, y, z -> props.house(x, y, z, 0.17f, -turn, PLASTER, THATCH) }
        at(mapX(0.12f, -0.03f), mapZ(0.12f, -0.03f)) { x, y, z -> props.house(x, y, z, 0.14f, PI.toFloat() / 2 - turn, TIMBER.shade(1.2f), TIMBER.shade(0.8f)) }
        if (!isBurnt) for (i in 0..1) at(mapX(-0.02f + i * 0.09f, 0.10f), mapZ(-0.02f + i * 0.09f, 0.10f)) { x, y, z ->
            props.blob(x, y - 0.01f, z, 0.034f, 0.075f, 7, Paint(0.80f, 0.66f, 0.34f))
        }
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

    //endregion
    //region On the ground

    /** Each tile draws its own part of a road, up to the middle of its edges, where it runs straight across. So the parts meet. */
    private fun addRoads(view: TileView) {
        if (view.roadStatus == RoadStatus.None) return
        for (isRailroad in booleanArrayOf(false, true)) {
            val sides = (0 until 6).filter { k ->
                val other = neighborView(view, k)?.roadStatus ?: RoadStatus.None
                other != RoadStatus.None && isRailroad == (other == RoadStatus.Railroad && view.roadStatus == RoadStatus.Railroad)
            }
            // Passing through, it takes the bend in a curve
            if (sides.size == 2) addRoad(FloatArray(ROAD_STEPS + 1) { bend(NEIGHBOR_X, sides, it) }, FloatArray(ROAD_STEPS + 1) { bend(NEIGHBOR_Z, sides, it) }, isRailroad)
            else for (k in sides) addRoad(floatArrayOf(0f, NEIGHBOR_X[k] / 4, NEIGHBOR_X[k] / 2), floatArrayOf(0f, NEIGHBOR_Z[k] / 4, NEIGHBOR_Z[k] / 2), isRailroad)
        }
    }

    private fun bend(neighbor: FloatArray, sides: List<Int>, step: Int): Float {
        val t = step / ROAD_STEPS.toFloat()
        return neighbor[sides[0]] / 2 * (1 - t) * (1 - t) + neighbor[sides[1]] / 2 * t * t
    }

    private fun addRoad(xs: FloatArray, zs: FloatArray, isRailroad: Boolean) {
        val color = if (isRailroad) RAIL else ROAD
        val worn = if (isRailroad) RAIL_EDGE else ROAD_EDGE
        val half = if (isRailroad) 0.075f else 0.062f
        // Worn ground on either side, fading into the grass
        decals.path(tile, xs, zs, -half * 1.9f, -half, worn, color)
        decals.path(tile, xs, zs, -half, half, color, color)
        decals.path(tile, xs, zs, half, half * 1.9f, color, worn)
        if (!isRailroad) {
            // Ruts left by the wheels
            decals.path(tile, xs, zs, -0.035f, -0.018f, RUT, RUT)
            decals.path(tile, xs, zs, 0.018f, 0.035f, RUT, RUT)
            return
        }
        for (i in 0 until xs.size - 1) {
            val dx = xs[i + 1] - xs[i]
            val dz = zs[i + 1] - zs[i]
            val length = sqrt(dx * dx + dz * dz)
            val sleepers = (length / 0.105f).toInt().coerceAtLeast(1)
            for (sleeper in 0 until sleepers) {
                val x = xs[i] + dx * (sleeper + 0.5f) / sleepers
                val z = zs[i] + dz * (sleeper + 0.5f) / sleepers
                decals.strip(tile, x + dz / length * 0.062f, z - dx / length * 0.062f, x - dz / length * 0.062f, z + dx / length * 0.062f, 0.026f, SLEEPER, 1)
            }
        }
        decals.path(tile, xs, zs, -0.048f, -0.032f, STEEL, STEEL)
        decals.path(tile, xs, zs, 0.032f, 0.048f, STEEL, STEEL)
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
            // Like dye soaked into the ground: strongest at the border, with soft edges that let the land show through
            band(0.09f, 0.36f, outer, 0.50f, 0f)
            band(0.045f, 0.09f, outer, 0.74f, 0.74f)
            band(0.09f, 0.115f, outer, 0.74f, 0.50f)
            band(0.004f, 0.016f, inner, 0f, 0.80f)
            band(0.016f, 0.036f, inner, 0.80f, 0.80f)
            band(0.036f, 0.048f, inner, 0.80f, 0.20f)
        }
    }

    //endregion

    companion object {
        private val TIMBER = Paint(0.42f, 0.29f, 0.17f)
        private val HIDE = Paint(0.72f, 0.58f, 0.40f)
        private val THATCH = Paint(0.66f, 0.52f, 0.27f)
        private val PLASTER = Paint(0.90f, 0.85f, 0.74f)
        private val TILE_ROOF = Paint(0.68f, 0.30f, 0.19f)
        private val ROAD = MeshWriter.packBytes(0.62f, 0.51f, 0.35f, 0.9f)
        private val ROAD_EDGE = MeshWriter.packBytes(0.56f, 0.47f, 0.30f, 0f)
        private val RUT = MeshWriter.packBytes(0.42f, 0.33f, 0.21f, 0.65f)
        private val RAIL_EDGE = MeshWriter.packBytes(0.40f, 0.37f, 0.33f, 0f)
        private val SLEEPER = MeshWriter.packBytes(0.27f, 0.19f, 0.13f, 1f)
        private const val ROAD_STEPS = 8
        private val HEDGE = Paint(0.24f, 0.35f, 0.14f, 0f, isLeafy = true)
        private const val FIELD_WIDTH = 0.50f
        private const val FIELD_DEPTH = 0.42f
        /** Ploughed earth, young green, ripe corn, stubble, meadow */
        private val FIELD_COLORS = listOf(
            Paint(0.46f, 0.34f, 0.22f), Paint(0.40f, 0.52f, 0.20f), Paint(0.80f, 0.66f, 0.27f), Paint(0.70f, 0.62f, 0.38f), Paint(0.34f, 0.46f, 0.18f)
        )
        private val RAIL = MeshWriter.packBytes(0.36f, 0.32f, 0.28f, 0.95f)
        private val STEEL = MeshWriter.packBytes(0.70f, 0.71f, 0.74f, 1f)
    }
}
