package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.Matrix4
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Crowd
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FarShape
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Individual
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertSame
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

    private val file get() = Gdx.files.internal("${UnitModels.FOLDER}/Units/Warrior.${PackedModel.EXTENSION}")
    private val bones = FloatArray(24 * 16).also { for (i in it.indices) if (i % 16 % 5 == 0) it[i] = 1f } // everyone stands as built
    private fun Crowd.standAt(member: Crowd.Member, x: Float) =
        pose(member, bones, Matrix4().setToTranslation(x, 0f, 0f), Color.RED, Color.BLUE, Individual(1, 0), FloatArray(4), 0f, false)

    @Test
    fun peopleKeepTheirVerticesWhenOthersComeAndGo() {
        val data = PackedModel.load(file)
        val shape = FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList())[0]
        val crowd = Crowd()
        crowd.begin()
        val first = crowd.join(1, shape)
        val second = crowd.join(2, shape)
        crowd.arrange()
        assertTrue(first.isStale && second.isStale)
        crowd.standAt(first, 10f)
        crowd.standAt(second, 20f)
        val before = crowd.placesOf(second)
        assertEquals(shape.places[0] + 20f, before[0], 0.001f)

        // The first leaves, others come before the second
        crowd.begin()
        val third = crowd.join(3, shape)
        assertSame(second, crowd.join(2, shape))
        crowd.arrange()
        assertTrue(third.isStale)
        assertFalse(second.isStale)
        assertArrayEquals(before, crowd.placesOf(second), 0f)

        // Who was away has to be posed again
        crowd.begin()
        crowd.join(2, shape)
        val again = crowd.join(1, shape)
        crowd.arrange()
        assertTrue(again.isStale)
        assertArrayEquals(before, crowd.placesOf(second), 0f)
        assertEquals(2 * shape.vertexCount, crowd.vertices)
    }

    @Test
    fun moreThanOneMeshWhenThereAreVeryMany() {
        val data = PackedModel.load(file)
        val shape = FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList())[0]
        val crowd = Crowd()
        val count = 65000 / shape.vertexCount * 2 + 5
        for (round in 0..1) {
            crowd.begin()
            // In another order the second time, so that most change to another mesh
            val members = (0 until count).map { crowd.join((if (round == 0) it else count - 1 - it).toLong(), shape) }
            crowd.arrange()
            if (round == 0) for ((i, member) in members.withIndex()) crowd.standAt(member, i.toFloat())
            else for ((i, member) in members.withIndex()) {
                assertFalse(member.isStale)
                assertEquals(shape.places[0] + (count - 1 - i), crowd.placesOf(member)[0], 0.01f)
            }
        }
    }

    @Test
    fun whoChangesSidesGetsOtherColours() {
        val data = PackedModel.load(file)
        val shape = FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList())[0]
        val crowd = Crowd()
        crowd.begin()
        val member = crowd.join(1, shape)
        crowd.arrange()
        member.owner = "Rome"
        crowd.standAt(member, 0f)
        member.owner = "Rome"
        assertFalse(member.isStale)
        member.owner = "Egypt"
        assertTrue(member.isStale)
    }

    /** Or they would be grey cards on the side that the sun does not reach */
    @Test
    fun sailsStaySailclothInTheCrowd() {
        fun sailsOf(name: String) = PackedModel.load(Gdx.files.internal("${UnitModels.FOLDER}/Units/$name.${PackedModel.EXTENSION}")).let { data ->
            FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList())[0].let { shape -> (0 until shape.vertexCount).count { shape.kinds[it * 4 + 2].toInt() == FarShape.CANVAS } }
        }
        for (ship in listOf("Trireme", "Galley", "Caravel", "Frigate", "Work Boats")) assertTrue(ship, sailsOf(ship) > 8)
        assertEquals(0, sailsOf("Warrior"))
    }

    @Test
    fun flagsCanBeReadWhicheverWayAShipLies() {
        val data = PackedModel.load(Gdx.files.internal("${UnitModels.FOLDER}/Units/Battleship-England.${PackedModel.EXTENSION}"))
        val shape = FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList())[0]
        val onFlag = (0 until shape.vertexCount).filter { shape.kinds[it * 4 + 2].toInt() == FarShape.FLAG }
        assertTrue("${onFlag.size} points", onFlag.size >= 24)
        // Bow to every neighbouring tile
        for (degrees in listOf(0f, 60f, 120f, 180f, 240f, 300f)) {
            val crowd = Crowd()
            crowd.begin()
            val ship = crowd.join(1, shape)
            crowd.arrange()
            crowd.pose(ship, bones, Matrix4().setToRotation(0f, 1f, 0f, degrees), Color.RED, Color.BLUE, Individual(1, 0), FloatArray(4), 0f, false)
            val places = crowd.placesOf(ship)
            val across = onFlag.maxOf { places[it * 3] } - onFlag.minOf { places[it * 3] }
            val away = onFlag.maxOf { places[it * 3 + 2] } - onFlag.minOf { places[it * 3 + 2] }
            assertTrue("$degrees: $across wide, $away deep", across > away * 0.95f)
        }
    }

    /** What is hidden lies in one point far away, so a triangle that is half there would be a line across the map */
    @Test
    fun nothingThatLastsHangsOnAShotOrSmoke() {
        val problems = ArrayList<String>()
        for (file in Gdx.files.internal("${UnitModels.FOLDER}/Units").list(PackedModel.EXTENSION)) {
            val data = PackedModel.load(file)
            val names = data.nodes.first { it.id == "figure" }.parts[0].bones.keys().toList()
            val passing = names.indices.filter { names[it] in setOf("flash", "smoke", "shot") }
            for (mesh in listOfNotNull(data.meshes[0], if (PackedModel.hasDetail(file)) PackedModel.loadDetail(file) else null)) {
                val torn = mesh.parts[0].indices.toList().chunked(3).count { corners -> corners.map { PackedModel.boneOf(mesh.vertices, (it.toInt() and 0xFFFF) * 7) in passing }.distinct().size > 1 }
                if (torn > 0) problems.add("${file.nameWithoutExtension()}: $torn triangles in the model")
            }
            for ((outfit, shape) in FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, passing).withIndex()) {
                val indices = shape.indices.map { it.toInt() and 0xFFFF }
                val mixed = indices.chunked(3).count { corners -> corners.any { it < shape.lastingVertices } && corners.any { it >= shape.lastingVertices } }
                val strayed = (0 until shape.vertexCount).count { v -> v < shape.lastingVertices && (shape.kinds[v * 4].toInt() in passing || shape.weights[v] < 0.99f && shape.kinds[v * 4 + 1].toInt() in passing) }
                if (mixed + strayed > 0) problems.add("${file.nameWithoutExtension()} $outfit: $mixed triangles, $strayed points")
            }
        }
        assertTrue(problems.joinToString("\n"), problems.isEmpty())
    }

    /** In the model the arm hangs down, and the front of the shield looks at the ground */
    @Test
    fun shieldsKeepTheirPaintedFaces() {
        for (name in listOf("Spearman-EastAsia", "Warrior", "Legion")) {
            val data = PackedModel.load(Gdx.files.internal("Models3D/Units/$name.u3d"))
            val bones = data.nodes.first { it.id == "figure" }.parts[0].bones
            val arm = (0 until bones.size).let { all -> all.firstOrNull { bones.getKeyAt(it) == "handL" } ?: all.first { bones.getKeyAt(it) == "foreL" } } // by the hand, if it has a wrist to turn
            fun faces(raised: List<Int>): Int {
                val shape = FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList(), raised = raised)[0]
                return shape.indices.count { at -> (at.toInt() and 0xFFFF).let { shape.kinds[it * 4].toInt() == arm && shape.kinds[it * 4 + 3].toInt() == 1 && shape.places[it * 6 + 4] < -0.5f } }
            }
            // Those made in Blender rest with the shield upright, and never lose its face
            val isLost = name != "Warrior"
            assertTrue("$name: ${faces(listOf(arm))}, without this ${faces(emptyList())}", faces(listOf(arm)) > if (isLost) faces(emptyList()) + 6 else 6)
        }
    }

    @Test
    fun nobodyIsDrawnInVainWhileTheMapRests() {
        val data = PackedModel.load(file)
        val (near, far) = listOf(FarShape.CELL, FarShape.FARTHER_CELL).map { FarShape.of(data.meshes[0].vertices, data.meshes[0].parts[0].indices, emptyList(), it)[0] }
        assertTrue("From farther away they are simpler", far.indices.size < near.indices.size * 0.95f)
        val crowd = Crowd()
        fun gather(people: LongRange, isAtRest: Boolean) {
            crowd.begin()
            for (key in people) crowd.join(key, near)
            crowd.arrange(isAtRest)
        }
        gather(1L..20L, false)
        gather(1L..18L, false)
        assertEquals("While it moves there is no time", 20 * near.indices.size / 3, crowd.triangles)
        assertTrue(crowd.hasHoles)
        gather(1L..18L, true)
        assertEquals(18 * near.indices.size / 3, crowd.triangles)
        assertSame(near, crowd.shapeOf(5L))
        assertEquals(null, crowd.shapeOf(20L))
    }
}
