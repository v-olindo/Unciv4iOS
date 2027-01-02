package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Site
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.random.Random

/**
 *  Small things that tell what goes on in a city: smoke, banners, people, building sites, rubble, barricades. The models are those of tools/buildings3d/citylife.py.
 *  All places are relative to the middle of its tile.
 */
internal class CityDetails(
    private val site: Site, private val buildings: BuildingBatch, private val life: CityLife, private val condition: CityCondition, private val era: Int, private val tints: Tints,
    /** Who founded it, if that is somebody else */
    private val founder: Tints?
) {
    /** Not that of the site: whatever happens in a city, its houses must stay where they are */
    private val random = Random(site.tile * 31 + 7)

    private fun model(name: String): Prefab {
        for (from in era downTo 0) Prefabs["life/$name@$from"]?.let { return it }
        return Prefabs["life/$name"]!!
    }

    private fun add(name: String, x: Float, z: Float, turn: Float, scale: Float = 1f, scaleX: Float = scale, isSmall: Boolean = false, isCasting: Boolean = false) =
        buildings.add(model(name), site.x + x, site.ground(x, z), site.z + z, turn, tints, scaleX, scale, scale, isSmall = isSmall, isCasting = isCasting)

    //region Smoke

    /** @param homes x, z and height of the roof of houses, the first ones preferred */
    fun hearths(homes: List<FloatArray>, population: Int) {
        val count = if (era >= 6) 1 + population / 14 else 2 + population / 4
        val step = max(1, homes.size / max(1, count))
        for (i in 0 until min(count, MAX_HEARTHS)) {
            val (x, z, height) = homes.getOrNull(i * step) ?: return
            chimney(x, z, height, if (era >= 6) CityLife.Smoke.Vent else if (era >= 4) CityLife.Smoke.Soot else CityLife.Smoke.Hearth)
        }
    }

    fun chimney(x: Float, z: Float, height: Float, kind: CityLife.Smoke, size: Float = 1f) =
        life.addChimney(site.x + x, site.ground(x, z) + height, site.z + z, kind, size * (0.85f + 0.3f * random.nextFloat()))

    //endregion
    //region Banners

    /** @param isMain Of whoever rules here. The others fly the colours of the city's founder while it is only a puppet. */
    fun banner(x: Float, z: Float, onTopOf: Float = 0f, scale: Float = 1f, isMain: Boolean = false) {
        val y = site.ground(x, z) + onTopOf
        buildings.add(model("pole"), site.x + x, y, site.z + z, 0f, tints, scale, isCasting = false)
        val colours = if (condition.isPuppet && !isMain && founder != null) founder else tints
        val cloth = model(if (isMain) "part-banner" else "part-pennant")
        life.parts.add(Banner(cloth, site.x + x, y + (0.194f - cloth.height) * scale, site.z + z, colours, scale * 1.15f, random.nextFloat() * 6f))
        if (condition.isPuppet && isMain && founder != null) {
            // Below the ruler's
            val lower = model("part-pennant")
            life.parts.add(Banner(lower, site.x + x, y + 0.095f * scale, site.z + z, founder, scale * 1.05f, random.nextFloat() * 6f))
        }
    }

    //endregion
    //region Streets

    /** @param way x and z of points along a street */
    fun street(way: List<FloatArray>, people: Int, carts: Int) {
        val end = way.indexOfFirst { CityPlan.isMuster(it[0], it[1], 0f) || site.ground(it[0], it[1]) < 0.03f }
        val usable = (if (end < 0) way else way.take(end)).map { floatArrayOf(site.x + it[0], site.ground(it[0], it[1]) + STREET_LIFT, site.z + it[1]) }
        if (usable.size < 2 || (1 until usable.size).sumOf { hypot(usable[it][0] - usable[it - 1][0], usable[it][2] - usable[it - 1][2]).toDouble() } < 0.12) return
        for (i in 0 until people) life.parts.add(Traveller(
            model("part-person"), usable, dressed(), 0.92f + 0.16f * random.nextFloat(), 0.022f + 0.014f * random.nextFloat(), 0.010f + 0.022f * random.nextFloat(), random.nextFloat(), 0.0022f, 7f
        ))
        for (i in 0 until carts) life.parts.add(Traveller(
            model("part-cart"), usable, dressed(), 1.15f, if (era >= 5) 0.10f else if (era >= 3) 0.060f else 0.034f, 0.017f, random.nextFloat(), 0f, 0f
        ))
    }

    private fun dressed(): Tints {
        val cloth = CLOTHES[random.nextInt(CLOTHES.size)]
        return Tints(cloth, cloth, tints.paints[3], tints.paints[4])
    }

    /** From the shore straight out to sea and back. @param alongX,alongZ Outwards */
    fun boat(shoreX: Float, shoreZ: Float, alongX: Float, alongZ: Float) {
        val way = (0..4).map { i ->
            val out = 0.12f + i * 0.16f
            val aside = -0.30f + 0.10f * sin(i * 0.9f)
            floatArrayOf(site.x + shoreX + alongX * out + alongZ * aside, 0.004f, site.z + shoreZ + alongZ * out - alongX * aside)
        }
        life.parts.add(Traveller(model("part-boat"), way, dressed(), 1.25f, if (era >= 5) 0.050f else 0.026f, 0.05f, random.nextFloat(), 0.004f, 1.6f))
    }

    //endregion
    //region Building sites

    /** How much of what is being built stands already */
    val builtShare get() = (condition.progress - 0.55f) / CityCondition.STAGES
    /** Only decided on: the ground is measured and what is needed is brought */
    val isPeggedOut get() = condition.progress == 0

    /**
     *  Around something being built
     *  @param width,depth,height Of the finished building, in world units
     *  @param hasCrane For large ones. Around an ordinary house there is only a scaffold.
     */
    fun buildingSite(x: Float, z: Float, turn: Float, width: Float, depth: Float, height: Float, hasCrane: Boolean, isClear: (x: Float, z: Float) -> Boolean = { _, _ -> true }) {
        val bay = Prefabs["life/scaffold"]!!
        val c = cos(turn)
        val s = sin(turn)
        fun place(u: Float, v: Float) = floatArrayOf(x + u * c + v * s, z - u * s + v * c)
        // In front, where it is seen: whoever looks at the city shall know at once that something is going on
        // but not on the rails
        val beside = width / 2 + 0.10f
        listOf(place(-width * 0.10f, depth / 2 + 0.075f), place(-beside, depth * 0.1f), place(beside, depth * 0.1f), place(0f, -depth / 2 - 0.075f)).firstOrNull { isClear(it[0], it[1]) }?.let { add(if (era < 5) "pile" else "stack", it[0], it[1], turn + 0.12f, 1.35f, isCasting = true) }
        if (isPeggedOut) {
            if (hasCrane) Prefabs["life/pegs"]!!.let { buildings.add(it, site.x + x, site.ground(x, z), site.z + z, turn, tints, width / it.width, 1.35f, depth / it.depth) }
            return
        }
        // One floor ahead of the masons
        val top = if (hasCrane) min(height * builtShare + 0.05f, height * 0.95f) else height * 0.8f
        val floors = (top / FLOOR).roundToInt().coerceIn(1, 4)
        val y = site.ground(x, z)
        for (side in 0 until 4) {
            val isLong = side % 2 == 0
            val length = (if (isLong) width else depth) * 0.96f
            val out = (if (isLong) depth else width) * 0.49f
            val facing = side * PI.toFloat() / 2
            val bays = (length / 0.15f).roundToInt().coerceIn(1, 3)
            for (floor in 0 until floors) for (i in 0 until bays) {
                val along = ((i + 0.5f) / bays - 0.5f) * length
                val u = along * cos(facing) + out * sin(facing)
                val v = -along * sin(facing) + out * cos(facing)
                buildings.add(
                    bay, site.x + x + u * c + v * s, y + floor * top / floors, site.z + z - u * s + v * c, turn + facing, tints, length / bays / 0.12f, top / floors / 0.09f, 1f, isCasting = false
                )
            }
        }
        if (!hasCrane) return
        if (era == 0) {
            // Two legs and a rope
            place(width / 2 + 0.05f, depth * 0.20f).let { buildings.add(Prefabs["works/hoist"]!!, site.x + it[0], site.ground(it[0], it[1]), site.z + it[1], turn + 0.5f, tints, ((height + 0.10f) / 0.11f).coerceIn(1.4f, 2.2f)) }
            return
        }
        val mast = model("mast")
        val at = place(width / 2 + 0.045f, depth * 0.22f)
        val scale = ((height + 0.24f) / mast.height).coerceIn(1.3f, 2.4f)
        add("mast", at[0], at[1], turn, scale, isCasting = true)
        // Swings over the building
        life.parts.add(Jib(model("part-jib"), site.x + at[0], site.ground(at[0], at[1]) + mast.height * scale * 0.97f, site.z + at[1], turn + PI.toFloat() * 0.85f, min(scale, 1.9f), random.nextFloat() * 6f))
    }

    //endregion
    //region Trouble and joy

    /** Across a street in the direction [turn] */
    fun barricade(x: Float, z: Float, turn: Float) {
        add("barricade", x, z, turn, 1.8f, isCasting = true)
        life.addFire(site.x + x + 0.075f * cos(turn) + 0.05f * sin(turn), site.ground(x, z), site.z + z - 0.075f * sin(turn) + 0.05f * cos(turn))
    }

    fun fire(x: Float, z: Float, height: Float) = life.addFire(site.x + x, site.ground(x, z) + height, site.z + z)

    /** One more flag for a feast, in a colour of its own */
    fun festiveFlag(x: Float, z: Float, index: Int, scale: Float = 0.9f) {
        life.parts.add(FestivePole(model("pole"), site.x + x, site.ground(x, z), site.z + z, tints, scale))
        val colour = CityLife.FESTIVE[index % CityLife.FESTIVE.size].let { Paint(it.r, it.g, it.b) }
        val cloth = model("part-banner")
        life.parts.add(Banner(cloth, site.x + x, site.ground(x, z) + 0.194f * scale - cloth.height * scale / 0.9f, site.z + z, Tints(colour, colour, colour, tints.paints[3]), scale / 0.9f, random.nextFloat() * 6f, isFestive = true))
    }

    fun bunting(x: Float, z: Float, turn: Float) = add("bunting", x, z, turn, 1.5f)

    //endregion

    companion object {
        private const val MAX_HEARTHS = 9
        private const val STREET_LIFT = 0.018f
        private const val FLOOR = 0.10f
        private val CLOTHES = listOf(Paint(0.92f, 0.86f, 0.72f), Paint(0.76f, 0.30f, 0.22f), Paint(0.30f, 0.42f, 0.62f), Paint(0.44f, 0.52f, 0.30f), Paint(0.88f, 0.66f, 0.28f), Paint(0.58f, 0.44f, 0.34f), Paint(0.96f, 0.95f, 0.92f))
    }
}
