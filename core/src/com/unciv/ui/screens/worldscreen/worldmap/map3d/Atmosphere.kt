package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.utils.Disposable
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.sin
import kotlin.math.sqrt

/** Something that goes on at a tile without anybody's doing */
internal class Stirring(val tile: Int, val kind: Kind) {
    enum class Kind { Mist, HighMist, Snow, DustDevil, Gulls, Songbirds, Fish, Whale, Reef, Geyser, Volcano, Spring, Fallout, GroundZero;

        /** A picture without it would be incomplete, so it is there in any case, if need be standing still */
        val isLasting get() = this == Geyser || this == Volcano || this == Spring || this == Fallout || this == GroundZero
    }
}

/**
 *  Small life of air and sea: mist, blowing snow, dust devils, birds, leaping fish, whales.
 *
 *  Everything is a function of tile and time. Like the animals, it is made anew only for frames that ambient animation draws anyway, never asks for
 *  one, allocates nothing, and only goes on where somebody is there to see it. In Economy quality and from afar there is
 *  none of it, except for the steam and smoke of natural wonders, which stand still there.
 */
internal class Atmosphere(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    /** Has to be drawn after everything solid */
    val soft = BillboardBatch(isRefilled = true)
    private val builder = PropBuilder()
    private var reused: Mesh? = null
    private var isEmpty = true
    /** Birds and fish */
    val mesh get() = if (isEmpty) null else reused

    private val places = ArrayList<Stirring>()
    private var offsets = FloatArray(32)
    private val sample = TerrainField.Sample()
    private val color = Color()
    private var softCount = 0
    private lateinit var dot: TextureRegion
    private var time = 0f
    // The tile it is about just now
    private var tile = 0
    private var x = 0f
    private var z = 0f

    /** To be called before the parts in view are entered with [add] */
    fun begin() = places.clear()

    fun add(parts: List<Stirring>, offsetX: Float) {
        for (i in parts.indices) {
            if (places.size == offsets.size) offsets = offsets.copyOf(offsets.size * 2)
            offsets[places.size] = offsetX
            places.add(parts[i])
        }
    }

    fun finish(time: Float, isCalm: Boolean, fog: FogTexture, dot: TextureRegion) {
        this.time = if (isCalm) STILL_MOMENT else time
        this.dot = dot
        softCount = 0
        soft.begin()
        builder.clear()
        for (i in places.indices) {
            val place = places[i]
            if (isCalm && !place.kind.isLasting) continue
            tile = place.tile
            if (!fog.isInView(tile) && !isCalm || softCount > MOST_SOFT) continue
            x = grid.x[tile] + offsets[i]
            z = grid.z[tile]
            when (place.kind) {
                Stirring.Kind.Mist -> mist(0.16f)
                Stirring.Kind.HighMist -> mist(0.40f)
                Stirring.Kind.Snow -> snow()
                Stirring.Kind.DustDevil -> dustDevil()
                Stirring.Kind.Gulls -> gulls()
                Stirring.Kind.Songbirds -> songbirds()
                Stirring.Kind.Fish -> for (fish in 0..1) leap(fish)
                Stirring.Kind.Whale -> spout()
                Stirring.Kind.Reef -> for (shoal in 0..2) shoal(shoal)
                Stirring.Kind.Geyser -> geyser()
                Stirring.Kind.Volcano -> volcano()
                Stirring.Kind.Spring -> spring()
                Stirring.Kind.Fallout -> fallout()
                Stirring.Kind.GroundZero -> smolder()
            }
        }
        soft.finish()
        isEmpty = builder.nextVertex == 0
        if (!isEmpty) reused = builder.refill(reused)
    }

    private fun chance(purpose: Int, index: Int = 0) = Noise3D.hash(tile, index, 800 + purpose)
    private fun part(value: Float) = value - floor(value)
    /** 0 at both ends, 1 for most of the time between them */
    private fun fade(t: Float, share: Float) = smoothStep(0f, share, t) * smoothStep(1f, 1 - share, t)
    /** @param localX Within half a tile of its middle */
    private fun ground(localX: Float, localZ: Float) = field.surfaceHeight(tile, grid.x[tile] + localX, z + localZ, sample)

    private fun isWater(localX: Float, localZ: Float) = field.isSwimmable(tile, grid.x[tile] + localX, z + localZ, sample)

    private fun puff(localX: Float, y: Float, localZ: Float, width: Float, height: Float, r: Float, g: Float, b: Float, alpha: Float) {
        if (alpha < 0.01f) return
        soft.add(dot, x + localX, y, z + localZ, width, height, 0f, 0f, 0.30f, color.set(r, g, b, alpha))
        softCount++
    }

    private fun spot(atX: Float, y: Float, atZ: Float, size: Float, shade: Float, alpha: Float) {
        if (alpha < 0.01f) return
        soft.addFlat(dot, atX, y + 0.02f, atZ, size, size * 0.8f, color.set(shade, shade, shade, alpha))
        softCount++
    }

    //region Weather

    /** @param height Between the crowns of a jungle, or low over a marsh */
    private fun mist(height: Float) {
        for (i in 0 until 4) {
            val turn = i * 1.7f + chance(0) * 6f
            val localX = cos(turn) * 0.52f + sin(time * 0.11f + i * 2f) * 0.20f
            val localZ = sin(turn) * 0.45f + 0.1f
            puff(localX, ground(localX, localZ) + height + 0.04f * i, localZ, 1.30f, 0.44f, 0.90f, 0.95f, 0.97f, 0.27f + 0.11f * sin(time * 0.23f + i * 1.9f + tile))
        }
    }

    /** A sickly haze that creeps over the ground, and ash that keeps coming down */
    private fun fallout() {
        for (i in 0 until 5) {
            val turn = i * 1.26f + chance(60) * 6f
            val localX = cos(turn) * 0.55f + sin(time * 0.17f + i * 2f) * 0.26f
            val localZ = sin(turn) * 0.48f + 0.08f
            val pulse = 0.5f + 0.5f * sin(time * 0.5f + i * 1.7f + tile)
            puff(localX, ground(localX, localZ) + 0.12f + 0.04f * i, localZ, 1.25f, 0.42f, mix(0.55f, 0.70f, pulse), mix(0.56f, 0.72f, pulse), mix(0.44f, 0.38f, pulse), 0.30f + 0.12f * pulse)
        }
        for (i in 0 until 9) {
            val fall = part(time * (0.10f + 0.05f * chance(61, i)) + chance(62, i))
            val localX = (chance(63, i) - 0.5f) * 1.5f + 0.10f * sin(time * 0.9f + i * 2.3f)
            val localZ = (chance(64, i) - 0.5f) * 1.3f
            puff(localX, ground(localX, localZ) + 0.75f * (1 - fall), localZ, 0.030f, 0.026f, 0.72f, 0.72f, 0.68f, 0.85f * fade(fall, 0.15f))
        }
    }

    /** The crater can be seen, so there is no haze in it, only thin smoke rising from its bottom */
    private fun smolder() {
        val y = ground(0f, 0f)
        for (i in 0 until 10) {
            val t = part(time * 0.10f + i * 0.1f)
            val side = chance(65, i) - 0.5f
            puff(0.30f * side + 0.22f * t * t, y + 0.03f + 0.75f * t, 0.16f * (chance(66, i) - 0.5f), 0.10f + 0.24f * t, 0.12f + 0.22f * t, 0.30f, 0.30f, 0.27f, 0.42f * fade(t, 0.25f))
        }
    }

    /** Comes in gusts that run over several tiles */
    private fun snow() {
        val gust = smoothStep(0.10f, 0.85f, sin(time * 0.6f - grid.x[tile] * 0.45f + z * 0.3f))
        if (gust == 0f) return
        for (i in 0 until 14) {
            val along = part(time * (0.42f + 0.2f * chance(1, i)) + chance(2, i))
            val localX = -1f + 2f * along
            val localZ = chance(3, i) * 1.6f - 0.8f + 0.08f * sin(along * 9f + i)
            val y = ground(localX * 0.8f, localZ) + 0.04f + 0.26f * chance(4, i) * sin(along * PI.toFloat())
            puff(localX, y, localZ, 0.11f, 0.055f, 1f, 1f, 1f, gust * fade(along, 0.25f))
        }
        for (i in 0 until 3) {
            val along = part(time * 0.34f + i * 0.37f + chance(5))
            val localX = -0.8f + 1.6f * along
            val localZ = i * 0.45f - 0.45f
            val y = ground(localX, localZ)
            val strength = gust * fade(along, 0.3f)
            // White on white: it shows by the shadow under it
            soft.addFlat(dot, x + localX + 0.10f, y + 0.02f, z + localZ + 0.10f, 1.1f, 0.24f, color.set(0.30f, 0.42f, 0.62f, strength * 0.34f))
            puff(localX, y + 0.13f, localZ, 1.05f, 0.24f, 1f, 1f, 1f, strength * 0.75f)
        }
    }

    /** Wanders across the sand for a while, then there is none for longer */
    private fun dustDevil() {
        val cycle = part(time / 24f + chance(6)) / 0.45f
        if (cycle >= 1f) return
        val strength = fade(cycle, 0.2f)
        val way = cycle * 2.4f + chance(7) * 6f
        val footX = cos(way) * 0.55f
        val footZ = sin(way) * 0.45f
        val footY = ground(footX, footZ)
        for (i in 0 until 12) {
            val t = i / 11f
            val turn = time * 5.5f + i * 0.95f
            val radius = 0.03f + 0.14f * t
            val lean = 0.10f * t * t * sin(time * 0.9f)
            puff(footX + cos(turn) * radius + lean, footY + 0.03f + 0.95f * t * strength, footZ + sin(turn) * radius, 0.13f + 0.20f * t, 0.14f + 0.13f * t, 0.66f + 0.10f * t, 0.51f + 0.12f * t, 0.34f + 0.13f * t, strength * (0.62f - 0.34f * t))
        }
        puff(footX, footY + 0.04f, footZ, 0.50f, 0.15f, 0.70f, 0.55f, 0.38f, strength * 0.50f)
        spot(x + footX + 0.12f, footY, z + footZ + 0.04f, 0.5f, 0.05f, strength * 0.28f)
    }

    //endregion
    //region Birds

    private fun gulls() {
        for (i in 0 until 5) {
            val speed = 0.30f + 0.08f * chance(10, i)
            val turn = time * speed + chance(11, i) * 1.6f + i * 0.9f
            val radius = 0.75f + 0.55f * chance(12, i)
            val localX = cos(turn) * radius
            val localZ = sin(turn) * radius * 0.8f
            val y = 0.75f + 0.35f * chance(13, i) + 0.06f * sin(time * 0.7f + i)
            // Mostly gliding, with a few beats of the wings now and then
            val beats = smoothStep(0.45f, 0.75f, sin(time * 0.55f + i * 2.3f))
            bird(x + localX, y, z + localZ, -sin(turn), cos(turn) * 0.8f, 0.145f, 0.20f + beats * 0.75f * sin(time * 11f + i), GULL, GULL_TIP)
        }
    }

    /** Cross the woods in a loose flock from time to time */
    private fun songbirds() {
        val cycle = part(time / 17f + chance(14)) / 0.50f
        if (cycle >= 1f) return
        val direction = chance(15, floor(time / 17f + chance(14)).toInt()) * 6.28f
        val alongX = cos(direction)
        val alongZ = sin(direction)
        val size = 0.092f * fade(cycle, 0.12f)
        for (i in 0 until 9) {
            val at = (cycle - 0.5f) * 5f - 0.22f * i + 0.10f * sin(time * 1.1f + i * 1.7f)
            val side = (chance(16, i) - 0.5f) * 1.0f + 0.08f * sin(time * 1.4f + i)
            bird(x + alongX * at - alongZ * side, 0.85f + 0.22f * chance(17, i) + 0.05f * sin(time * 2f + i), z + alongZ * at + alongX * side, alongX, alongZ, size, 0.15f + 0.8f * sin(time * 14f + i * 1.3f), SONGBIRD, SONGBIRD)
        }
    }

    /** @param size Half its span
     *  @param lift How far the wings are raised, about -1 to 1 */
    private fun bird(atX: Float, y: Float, atZ: Float, alongX: Float, alongZ: Float, size: Float, lift: Float, paint: Paint, tip: Paint) {
        val length = sqrt(alongX * alongX + alongZ * alongZ).coerceAtLeast(0.001f)
        val dx = alongX / length * size
        val dz = alongZ / length * size
        val up = lift * size
        builder.reserve(9)
        fun at(ahead: Float, aside: Float, height: Float, paint: Paint) = builder.vertex(atX + dx * ahead - dz * aside, y + height, atZ + dz * ahead + dx * aside, 0f, 1f, 0f, paint)
        val head = at(0.55f, 0f, 0f, paint)
        val tail = at(-0.60f, 0f, 0f, tip)
        for (side in -1..1 step 2) {
            val front = at(0.22f, 0.10f * side, size * 0.05f, paint)
            val back = at(-0.18f, 0.10f * side, size * 0.05f, paint)
            val elbow = at(0.20f, 0.52f * side, up * 0.55f + size * 0.10f, paint)
            val end = at(-0.22f, side.toFloat(), up * 0.80f, tip)
            builder.triangle(front, elbow, back)
            builder.triangle(elbow, end, back)
            builder.triangle(head, front, tail)
            builder.triangle(front, back, tail)
        }
        // Its shadow, on whatever is below
        val under = grid.tileAt(atX + ShadowCasters.DIRECTION_X * y * SHADOW_LENGTH, atZ + ShadowCasters.DIRECTION_Z * y * SHADOW_LENGTH)
        if (under < 0) return
        val shadowX = atX + ShadowCasters.DIRECTION_X * y * SHADOW_LENGTH
        val shadowZ = atZ + ShadowCasters.DIRECTION_Z * y * SHADOW_LENGTH
        spot(shadowX, field.surfaceHeight(under, grid.wrapNear(shadowX, grid.x[under]), shadowZ, sample), shadowZ, size * 1.3f, 0.03f, 0.30f)
    }

    //endregion
    //region Sea

    /** Each time somewhere else on the tile */
    private fun leap(fish: Int) {
        val clock = time / LEAP_EVERY + chance(20, fish)
        val round = floor(clock).toInt()
        val since = part(clock) * LEAP_EVERY
        if (since > LEAP_SECONDS + SPLASH_SECONDS) return
        val fromX = (chance(21 + fish, round) - 0.5f) * 1.0f
        val fromZ = (chance(23 + fish, round) - 0.5f) * 0.9f
        val direction = if (chance(25 + fish, round) < 0.5f) -1f else 1f
        val reach = 0.34f * direction
        if (!isWater(fromX, fromZ) || !isWater(fromX + reach, fromZ)) return
        val t = since / LEAP_SECONDS
        if (t < 1f) {
            val rise = sin(t * PI.toFloat())
            val climb = cos(t * PI.toFloat())
            val atX = x + fromX + reach * t
            val y = 0.32f * rise - 0.02f
            // A back, a belly and a tail, bent along its way
            val size = 0.12f
            val aheadX = direction * size
            val aheadY = climb * size * 0.9f
            builder.reserve(6)
            val nose = builder.vertex(atX + aheadX, y + aheadY, z + fromZ, 0f, 0.7f, 0.7f, FISH)
            val back = builder.vertex(atX - aheadY * 0.35f * direction, y + size * 0.42f, z + fromZ, 0f, 0.9f, 0.4f, FISH_BACK)
            val belly = builder.vertex(atX + aheadY * 0.35f * direction, y - size * 0.34f, z + fromZ + 0.01f, 0f, 0.5f, 0.86f, FISH)
            val waist = builder.vertex(atX - aheadX * 0.85f, y - aheadY * 0.85f, z + fromZ, 0f, 0.7f, 0.7f, FISH_BACK)
            val upper = builder.vertex(atX - aheadX * 1.4f - aheadY * 0.4f * direction, y - aheadY * 1.4f + size * 0.38f, z + fromZ, 0f, 0.8f, 0.6f, FISH_BACK)
            val lower = builder.vertex(atX - aheadX * 1.4f + aheadY * 0.4f * direction, y - aheadY * 1.4f - size * 0.34f, z + fromZ, 0f, 0.8f, 0.6f, FISH_BACK)
            builder.triangle(nose, back, belly)
            builder.triangle(back, waist, belly)
            builder.triangle(waist, upper, lower)
        }
        splash(fromX, fromZ, since, 0.6f)
        splash(fromX + reach, fromZ, since - LEAP_SECONDS, 1f)
    }

    /** Small bright fish just below the surface, turning together */
    private fun shoal(shoal: Int) {
        val paint = REEF_FISH[shoal % REEF_FISH.size]
        val heading = if (shoal == 1) -1f else 1f
        val turn = time * (0.34f + 0.08f * shoal) * heading + shoal * 2.1f
        for (i in 0 until 9) {
            // Loosely one behind the other on a bent ring around the lagoon
            val angle = turn + i * 0.105f
            val away = 0.30f + 0.12f * shoal + 0.09f * (chance(50 + shoal, i) - 0.5f) + 0.05f * sin(angle * 2f + shoal)
            val localX = cos(angle) * away * 1.25f - 0.08f
            val localZ = sin(angle) * away * 0.62f + 0.04f
            if (!isWater(localX, localZ)) continue
            val aheadX = -sin(angle) * heading
            val aheadZ = cos(angle) * heading
            val wag = sin(time * 9f + i * 1.7f) * 0.35f
            builder.reserve(6)
            val nose = fishPoint(localX, localZ, aheadX, aheadZ, 1.2f, 0f, paint)
            val left = fishPoint(localX, localZ, aheadX, aheadZ, 0.1f, 0.42f, paint)
            val right = fishPoint(localX, localZ, aheadX, aheadZ, 0.1f, -0.42f, paint)
            val waist = fishPoint(localX, localZ, aheadX, aheadZ, -0.8f, wag * 0.4f, paint)
            builder.triangle(nose, left, right)
            builder.triangle(left, waist, right)
            val upper = fishPoint(localX, localZ, aheadX, aheadZ, -1.5f, 0.40f + wag, paint)
            val lower = fishPoint(localX, localZ, aheadX, aheadZ, -1.5f, -0.40f + wag, paint)
            builder.triangle(waist, upper, lower)
        }
    }

    private fun fishPoint(localX: Float, localZ: Float, aheadX: Float, aheadZ: Float, ahead: Float, aside: Float, paint: Paint) = builder.vertex(
        x + localX + (aheadX * ahead - aheadZ * aside) * REEF_FISH_SIZE, 0.030f, z + localZ + (aheadZ * ahead + aheadX * aside) * REEF_FISH_SIZE, 0f, 1f, 0f, paint
    )

    private fun splash(localX: Float, localZ: Float, since: Float, strength: Float) {
        val t = since / SPLASH_SECONDS
        if (t < 0f || t >= 1f) return
        // Foam spreading out flat, and one ragged spray that leans. Drops in a neat row would look like the toes of a paw.
        spot(x + localX, 0f, z + localZ, 0.16f + 0.40f * t, 1f, strength * 0.60f * (1 - t) * (1 - t))
        val rise = strength * 0.17f * 4f * t * (1 - t)
        val lean = 0.10f * (chance(26, (localX * 50).toInt()) - 0.5f)
        puff(localX + lean * t, rise * 0.5f, localZ, 0.07f + 0.05f * t, 0.05f + rise, 1f, 1f, 1f, strength * 0.80f * (1 - t))
        for (i in 0 until 4) {
            val side = chance(27, i) * 2f - 1f
            val high = 0.6f + 0.8f * chance(28, i)
            puff(localX + (side * 0.13f + lean) * t, rise * high + 0.01f, localZ + 0.05f * (chance(29, i) - 0.5f), 0.022f, 0.030f, 1f, 1f, 1f, strength * 0.9f * (1 - t))
        }
    }

    private fun spout() {
        val clock = time / BLOW_EVERY + chance(30)
        val round = floor(clock).toInt()
        val since = part(clock) * BLOW_EVERY
        if (since > 2.6f) return
        val localX = (chance(31, round) - 0.5f) * 0.7f
        val localZ = (chance(32, round) - 0.5f) * 0.6f
        if (!isWater(localX, localZ)) return
        for (i in 0 until 9) {
            val age = since - i * 0.07f
            if (age < 0f || age > 1.7f) continue
            val t = age / 1.7f
            val side = (chance(33, i) - 0.5f) * 2f
            puff(localX + side * 0.16f * t + 0.06f * t, 0.10f + 0.95f * t * (1.25f - t) * (0.75f + 0.25f * chance(34, i)), localZ, 0.09f + 0.20f * t, 0.11f + 0.20f * t, 0.94f, 0.98f, 1f, 0.75f * (1 - t))
        }
        spot(x + localX, 0f, z + localZ, 0.35f + 0.20f * since, 1f, 0.45f * fade(since / 2.6f, 0.2f))
    }

    //endregion
    //region Natural wonders

    /** Boils quietly, then throws up water for a while */
    private fun geyser() {
        val y = ground(0f, 0f) + 0.15f
        val cycle = part(time / GEYSER_EVERY)
        val force = 0.16f + 0.84f * smoothStep(0.02f, 0.09f, cycle) * smoothStep(0.80f, 0.60f, cycle)
        for (i in 0 until 26) {
            val t = part(time * 0.42f + i / 26f)
            val side = chance(40, i) - 0.5f
            val height = 0.10f + 1.05f * force
            val drift = 0.55f * t * t * (0.4f + 0.6f * force)
            puff(drift + side * (0.05f + 0.26f * t), y + height * (1 - (1 - t) * (1 - t)), 0.02f * side, 0.09f + 0.30f * t, 0.12f + 0.28f * t, 0.93f, 0.96f, 1f, (0.22f + 0.50f * force) * (1 - t) * smoothStep(0f, 0.08f, t))
        }
        // The jet, in spurts
        for (i in 0 until 9) {
            val t = i / 8f
            val spurt = 0.85f + 0.15f * sin(time * 9f + i * 2.1f)
            puff(0.012f * sin(time * 7f + i), y + 0.72f * t * force * spurt, 0.01f, 0.055f + 0.05f * t, 0.20f, 1f, 1f, 1f, force * (0.95f - 0.55f * t))
        }
    }

    private fun volcano() {
        val y = ground(0f, 0f) + 0.58f
        for (i in 0 until 34) {
            val t = part(time * 0.055f + i / 34f)
            val side = chance(41, i) - 0.5f
            val shade = mix(0.20f, 0.52f, t) + 0.10f * chance(42, i)
            puff(
                0.06f * side + 0.85f * t.let { it * it } + 0.05f * sin(time * 0.5f + i), y + 1.15f * (1 - (1 - t) * (1 - t)) + 0.10f * side, 0.03f * side,
                0.16f + 0.42f * t, 0.17f + 0.38f * t, shade, shade * 0.97f, shade * 0.95f, 0.72f * smoothStep(0f, 0.05f, t) * smoothStep(1f, 0.45f, t)
            )
        }
        val glow = 0.75f + 0.25f * sin(time * 2.3f) * sin(time * 3.7f)
        puff(0f, y + 0.04f, 0f, 0.30f, 0.20f, 1f, 0.42f, 0.10f, 0.60f * glow)
    }

    private fun spring() {
        for (i in 0 until 7) {
            val t = part(time * 0.22f + i / 7f)
            val localX = (chance(43, i) - 0.5f) * 0.30f
            puff(localX, ground(localX, -0.3f) + 0.13f + 0.10f * t, -0.30f + 0.14f * t, 0.14f + 0.16f * t, 0.09f + 0.08f * t, 0.94f, 0.98f, 1f, 0.42f * fade(t, 0.25f))
        }
    }

    //endregion

    override fun dispose() {
        soft.dispose()
        reused?.dispose()
        reused = null
        isEmpty = true
    }

    companion object {
        private const val MOST_SOFT = 320
        /** How far away from under it a bird's shadow falls, for each unit of height. Less than it should be, to be seen as its own. */
        private const val SHADOW_LENGTH = 0.6f
        private const val LEAP_EVERY = 6.5f
        private const val LEAP_SECONDS = 0.95f
        private const val SPLASH_SECONDS = 0.9f
        private const val GEYSER_EVERY = 16f
        /** For pictures: the geyser is at its highest then */
        private const val STILL_MOMENT = 5f
        private const val BLOW_EVERY = 11f
        private val GULL = Paint(0.97f, 0.97f, 0.96f)
        private val GULL_TIP = Paint(0.50f, 0.52f, 0.56f)
        private val SONGBIRD = Paint(0.13f, 0.12f, 0.13f)
        private const val REEF_FISH_SIZE = 0.015f
        private val REEF_FISH = arrayOf(Paint(1.0f, 0.62f, 0.10f), Paint(1.0f, 0.92f, 0.28f), Paint(0.24f, 0.52f, 1.0f))
        private val FISH = Paint(0.86f, 0.93f, 0.95f)
        private val FISH_BACK = Paint(0.34f, 0.52f, 0.62f)
    }
}
