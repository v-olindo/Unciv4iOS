package com.unciv.ui.theme

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.ByteArrayOutputStream
import java.io.DataOutputStream
import java.io.File
import javax.imageio.ImageIO
import kotlin.math.abs

/** The files and the arithmetic of living portraits, docs/ios-port/Leader-animation.md. No graphics. */
class LeaderAnimTest {
    //region A file of our own
    private class Writer {
        private val bytes = ByteArrayOutputStream()
        val out = DataOutputStream(bytes) // Big-endian

        fun text(value: String) {
            out.writeByte(value.length)
            out.write(value.toByteArray(Charsets.US_ASCII))
        }

        fun head(size: Int = 64, nodes: Int = 8, coarse: Int = 2, sheetWidth: Int = 48, sheetHeight: Int = 40) {
            out.write("ULA1".toByteArray(Charsets.US_ASCII))
            out.writeShort(size)
            out.writeByte(nodes)
            out.writeByte(coarse)
            out.writeShort(sheetWidth)
            out.writeShort(sheetHeight)
        }

        fun field(name: String, isWide: Boolean, x0: Int, y0: Int, columns: Int, rows: Int, scale: Float, moves: (column: Int, row: Int) -> Pair<Int, Int>) {
            text(name)
            out.writeByte(if (isWide) 1 else 0)
            for (value in listOf(x0, y0, columns, rows)) out.writeByte(value)
            out.writeFloat(scale)
            for (row in 0 until rows) for (column in 0 until columns) {
                val (dx, dy) = moves(column, row)
                out.writeByte(dx)
                out.writeByte(dy)
            }
        }

        fun piece(name: String, x0: Int, y0: Int, columns: Int, rows: Int, sheetX: Int, sheetY: Int, vararg made: String) {
            text(name)
            for (value in listOf(x0, y0, columns, rows)) out.writeByte(value)
            out.writeShort(sheetX)
            out.writeShort(sheetY)
            out.writeByte(made.size)
            for (field in made) text(field)
        }

        fun toBytes(): ByteArray = bytes.toByteArray()
    }

    /** 64 pixels, 8 x 8 cells of 8 pixels, a coarse net of 2 x 2 */
    private fun sample(): ByteArray = Writer().apply {
        head()
        out.writeByte(4)
        // To the right by 10 * column and down by 20 * row at the crossings of the coarse net, in units of half a pixel
        field("yaw", true, 0, 0, 3, 3, 0.5f) { column, row -> 10 * column to 20 * row }
        field("blink", false, 3, 2, 3, 2, 0.25f) { column, row -> -4 * (column + 1) to 8 * (row + 1) }
        field("pleased", false, 2, 2, 5, 5, 1f) { _, _ -> 2 to -2 }
        field("still", false, 0, 0, 0, 0, 1f) { _, _ -> 0 to 0 }
        out.writeByte(4)
        piece("blink", 3, 2, 3, 2, 6, 6, "blink")
        piece("pleased", 2, 2, 5, 5, 0, 0, "pleased")
        piece("pleased-blink", 3, 2, 3, 2, 20, 6, "pleased", "blink")
        piece("glance-a", 3, 2, 3, 2, 6, 20)
    }.toBytes()

    @Test
    fun `reads a file`() {
        val data = LeaderAnimData.parse(sample())!!
        assertEquals(64, data.size)
        assertEquals(8, data.nodes)
        assertEquals(9, data.side)
        assertEquals(8f, data.cell, 0f)
        assertEquals(48, data.sheetWidth)
        assertEquals(40, data.sheetHeight)
        assertEquals(listOf("yaw", "blink", "pleased", "still"), data.fields.map { it.name })
        assertEquals(listOf("blink", "pleased", "pleased-blink", "glance-a"), data.pieces.map { it.name })
        assertEquals(1, data.fieldIndex("blink"))
        assertEquals(-1, data.fieldIndex("nothing"))
        assertEquals(2, data.pieceIndex("pleased-blink"))

        val blink = data.fields[1]
        // Signed bytes times the scale, x then y, row by row
        assertEquals(-1f, blink.dx(3, 2), 0f)
        assertEquals(2f, blink.dy(3, 2), 0f)
        assertEquals(-3f, blink.dx(5, 3), 0f)
        assertEquals(4f, blink.dy(5, 3), 0f)
        // And nothing around its rectangle
        for ((i, j) in listOf(2 to 2, 6 to 2, 3 to 1, 3 to 4, 0 to 0, 8 to 8)) {
            assertEquals(0f, blink.dx(i, j), 0f)
            assertEquals(0f, blink.dy(i, j), 0f)
        }

        val piece = data.pieces[2]
        assertEquals(listOf(3, 2, 3, 2, 20, 6), listOf(piece.x0, piece.y0, piece.columns, piece.rows, piece.sheetX, piece.sheetY))
        assertArrayEquals(intArrayOf(2, 1), piece.made)
        assertEquals(0, data.pieces[3].made.size)
    }

    @Test
    fun `spreads a wide field over the fine net`() {
        val yaw = LeaderAnimData.parse(sample())!!.fields[0]
        assertEquals(listOf(0, 0, 9, 9), listOf(yaw.x0, yaw.y0, yaw.columns, yaw.rows))
        // The coarse crossings are every fourth fine one: there 5 pixels a column and 10 a row, and straight lines in between
        for (j in 0..8) for (i in 0..8) {
            assertEquals("x at $i, $j", 5f * i / 4, yaw.dx(i, j), 1e-5f)
            assertEquals("y at $i, $j", 10f * j / 4, yaw.dy(i, j), 1e-5f)
        }
    }

    @Test
    fun `spreading is linear in both directions`() {
        // One corner of one coarse cell up, the rest down
        val stored = floatArrayOf(8f, 0f, 0f, 0f, 0f, 0f, 0f, 0f)
        val spread = LeaderAnimData.spread(stored, 1, 4)
        fun x(i: Int, j: Int) = spread[(j * 5 + i) * 2]
        assertEquals(8f, x(0, 0), 0f)
        assertEquals(4f, x(2, 0), 0f)
        assertEquals(4f, x(0, 2), 0f)
        assertEquals(2f, x(2, 2), 0f)
        assertEquals(0.5f, x(3, 3), 0f)
        assertEquals(0f, x(4, 1), 0f)
    }

    @Test
    fun `turns down what is not a whole file`() {
        val whole = sample()
        assertNotNull(LeaderAnimData.parse(whole))
        for (length in 0 until whole.size) assertNull("with $length bytes", LeaderAnimData.parse(whole.copyOf(length)))
        assertNull(LeaderAnimData.parse(whole + 0))
        assertNull(LeaderAnimData.parse("ULA2".toByteArray() + whole.copyOfRange(4, whole.size)))
        assertNull(LeaderAnimData.parse(ByteArray(64)))
        assertTrue(LeaderAnimData.lastError.isNotEmpty())
    }

    @Test
    fun `turns down what does not fit`() {
        fun parse(write: Writer.() -> Unit) = LeaderAnimData.parse(Writer().apply(write).toBytes())
        // As a check of the checks: this one is fine
        assertNotNull(parse {
            head(); out.writeByte(1)
            field("a", false, 6, 6, 3, 3, 1f) { _, _ -> 1 to 1 }
            out.writeByte(1)
            piece("a", 6, 6, 3, 3, 32, 24, "a")
        })
        assertNull("a field beyond the net", parse {
            head(); out.writeByte(1)
            field("a", false, 6, 6, 4, 3, 1f) { _, _ -> 1 to 1 }
            out.writeByte(0)
        })
        assertNull("a wide field that is not the coarse net", parse {
            head(); out.writeByte(1)
            field("a", true, 0, 0, 2, 3, 1f) { _, _ -> 1 to 1 }
            out.writeByte(0)
        })
        assertNull("a scale that is not a number", parse {
            head(); out.writeByte(1)
            field("a", false, 0, 0, 1, 1, Float.NaN) { _, _ -> 1 to 1 }
            out.writeByte(0)
        })
        assertNull("a piece beyond the net", parse {
            head(); out.writeByte(0); out.writeByte(1)
            piece("a", 6, 6, 3, 4, 0, 0)
        })
        assertNull("a piece beyond the sheet", parse {
            head(); out.writeByte(0); out.writeByte(1)
            piece("a", 6, 6, 3, 3, 33, 24)
        })
        assertNull("a piece of an unknown field", parse {
            head(); out.writeByte(0); out.writeByte(1)
            piece("a", 6, 6, 3, 3, 0, 0, "b")
        })
        assertNull("no net", parse { head(nodes = 0); out.writeByte(0); out.writeByte(0) })
    }
    //endregion

    //region Where the crossings go
    @Test
    fun `at rest the crossings are a regular net`() {
        val pose = LeaderAnimPose(LeaderAnimData.parse(sample())!!)
        for (j in 0..8) for (i in 0..8) {
            assertEquals(8f * i, pose.positions[(j * 9 + i) * 2], 0f)
            assertEquals(8f * j, pose.positions[(j * 9 + i) * 2 + 1], 0f)
        }
    }

    @Test
    fun `fields add up by their weights`() {
        val pose = LeaderAnimPose(LeaderAnimData.parse(sample())!!)
        pose.set { mapOf("blink" to 0.5f, "pleased" to 2f, "yaw" to -1f)[it] ?: 0f }
        pose.computePositions()
        fun x(i: Int, j: Int) = pose.positions[(j * 9 + i) * 2]
        fun y(i: Int, j: Int) = pose.positions[(j * 9 + i) * 2 + 1]
        // At (4, 4) all of the motion counts. blink is not there, pleased is (2, -2), yaw (5, 10)
        assertEquals(32f + 2 * 2f - 5f, x(4, 4), 1e-4f)
        assertEquals(32f + 2 * -2f - 10f, y(4, 4), 1e-4f)
        // (4, 3) is one crossing closer to the border, and takes three quarters of it. blink is (-2, 4) there, yaw (5, 7.5)
        assertEquals(32f + 0.75f * (0.5f * -2f + 2 * 2f - 5f), x(4, 3), 1e-4f)
        assertEquals(24f + 0.75f * (0.5f * 4f + 2 * -2f - 7.5f), y(4, 3), 1e-4f)
        // The border stays where it is
        for (k in 0..8) {
            assertEquals(8f * k, x(k, 0), 0f)
            assertEquals(0f, y(k, 0), 0f)
            assertEquals(64f, x(8, k), 0f)
            assertEquals(8f * k, y(8, k), 0f)
        }
        // And taking the weights away brings everything back
        pose.set { 0f }
        pose.computePositions()
        assertEquals(32f, x(4, 4), 0f)
        assertEquals(24f, y(4, 3), 0f)
    }

    @Test
    fun `closed lids are those of the mood`() {
        val data = LeaderAnimData.parse(sample())!!
        val pose = LeaderAnimPose(data)
        fun opacity(vararg weights: Pair<String, Float>): Map<String, Float> {
            pose.set { name -> weights.toMap()[name] ?: 0f }
            return data.pieces.indices.associate { data.pieces[it].name to pose.pieceOpacity[it] }
        }
        assertEquals(mapOf("blink" to 0f, "pleased" to 0f, "pleased-blink" to 0f, "glance-a" to 0f), opacity())
        assertEquals(mapOf("blink" to 0.75f, "pleased" to 0f, "pleased-blink" to 0f, "glance-a" to 0f), opacity("blink" to 0.75f))
        assertEquals(mapOf("blink" to 1f, "pleased" to 0.5f, "pleased-blink" to 0f, "glance-a" to 0f), opacity("blink" to 1f, "pleased" to 0.5f))
        assertEquals(mapOf("blink" to 0f, "pleased" to 0.75f, "pleased-blink" to 1f, "glance-a" to 0f), opacity("blink" to 1f, "pleased" to 0.75f))
        assertEquals(mapOf("blink" to 0f, "pleased" to 1f, "pleased-blink" to 0f, "glance-a" to 0.25f), opacity("pleased" to 3f, "glance-a" to 0.25f))
        // The fields get the weights as they are
        pose.set { if (it == "pleased") 3f else -1f }
        assertEquals(listOf(-1f, -1f, 3f, -1f), pose.fieldWeights.toList())
    }
    //endregion

    //region The first leader that has the files
    @Test
    fun `reads the files of George Washington`() {
        // Tests run in android/assets
        val folder = File("ExtraImages/LeaderAnim")
        val data = LeaderAnimData.parse(File(folder, "George Washington.anim").readBytes())
        assertNotNull(LeaderAnimData.lastError, data)
        data!!
        assertEquals(640, data.size)
        assertEquals(128, data.nodes)
        assertEquals(5f, data.cell, 0f)
        assertEquals(listOf("yaw", "pitch", "roll", "breath", "blink", "pleased", "angry", "defeated"), data.fields.map { it.name })
        assertEquals(
            setOf("blink", "glance-a", "glance-b", "pleased", "pleased-blink", "angry", "angry-blink", "defeated", "defeated-blink"),
            data.pieces.map { it.name }.toSet()
        )
        assertEquals(9, data.pieces.size)
        val sheet = ImageIO.read(File(folder, "George Washington.jpg"))
        assertEquals(sheet.width, data.sheetWidth)
        assertEquals(sheet.height, data.sheetHeight)
        val painting = ImageIO.read(File("ExtraImages/LeaderIcons/George Washington.jpg"))
        assertEquals(painting.width, data.size)

        // What turns the head and lifts the chest covers the whole net, and moves it by pixels, not by hundreds
        for (name in listOf("yaw", "pitch", "roll", "breath")) {
            val field = data.fields[data.fieldIndex(name)]
            assertEquals(name, listOf(0, 0, 129, 129), listOf(field.x0, field.y0, field.columns, field.rows))
            val most = (0..128).maxOf { j -> (0..128).maxOf { i -> maxOf(abs(field.dx(i, j)), abs(field.dy(i, j))) } }
            assertTrue("$name moves by $most", most > 1f && most < 20f)
        }
        // Lowering the head moves the face down, and breathing in lifts it
        val middle = data.pieces[data.pieceIndex("blink")].let { it.x0 + it.columns / 2 to it.y0 + it.rows / 2 }
        assertTrue(data.fields[data.fieldIndex("pitch")].dy(middle.first, middle.second) > 1f)
        assertTrue(data.fields[data.fieldIndex("breath")].dy(middle.first, middle.second) < -0.5f)
        // The eyes are in the face, and each piece knows the fields that lead to it
        val eyes = data.pieces[data.pieceIndex("blink")]
        val face = data.pieces[data.pieceIndex("pleased")]
        assertTrue(middle.first > face.x0 && middle.first < face.x0 + face.columns && middle.second > face.y0 && middle.second < face.y0 + face.rows)
        assertTrue(face.columns * face.rows > eyes.columns * eyes.rows)
        assertEquals(listOf("angry", "blink"), data.pieces[data.pieceIndex("angry-blink")].made.map { data.fields[it].name })
        assertEquals(0, data.pieces[data.pieceIndex("glance-a")].made.size)

        // Shut eyes move the lids and nothing far away, and the frame holds
        val pose = LeaderAnimPose(data)
        pose.set { if (it == "blink") 1f else 0f }
        pose.computePositions()
        var moved = 0
        for (j in 0..128) for (i in 0..128) {
            val dx = pose.positions[(j * 129 + i) * 2] - i * 5f
            val dy = pose.positions[(j * 129 + i) * 2 + 1] - j * 5f
            if (abs(dx) + abs(dy) < 0.01f) continue
            moved++
            assertTrue("$i, $j", i >= eyes.x0 && i < eyes.x0 + eyes.columns && j >= eyes.y0 && j < eyes.y0 + eyes.rows)
        }
        assertTrue(moved > 50)
        assertEquals(1f, pose.pieceOpacity[data.pieceIndex("blink")], 0f)
        pose.set { 1f }
        pose.computePositions()
        for (k in 0..128) {
            assertEquals(0f, pose.positions[k * 2 + 1], 0f)
            assertEquals(640f, pose.positions[(128 * 129 + k) * 2 + 1], 0f)
            assertEquals(0f, pose.positions[k * 129 * 2], 0f)
            assertEquals(640f, pose.positions[(k * 129 + 128) * 2], 0f)
        }
    }
    //endregion

    //region How it moves with time
    private val step = 1f / 30
    private fun LeaderAnimator.run(seconds: Float, each: (time: Float) -> Unit = {}) {
        var time = 0f
        while (time < seconds) {
            advance(step)
            time += step
            each(time)
        }
    }

    @Test
    fun `the same seed moves the same way`() {
        val first = LeaderAnimator(7)
        val second = LeaderAnimator(7)
        val other = LeaderAnimator(8)
        var differs = false
        first.run(20f) {
            second.advance(step)
            other.advance(step)
            for (name in listOf("yaw", "pitch", "roll", "breath", "blink", "glance-a", "glance-b"))
                assertEquals(first.weight(name), second.weight(name), 0f)
            if (first.weight("yaw") != other.weight("yaw")) differs = true
        }
        assertTrue(differs)
    }

    @Test
    fun `breathes and moves the head within bounds`() {
        for (seed in 1L..5L) {
            val animator = LeaderAnimator(seed)
            var deepest = 0f
            var shallowest = 1f
            val widest = FloatArray(3)
            animator.run(60f) {
                val breath = animator.weight("breath")
                assertTrue(breath in 0f..1f)
                deepest = maxOf(deepest, breath)
                shallowest = minOf(shallowest, breath)
                for ((index, name) in listOf("yaw", "pitch", "roll").withIndex()) widest[index] = maxOf(widest[index], abs(animator.weight(name)))
            }
            assertTrue(deepest > 0.99f && shallowest < 0.01f)
            // 1.5 of the 2 degrees a field stands for, and most of that within a minute
            for (most in widest) assertTrue(most <= LeaderAnimator.HEAD_UNITS + 1e-4f && most > 0.6f)
        }
        // One breath takes 4.4 seconds
        val animator = LeaderAnimator(1)
        animator.advance(LeaderAnimator.BREATH_SECONDS / 2)
        assertEquals(1f, animator.weight("breath"), 1e-4f)
        animator.advance(LeaderAnimator.BREATH_SECONDS / 2)
        assertEquals(0f, animator.weight("breath"), 1e-4f)
    }

    @Test
    fun `blinks every few seconds and now and then twice`() {
        val starts = ArrayList<Float>()
        val lengths = ArrayList<Float>()
        for (seed in 1L..4L) {
            val animator = LeaderAnimator(seed)
            var wasShut = false
            var began = 0f
            var fullyShut = false
            animator.run(300f) { time ->
                val blink = animator.weight("blink")
                assertTrue(blink in 0f..1f)
                val isShut = blink > 0f
                if (isShut) assertTrue(animator.isBusy)
                if (isShut && !wasShut) { starts += time + seed * 1000; began = time; fullyShut = false }
                if (blink == 1f) fullyShut = true
                if (!isShut && wasShut) { lengths += time - began; assertTrue(fullyShut) }
                wasShut = isShut
            }
        }
        val gaps = starts.zipWithNext { a, b -> b - a }.filter { it in 0f..100f }
        val whole = LeaderAnimator.BLINK_DOWN + LeaderAnimator.BLINK_SHUT + LeaderAnimator.BLINK_UP
        for (length in lengths) assertEquals(whole, length, 2 * step)
        val again = gaps.filter { it < 1f }
        val others = gaps.filter { it >= 1f }
        // One blink and the wait for the next: 2.5 to 6.5 seconds
        for (gap in others) assertTrue("after $gap s", gap > whole + 2.5f - 2 * step && gap < whole + 6.5f + 3 * step)
        for (gap in again) assertEquals(whole + LeaderAnimator.BLINK_AGAIN_AFTER, gap, 2 * step)
        assertTrue(others.size > 150)
        assertTrue("${again.size} of ${gaps.size} twice", again.size > gaps.size / 12 && again.size < gaps.size / 3)
    }

    @Test
    fun `a blink is seen from its start at 15 frames a second`() {
        val animator = LeaderAnimator(3)
        var blinks = 0
        var time = 0f
        while (time < 120f) {
            // As the portrait does it: 15 frames a second, sooner if something is about to start, 30 while it lasts
            val wait = if (animator.isBusy) step else animator.secondsToNextEvent.coerceIn(step, 2 * step)
            val before = animator.weight("blink")
            animator.advance(wait)
            time += wait
            val blink = animator.weight("blink")
            if (before > 0f || blink == 0f) continue
            blinks++
            // The lids are a third of the way down after one frame. Without looking ahead they could be shut already.
            assertTrue("first seen at $blink", blink < 0.35f)
        }
        assertTrue("$blinks", blinks > 15)
    }

    @Test
    fun `the first mood is there at once and the next takes its time`() {
        val animator = LeaderAnimator(1)
        animator.mood = LeaderMood.Angry
        animator.advance(0f)
        assertEquals(1f, animator.weight("angry"), 0f)
        assertFalse(animator.isBusy)

        animator.mood = LeaderMood.Pleased
        assertEquals(1f, animator.weight("angry"), 0f)
        animator.advance(LeaderAnimator.MOOD_SECONDS / 2)
        assertTrue(animator.isBusy)
        assertEquals(0.5f, animator.weight("angry"), 1e-4f)
        assertEquals(0.5f, animator.weight("pleased"), 1e-4f)
        animator.advance(LeaderAnimator.MOOD_SECONDS / 4)
        assertTrue(animator.weight("pleased") > 0.8f && animator.weight("pleased") < 1f)
        animator.advance(LeaderAnimator.MOOD_SECONDS / 4 + 0.001f)
        assertEquals(0f, animator.weight("angry"), 0f)
        assertEquals(1f, animator.weight("pleased"), 0f)
        assertEquals(0f, animator.weight("defeated"), 0f)

        // A change of mind half way goes on from where the face is
        animator.mood = LeaderMood.Calm
        animator.advance(LeaderAnimator.MOOD_SECONDS / 2)
        assertEquals(0.5f, animator.weight("pleased"), 1e-4f)
        animator.mood = LeaderMood.Defeated
        assertEquals(0.5f, animator.weight("pleased"), 1e-4f)
        animator.advance(LeaderAnimator.MOOD_SECONDS / 2)
        assertEquals(0.25f, animator.weight("pleased"), 1e-4f)
        assertEquals(0.5f, animator.weight("defeated"), 1e-4f)
        animator.advance(LeaderAnimator.MOOD_SECONDS)
        assertEquals(1f, animator.weight("defeated"), 0f)
        assertEquals(0f, animator.weight("pleased"), 0f)
    }

    @Test
    fun `the defeated hang their head`() {
        val calm = LeaderAnimator(5)
        val defeated = LeaderAnimator(5)
        defeated.mood = LeaderMood.Defeated
        calm.run(30f) {
            defeated.advance(step)
            assertEquals(calm.weight("pitch") + LeaderAnimator.DEFEATED_PITCH, defeated.weight("pitch"), 1e-4f)
            assertEquals(calm.weight("yaw"), defeated.weight("yaw"), 0f)
        }
        // Down is the positive direction, as `reads the files of George Washington` checks
        assertTrue(LeaderAnimator.DEFEATED_PITCH > 0f)
    }

    @Test
    fun `glances aside only when calm and not across a blink`() {
        var calmGlances = 0
        for (seed in 1L..4L) {
            val animator = LeaderAnimator(seed)
            var wasGlancing = false
            var began = 0f
            animator.run(300f) { time ->
                val a = animator.weight("glance-a")
                val b = animator.weight("glance-b")
                assertTrue(a == 0f || b == 0f)
                val glance = maxOf(a, b)
                assertTrue(glance in 0f..1f)
                if (glance > 0f) assertEquals("at $time", 0f, animator.weight("blink"), 0f)
                if (glance > 0f && !wasGlancing) { calmGlances++; began = time }
                // About a second, the eyes moving there and back included
                if (glance == 0f && wasGlancing) assertTrue(time - began > 0.8f && time - began < 1.4f)
                wasGlancing = glance > 0f
            }
        }
        // Every 6 to 14 seconds, or later if a blink was in the way: 4 x 300 s
        assertTrue("$calmGlances", calmGlances in 70..190)

        for (mood in listOf(LeaderMood.Angry, LeaderMood.Pleased, LeaderMood.Defeated)) {
            val animator = LeaderAnimator(2)
            animator.mood = mood
            animator.run(120f) {
                assertEquals(0f, animator.weight("glance-a"), 0f)
                assertEquals(0f, animator.weight("glance-b"), 0f)
            }
        }
    }

    @Test
    fun `the eyes come back when the mood changes`() {
        val animator = LeaderAnimator(11)
        var time = 0f
        while (maxOf(animator.weight("glance-a"), animator.weight("glance-b")) < 1f) {
            animator.advance(step)
            time += step
            assertTrue(time < 60f)
        }
        animator.mood = LeaderMood.Angry
        animator.advance(LeaderAnimator.GLANCE_FADE / 2)
        assertEquals(0.5f, maxOf(animator.weight("glance-a"), animator.weight("glance-b")), 0.01f)
        animator.advance(LeaderAnimator.GLANCE_FADE / 2 + 0.001f)
        assertEquals(0f, maxOf(animator.weight("glance-a"), animator.weight("glance-b")), 0f)
    }

    @Test
    fun `a frozen pose is exactly what it says`() {
        val animator = LeaderAnimator(1)
        animator.mood = LeaderMood.Angry
        animator.advance(1f)
        animator.frozen = LeaderAnimator.parsePose("yaw=3, breath = 1\nblink=0.5\n# a remark\nnonsense\nroll=x\n")
        assertEquals(3f, animator.weight("yaw"), 0f)
        assertEquals(1f, animator.weight("breath"), 0f)
        assertEquals(0.5f, animator.weight("blink"), 0f)
        assertEquals(0f, animator.weight("angry"), 0f)
        assertEquals(0f, animator.weight("pitch"), 0f)
        assertEquals(0f, animator.weight("roll"), 0f)
        assertFalse(animator.isBusy)
        animator.advance(100f)
        assertEquals(3f, animator.weight("yaw"), 0f)
        animator.frozen = null
        assertEquals(1f, animator.weight("angry"), 0f)
    }

    @Test
    fun `a pose can name a mood`() {
        assertEquals(emptyMap<String, Float>(), LeaderAnimator.parsePose(""))
        assertEquals(emptyMap<String, Float>(), LeaderAnimator.parsePose("mood=calm"))
        assertEquals(mapOf("angry" to 1f), LeaderAnimator.parsePose("mood=angry"))
        assertEquals(mapOf("pleased" to 1f, "blink" to 1f), LeaderAnimator.parsePose("mood=Pleased\nblink=1"))
        assertEquals(mapOf("defeated" to 1f, "pitch" to LeaderAnimator.DEFEATED_PITCH), LeaderAnimator.parsePose("mood=defeated"))
        assertEquals(mapOf("defeated" to 1f), LeaderAnimator.parsePose("defeated=1"))
        assertEquals(LeaderAnimator.still(LeaderMood.Defeated), LeaderAnimator.parsePose("mood=defeated"))
        assertEquals(emptyMap<String, Float>(), LeaderAnimator.parsePose("mood=furious"))
    }
    //endregion
}
