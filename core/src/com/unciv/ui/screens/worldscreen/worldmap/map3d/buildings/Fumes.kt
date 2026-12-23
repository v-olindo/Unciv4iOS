package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BillboardBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.FogTexture
import kotlin.math.hypot
import kotlin.math.PI
import kotlin.math.pow
import kotlin.math.sin

/** Where something burns: a stack, a kiln, a camp fire, or a ruin. [size] is the width of a full grown puff. */
internal class Fume(val tile: Int, val x: Float, val y: Float, val z: Float, val size: Float, val kind: Kind) {
    /** Brightness of the smoke, how thick it is, how long a plume it makes, and whether flames are seen */
    enum class Kind(val shade: Float, val density: Float, val rise: Float, val hasFlames: Boolean = false) {
        Wood(0.74f, 0.34f, 2.5f), Coal(0.32f, 0.48f, 3.0f), Blaze(0.26f, 0.62f, 3.2f, true), Embers(0.52f, 0.32f, 2.6f)
    }
}

/**
 *  All smoke of the land in one small batch. Like everything that moves by itself it is only made anew for frames that are drawn anyway;
 *  in Economy quality and from afar the plumes stand still. Wind comes from the left, as over burning cities.
 */
internal class Fumes : Disposable {
    private val batch = BillboardBatch(isRefilled = true)
    private val fumes = ArrayList<Fume>()
    private var offsets = FloatArray(16)
    private var shownTime = Float.NaN
    private var shownFumes = 0
    private val color = Color()

    fun begin() = fumes.clear()

    fun add(list: List<Fume>, offsetX: Float) {
        for (i in list.indices) {
            if (fumes.size >= MOST) return
            fumes.add(list[i])
            if (fumes.size > offsets.size) offsets = offsets.copyOf(offsets.size * 2)
            offsets[fumes.size - 1] = offsetX
        }
    }

    fun finish(time: Float, isCalm: Boolean, isFar: Boolean, fog: FogTexture, puff: TextureRegion, glow: TextureRegion, trains: Traffic) {
        val moment = if (isCalm) 0f else time
        var signature = trains.inSightCount * 2 + (if (isFar) 1 else 0)
        for (i in fumes.indices) signature = (signature * 31 + System.identityHashCode(fumes[i])) * 31 + offsets[i].toRawBits() + (if (fog.isInView(fumes[i].tile)) 1 else 0)
        if (moment == shownTime && signature == shownFumes) return
        shownTime = moment
        shownFumes = signature
        batch.begin()
        val puffs = if (isFar) 5 else 9
        for (i in fumes.indices) if (fog.isInView(fumes[i].tile)) plume(fumes[i], offsets[i], moment, puffs, puff, glow)
        trains.eachEngine(moment) { engine, offsetX ->
            // It leaves its smoke behind where it was a moment ago
            for (i in 0 until puffs) {
                val age = (moment * 0.45f + i / puffs.toFloat()) % 1f
                // The stack is in front of the middle
                engine.find(engine.distance(moment - age * 1.3f) + 0.099f)
                val wide = 0.05f + 0.12f * age
                val shade = 0.52f + 0.34f * age
                batch.add(puff, engine.foundX + offsetX + 0.05f * age, engine.foundY + 0.11f + 0.16f * age, engine.foundZ, wide, wide, 0f, 0f, 0.3f, color.set(shade, shade, shade, 0.62f * fade(age)))
            }
        }
        trains.eachShip(moment) { ship, offsetX, length -> wake(ship, offsetX, length, moment, glow) }
        batch.finish()
    }

    /** White water behind a ship, on the way she has come, wider and fainter the longer ago */
    private fun wake(ship: Walker, offsetX: Float, length: Float, moment: Float, glow: TextureRegion) {
        val at = ship.distance(moment)
        ship.find(at)
        var aheadX = ship.foundX
        var aheadZ = ship.foundZ
        for (i in 0 until WAKE_PIECES) {
            val age = i / (WAKE_PIECES - 1f)
            ship.find(at - length * (0.30f + 1.25f * age))
            val dx = aheadX - ship.foundX
            val dz = aheadZ - ship.foundZ
            val long = hypot(dx, dz)
            aheadX = ship.foundX
            aheadZ = ship.foundZ
            if (long < 0.0001f) continue
            val alongX = dx / long
            val alongZ = dz / long
            val wide = length * (0.10f + 0.16f * age)
            batch.addFlat(glow, ship.foundX + offsetX, 0.035f, ship.foundZ, length * 0.52f, wide * 1.5f, color.set(0.90f, 0.97f, 1f, 0.42f * (1 - age)), alongX, alongZ)
            // What the bow has thrown to both sides
            for (side in -1..1 step 2)
                batch.addFlat(glow, ship.foundX + offsetX - alongZ * side * wide, 0.035f, ship.foundZ + alongX * side * wide, length * 0.46f, length * 0.055f, color.set(0.94f, 0.99f, 1f, 0.55f * (1 - age)), alongX, alongZ)
        }
    }

    private fun plume(fume: Fume, offsetX: Float, time: Float, puffs: Int, puff: TextureRegion, glow: TextureRegion) {
        val kind = fume.kind
        val x = fume.x + offsetX
        val size = fume.size
        val seed = fume.tile * 0.37f + fume.x * 3.1f
        if (kind.hasFlames) for (i in 0 until 2) {
            val flicker = 0.75f + 0.25f * sin(time * 11f + i * 2f + seed * 4f)
            batch.add(puff, x + size * 0.3f * (i - 0.5f), fume.y + size * 0.35f, fume.z, size * 0.9f * flicker, size * 1.3f * flicker, 0f, 0f, 0.25f, color.set(1f, 0.58f + 0.28f * i, 0.16f, 0.95f))
            batch.add(glow, x, fume.y + size * 0.2f, fume.z, size * 1.6f * flicker, size * 1.6f * flicker, 0f, 0f, 0.3f, color.set(1f, 0.52f, 0.12f, 0.34f))
        }
        for (i in 0 until puffs) {
            val age = (time * 0.16f + (i + seed) / puffs).mod(1f)
            val wide = size * (0.55f + 1.25f * age)
            val shade = kind.shade + (0.80f - kind.shade) * 0.5f * age
            batch.add(
                puff, x + size * (1.9f * age * age + 0.12f * sin(time * 0.9f + i + seed)), fume.y + size * (0.15f + kind.rise * age), fume.z, wide, wide, 0f, 0f, 0.3f,
                color.set(shade, shade * 0.985f, shade * 0.96f, kind.density * fade(age))
            )
        }
    }

    private fun fade(age: Float) = sin(age.pow(0.5f) * PI.toFloat()).coerceAtLeast(0f)

    fun draw(shader: com.badlogic.gdx.graphics.glutils.ShaderProgram) = batch.draw(shader)
    override fun dispose() = batch.dispose()

    companion object {
        private const val WAKE_PIECES = 5
        /** In one view. Each is up to 13 quads. */
        private const val MOST = 60
    }
}
