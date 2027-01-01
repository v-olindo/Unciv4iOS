package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.models.metadata.GameSettings
import com.unciv.view.TileView
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

/**
 *  Trees and other plants of a tile. What grows depends on terrain and latitude.
 *
 *  Woods cover the whole tile. Trees near its middle are marked as "parting": they sink out of the way while a unit stands there.
 *  @param props Trees, drawn at every zoom
 *  @param details Undergrowth, drawn only when near
 */
internal class Flora(private val site: Site, private val props: PropBuilder, private val details: PropBuilder) {
    private val random get() = site.random
    /** Percent of the trees that Full quality has */
    private val density = if (UncivGame.Current.settings.map3dQuality == GameSettings.Map3DQuality.Economy) 55 else 100

    /** @param hasClearing Something is on the tile that needs the space in its middle for good */
    fun plant(view: TileView, hasClearing: Boolean) {
        val features = site.field.held.features(site.tile.let { site.grid.tileMap.tileList[it] })
        if (site.field.hasRiver(site.tile)) riverBanks(view)
        if (TerrainField.FALLOUT in features) return burntLand(hasClearing, site.field.isGroundZero(site.tile))
        when {
            Constants.forest in features -> wood(view, hasClearing)
            Constants.jungle in features -> jungle(hasClearing)
            TerrainField.OASIS in features -> site.scatter(9, 0.40f) { localX, localZ ->
                site.at(localX * 0.75f, localZ * 0.75f) { x, y, z ->
                    if (site.chance(0.7f)) props.palm(x, y, z, site.between(0.38f, 0.56f), site.angle())
                    else details.bush(x, y, z, 0.07f, OAK, random)
                }
            }
            TerrainField.MARSH in features -> marsh()
            TerrainField.ATOLL in features -> site.scatter(6, 0.5f) { localX, localZ ->
                site.at(localX * 0.65f, localZ * 0.65f) { x, y, z -> props.palm(x, y, z, site.between(0.26f, 0.38f), site.angle()) }
            }
            view.baseTerrain == Constants.mountain && view.naturalWonder == null -> scree()
            view.isLand && view.baseTerrain != Constants.mountain && view.naturalWonder == null -> openLand(view, hasClearing)
        }
    }

    /** Reeds in the shallows, shingle and willows beside them */
    private fun riverBanks(view: TileView) {
        val isBarren = view.baseTerrain == Constants.desert || view.baseTerrain == Constants.snow || view.baseTerrain == Constants.tundra
        site.scatter(120 * density / 100, 0.45f, 1.0f) { localX, localZ ->
            val x = site.x + localX
            val z = site.z + localZ
            site.field.sample(site.tile, x, z, site.sample, heightOnly = true)
            val river = site.sample.river
            // Not through the deck of a bridge
            if (!site.clearing.isClear(localX, localZ, 0.02f)) return@scatter
            if (river < 0.33f || river > 0.60f || site.sample.height < 0f) return@scatter
            val y = site.sample.height
            // They keep together
            val isReedy = Noise3D.value(x * 2.3f, z * 2.3f, 96) > (if (isBarren) 0.75f else 0.45f)
            when {
                river < 0.47f && isReedy -> {
                    val paint = REED.shade(site.between(0.8f, 1.2f))
                    details.reeds(x, y, z, site.between(0.09f, 0.17f), paint)
                }
                river > 0.38f && river < 0.54f && !isReedy -> details.boulder(x, y, z, site.between(0.018f, 0.050f), SHINGLE.shade(site.between(0.85f, 1.15f)), random)
                river > 0.54f && isReedy && !isBarren && site.chance(0.25f) -> details.bush(x, y, z, site.between(0.05f, 0.08f), OLIVE.shade(1.1f), random)
            }
        }
    }

    private fun wood(view: TileView, hasClearing: Boolean) {
        val isCold = view.baseTerrain == Constants.tundra || view.baseTerrain == Constants.snow
        val isDry = !isCold && (view.baseTerrain != Constants.grassland || site.latitude < 0.22f)
        // Conifers take over towards the poles
        val conifers = if (isCold) 0.94f else if (isDry) 0.12f else 0.10f + 0.65f * smoothStep(0.40f, 0.80f, site.latitude)
        val snow = if (view.baseTerrain == Constants.snow) 0.75f else if (isCold) 0.30f * smoothStep(0.6f, 0.9f, site.latitude) else 0f
        trees((if (hasClearing) 40 else 62) * density / 100, hasClearing) { x, y, z, vigour ->
            val turn = site.angle()
            // Many young ones, few giants
            val size = 0.15f + 0.17f * random.nextFloat() * random.nextFloat() + 0.12f * vigour
            when {
                site.chance(conifers) -> props.conifer(
                    x, y, z, size * 1.18f, (if (isCold) COLD_PINE else PINE).shade(site.between(0.85f, 1.2f)), turn, snow
                )
                isDry && site.chance(0.40f) -> props.umbrellaPine(x, y, z, size * 1.10f, OLIVE.shade(site.between(0.9f, 1.15f)), turn, random)
                else -> {
                    // Trees of a kind stand together, and none is quite like the next
                    val kind = Noise3D.value(x * 1.1f, z * 1.1f, 97) + site.between(-0.22f, 0.22f)
                    val leaves = when {
                        isDry -> OLIVE.towards(if (kind > 0.5f) DUSTY else OAK, site.between(0f, 0.6f))
                        site.chance(0.025f) -> RUSSET
                        kind > 0.62f -> LIME
                        kind < 0.36f -> BEECH
                        else -> OAK
                    }.towards(if (site.chance(0.5f)) LIME else BEECH, site.between(0f, 0.35f))
                    if (!isDry && kind > 0.72f) props.poplar(x, y, z, size * 1.25f, leaves.shade(site.between(0.85f, 1.1f)), turn, random)
                    else props.broadleaf(x, y, z, size, leaves.shade(site.between(0.76f, 1.18f)), turn, random)
                }
            }
        }
        undergrowth(if (isCold) COLD_PINE else if (isDry) OLIVE else OAK)
    }

    private fun jungle(hasClearing: Boolean) {
        trees((if (hasClearing) 40 else 60) * density / 100, hasClearing) { x, y, z, vigour ->
            val turn = site.angle()
            when {
                site.chance(0.28f) -> props.palm(x, y, z, site.between(0.30f, 0.44f), turn)
                // Giants above the canopy
                site.chance(0.10f) -> props.broadleaf(x, y, z, 0.48f, JUNGLE.shade(1.2f), turn, random, trunk = 0.45f)
                else -> props.broadleaf(x, y, z, site.between(0.19f, 0.31f) + 0.08f * vigour, (if (site.chance(0.3f)) JUNGLE_LIGHT else JUNGLE).shade(site.between(0.8f, 1.2f)), turn, random)
            }
        }
        undergrowth(JUNGLE)
    }

    /** After a nuclear strike: nothing green, charred trunks and broken stone */
    private fun burntLand(hasClearing: Boolean, isGroundZero: Boolean) {
        site.scatter((if (isGroundZero) 6 else if (hasClearing) 14 else 24) * density / 100, if (isGroundZero) 0.86f else if (hasClearing) 0.50f else 0.18f, 1.0f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z ->
                val isParting = sqrt(localX * localX + localZ * localZ) < PARTING_RADIUS
                props.partFrom(y, isParting)
                val paint = CHARCOAL.shade(site.between(0.8f, 1.5f))
                if (site.chance(0.22f)) {
                    // Blown over
                    val angle = site.angle()
                    val length = site.between(0.14f, 0.26f)
                    props.tube(x, y + 0.012f, z, 0.018f, x + cos(angle) * length, y + 0.02f, z + sin(angle) * length, 0.006f, 4, paint)
                } else props.snag(x, y, z, site.between(0.16f, 0.40f), paint, random)
                props.partFrom(y, false)
            }
        }
        site.scatter(16 * density / 100, 0.1f, 1.0f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> details.rock(x, y - 0.01f, z, site.between(0.03f, 0.09f), site.between(0.02f, 0.05f), CINDER.shade(site.between(0.7f, 1.3f)), random) }
        }
    }

    /** Woods grow in clumps: taller and denser in some places, thin in others */
    private inline fun trees(count: Int, hasClearing: Boolean, plant: (x: Float, y: Float, z: Float, vigour: Float) -> Unit) =
        site.scatter(count, if (hasClearing) 0.50f else 0f, 1.0f) { localX, localZ ->
            val vigour = Noise3D.value((site.x + localX) * 1.9f, (site.z + localZ) * 1.9f, 91)
            if (vigour > 0.22f) site.at(localX, localZ, CROWN) { x, y, z ->
                props.partFrom(y, sqrt(localX * localX + localZ * localZ) < PARTING_RADIUS)
                plant(x, y, z, vigour)
                props.partFrom(y, false)
            }
        }

    private fun undergrowth(paint: Paint) = site.scatter(12, 0.55f, 1.08f) { localX, localZ ->
        site.at(localX, localZ) { x, y, z -> details.bush(x, y, z, site.between(0.05f, 0.085f), paint.shade(site.between(0.9f, 1.25f)), random) }
    }

    private fun marsh() {
        site.scatter(20, 0.12f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z ->
                val paint = REED.shade(site.between(0.8f, 1.2f))
                details.reeds(x, y, z, site.between(0.14f, 0.26f), paint)
            }
        }
        site.scatter(4, 0.5f) { localX, localZ ->
            site.at(localX, localZ) { x, y, z -> props.broadleaf(x, y, z, site.between(0.22f, 0.32f), OLIVE.shade(0.85f), site.angle(), random) }
        }
    }

    /** What has come down from a mountain lies at its foot */
    private fun scree() = site.scatter(16, 0.70f, 1.12f) { localX, localZ ->
        site.at(localX, localZ) { x, y, z -> if (y < 0.75f) details.boulder(x, y, z, site.between(0.025f, 0.085f), SCREE.shade(site.between(0.85f, 1.15f)), random) }
    }

    /** Grass, flowers, bushes and stones so open land is not bare, and here and there a tree standing alone */
    private fun openLand(view: TileView, hasClearing: Boolean) {
        val isGreen = view.baseTerrain == Constants.grassland || view.baseTerrain == Constants.plains
        val isDry = view.baseTerrain == Constants.plains
        // Grass keeps together, with open ground between, and each kind of flower to its own corner
        if (isGreen) site.scatter(30 * density / 100, 0.10f, 1.04f) { localX, localZ ->
            val growth = Noise3D.fractal((site.x + localX) * 1.3f, (site.z + localZ) * 1.3f, 94, 2)
            if (growth > 0.50f) for (i in 0 until (if (growth > 0.58f) 3 else 2)) {
                val nearX = localX + (if (i == 0) 0f else site.between(-0.11f, 0.11f))
                val nearZ = localZ + (if (i == 0) 0f else site.between(-0.09f, 0.09f))
                if (!site.isOnLandmark(nearX, nearZ)) site.at(nearX, nearZ) { x, y, z ->
                    val paint = (if (isDry) HAY else MEADOW).shade(site.between(0.88f, 1.15f))
                    val flower = if (i == 1 && growth > 0.60f && site.chance(0.6f)) FLOWERS[((growth * 40).toInt()) % FLOWERS.size] else null
                    details.tuft(x, y, z, site.between(0.034f, 0.066f), paint, flower, random)
                }
            }
        }
        site.scatter(9, 0.42f, 1.02f) { localX, localZ ->
            // In drifts, with bare ground between them
            if (Noise3D.fractal((site.x + localX) * 0.8f, (site.z + localZ) * 0.8f, 92, 2) > 0.50f && !site.isOnLandmark(localX, localZ)) site.at(localX, localZ) { x, y, z ->
                val roll = random.nextFloat()
                when {
                    isGreen && roll < 0.62f -> details.bush(x, y, z, site.between(0.022f, 0.048f), (if (isDry) OLIVE else OAK).shade(1.12f), random)
                    view.baseTerrain == Constants.desert && roll < 0.22f -> details.bush(x, y, z, 0.045f, OLIVE.shade(1.1f), random)
                    roll > (if (isGreen) 0.86f else 0.66f) -> details.boulder(x, y, z, site.between(0.03f, 0.08f), STONE, random)
                }
            }
        }
        val lushness = Noise3D.value(site.x * 0.45f, site.z * 0.45f, 93)
        if (!isGreen || hasClearing || lushness < 0.60f) return
        site.scatter(1 + ((lushness - 0.6f) * 10).toInt(), 0.58f, 0.96f) { localX, localZ ->
            if (!site.isOnLandmark(localX, localZ)) site.at(localX, localZ, CROWN) { x, y, z ->
                val size = site.between(0.18f, 0.27f)
                if (site.latitude > 0.62f) props.conifer(x, y, z, size * 1.3f, PINE, site.angle(), 0f)
                else if (isDry && site.latitude < 0.45f) props.acacia(x, y, z, size * 1.35f, OLIVE, site.angle(), random)
                else props.loneTree(x, y, z, size * 1.3f, if (isDry) OLIVE else OAK, site.angle(), random)
            }
        }
    }

    companion object {
        /** Reaches past the feet of three soldiers */
        const val PARTING_RADIUS = 0.68f

        /** Of a tree, to its sides: less than it is wide, as branches may hang over a road, but not over a wall */
        private const val CROWN = 0.075f

        private val CHARCOAL = Paint(0.115f, 0.10f, 0.095f)
        private val CINDER = Paint(0.25f, 0.235f, 0.22f)
        val PINE = Paint(0.215f, 0.335f, 0.185f, 0.6f, isLeafy = true)
        val COLD_PINE = Paint(0.255f, 0.36f, 0.27f, 0.5f, isLeafy = true)
        val OAK = Paint(0.26f, 0.42f, 0.17f, 0.8f, isLeafy = true)
        val LIME = Paint(0.33f, 0.48f, 0.19f, 0.8f, isLeafy = true)
        private val BEECH = Paint(0.215f, 0.36f, 0.165f, 0.8f, isLeafy = true)
        private val DUSTY = Paint(0.46f, 0.47f, 0.28f, 0.7f, isLeafy = true)
        val RUSSET = Paint(0.50f, 0.36f, 0.17f, 0.8f, isLeafy = true)
        val OLIVE = Paint(0.36f, 0.43f, 0.23f, 0.7f, isLeafy = true)
        val JUNGLE = Paint(0.21f, 0.35f, 0.15f, 0.8f, isLeafy = true)
        val JUNGLE_LIGHT = Paint(0.32f, 0.43f, 0.19f, 0.8f, isLeafy = true)
        val REED = Paint(0.48f, 0.53f, 0.26f, 1f)
        val STONE = Paint(0.49f, 0.475f, 0.45f)
        private val SHINGLE = Paint(0.55f, 0.525f, 0.475f)
        private val SCREE = Paint(0.47f, 0.435f, 0.39f)
        private val MEADOW = Paint(0.45f, 0.575f, 0.26f, 0.5f)
        private val HAY = Paint(0.75f, 0.70f, 0.42f, 0.5f)
        private val FLOWERS = listOf(Paint(0.95f, 0.93f, 0.86f), Paint(0.94f, 0.80f, 0.24f), Paint(0.80f, 0.26f, 0.22f), Paint(0.60f, 0.48f, 0.82f))
    }
}
