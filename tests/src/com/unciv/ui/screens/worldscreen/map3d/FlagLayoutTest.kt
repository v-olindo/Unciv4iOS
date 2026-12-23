package com.unciv.ui.screens.worldscreen.worldmap.map3d

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs
import kotlin.random.Random

class FlagLayoutTest {
    private class Plate(val x: Float, val y: Float, val width: Float, val height: Float)

    private val size = 24f
    /** Every other one is a civilian's */
    private fun heightOf(flag: Int) = if (flag % 2 == 0) size else size * 1.2f

    private fun solve(plates: List<Plate>, flags: List<Pair<Float, Float>>, fixed: Int = -1) = FlagLayout().apply {
        clear()
        for (plate in plates) addPlate(plate.x, plate.y, plate.width, plate.height)
        flags.forEachIndexed { i, (x, y) -> addFlag(x, y, size, heightOf(i), i == fixed) }
        solve()
    }

    private fun assertClear(layout: FlagLayout, plates: List<Plate>) {
        for (i in 0 until layout.count) for (plate in plates) assertTrue(
            "Flag $i at ${layout.x[i]}, ${layout.y[i]} is under a plate",
            layout.x[i] >= plate.x + plate.width || layout.x[i] + size <= plate.x || layout.y[i] >= plate.y + plate.height || layout.y[i] + heightOf(i) <= plate.y
        )
    }

    /** Name, strength above it, influence below it */
    private fun city(x: Float, y: Float) = listOf(Plate(x, y, 130f, 26f), Plate(x + 45f, y + 26f, 40f, 14f), Plate(x + 15f, y - 8f, 100f, 7f))

    @Test
    fun `a flag with room stays where it is`() {
        val layout = solve(city(100f, 100f), listOf(20f to 20f))
        assertEquals(20f, layout.x[0], 0f)
        assertEquals(20f, layout.y[0], 0f)
    }

    @Test
    fun `soldiers and civilians in a city both get out from under its name`() {
        val plates = city(100f, 100f)
        val layout = solve(plates, listOf(150f to 95f, 155f to 97f, 158f to 90f))
        assertClear(layout, plates)
        assertTrue("They are told apart", abs(layout.x[0] - layout.x[1]) > size * 0.8f || abs(layout.y[0] - layout.y[1]) > size * 0.8f)
    }

    @Test
    fun `no crowd pushes a flag back under a name`() {
        val random = Random(7)
        repeat(300) {
            val plates = city(100f, 100f) + city(100f + random.nextInt(60, 200), 100f + random.nextInt(-90, 90))
            val flags = List(20) { random.nextFloat() * 320f + 40f to random.nextFloat() * 200f + 20f }
            assertClear(solve(plates, flags, fixed = random.nextInt(20)), plates)
        }
    }

    @Test
    fun `others make room for the chosen one`() {
        val layout = solve(emptyList(), listOf(50f to 50f, 60f to 50f), fixed = 0)
        assertEquals(50f, layout.x[0], 0f)
        assertTrue(layout.x[1] - layout.x[0] > size * 0.9f)
    }

    @Test
    fun `one flag that is nowhere does not take the others along`() {
        val random = Random(5)
        val plates = city(100f, 100f)
        for (nowhere in listOf(Float.NaN to 50f, 50f to Float.NaN, Float.POSITIVE_INFINITY to 50f, Float.NaN to Float.NaN)) for (isChosen in listOf(false, true)) {
            val flags = List(40) { if (it == 17) nowhere else random.nextFloat() * 320f + 40f to random.nextFloat() * 200f + 20f }
            val layout = solve(plates, flags, fixed = if (isChosen) 17 else 3)
            for (i in flags.indices) if (i != 17) assertTrue("Flag $i", layout.x[i].isFinite() && layout.y[i].isFinite())
        }
        val layout = FlagLayout().apply {
            clear()
            addPlate(Float.NaN, 100f, 130f, 26f)
            addPlate(100f, 100f, Float.NaN, 26f)
            addFlag(110f, 105f, size, size, false)
            solve()
        }
        assertEquals("A plate that is nowhere is in nobody's way", 110f, layout.x[0], 0f)
    }
}
