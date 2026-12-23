package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FarShape
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** The simple shapes everybody is drawn with from farther away */
@RunWith(GdxTestRunner::class)
class CrowdTest {
    @Test
    fun simpleShapesAreSmallAndKeepTheirOutline() {
        val files = Gdx.files.internal("${UnitModels.FOLDER}/Units").list(PackedModel.EXTENSION).sortedBy { it.name() }
        assertTrue(files.size > 600)
        val problems = ArrayList<String>()
        var before = 0L
        var after = 0L
        var nanos = 0L
        for (file in files) {
            val data = PackedModel.load(file)
            val names = data.nodes.first { it.id == "figure" }.parts[0].bones.let { map -> List(map.size) { map.getKeyAt(it) } }
            val passing = names.indices.filter { names[it] in setOf("flash", "smoke", "shot") }
            val vertices = data.meshes[0].vertices
            val indices = data.meshes[0].parts[0].indices
            val start = System.nanoTime()
            val shapes = FarShape.of(vertices, indices, passing)
            nanos += System.nanoTime() - start
            assertTrue(shapes.size == 3)
            before += indices.size / 3
            after += shapes.sumOf { it.lastingIndices.size / 3 } / 3
            val low = FloatArray(3) { Float.MAX_VALUE }
            val high = FloatArray(3) { -Float.MAX_VALUE }
            for (at in vertices.indices step 7) if (PackedModel.boneOf(vertices, at) !in passing) for (k in 0..2) {
                low[k] = min(low[k], vertices[at + k])
                high[k] = max(high[k], vertices[at + k])
            }
            val farLow = FloatArray(3) { Float.MAX_VALUE }
            val farHigh = FloatArray(3) { -Float.MAX_VALUE }
            for (shape in shapes) {
                if (shape.indices.any { (it.toInt() and 0xFFFF) >= shape.vertexCount }) problems.add("${file.name()}: corners that are not there")
                if (shape.lastingIndices.any { (it.toInt() and 0xFFFF) >= shape.lastingVertices }) problems.add("${file.name()}: needs a flash to be whole")
                for (i in 0 until shape.lastingVertices) for (k in 0..2) {
                    farLow[k] = min(farLow[k], shape.places[i * 6 + k])
                    farHigh[k] = max(farHigh[k], shape.places[i * 6 + k])
                }
                for (i in 0 until shape.vertexCount) if (shape.kinds[i * 4] !in names.indices || shape.kinds[i * 4 + 1] !in names.indices) problems.add("${file.name()}: no such bone")
            }
            // Two or three pixels at the most: the rays round a prophet's head lose their tips, but an aerial has to stay
            for (k in 0..2) if (abs(low[k] - farLow[k]) > FarShape.CELL * 2.1f || abs(high[k] - farHigh[k]) > FarShape.CELL * 2.1f)
                problems.add("${file.name()}: reaches from ${farLow[k]} to ${farHigh[k]} instead of ${low[k]} to ${high[k]} along $k")
        }
        println("Simple shapes: ${after / files.size} of ${before / files.size} triangles on average, ${nanos / files.size / 1000} microseconds each")
        assertTrue(problems.distinct().take(40).joinToString("\n"), problems.isEmpty())
        assertTrue("$after of $before", after * 2 < before)
    }
}
