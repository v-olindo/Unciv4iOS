package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.Glide
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class GlideTest {
    @Test
    fun `it goes on from where it is, without a jump, and comes back to nothing`() {
        val glide = Glide()
        glide.goTo(4f, 0.6f)
        var last = 0f
        fun run(steps: Int) = repeat(steps) {
            glide.advance(1 / 60f)
            assertTrue("From $last to ${glide.value}", kotlin.math.abs(glide.value - last) < 0.25f)
            last = glide.value
        }
        run(20) // on the way, when the second bomb comes
        glide.goTo(1f, 0.6f)
        run(60)
        assertEquals(1f, glide.value, 0f)
        glide.goTo(0f, 1.1f)
        run(80)
        assertEquals(0f, glide.value, 0f)
        assertFalse(glide.isMoving)
        assertFalse(glide.advance(0.1f))
    }
}
