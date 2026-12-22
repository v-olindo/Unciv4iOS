package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.view.ForeignCityView
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

/**
 *  World wonders standing in the city that built them.
 *
 *  To add one, write a function that builds it within about 0.42 units each way around a point on the ground, front towards the viewer (+z),
 *  here, in [WondersOld] or in [WondersNew], and list it in [MODELS] under its name in the ruleset. A city has room for [MAX_PER_CITY]; the ones built last are shown.
 */
object Wonders {
    private const val MAX_PER_CITY = 4

    private val MODELS = linkedMapOf<String, PropBuilder.(x: Float, y: Float, z: Float, random: Random) -> Unit>(
        "The Pyramids" to { x, y, z, _ -> pyramids(x, y, z) },
        "Stonehenge" to { x, y, z, _ -> stonehenge(x, y, z) },
        "The Great Library" to { x, y, z, random -> greatLibrary(x, y, z, random) },
        "The Great Lighthouse" to { x, y, z, _ -> greatLighthouse(x, y, z) },
        "Colossus" to { x, y, z, _ -> colossus(x, y, z) },
        "Hanging Gardens" to { x, y, z, random -> hangingGardens(x, y, z, random) },
        "Temple of Artemis" to { x, y, z, _ -> templeOfArtemis(x, y, z) },
        "Mausoleum of Halicarnassus" to { x, y, z, _ -> with(WondersOld) { mausoleum(x, y, z) } },
        "Statue of Zeus" to { x, y, z, _ -> with(WondersOld) { statueOfZeus(x, y, z) } },
        "Terracotta Army" to { x, y, z, _ -> with(WondersOld) { terracottaArmy(x, y, z) } },
        "The Oracle" to { x, y, z, random -> with(WondersOld) { oracle(x, y, z, random) } },
        "Petra" to { x, y, z, random -> with(WondersOld) { petra(x, y, z, random) } },
        "Great Wall" to { x, y, z, _ -> with(WondersOld) { greatWall(x, y, z) } },
        "Hagia Sophia" to { x, y, z, _ -> with(WondersOld) { hagiaSophia(x, y, z) } },
        "Great Mosque of Djenne" to { x, y, z, _ -> with(WondersOld) { djenne(x, y, z) } },
        "Chichen Itza" to { x, y, z, _ -> with(WondersOld) { chichenItza(x, y, z) } },
        "Machu Picchu" to { x, y, z, random -> with(WondersOld) { machuPicchu(x, y, z, random) } },
        "Angkor Wat" to { x, y, z, _ -> with(WondersOld) { angkorWat(x, y, z) } },
        "Alhambra" to { x, y, z, random -> with(WondersOld) { alhambra(x, y, z, random) } },
        "Notre Dame" to { x, y, z, _ -> with(WondersOld) { notreDame(x, y, z) } },
        "Sistine Chapel" to { x, y, z, _ -> with(WondersOld) { sistineChapel(x, y, z) } },
        "Forbidden Palace" to { x, y, z, _ -> with(WondersOld) { forbiddenPalace(x, y, z) } },
        "Leaning Tower of Pisa" to { x, y, z, _ -> with(WondersOld) { leaningTower(x, y, z) } },
        "Himeji Castle" to { x, y, z, random -> with(WondersOld) { himejiCastle(x, y, z, random) } },
        "Taj Mahal" to { x, y, z, _ -> with(WondersOld) { tajMahal(x, y, z) } },
        "Porcelain Tower" to { x, y, z, _ -> with(WondersOld) { porcelainTower(x, y, z) } },
        "Kremlin" to { x, y, z, _ -> with(WondersOld) { kremlin(x, y, z) } },
        "The Louvre" to { x, y, z, _ -> with(WondersNew) { louvre(x, y, z) } },
        "Big Ben" to { x, y, z, _ -> with(WondersNew) { bigBen(x, y, z) } },
        "Brandenburg Gate" to { x, y, z, _ -> with(WondersNew) { brandenburgGate(x, y, z) } },
        "Eiffel Tower" to { x, y, z, _ -> with(WondersNew) { eiffelTower(x, y, z) } },
        "Statue of Liberty" to { x, y, z, _ -> with(WondersNew) { statueOfLiberty(x, y, z) } },
        "Neuschwanstein" to { x, y, z, random -> with(WondersNew) { neuschwanstein(x, y, z, random) } },
        "Cristo Redentor" to { x, y, z, random -> with(WondersNew) { cristoRedentor(x, y, z, random) } },
        "Pentagon" to { x, y, z, _ -> with(WondersNew) { pentagon(x, y, z) } },
        "Sydney Opera House" to { x, y, z, _ -> with(WondersNew) { sydneyOperaHouse(x, y, z) } },
        "CN Tower" to { x, y, z, _ -> with(WondersNew) { cnTower(x, y, z) } },
        "United Nations" to { x, y, z, _ -> with(WondersNew) { unitedNations(x, y, z) } },
    )

    /** Those that can be shown */
    val names: Set<String> get() = MODELS.keys

    /** Of its model */
    fun vertexCount(name: String) = PropBuilder().also { build(name, it, 0f, 0f, 0f, Random(1)) }.nextVertex

    fun of(city: ForeignCityView): List<String> =
        city.getCity().cityConstructions.getBuiltBuildings().filter { it.isWonder && it.name in MODELS }.map { it.name }.toList().takeLast(MAX_PER_CITY)

    internal fun build(name: String, props: PropBuilder, x: Float, y: Float, z: Float, random: Random) = MODELS.getValue(name)(props, x, y, z, random)

    private fun PropBuilder.pyramids(x: Float, y: Float, z: Float) {
        val stone = Paint(0.86f, 0.74f, 0.52f)
        fun pyramid(atX: Float, atZ: Float, size: Float) {
            cast(atX, atZ, size * 0.36f, size * 0.45f)
            // Courses of stone, and the last of the smooth casing at the tip
            val height = size * 0.64f
            for (course in 0..5) {
                val w0 = size * (1 - course / 7.2f)
                val shade = if (course % 2 == 0) 1f else 0.92f
                frustum(atX, y - 0.03f + course * height / 7.2f, atZ, w0, w0, w0 - size * 0.12f, w0 - size * 0.12f, height / 7.2f, 0.10f, stone.shade(shade))
            }
            frustum(atX, y - 0.03f + 6 * height / 7.2f, atZ, size * 0.17f, size * 0.17f, 0.002f, 0.002f, height * 0.17f, 0.10f, Paint(0.96f, 0.92f, 0.82f))
        }
        pyramid(x - 0.04f, z - 0.04f, 0.40f)
        pyramid(x + 0.17f, z + 0.12f, 0.22f)
        pyramid(x - 0.15f, z + 0.16f, 0.15f)
    }

    private fun PropBuilder.stonehenge(x: Float, y: Float, z: Float) {
        val stone = Paint(0.60f, 0.60f, 0.57f)
        val count = 11
        for (i in 0 until count) {
            val direction = i * 2 * PI.toFloat() / count
            val at = 0.18f
            val atX = x + cos(direction) * at
            val atZ = z + sin(direction) * at
            val turn = PI.toFloat() / 2 - direction
            // Some have fallen
            if (i == 3) { box(atX, y - 0.01f, atZ, 0.05f, 0.035f, 0.14f, turn + 0.6f, stone.shade(0.9f)); continue }
            cast(atX, atZ, 0.03f, 0.15f)
            box(atX, y - 0.02f, atZ, 0.055f, 0.17f, 0.032f, turn, stone.shade(0.92f + (i % 3) * 0.06f))
            if (i in 5..9 || i == 0) {
                val next = direction + PI.toFloat() / count
                box(x + cos(next) * at, y + 0.15f, z + sin(next) * at, 0.13f, 0.03f, 0.04f, PI.toFloat() / 2 - next, stone.shade(1.08f))
            }
        }
        // The great trilithons inside
        for (side in intArrayOf(-1, 1)) {
            for (leg in intArrayOf(-1, 1)) box(x + side * 0.07f, y - 0.02f, z + leg * 0.035f, 0.032f, 0.22f, 0.035f, 0f, stone)
            box(x + side * 0.07f, y + 0.20f, z, 0.042f, 0.032f, 0.12f, 0f, stone.shade(1.1f))
            cast(x + side * 0.07f, z, 0.05f, 0.2f)
        }
        box(x, y - 0.01f, z + 0.02f, 0.05f, 0.03f, 0.10f, 0.3f, stone.shade(0.85f))
    }

    private fun PropBuilder.greatLibrary(x: Float, y: Float, z: Float, random: Random) {
        val marble = CityBuilder.MARBLE
        cast(x, z, 0.17f, 0.24f)
        box(x, y - 0.03f, z, 0.42f, 0.07f, 0.34f, 0f, marble.shade(0.92f), marble)
        box(x, y + 0.04f, z - 0.03f, 0.32f, 0.17f, 0.22f, 0f, marble.shade(0.90f), CityBuilder.TERRACOTTA)
        // A drum with a skylight over the reading room, two wings, a porch
        cone(x, y + 0.21f, z - 0.04f, 0.095f, 0.095f, 0.05f, 10, marble, 0f)
        dome(x, y + 0.26f, z - 0.04f, 0.10f, 0.07f, 10, Paint(0.36f, 0.52f, 0.50f))
        for (i in 0..5) {
            val atX = x + (i / 5f - 0.5f) * 0.30f
            cone(atX, y + 0.04f, z + 0.12f, 0.014f, 0.012f, 0.155f, 5, marble, 0f)
        }
        box(x, y + 0.195f, z + 0.10f, 0.35f, 0.022f, 0.09f, 0f, marble.shade(1.05f))
        gable(x, y + 0.217f, z + 0.10f, 0.09f, 0.055f, 0.35f, PI.toFloat() / 2, CityBuilder.TERRACOTTA, marble)
        for (side in intArrayOf(-1, 1)) {
            box(x + side * 0.19f, y + 0.04f, z - 0.02f, 0.06f, 0.11f, 0.24f, 0f, marble.shade(0.95f), CityBuilder.TERRACOTTA.shade(0.9f))
            // Scrolls carried in and scholars' trees
            broadleaf(x + side * 0.18f, y + 0.03f, z + 0.17f, 0.13f, Flora.OLIVE, side * 1f, random)
        }
    }

    private fun PropBuilder.greatLighthouse(x: Float, y: Float, z: Float) {
        val stone = Paint(0.90f, 0.86f, 0.76f)
        cast(x, z, 0.07f, 0.65f)
        box(x, y - 0.03f, z, 0.26f, 0.09f, 0.26f, 0f, stone.shade(0.88f), stone)
        frustum(x, y + 0.06f, z, 0.15f, 0.15f, 0.12f, 0.12f, 0.27f, 0f, stone)
        box(x, y + 0.33f, z, 0.14f, 0.02f, 0.14f, 0f, stone.shade(1.06f))
        cone(x, y + 0.35f, z, 0.050f, 0.042f, 0.16f, 8, stone.shade(0.96f), 0f)
        cone(x, y + 0.51f, z, 0.052f, 0.052f, 0.015f, 8, stone, 0f)
        for (i in 0..3) cone(x + cos(i * 1.57f + 0.8f) * 0.032f, y + 0.525f, z + sin(i * 1.57f + 0.8f) * 0.032f, 0.007f, 0.007f, 0.05f, 4, stone, 0f)
        cone(x, y + 0.525f, z, 0.020f, 0f, 0.05f, 5, Paint(1f, 0.62f, 0.16f, 0.6f), 1f)
        dome(x, y + 0.572f, z, 0.045f, 0.035f, 8, CityBuilder.GOLD)
    }

    private fun PropBuilder.colossus(x: Float, y: Float, z: Float) {
        val bronze = Paint(0.62f, 0.44f, 0.22f)
        cast(x, z, 0.07f, 0.50f)
        box(x, y - 0.03f, z, 0.22f, 0.12f, 0.18f, 0f, CityBuilder.MARBLE.shade(0.9f), CityBuilder.MARBLE)
        for (side in intArrayOf(-1, 1)) cone(x + side * 0.030f, y + 0.09f, z, 0.020f, 0.026f, 0.17f, 6, bronze.shade(0.92f), 0f)
        cone(x, y + 0.24f, z, 0.050f, 0.040f, 0.05f, 7, bronze.shade(0.85f), 0f) // hips
        cone(x, y + 0.28f, z, 0.040f, 0.062f, 0.11f, 7, bronze, 0f)
        blob(x, y + 0.40f, z, 0.028f, 0.062f, 7, bronze.shade(1.1f), 0f, 0.8f)
        // A torch held high, the other arm at the side
        cone(x + 0.066f, y + 0.36f, z, 0.017f, 0.013f, 0.16f, 5, bronze, 0f)
        cone(x + 0.066f, y + 0.52f, z, 0.018f, 0f, 0.05f, 5, Paint(1f, 0.64f, 0.18f, 0.6f), 1f)
        cone(x - 0.066f, y + 0.22f, z, 0.013f, 0.017f, 0.16f, 5, bronze, 0f)
        for (i in -2..2) cone(x + i * 0.013f, y + 0.455f, z, 0.005f, 0f, 0.028f, 3, CityBuilder.GOLD)
    }

    private fun PropBuilder.hangingGardens(x: Float, y: Float, z: Float, random: Random) {
        val brick = Paint(0.76f, 0.62f, 0.44f)
        cast(x, z, 0.19f, 0.28f)
        for (level in 0..3) {
            val width = 0.42f - level * 0.095f
            val at = y + level * 0.085f
            box(x, at - 0.03f, z - level * 0.018f, width, 0.115f, width * 0.86f, 0f, brick.shade(1f - 0.04f * level), Paint(0.40f, 0.48f, 0.24f))
            for (arch in 0 until 4 - level) box(x + (arch - (3 - level) / 2f) * 0.092f, at, z - level * 0.018f + width * 0.43f, 0.042f, 0.055f, 0.012f, 0f, brick.shade(0.5f))
            // Greenery spilling over every terrace
            for (i in 0 until 7 - level) {
                val atX = x + (i / (6f - level) - 0.5f) * width * 0.92f
                bush(atX, at + 0.085f, z - level * 0.018f + width * 0.40f, 0.030f + random.nextFloat() * 0.014f, if (i % 2 == 0) Flora.OAK else Flora.JUNGLE_LIGHT, random)
            }
        }
        for (side in intArrayOf(-1, 1)) palm(x + side * 0.05f, y + 0.34f, z - 0.05f, 0.17f, side * 1f)
        // Water running down the middle
        ramp(x, y, z + 0.17f, 0.030f, 0.33f, 0.13f, Paint(0.45f, 0.72f, 0.82f))
    }

    private fun PropBuilder.templeOfArtemis(x: Float, y: Float, z: Float) {
        val marble = CityBuilder.MARBLE
        cast(x, z, 0.18f, 0.24f)
        for (step in 0..2) box(x, y - 0.03f + step * 0.022f, z, 0.46f - step * 0.03f, 0.05f, 0.38f - step * 0.03f, 0f, marble.shade(0.95f), marble.shade(1.04f))
        box(x, y + 0.06f, z, 0.24f, 0.15f, 0.18f, 0f, Paint(0.72f, 0.36f, 0.26f))
        for (row in intArrayOf(-1, 1)) for (i in 0..7) cone(x + (i / 7f - 0.5f) * 0.36f, y + 0.06f, z + row * 0.135f, 0.012f, 0.010f, 0.15f, 5, marble, 0f)
        for (side in intArrayOf(-1, 1)) for (i in 0..2) cone(x + side * 0.18f, y + 0.06f, z + (i - 1) * 0.07f, 0.012f, 0.010f, 0.15f, 5, marble, 0f)
        box(x, y + 0.21f, z, 0.41f, 0.022f, 0.32f, 0f, Paint(0.30f, 0.44f, 0.60f), marble)
        gable(x, y + 0.232f, z, 0.33f, 0.085f, 0.43f, PI.toFloat() / 2, CityBuilder.TERRACOTTA.shade(1.1f), marble)
        cone(x, y + 0.315f, z + 0.165f, 0.010f, 0f, 0.045f, 4, CityBuilder.GOLD)
    }
}
