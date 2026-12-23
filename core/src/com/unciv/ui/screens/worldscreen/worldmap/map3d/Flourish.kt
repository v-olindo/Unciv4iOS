package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.view.CivView
import com.unciv.view.TileView
import kotlin.math.exp
import kotlin.math.max

/** Something good has happened to one of the player's cities */
class CityNews(
    val cityTile: Int,
    /** What was finished, a wonder last */
    val building: String?, /** Of the world or of the nation */ val isWonder: Boolean, val hasGrown: Boolean,
    /** That now belong to it */
    val newTiles: List<Int>
)

/** Compares the player's cities with how they were at the last update. Nothing is saved, and after loading or somebody else's turn there is no comparison. */
class CityChronicle {
    private class Record(val buildings: Set<String>, val population: Int, val tiles: Set<Int>)
    private val records = HashMap<String, Record>()

    fun forget() = records.clear()

    fun update(tileViews: List<TileView>, civView: CivView, indexOf: (TileView) -> Int): List<CityNews> {
        val news = ArrayList<CityNews>()
        val seen = HashSet<String>()
        for ((tile, view) in tileViews.withIndex()) {
            if (!view.isCityCenter()) continue
            val city = view.owningCity() ?: continue
            if (!civView.isSpectator() && city.owningCiv().civID == civView.getCiv().civID) {
                val built = city.tryGetCityView()!!.getBuiltBuildings()
                val now = Record(built.mapTo(LinkedHashSet()) { it.name }, city.getPopulationCount(), city.tryGetCityView()!!.getTiles().mapTo(HashSet()) { indexOf(it) })
                val id = city.getCity().id
                seen.add(id)
                val before = records.put(id, now) ?: continue
                val finished = built.filter { it.name !in before.buildings }.sortedBy { if (it.isWonder) 2 else if (it.isNationalWonder) 1 else 0 }.lastOrNull()
                val newTiles = now.tiles.filter { it !in before.tiles }
                val hasGrown = now.population > before.population
                if (finished != null || hasGrown || newTiles.isNotEmpty()) news.add(CityNews(tile, finished?.name, finished?.isAnyWonder() == true, hasGrown, newTiles))
            }
        }
        records.keys.retainAll(seen)
        return news
    }
}

/** A building or wonder is finished: dust, a glow, and sparks in the colours of the nation. For wonders there are fireworks too. */
internal class Unveiling(private val x: Float, private val y: Float, private val z: Float, private val groundY: Float, private val isWonder: Boolean, private val nation: Color, private val delay: Float) : Effect {
    private var time = 0f
    private val seconds = if (isWonder) 4.2f else 1.9f

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < delay + seconds
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time - delay
        if (t < 0f) return
        val size = (if (isWonder) 1.5f else 0.85f) * far
        val spread = 1 - exp(-2.6f * t)
        // The scaffold comes down
        val dust = smoothStep(1.5f, 0.2f, t)
        if (dust > 0f) for (i in 0 until if (isEconomical) 5 else 9) {
            val angle = i * 0.7f + 0.4f * MathUtils.sin(i * 3.1f)
            val out = size * (0.08f + 0.20f * spread)
            val wide = size * (0.09f + 0.14f * spread)
            sprites.add(puff, x + MathUtils.cos(angle) * out, groundY + 0.03f + 0.05f * spread, z + MathUtils.sin(angle) * out * 0.8f, wide, wide * 0.8f, 0f, 0.02f, 0.3f, color.set(1f, 0.95f, 0.84f, 0.50f * dust))
        }
        val glow = smoothStep(0f, 0.15f, t) * smoothStep(1.5f, 0.2f, t)
        if (glow > 0f) sprites.add(dot, x, (y + groundY) / 2, z, size * 1.0f, size * 1.1f, 0f, 0f, 0.8f, color.set(1f, 0.88f, 0.50f, 0.80f * glow))
        // Sparks from the roof
        for (i in 0 until if (isEconomical) 8 else 18) {
            val since = t - (i % 6) * 0.05f
            if (since < 0f) continue
            val fade = smoothStep(1.4f, 0.5f, since)
            if (fade <= 0f) continue
            val angle = i * 2.4f
            val out = size * (0.12f + 0.10f * (i % 4)) * (1 - exp(-2f * since))
            val high = size * (0.55f + 0.09f * (i % 5)) * since - 0.42f * size * since * since
            spark(sprites, dot, x + MathUtils.cos(angle) * out, max(groundY, y + high), z + MathUtils.sin(angle) * out * 0.7f, 0.030f * size, i, fade)
        }
        if (isWonder) for (rocket in 0 until if (isEconomical) 2 else 5) firework(sprites, dot, rocket, t - 0.35f - rocket * 0.55f, isEconomical, far)
    }

    private fun firework(sprites: BillboardBatch, dot: TextureRegion, seed: Int, t: Float, isEconomical: Boolean, far: Float) {
        if (t < 0f || t > 1.9f) return
        val atX = x + 0.34f * far * MathUtils.sin(seed * 2.3f + 0.6f)
        val top = y + (0.42f + 0.13f * (seed % 3)) * far
        val rise = 0.35f
        if (t < rise) {
            val share = t / rise
            sprites.add(dot, atX, mix(y, top, 1 - (1 - share) * (1 - share)), z, 0.05f * far, 0.15f * far, 0f, 0f, 1.5f, color.set(1f, 0.88f, 0.60f, 0.9f))
            return
        }
        val since = t - rise
        val fade = smoothStep(1.45f, 0.45f, since)
        val out = 0.32f * far * (1 - exp(-3.2f * since))
        val count = if (isEconomical) 9 else 20
        if (since < 0.16f) sprites.add(dot, atX, top, z, 0.70f * far, 0.70f * far, 0f, 0f, 1.5f, color.set(1f, 0.96f, 0.82f, 0.8f * (1 - since / 0.16f)))
        for (i in 0 until count) {
            // As if on a ball
            val angle = i * 2.39996f
            val height = 1 - 2 * (i + 0.5f) / count
            val around = kotlin.math.sqrt(1 - height * height)
            spark(sprites, dot, atX + MathUtils.cos(angle) * around * out, top + height * out - 0.13f * since * since, z + MathUtils.sin(angle) * around * out, 0.034f * far, if (i % 4 == 0) seed + 1 else seed, fade * (0.75f + 0.25f * MathUtils.sin(since * 30f + i)))
        }
    }

    private fun spark(sprites: BillboardBatch, dot: TextureRegion, x: Float, y: Float, z: Float, size: Float, which: Int, alpha: Float) {
        // Brighter than on maps, as if it glowed
        if (which % 3 == 0) color.set(mix(nation.r, 1f, 0.3f), mix(nation.g, 1f, 0.3f), mix(nation.b, 1f, 0.3f), alpha)
        else CityLife.FESTIVE[which % CityLife.FESTIVE.size].let { color.set(it.r, it.g, it.b, alpha) }
        sprites.add(dot, x, y, z, size * 3.6f, size * 3.6f, 0f, 0f, 1.5f, color)
        color.set(1f, 0.98f, 0.92f, alpha)
        sprites.add(dot, x, y, z, size * 1.7f, size * 1.7f, 0f, 0f, 1.51f, color)
    }

    private companion object {
        val color = Color()
    }
}

/** More people live here: a warm ring runs out over the town */
internal class Growth(private val x: Float, private val y: Float, private val z: Float, private val delay: Float) : Effect {
    private var time = 0f
    private val color = Color()

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < delay + 1.5f
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time - delay
        if (t < 0f) return
        val out = 0.78f * (1 - exp(-2.4f * t))
        val fade = smoothStep(0f, 0.12f, t) * smoothStep(1.5f, 0.5f, t)
        for (i in 0 until if (isEconomical) 14 else 30) {
            val angle = i * 2 * MathUtils.PI / if (isEconomical) 14 else 30
            val high = 0.06f + 0.16f * t * (0.6f + 0.4f * MathUtils.sin(i * 2.7f))
            sprites.add(dot, x + MathUtils.cos(angle) * out, y + high, z + MathUtils.sin(angle) * out * 0.92f, 0.15f, 0.15f, 0f, 0f, 0.5f, color.set(1f, 0.90f, 0.48f, fade))
        }
        ground.addFlat(dot, x, y + 0.03f, z, 2.6f * out, 2.6f * out, color.set(1f, 0.92f, 0.56f, 0.45f * fade))
    }
}

/** Land joins the city: its colour runs out over the new tile */
internal class Claim(private val x: Float, private val y: Float, private val z: Float, private val nation: Color, private val delay: Float) : Effect {
    private var time = 0f
    private val color = Color()

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < delay + 1.8f
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time - delay
        if (t < 0f) return
        val spread = 1 - exp(-2.8f * t)
        val fade = smoothStep(0f, 0.10f, t) * smoothStep(1.8f, 0.6f, t)
        ground.addFlat(dot, x, y + 0.03f, z, 2.3f * spread, 2.1f * spread, color.set(nation.r, nation.g, nation.b, 0.85f * fade))
        // Along the six sides
        for (side in 0 until 6) for (i in 0 until if (isEconomical) 2 else 4) {
            val share = (i + 0.5f) / if (isEconomical) 2 else 4
            val cornerX = mix(HexGrid3D.CORNER_X[side], HexGrid3D.CORNER_X[(side + 1) % 6], share) * 0.92f * spread
            val cornerZ = mix(HexGrid3D.CORNER_Z[side], HexGrid3D.CORNER_Z[(side + 1) % 6], share) * 0.92f * spread
            sprites.add(dot, x + cornerX, y + 0.05f + 0.10f * t, z + cornerZ, 0.16f, 0.16f, 0f, 0f, 0.5f, color.set(mix(nation.r, 1f, 0.45f), mix(nation.g, 1f, 0.45f), mix(nation.b, 1f, 0.45f), 0.9f * fade))
        }
    }
}
