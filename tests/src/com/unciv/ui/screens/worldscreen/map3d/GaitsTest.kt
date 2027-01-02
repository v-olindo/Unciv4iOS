package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.g3d.Model
import com.badlogic.gdx.graphics.g3d.ModelInstance
import com.badlogic.gdx.math.Vector3
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Bearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Gaits
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Step
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.max

/** Feet stay where they are put down, wheels turn by the way they roll, and every model that ships knows how to move */
@RunWith(GdxTestRunner::class)
class GaitsTest {
    private class Walker(name: String) {
        val instance = ModelInstance(Model(PackedModel.load(Gdx.files.internal("Models3D/Units/$name.${PackedModel.EXTENSION}"))))
        val gaits = Gaits(instance.nodes.first { it.id == "figure" }.parts.first(), instance.animations)
        val bones = FloatArray(gaits.skeleton.count * 16)
        val step = Step()
        private val at = Vector3()

        fun pose(bearing: Bearing, speed: Float, grade: Float, phase: Float) {
            step.bearing = bearing
            step.speed = speed
            step.grade = grade
            step.strain = (max(0f, grade) * 1.5f).coerceAtMost(1f)
            step.stride = gaits.leg * Gaits.strideAt(speed, bearing, grade, step.strain)
            step.phase = phase
            step.travelled = phase * step.stride
            gaits.pose(step, bones, 1f)
        }

        /** Where the sole of a leg touches the ground, or comes nearest: height above the slope, and place ahead */
        fun sole(shin: String, toe: Float, heel: Float, grade: Float): FloatArray {
            val bone = gaits.skeleton.find(shin)
            val z = gaits.skeleton.z(bone)
            gaits.skeleton.placeOf(bone, gaits.skeleton.x(bone), 0f, z + toe, bones, at)
            val front = floatArrayOf(at.y - at.z * grade, at.z)
            gaits.skeleton.placeOf(bone, gaits.skeleton.x(bone), 0f, z - heel, bones, at)
            val back = floatArrayOf(at.y - at.z * grade, at.z)
            return if (front[0] < back[0]) front else back
        }
    }

    /** @return how far a foot drifts over the land while it is down, and the farthest it is under the ground, or above it at its lowest, in lengths of the leg */
    private fun check(name: String, bearing: Bearing, speed: Float, grade: Float): Pair<Float, Float> {
        val walker = Walker(name)
        val isAnimal = walker.gaits.skeleton.find("foreShinR") >= 0
        val shins = if (isAnimal) listOf("foreShinR", "foreShinL", "hindShinR", "hindShinL") else if (walker.gaits.skeleton.find("footR") >= 0) listOf("footR", "footL") else listOf("shinR", "shinL")
        val slope = if (bearing.isLong) 0f else grade
        val hip = walker.gaits.skeleton.y(walker.gaits.skeleton.find(if (isAnimal) "foreLegR" else "legR"))
        val toe = if (isAnimal) 0.035f else 0.150f * hip
        val heel = if (isAnimal) 0.02f else 0.055f * hip
        val leg = walker.gaits.leg
        var drift = 0f
        var deepest = 0f
        for (shin in shins) {
            // Two rounds, so that the time it is down is there in one piece
            val height = FloatArray(STEPS * 2)
            val place = FloatArray(STEPS * 2)
            for (i in height.indices) {
                walker.pose(bearing, speed, grade, 3f + i / STEPS.toFloat())
                val sole = walker.sole(shin, toe, heel, slope)
                height[i] = sole[0]
                // The middle of the foot over the land
                val bone = walker.gaits.skeleton.find(shin)
                place[i] = walker.gaits.skeleton.placeOf(bone, 0f, 0f, walker.gaits.skeleton.z(bone) + (toe - heel) / 2, walker.bones, Vector3()).z + walker.step.stride * i / STEPS
            }
            deepest = max(deepest, max(-height.min(), abs(height.min())))
            var start = 0
            var longest = 0..0
            for (i in height.indices) {
                if (height[i] > height.min() + 0.012f * leg) start = i + 1
                else if (i - start > longest.last - longest.first) longest = start..i
            }
            // It comes down on the heel and leaves from the toe: the moments of that are left out
            val trim = (longest.last - longest.first) / 7
            val still = (longest.first + trim..longest.last - trim).map { place[it] }
            drift = max(drift, still.max() - still.min())
        }
        return drift / leg to deepest / leg
    }

    @Test
    fun feetStayWhereTheyArePutDown() {
        val cases = listOf(
            Triple("Warrior", Bearing.Warband, 5f), Triple("Warrior", Bearing.Warband, 2f), Triple("Musketman", Bearing.Drilled, 4f), Triple("Infantry", Bearing.Modern, 5f),
            Triple("Settler", Bearing.Burdened, 3.5f), Triple("Great Artist", Bearing.Dignified, 3.5f), Triple("Giant Death Robot", Bearing.Robot, 3f),
            Triple("Horseman", Bearing.Rider, 7f), Triple("Horseman", Bearing.Rider, 3.4f), Triple("Horseman", Bearing.Rider, 1.5f), Triple("Camel Archer", Bearing.Camel, 4f),
            Triple("War Elephant", Bearing.Elephant, 3f), Triple("War Chariot", Bearing.Chariot, 6f), Triple("Cannon", Bearing.Crew, 2.6f), Triple("Catapult", Bearing.Crew, 2.6f)
        )
        val report = StringBuilder()
        var isGood = true
        for ((name, bearing, speed) in cases) for (grade in floatArrayOf(0f, 0.35f, -0.35f)) {
            val (slide, gap) = check(name, bearing, speed, grade)
            val isFine = slide < 0.16f && gap < 0.06f
            isGood = isGood && isFine
            report.append("\n$name $bearing at $speed, slope $grade: a foot that is down drifts by ${"%.3f".format(slide)} legs and is ${"%.3f".format(gap)} off the ground${if (isFine) "" else "  <--"}")
        }
        System.getenv("GAITS_REPORT")?.let { java.io.File("$it-feet.txt").writeText(report.toString()) }
        assertTrue(report.toString(), isGood)
    }

    /** The display may show 30, 60 or 120 frames a second, and all of them have to see the same */
    @Test
    fun motionDoesNotDependOnTheFrameRate() {
        for ((name, bearing) in listOf("Warrior" to Bearing.Warband, "Musketman" to Bearing.Drilled, "Horseman" to Bearing.Rider, "Cannon" to Bearing.Crew, "Tank" to Bearing.Tracked)) {
            val walker = Walker(name)
            val scale = 0.8f
            val leg = walker.gaits.leg
            class Look(val phase: Float, val speed: Float, val acceleration: Float, val steps: Int, val bones: FloatArray)
            fun run(rate: Int): List<Look> {
                // Over a hill
                val land = object : com.unciv.ui.screens.worldscreen.worldmap.map3d.Route.Land {
                    override fun height(x: Float, z: Float) = 0.3f * kotlin.math.sin(x * 1.8f).coerceAtLeast(0f)
                    override fun going(progress: Float) = 1f
                }
                val route = com.unciv.ui.screens.worldscreen.worldmap.map3d.Route(floatArrayOf(0f, 1.5f, 3f), floatArrayOf(0f, 0.87f, 0f), 0.4f, 1.6f, 2f, land, 1f, 1f)
                val pace = com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Pace()
                val looks = ArrayList<Look>()
                var x = 0f
                var z = 0f
                var y = 0f
                for (i in 1..rate * 2) {
                    val delta = 1f / rate
                    route.at(i * delta)
                    val height = land.height(route.atX, 0f)
                    val way = kotlin.math.hypot(route.atX - x, route.atZ - z) / scale
                    pace.advance(delta, way, (height - y) / scale, if (way > 0f) ((height - y) / scale / way).coerceIn(-0.7f, 0.7f) else 0f, leg, bearing, 0f, 0f)
                    x = route.atX; z = route.atZ; y = height
                    if (i % (rate / 30) != 0) continue
                    walker.step.apply {
                        this.bearing = bearing
                        phase = pace.phase; stride = pace.stride; speed = pace.speed / leg; grade = pace.grade; strain = pace.strain; acceleration = pace.acceleration; travelled = pace.travelled
                    }
                    walker.gaits.pose(walker.step, walker.bones, 1f)
                    looks.add(Look(pace.phase, pace.speed / leg, pace.acceleration, pace.steps, walker.bones.copyOf()))
                }
                return looks
            }
            val usual = run(60)
            for (rate in listOf(30, 120)) {
                val other = run(rate)
                val phase = usual.indices.maxOf { abs(usual[it].phase - other[it].phase) }
                val speed = usual.indices.maxOf { abs(usual[it].speed - other[it].speed) }
                System.getenv("GAITS_REPORT")?.let { java.io.File("$it-rates.txt").appendText("$name at $rate against 60 frames a second: phase differs by at most $phase of a cycle, speed by $speed legs a second, after ${usual.last().steps} and ${other.last().steps} steps\n") }
                assertTrue("$name at $rate: phase differs by $phase", phase < 0.06f)
                assertTrue("$name at $rate: speed differs by $speed", speed < 0.6f)
                assertTrue("$name at $rate: ${usual.last().steps} and ${other.last().steps} steps", abs(usual.last().steps - other.last().steps) <= 1)
            }
        }
    }

    @Test
    fun skisStayOnTheSnow() {
        val walker = Walker("Norwegian Ski Infantry")
        for (i in 0..STEPS) {
            walker.pose(Bearing.Skier, 4.5f, 0f, i / STEPS.toFloat())
            for (shin in listOf("shinR", "shinL")) for (toe in floatArrayOf(-0.2f, 0.2f)) {
                val bone = walker.gaits.skeleton.find(shin)
                val at = walker.gaits.skeleton.placeOf(bone, 0f, 0f, walker.gaits.skeleton.z(bone) + toe, walker.bones, Vector3())
                assertEquals("$shin at $i", 0f, at.y, 0.012f)
            }
        }
    }

    /** What a machine made in Blender covers in one round of its walk is taken from its wheels or tracks. If those do not say so, legs go many times too fast. */
    @Test
    fun crewsWalkAsFarAsTheirMachinesRoll() {
        var looked = 0
        for (file in Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION).sortedBy { it.name() }) {
            val name = file.nameWithoutExtension()
            val skeleton = Walker(name).gaits.skeleton
            if (!skeleton.isRehearsed) continue
            looked++
            if (skeleton.find("runL0") >= 0) {
                val below = -skeleton.slidInWalk(skeleton.find("runL0"))
                val above = skeleton.slidInWalk(skeleton.find("runL3"))
                assertTrue("$name: its tracks go $below back on the ground and $above ahead above it", below > 0.02f && abs(below - above) < 0.1f * below)
                continue
            }
            val (slide, _) = check(name, Bearing.Crew, 2.6f, 0f)
            assertTrue("$name: a foot that is down drifts by $slide legs", slide < 0.16f)
        }
        assertTrue("No machine was made in Blender", looked > 0)
    }

    @Test
    fun wheelsTurnByTheWayTheyRoll() {
        for ((name, bearing, axle) in listOf(Triple("Cannon", Bearing.Crew, "axleL"), Triple("Catapult", Bearing.Crew, "axleB"), Triple("War Chariot", Bearing.Chariot, "axle"), Triple("Tank", Bearing.Tracked, "axleL2"))) {
            val walker = Walker(name)
            val bone = walker.gaits.skeleton.find(axle)
            val radius = walker.gaits.skeleton.y(bone)
            walker.pose(bearing, 2.5f, 0f, 0f)
            walker.step.travelled = radius * PI.toFloat() / 2
            walker.gaits.pose(walker.step, walker.bones, 1f)
            // After a quarter of a turn what was on top is in front
            val at = walker.gaits.skeleton.placeOf(bone, 0f, radius * 2, walker.gaits.skeleton.z(bone), walker.bones, Vector3())
            assertEquals("$name rolls forward", walker.gaits.skeleton.z(bone) + radius, at.z, 0.03f * radius + 0.02f)
        }
    }

    @Test
    fun noPopBetweenOneMomentAndTheNext() {
        for ((name, bearing, speed) in listOf(Triple("Warrior", Bearing.Warband, 5f), Triple("Horseman", Bearing.Rider, 7f), Triple("Cannon", Bearing.Crew, 2.6f), Triple("War Elephant", Bearing.Elephant, 3f), Triple("Trireme", Bearing.Ship, 4f))) {
            val walker = Walker(name)
            val before = FloatArray(walker.bones.size)
            walker.pose(bearing, speed, 0.2f, 0f)
            var farthest = 0f
            var where = ""
            for (i in 1..STEPS) {
                System.arraycopy(walker.bones, 0, before, 0, before.size)
                walker.pose(bearing, speed, 0.2f, i / STEPS.toFloat())
                for (k in before.indices) if (k % 16 < 12 && abs(walker.bones[k] - before[k]) > farthest) {
                    farthest = abs(walker.bones[k] - before[k])
                    where = "bone ${k / 16} at $i"
                }
            }
            // Wheels turn fastest
            assertTrue("$name jumps by $farthest, $where", farthest < 0.32f)
        }
    }

    @Test
    fun everyModelKnowsHowToMove() {
        val byBearing = java.util.TreeMap<Bearing, Int>()
        for (file in Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION)) {
            val name = file.nameWithoutExtension()
            val walker = Walker(name)
            val bearing = walker.gaits.usual
            assertTrue("$name would slide", bearing != null)
            byBearing.merge(bearing!!, 1, Int::plus)
            walker.pose(bearing, 3f, 0.1f, 0.3f)
            assertTrue("$name has places that are no numbers", walker.bones.all { it.isFinite() })
        }
        System.getenv("GAITS_REPORT")?.let { java.io.File("$it-models.txt").writeText(byBearing.toString()) }
        assertEquals(730, byBearing.values.sum())
    }

    /** Dozens of units move at once, and RoboVM is slow to clean up. Next to it, for the report, what reading a clip takes. */
    @Test
    fun posingMakesNoObjects() {
        val threads = java.lang.management.ManagementFactory.getThreadMXBean() as com.sun.management.ThreadMXBean
        val me = Thread.currentThread().id
        val report = StringBuilder()
        for ((name, bearing) in listOf("Warrior" to Bearing.Warband, "Musketman" to Bearing.Drilled, "Horseman" to Bearing.Rider, "Cannon" to Bearing.Crew, "Tank" to Bearing.Tracked, "Trireme" to Bearing.Ship, "Fighter" to Bearing.Aircraft)) {
            val walker = Walker(name)
            val controller = com.badlogic.gdx.graphics.g3d.utils.AnimationController(walker.instance)
            val part = walker.instance.nodes.first { it.id == "figure" }.parts.first()
            controller.setAnimation("walk", -1)
            fun gait(i: Int) = walker.pose(bearing, 3f, 0.1f, i * 0.013f)
            fun clip(i: Int) {
                controller.current.time = (i * 0.013f) % 0.7f
                controller.update(0f)
                for (k in part.bones.indices) System.arraycopy(part.bones[k].`val`, 0, walker.bones, k * 16, 16)
            }
            // Not a Kotlin lambda: that would make an object of each number
            fun measure(action: java.util.function.IntConsumer): Pair<Long, Long> {
                for (i in 0 until 20000) action.accept(i)
                val before = threads.getThreadAllocatedBytes(me)
                val start = System.nanoTime()
                for (i in 0 until 20000) action.accept(i)
                val nanos = (System.nanoTime() - start) / 20000
                return nanos to (threads.getThreadAllocatedBytes(me) - before) / 20000
            }
            val (clipNanos, clipBytes) = measure { clip(it) }
            val (gaitNanos, gaitBytes) = measure { gait(it) }
            report.append("$name: clip $clipNanos ns, $clipBytes bytes; gait $gaitNanos ns, $gaitBytes bytes\n")
            assertEquals("$name allocates while it moves", 0L, gaitBytes)
        }
        System.getenv("GAITS_REPORT")?.let { java.io.File("$it-cost.txt").writeText(report.toString()) }
    }

    private companion object { const val STEPS = 120 }
}
