package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** What tools/materials3d has written for the game */
@RunWith(GdxTestRunner::class)
class MaterialsTest {
    private val lines = Gdx.files.internal("Models3D/Materials.txt").readString("UTF-8").lines().map { it.split(' ') }
    private fun of(kind: String) = lines.filter { it[0] == kind }

    @Test
    fun everyoneWhoBuildsHasAMaterialThatIsThere() {
        val names = of("material").map { it[1] }
        assertTrue(names.isNotEmpty())
        for (use in of("use")) assertTrue(use.joinToString(" "), use[4] in names)
    }

    @Test
    fun stripsLieWithinTheAtlasOneBelowTheOther() {
        val height = of("height").single()[1].toInt()
        val places = (of("strip") + of("material")).map { it[2].toInt() to it[3].toInt() }.distinct().sortedBy { it.first }
        for ((a, b) in places.zipWithNext()) assertEquals(a.first + a.second, b.first)
        assertTrue(places.last().run { first + second } <= height)
    }

    /** Without all its smaller copies a texture is black, and no error tells so */
    @Test
    fun texturesAreWhole() {
        for (name in listOf("MaterialsA", "MaterialsB")) {
            val file = ByteBuffer.wrap(Gdx.files.internal("Models3D/$name.ktx").readBytes()).order(ByteOrder.LITTLE_ENDIAN)
            val width = file.getInt(36)
            val height = file.getInt(40)
            assertEquals(of("height").single()[1].toInt(), height)
            val block = mapOf(0x93B0 to 4, 0x93B4 to 6).getValue(file.getInt(28)) // ASTC
            val levels = file.getInt(56)
            assertEquals(32 - Integer.numberOfLeadingZeros(maxOf(width, height)), levels)
            var at = 64
            for (level in 0 until levels) {
                val size = file.getInt(at)
                assertEquals((maxOf(1, width shr level) + block - 1) / block * ((maxOf(1, height shr level) + block - 1) / block) * 16, size)
                at += 4 + size
            }
            assertEquals(file.capacity(), at)
        }
    }
}
