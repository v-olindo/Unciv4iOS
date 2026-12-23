package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.unciv.models.ruleset.Building
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BillboardBatch
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Hit
import com.unciv.ui.screens.worldscreen.worldmap.map3d.mix
import com.unciv.ui.screens.worldscreen.worldmap.map3d.smoothStep
import com.unciv.view.ForeignCityView
import kotlin.math.PI
import kotlin.math.pow
import kotlin.math.sin

/**
 *  How a city fares, as far as the player may know. Everything here changes how it looks.
 *  @param damage 0 to 3. The steps are those of its smoke, see [damageOf].
 *  @param work What is being built, for those who can look into the city
 *  @param progress How far that is, 0 to [STAGES]
 */
data class CityCondition(
    val damage: Int = 0, val work: String? = null, val progress: Int = 0,
    val isResisting: Boolean = false, val isPuppet: Boolean = false, val isRazed: Boolean = false, val isFestive: Boolean = false
) {
    /** The generated one needs Boolean.hashCode(boolean), which RoboVM does not have */
    override fun hashCode(): Int {
        var flags = 0
        for (flag in booleanArrayOf(isResisting, isPuppet, isRazed, isFestive)) flags = flags * 2 + (if (flag) 1 else 0)
        return ((damage * 31 + (work?.hashCode() ?: 0)) * 31 + progress) * 31 + flags
    }

    companion object {
        /** Each is another look of the building, and the map is built anew around it. So there are few. */
        const val STAGES = 4
        val FINE = CityCondition()

        /** @param health As shown on its banner, which is that from before the blow until the blow lands */
        fun of(city: ForeignCityView, health: Int): CityCondition {
            // Only of one's own cities, or those a spy is in
            val constructions = city.tryGetCityView()?.constructions
            val building = constructions?.getCurrentConstruction() as? Building
            var progress = 0
            if (building != null) {
                val done = constructions.getWorkDone(building.name)
                val cost = city.tryGetCityView()!!.getConstructionProductionCost(building)
                progress = if (done <= 0 || cost <= 0) 0 else (done * STAGES / cost).coerceIn(0, STAGES - 1) + 1
            }
            return CityCondition(
                damageOf(1f - health.toFloat() / city.getMaxHealth()), building?.name?.takeIf { progress > 0 }, progress,
                city.isInResistance(), city.isPuppet(), city.isBeingRazed(), city.isWeLoveTheKingDayActive()
            )
        }

        /** Begins with the smoke of [Hit.smolder][com.unciv.ui.screens.worldscreen.worldmap.map3d.Hit]; ruins begin with its open fire. @param lost Share of the health that is gone */
        fun damageOf(lost: Float) = if (lost > 0.75f) 3 else if (lost > 0.45f) 2 else if (lost >= 0.25f) 1 else 0
    }
}

/**
 *  What goes on in one city, found out while it is built: where smoke rises, who walks where. Drawn while the map is animated for its
 *  waves anyway. Nothing here asks for a frame of its own.
 */
internal class CityLife(val tile: Int) {
    enum class Smoke { Hearth, Soot, Stack, Vent }

    private class Chimney(val x: Float, val y: Float, val z: Float, val kind: Smoke, val size: Float)
    private val chimneys = ArrayList<Chimney>()
    private val fires = ArrayList<FloatArray>()
    /** World position of the roof of each building that has a model of its own, and the height of the ground there: for celebrating when it is finished, and for telling its name */
    val places = HashMap<String, FloatArray>()
    /** From the middle of the city, x and z of the houses that have burnt down, or are charred. A damaged city smokes from there. */
    val burnt = ArrayList<FloatArray>()
    var isFestive = false
    val parts = ArrayList<Moving>()

    fun addChimney(x: Float, y: Float, z: Float, kind: Smoke, size: Float = 1f) { chimneys.add(Chimney(x, y, z, kind, size)) }
    fun addFire(x: Float, y: Float, z: Float) { fires.add(floatArrayOf(x, y, z)) }
    val isEmpty get() = chimneys.isEmpty() && fires.isEmpty() && !isFestive

    /**
     *  @param offsetX To the copy of a wrapping world that is in view
     *  @param nearness 0 where chimneys are too small to be seen, 1 from close by
     */
    fun drawSmoke(sprites: BillboardBatch, puff: TextureRegion, dot: TextureRegion, flames: Array<TextureRegion>, offsetX: Float, time: Float, nearness: Float) {
        if (nearness > 0f) for ((i, chimney) in chimneys.withIndex()) smoke(sprites, puff, chimney, offsetX, time, i, nearness)
        for ((i, fire) in fires.withIndex()) burn(sprites, puff, dot, flames, fire[0] + offsetX, fire[1], fire[2], time, i)
    }

    /** @param far Grows with the distance of the camera.
     *  What has another texture than the smoke. To be called for all cities after the smoke of all, or each would take draw calls of its own. */
    fun drawGlow(sprites: BillboardBatch, dot: TextureRegion, offsetX: Float, centreX: Float, y: Float, centreZ: Float, time: Float, nearness: Float, far: Float) {
        for (fire in fires) sprites.add(dot, fire[0] + offsetX, fire[1] + 0.02f, fire[2], 0.30f, 0.24f, 0f, 0f, 0.26f, color.set(1f, 0.52f, 0.14f, 0.42f))
        if (isFestive) {
            confetti(sprites, dot, centreX + offsetX, y, centreZ, time, nearness)
            fireworks(sprites, dot, centreX + offsetX, y, centreZ, time, far, isSparing = nearness == 0f)
        }
    }

    private fun smoke(sprites: BillboardBatch, puff: TextureRegion, from: Chimney, offsetX: Float, time: Float, seed: Int, nearness: Float) {
        val puffs = if (from.kind == Smoke.Stack) 6 else 4
        for (i in 0 until puffs) {
            // Each at its own pace, or a town would breathe as one
            val age = (time * (0.13f + 0.017f * (seed % 4)) + i / puffs.toFloat() + seed * 0.37f) % 1f
            val high = when (from.kind) {
                Smoke.Hearth -> 0.30f
                Smoke.Soot -> 0.36f
                Smoke.Stack -> 0.66f
                Smoke.Vent -> 0.20f
            } * from.size
            val wide = high * (0.20f + 0.50f * age)
            val fade = sin(age.pow(0.6f) * PI.toFloat()).coerceAtLeast(0f) * nearness
            when (from.kind) {
                Smoke.Hearth -> color.set(0.90f, 0.90f, 0.92f, 0.68f * fade)
                Smoke.Vent -> color.set(1f, 1f, 1f, 0.55f * fade)
                else -> (0.26f + 0.34f * age).let { color.set(it, it * 0.97f, it * 0.94f, 0.80f * fade) }
            }
            // With the wind, which blows from the left
            sprites.add(puff, from.x + offsetX + high * 0.75f * age * age, from.y + high * age, from.z, wide, wide, 0f, 0f, 0.12f, color)
        }
    }

    private fun burn(sprites: BillboardBatch, puff: TextureRegion, dot: TextureRegion, flames: Array<TextureRegion>, x: Float, y: Float, z: Float, time: Float, seed: Int) {
        Hit.flames(sprites, dot, flames, x, y - 0.01f, z, time, seed, 0.36f, isEconomical = false, towardsEye = 0.25f)
        for (i in 0 until 4) {
            val age = (time * 0.21f + i * 0.25f + seed * 0.3f) % 1f
            val wide = 0.09f + 0.24f * age
            val shade = 0.20f + 0.30f * age
            sprites.add(puff, x + 0.24f * age * age, y + 0.09f + 0.62f * age, z, wide, wide, 0f, 0f, 0.3f, color.set(shade, shade, shade, 0.66f * sin(age.pow(0.5f) * PI.toFloat()).coerceAtLeast(0f)))
        }
    }

    /** Falls slowly over the town */
    private fun confetti(sprites: BillboardBatch, dot: TextureRegion, x: Float, y: Float, z: Float, time: Float, nearness: Float) {
        if (nearness <= 0f) return
        for (i in 0 until 56) {
            val age = (time * (0.10f + 0.012f * (i % 5)) + i * 0.618f) % 1f
            val angle = i * 2.39996f
            val out = 0.06f + 0.58f * ((i * 0.377f) % 1f)
            val sway = 0.03f * MathUtils.sin(time * 1.7f + i)
            FESTIVE[i % FESTIVE.size].let { color.set(it.r, it.g, it.b, smoothStep(0f, 0.12f, age) * smoothStep(1f, 0.8f, age) * nearness) }
            // Flutters: seen from the edge half of the time
            val wide = 0.080f * (0.35f + 0.65f * kotlin.math.abs(MathUtils.sin(time * 3f + i * 1.3f)))
            sprites.add(dot, x + MathUtils.cos(angle) * out + sway, y + 0.04f + 0.60f * (1 - age), z + MathUtils.sin(angle) * out, wide, 0.092f, 0f, 0f, 0.3f, color)
        }
    }

    /** One after the other to both sides of the city's name, beyond the plate with its name, which is wider than the city from the usual height, and large enough to be seen from there. If time stands still, so do they. */
    private fun fireworks(sprites: BillboardBatch, dot: TextureRegion, x: Float, y: Float, z: Float, time: Float, far: Float, isSparing: Boolean) {
        for (slot in 0 until 3) {
            // Each city in its own time
            val turns = time / 3.6f + slot / 3f + 0.12f + tile * 0.37f % 5f
            val age = turns % 1f * 3.6f
            val round = turns.toInt() * 3 + slot
            val atX = x + (if (round % 2 == 0) -1 else 1) * (1.12f + 0.12f * (round * 7 % 4)) * far
            val top = y + (0.70f + 0.14f * (round * 5 % 4)) * far
            if (age < RISE) {
                sprites.add(dot, atX, mix(y + 0.10f, top, age / RISE), z, 0.06f * far, 0.22f * far, 0f, 0f, 1.2f, color.set(1f, 0.88f, 0.60f, 0.9f))
                continue
            }
            val since = age - RISE
            val fade = smoothStep(1.9f, 0.7f, since)
            if (fade <= 0f) continue
            val out = 0.68f * far * (1 - kotlin.math.exp(-3.4f * since))
            val paint = FESTIVE[round % FESTIVE.size]
            sprites.add(dot, atX, top, z, out * 2.6f + 0.3f * far, out * 2.6f + 0.3f * far, 0f, 0f, 1.2f, color.set(paint.r, paint.g, paint.b, 0.55f * smoothStep(0.9f, 0f, since)))
            val count = if (isSparing) 14 else 30
            for (i in 0 until count) {
                val angle = i * 2.39996f
                val height = 1 - 2 * (i + 0.5f) / count
                val around = kotlin.math.sqrt(1 - height * height)
                sprites.add(dot, atX + MathUtils.cos(angle) * around * out, top + height * out - 0.10f * since * since, z + MathUtils.sin(angle) * around * out, 0.14f * far, 0.14f * far, 0f, 0f, 1.2f, (if (i % 4 == 0) FESTIVE[(round + 1) % FESTIVE.size] else paint).let { color.set(it.r, it.g, it.b, fade) })
            }
        }
    }

    companion object {
        /** Seconds until a rocket bursts */
        private const val RISE = 0.45f
        private val color = Color()
        val FESTIVE = listOf(Color(1f, 0.82f, 0.25f, 1f), Color(0.95f, 0.34f, 0.32f, 1f), Color(0.98f, 0.96f, 0.90f, 1f), Color(0.36f, 0.66f, 0.94f, 1f), Color(0.98f, 0.56f, 0.72f, 1f))
    }
}
