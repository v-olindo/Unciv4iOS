package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.math.Vector3
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Map3DCamera
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.random.Random

/** Buildings seen from afar are made without the faces that can never be seen. None of the others may be missing. */
@RunWith(GdxTestRunner::class)
class FacesSeenTest {
    private val random = Random(5)

    @Test
    fun `whatever the camera of the map is in front of counts as seen`() {
        val camera = Map3DCamera()
        val point = Vector3()
        var inFront = 0
        for ((width, height) in listOf(852f to 393f, 393f to 852f, 1024f to 768f, 2300f to 900f)) for (unitsToView in listOf(10f, 20f, 40f, 70f, 100f, 150f)) for (overview in listOf(0f, 0.5f, 1f)) {
            camera.update(3f, 5f, width, height, unitsToView, overview = overview)
            repeat(400) {
                camera.pointAtHeight(random.nextFloat() * width, random.nextFloat() * height, random.nextFloat() * 1.5f, point)
                val east = random.nextFloat() * 2 - 1
                val up = random.nextFloat() * 2 - 1
                val south = random.nextFloat() * 2 - 1
                val eye = camera.gdxCamera.position
                if (east * (eye.x - point.x) + up * (eye.y - point.y) + south * (eye.z - point.z) <= 0f) return@repeat
                inFront++
                assertTrue("$width x $height, $unitsToView: $east $up $south at $point", Map3DCamera.canSee(east, up, south))
            }
        }
        assertTrue(inFront > 5000)
    }

    @Test
    fun `what looks away does not`() {
        assertFalse("A wall to the north", Map3DCamera.canSee(0f, 0f, -1f))
        assertFalse("A floor from below", Map3DCamera.canSee(0f, -1f, 0f))
        assertTrue("A roof", Map3DCamera.canSee(0f, 1f, 0f))
        assertTrue("A steep roof to the north, looked down on", Map3DCamera.canSee(0f, 0.5f, -0.5f))
        for (side in listOf(-1f, 1f)) assertTrue("Walls to the sides", Map3DCamera.canSee(side, 0f, 0f))
    }
}
