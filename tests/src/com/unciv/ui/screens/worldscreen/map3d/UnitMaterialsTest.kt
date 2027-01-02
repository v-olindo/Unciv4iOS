package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class UnitMaterialsTest {
    /** As tools/models3d/matter.py writes it, for `matterOf` in UnitMaterials.kt */
    @Test
    fun `what a unit is made of is one of 31 codes`() {
        val found = sortedMapOf<Int, Int>()
        for (file in Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION)) {
            val meshes = listOf(PackedModel.load(file).meshes[0]) + (if (PackedModel.hasDetail(file)) listOf(PackedModel.loadDetail(file)) else emptyList())
            for (mesh in meshes) for (at in mesh.vertices.indices step 7) {
                val code = java.lang.Float.floatToRawIntBits(mesh.vertices[at + 3]) ushr 24 and PackedModel.CARD.inv()
                assertTrue("${file.name()}: $code", code in 0..31)
                // The unused byte of the texture coordinates must be a number that survives copying
                assertTrue(file.name(), !mesh.vertices[at + 6].isNaN())
                found.merge(code, 1, Int::plus)
            }
        }
        assertTrue(found.isNotEmpty())
    }
}
