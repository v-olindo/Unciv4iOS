package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.utils.Disposable
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.sqrt

/** Animals of one tile
 *  @param paddocks If they are fenced in: x and z of the four corners of each paddock relative to the tile's middle, in turn. Each animal stays in one. */
internal class Herd(val tile: Int, val species: Species, val paddocks: List<FloatArray> = emptyList()) {
    /** Not all of a fenced herd walks about: the rest is part of the scenery */
    val count get() = if (paddocks.isEmpty()) species.count else min(species.count, 4)
}

/** Proportions as fractions of the body's length. [size] is that length: next to a farmhouse 0.2 wide, nearly twice what it should be, or nobody would see them. */
internal enum class Species(
    val count: Int, val size: Float, val coat: Paint, val belly: Paint, val face: Paint,
    val girth: Float, val legs: Float, val neck: Float, val neckRise: Float, val head: Float,
    val feature: Feature = Feature.None, val pace: Float = 1f
) {
    Cattle(6, 0.125f, Paint(0.52f, 0.37f, 0.26f), Paint(0.82f, 0.76f, 0.66f), Paint(0.80f, 0.74f, 0.64f), 0.25f, 0.42f, 0.30f, 0.20f, 0.17f, Feature.Horns, 0.8f),
    Sheep(8, 0.085f, Paint(0.90f, 0.88f, 0.81f), Paint(0.80f, 0.77f, 0.70f), Paint(0.24f, 0.21f, 0.20f), 0.36f, 0.36f, 0.20f, 0.14f, 0.17f, Feature.Wool),
    Deer(6, 0.115f, Paint(0.62f, 0.46f, 0.31f), Paint(0.76f, 0.64f, 0.48f), Paint(0.54f, 0.39f, 0.26f), 0.18f, 0.60f, 0.42f, 0.55f, 0.13f, Feature.Antlers, 1.2f),
    Bison(5, 0.145f, Paint(0.38f, 0.28f, 0.20f), Paint(0.26f, 0.17f, 0.11f), Paint(0.18f, 0.12f, 0.09f), 0.27f, 0.36f, 0.20f, -0.02f, 0.20f, Feature.Hump, 0.7f),
    Horses(6, 0.125f, Paint(0.55f, 0.38f, 0.25f), Paint(0.44f, 0.30f, 0.20f), Paint(0.50f, 0.34f, 0.22f), 0.20f, 0.56f, 0.44f, 0.50f, 0.15f, Feature.Mane, 1.4f),
    Ivory(3, 0.20f, Paint(0.52f, 0.50f, 0.50f), Paint(0.46f, 0.44f, 0.44f), Paint(0.54f, 0.52f, 0.52f), 0.34f, 0.44f, 0.12f, 0.14f, 0.24f, Feature.Trunk, 0.6f),
    Furs(6, 0.075f, Paint(0.74f, 0.38f, 0.17f), Paint(0.90f, 0.86f, 0.80f), Paint(0.80f, 0.44f, 0.20f), 0.17f, 0.34f, 0.18f, 0.22f, 0.15f, Feature.Brush, 1.5f),
    Truffles(6, 0.085f, Paint(0.84f, 0.60f, 0.54f), Paint(0.78f, 0.53f, 0.48f), Paint(0.86f, 0.62f, 0.56f), 0.29f, 0.26f, 0.10f, 0.02f, 0.19f, Feature.None, 0.9f),
    // Not resources: these just live there
    Reindeer(5, 0.115f, Paint(0.47f, 0.41f, 0.36f), Paint(0.80f, 0.78f, 0.74f), Paint(0.40f, 0.34f, 0.30f), 0.22f, 0.52f, 0.36f, 0.34f, 0.14f, Feature.Antlers, 1.1f),
    // In its summer coat, or nobody would see it on the snow
    ArcticFox(2, 0.075f, Paint(0.50f, 0.45f, 0.41f), Paint(0.88f, 0.87f, 0.85f), Paint(0.42f, 0.37f, 0.34f), 0.18f, 0.32f, 0.18f, 0.22f, 0.15f, Feature.Brush, 1.6f),
    Seals(5, 0.105f, Paint(0.37f, 0.37f, 0.40f), Paint(0.62f, 0.61f, 0.60f), Paint(0.33f, 0.33f, 0.36f), 0.18f, 0f, 0.14f, 0.12f, 0.13f, Feature.Flippers, 0.25f);

    enum class Feature { None, Horns, Wool, Antlers, Hump, Mane, Trunk, Brush, Flippers }

    companion object {
        fun of(resource: String) = entries.firstOrNull { it.name == resource }
    }
}

/**
 *  The animals on the map. They graze, look up and wander to another spot, along paths that depend only on tile and time.
 *
 *  All of them are one small mesh that is made anew for each frame in which they move, which is only while ambient animation runs. In
 *  Economy quality and from afar they stand still, and the mesh is only made anew when others come into view.
 */
internal class Fauna(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    private val sample = TerrainField.Sample()
    private val builder = PropBuilder()
    private var reused: Mesh? = null
    private var isEmpty = true
    val mesh get() = if (isEmpty) null else reused
    val shadows = BillboardBatch(isRefilled = true)
    private var shownTime = Float.NaN
    private var shownHerds = 0

    /**
     *  @param herds Those in view
     *  @param offsets Of each: that of the copy of the world it is seen in
     *  @param isCalm They stand still
     *  @param fog Where nobody is there to see them, they stand still as well.
     */
    fun update(herds: List<Herd>, offsets: com.badlogic.gdx.utils.FloatArray, time: Float, isCalm: Boolean, shadowRegion: TextureRegion, fog: FogTexture) {
        // Any moment will do for standing still
        val moment = if (isCalm) 0f else time
        var signature = 1
        for (k in herds.indices) signature = ((signature * 31 + herds[k].tile) * 31 + offsets[k].toRawBits()) * 2 + (if (fog.isInView(herds[k].tile)) 1 else 0)
        if (moment == shownTime && signature == shownHerds) return
        shownTime = moment
        shownHerds = signature

        builder.clear()
        shadows.begin()
        var animals = 0
        for (k in herds.indices) {
            val herd = herds[k]
            for (i in 0 until herd.count) {
                if (animals >= MAX_ANIMALS) break
                place(herd, i, if (fog.isInView(herd.tile)) moment else 0f, offsets[k], shadowRegion, animals++)
            }
        }
        shadows.finish()
        isEmpty = builder.nextVertex == 0
        if (!isEmpty) reused = builder.refill(reused)
    }

    /** Where an animal of a herd goes on one of its walks */
    private fun spotX(herd: Herd, animal: Int, leg: Int) = if (herd.paddocks.isEmpty()) spotX(herd.tile, animal, leg) else inPaddock(herd, animal, leg, 0)
    private fun spotZ(herd: Herd, animal: Int, leg: Int) = if (herd.paddocks.isEmpty()) spotZ(herd.tile, animal, leg) else inPaddock(herd, animal, leg, 1)
    /** @param axis 0 for x, 1 for z */
    private fun inPaddock(herd: Herd, animal: Int, leg: Int, axis: Int): Float {
        val corners = herd.paddocks[animal % herd.paddocks.size]
        // Straight ways between places inside it never lead through the fence
        val s = 0.16f + 0.68f * Noise3D.hash(herd.tile, leg, animal + 300)
        val t = 0.18f + 0.64f * Noise3D.hash(herd.tile, leg, animal + 400)
        return mix(mix(corners[axis], corners[2 + axis], s), mix(corners[6 + axis], corners[4 + axis], s), t)
    }

    private fun spotX(tile: Int, animal: Int, leg: Int) = cos(spotAngle(tile, animal, leg)) * spotRadius(tile, animal, leg)
    private fun spotZ(tile: Int, animal: Int, leg: Int) = sin(spotAngle(tile, animal, leg)) * spotRadius(tile, animal, leg)
    /** Each keeps to its part of the tile, and all of them off its middle, where units stand */
    private fun spotAngle(tile: Int, animal: Int, leg: Int) = animal * 2.39996f + tile * 1.7f + Noise3D.hash(tile, leg, animal + 300) * 1.3f
    private fun spotRadius(tile: Int, animal: Int, leg: Int) = 0.50f + 0.28f * Noise3D.hash(tile, leg, animal + 400)

    private fun place(herd: Herd, animal: Int, time: Float, offset: Float, shadowRegion: TextureRegion, number: Int) {
        val species = herd.species
        val tile = herd.tile
        // Grazing for a while, then walking on to the next spot
        val round = time / ROUND_SECONDS + Noise3D.hash(tile, animal, 500) * 7f + 3f
        val leg = floor(round).toInt()
        val part = round - leg
        val walk = smoothStep(GRAZING, 1f, part)
        val fromX = spotX(herd, animal, leg)
        val fromZ = spotZ(herd, animal, leg)
        val toX = spotX(herd, animal, leg + 1)
        val toZ = spotZ(herd, animal, leg + 1)
        val distance = sqrt((toX - fromX) * (toX - fromX) + (toZ - fromZ) * (toZ - fromZ))
        val x = mix(fromX, toX, walk)
        val z = mix(fromZ, toZ, walk)
        // Turns before it sets off
        val before = atan2(fromZ - spotZ(herd, animal, leg - 1), fromX - spotX(herd, animal, leg - 1))
        val after = atan2(toZ - fromZ, toX - fromX)
        var turn = after - before
        if (turn > PI) turn -= 2 * PI.toFloat()
        if (turn < -PI) turn += 2 * PI.toFloat()
        val heading = before + turn * smoothStep(GRAZING - 0.14f, GRAZING, part)

        // They graze two thirds of the time, and the height of the land is most of the work then
        val at = grounds[number]
        if (at.tile != tile || at.x != x || at.z != z) {
            at.tile = tile
            at.x = x
            at.z = z
            at.y = field.surfaceHeight(tile, grid.x[tile] + x, grid.z[tile] + z, sample)
            at.isDry = sample.height >= 0.02f && sample.river >= 0.55f
        }
        if (!at.isDry) return
        val y = at.y
        val isWalking = walk > 0.01f && walk < 0.99f
        val stride = if (isWalking) sin(walk * distance / species.size * 8f / species.pace) * 0.55f else 0f
        // Up to look around now and then
        val alert = smoothStep(0.30f, 0.36f, part) * smoothStep(0.50f, 0.44f, part)
        val graze = (1 - smoothStep(GRAZING - 0.10f, GRAZING - 0.02f, part)) * smoothStep(0f, 0.06f, part) * (1 - alert)
        val nibble = graze * 0.05f * sin(time * 5f + animal * 2f)
        val size = species.size * (0.88f + 0.24f * Noise3D.hash(tile, animal, 600))
        draw(species, grid.x[tile] + x + offset, y, grid.z[tile] + z, size, heading, stride, graze + nibble, coatOf(species, (Noise3D.hash(tile, animal, 700) * SHADES).toInt().coerceIn(0, SHADES - 1)))
        shadows.addFlat(
            shadowRegion, grid.x[tile] + x + offset + ShadowCasters.DIRECTION_X * size * 0.2f, y + 0.015f, grid.z[tile] + z + ShadowCasters.DIRECTION_Z * size * 0.2f,
            size * 1.7f, size * 1.0f, SHADOW, cos(heading), sin(heading)
        )
    }

    /** Where an animal was in the last frame, and what the ground is like there */
    private class Ground {
        var tile = -1
        var x = 0f
        var z = 0f
        var y = 0f
        var isDry = false
    }
    private val grounds = Array(MAX_ANIMALS) { Ground() }

    /** To be called when the land has changed its shape */
    fun forgetGround() { for (ground in grounds) ground.tile = -1 }

    /** The colours of one animal. No two are quite alike, but there are only so many shades. */
    private class Coat(species: Species, val tone: Float) {
        val body = species.coat.shade(tone)
        val leg = if (species.feature == Species.Feature.Wool) species.face else body.shade(0.74f)
        val hoof = leg.shade(0.7f)
        val neck = if (species.feature == Species.Feature.Wool) body else body.shade(0.95f)
        val face = species.face.shade(tone)
        val ear = if (species.feature == Species.Feature.Trunk) body.shade(0.92f) else species.face.shade(tone * 0.9f)
        val hump = body.shade(0.86f)
        val tail = if (species.feature == Species.Feature.Mane) MANE else body.shade(0.85f)
    }
    private val coats = arrayOfNulls<Coat>(Species.entries.size * SHADES)
    private fun coatOf(species: Species, shade: Int): Coat {
        val at = species.ordinal * SHADES + shade
        return coats[at] ?: Coat(species, 0.82f + 0.36f * (shade + 0.5f) / SHADES).also { coats[at] = it }
    }

    /** @param graze How far its head is down, 0 to 1 */
    private fun draw(species: Species, x: Float, y: Float, z: Float, size: Float, heading: Float, stride: Float, graze: Float, colors: Coat) {
        val c = cos(heading)
        val s = sin(heading)
        // Forward, up and sideways in fractions of the body's length
        fun part(
            f0: Float, u0: Float, s0: Float, r0: Float, f1: Float, u1: Float, s1: Float, r1: Float, sides: Int, paint: Paint, end: Paint = paint
        ) = builder.tube(
            x + (f0 * c - s0 * s) * size, y + u0 * size, z + (f0 * s + s0 * c) * size, r0 * size,
            x + (f1 * c - s1 * s) * size, y + u1 * size, z + (f1 * s + s1 * c) * size, r1 * size, sides, paint, end
        )

        val coat = colors.body
        if (species.feature == Species.Feature.Flippers) {
            // On its belly, with its head up when it looks around and its tail in the air
            val girth = species.girth
            val lift = (1 - graze) * 0.20f
            part(0.30f, girth * 0.95f, 0f, girth * 0.86f, -0.18f, girth * 0.80f, 0f, girth * 0.78f, 6, coat)
            part(-0.18f, girth * 0.80f, 0f, girth * 0.78f, -0.62f, 0.07f, 0f, 0.05f, 6, coat)
            part(0.26f, girth * 0.95f, 0f, girth * 0.84f, 0.56f, girth * 1.05f + lift, 0f, 0.105f, 6, coat, colors.face)
            part(0.52f, girth * 1.05f + lift, 0f, 0.115f, 0.72f, girth * 0.95f + lift, 0f, 0.055f, 5, colors.face)
            for (side in -1..1 step 2) {
                part(0.20f, girth * 0.5f, side * girth * 0.7f, 0.05f, 0.06f, 0.015f, side * girth * 1.9f, 0.018f, 3, colors.leg)
                part(-0.60f, 0.07f, 0f, 0.045f, -0.84f, 0.10f + abs(stride) * 0.1f, side * 0.12f, 0.014f, 3, colors.leg)
            }
            return
        }
        val legs = species.legs
        val girth = species.girth
        val back = legs + girth * 0.8f
        val isWoolly = species.feature == Species.Feature.Wool
        // Barrel in two halves, so that it can be thickest where it should
        val chest = if (species.feature == Species.Feature.Hump) girth * 1.18f else girth
        val rump = if (species.feature == Species.Feature.Hump) girth * 0.74f else girth * 0.94f
        part(-0.44f, back - 0.01f, 0f, rump * 0.72f, 0.02f, back, 0f, girth, if (isWoolly) 7 else 6, coat)
        part(0.02f, back, 0f, girth, 0.42f, back + (chest - girth), 0f, chest * 0.74f, if (isWoolly) 7 else 6, coat)

        for (side in -1..1 step 2) {
            val swing = stride * side
            val leg = colors.leg
            val thick = if (species.feature == Species.Feature.Trunk) 0.095f else 0.048f
            part(0.30f, legs + girth * 0.25f, side * girth * 0.52f, thick * 1.25f, 0.30f + swing * legs * 0.7f, 0f, side * girth * 0.52f, thick * 0.8f, 4, leg, colors.hoof)
            part(-0.32f, legs + girth * 0.25f, side * girth * 0.52f, thick * 1.35f, -0.32f - swing * legs * 0.7f, 0f, side * girth * 0.52f, thick * 0.8f, 4, leg, colors.hoof)
        }

        // The neck swings down until the muzzle meets the grass
        val shoulderF = 0.38f
        val shoulderU = back + chest * 0.20f
        val pollF = shoulderF + mix(species.neck * 0.62f, species.neck * 0.95f, graze)
        val pollU = shoulderU + mix(species.neckRise, -(shoulderU - species.head * 1.25f) * 0.80f, graze)
        part(shoulderF, shoulderU, 0f, girth * 0.56f, pollF, pollU, 0f, species.head * 0.60f, 5, colors.neck)
        val head = species.head
        val noseF = pollF + head * mix(1.55f, 0.80f, graze)
        val noseU = pollU - head * mix(0.55f, 1.25f, graze)
        part(pollF - head * 0.25f, pollU + head * 0.10f, 0f, head * 0.66f, noseF, noseU, 0f, head * 0.38f, 5, colors.face)
        for (side in -1..1 step 2) when (species.feature) {
            Species.Feature.Trunk -> { // ears and tusks
                part(pollF - head * 0.1f, pollU + head * 0.45f, side * head * 0.6f, 0.02f, pollF - head * 0.35f, pollU - head * 0.35f, side * head * 1.35f, head * 0.42f, 4, colors.ear)
                part(noseF - head * 0.3f, noseU, side * head * 0.32f, 0.035f, noseF + head * 0.6f, noseU - head * 0.35f, side * head * 0.38f, 0.008f, 4, TUSK)
            }
            Species.Feature.Horns, Species.Feature.Hump ->
                part(pollF, pollU + head * 0.45f, side * head * 0.35f, 0.028f, pollF + head * 0.15f, pollU + head * 0.95f, side * head * 1.05f, 0.006f, 3, TUSK)
            Species.Feature.Antlers -> if (colors.tone > 0.98f || species == Species.Reindeer) { // stags, and all reindeer
                val thick = if (species == Species.Reindeer) 1.9f else 1f
                part(pollF, pollU + head * 0.45f, side * head * 0.25f, 0.022f * thick, pollF - head * 0.5f, pollU + head * 2.1f, side * head * 1.2f, 0.010f * thick, 3, ANTLER)
                part(pollF - head * 0.22f, pollU + head * 1.2f, side * head * 0.7f, 0.016f * thick, pollF + head * 0.5f, pollU + head * 2.0f, side * head * 1.0f, 0.006f * thick, 3, ANTLER)
            }
            else -> part(pollF - head * 0.1f, pollU + head * 0.40f, side * head * 0.30f, 0.030f, pollF - head * 0.25f, pollU + head * 0.95f, side * head * 0.55f, 0.008f, 3, colors.ear)
        }
        when (species.feature) {
            Species.Feature.Trunk -> {
                part(noseF - head * 0.1f, noseU, 0f, head * 0.30f, noseF + head * 0.35f, noseU * 0.45f, 0f, head * 0.18f, 5, coat)
                part(noseF + head * 0.35f, noseU * 0.45f, 0f, head * 0.18f, noseF + head * 0.75f, noseU * 0.25f, 0f, head * 0.09f, 5, coat)
            }
            Species.Feature.Mane -> part(shoulderF - 0.05f, shoulderU + girth * 0.55f, 0f, 0.030f, pollF - head * 0.2f, pollU + head * 0.75f, 0f, 0.045f, 4, MANE)
            Species.Feature.Hump -> part(0.02f, back + girth * 0.55f, 0f, girth * 0.30f, 0.30f, back + chest * 0.75f, 0f, girth * 0.55f, 5, colors.hump)
            Species.Feature.Brush -> part(-0.42f, back, 0f, 0.05f, -0.95f, back * 0.72f, 0f, 0.13f, 5, coat, species.belly)
            else -> {}
        }
        if (species.feature != Species.Feature.Brush)
            part(-0.44f, back + rump * 0.35f, 0f, 0.030f, -0.56f - abs(stride) * 0.1f, min(back * 0.62f, legs), 0f, 0.022f, 3, colors.tail)
    }

    override fun dispose() {
        reused?.dispose()
        shadows.dispose()
    }

    companion object {
        private const val MAX_ANIMALS = 130
        private const val SHADES = 9
        private const val ROUND_SECONDS = 11f
        /** Share of the time spent in one place */
        private const val GRAZING = 0.68f
        private val TUSK = Paint(0.92f, 0.88f, 0.76f)
        private val ANTLER = Paint(0.62f, 0.50f, 0.36f)
        private val MANE = Paint(0.16f, 0.11f, 0.08f)
        private val SHADOW = Color(0.02f, 0.03f, 0.08f, 0.40f)
    }
}
