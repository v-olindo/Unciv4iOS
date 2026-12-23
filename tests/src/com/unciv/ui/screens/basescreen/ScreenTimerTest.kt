package com.unciv.ui.screens.basescreen

import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.lang.ref.WeakReference

/** A wait must never keep a replaced screen: with a Huge map that is tens of megabytes each */
@RunWith(GdxTestRunner::class)
class ScreenTimerTest {
    /** Stands for a world screen and its game */
    private class FakeScreen {
        val weight = ByteArray(1 shl 20)
        var current: FakeScreen? = this
    }

    private fun timerFor(screen: FakeScreen) = ScreenTimer({ screen.current === screen }) { screen.weight.size.let { 600f } }

    @Test fun asksAgainOnlyWhileItsScreenIsShown() {
        val screen = FakeScreen()
        val timer = timerFor(screen)
        timer.tick()
        assertTrue(timer.isScheduled)
        timer.cancel()

        screen.current = null // replaced
        timer.tick()
        assertFalse(timer.isScheduled)
    }

    /** Scheduled and then thrown away, as screens are turn after turn */
    private fun playAScreen(): WeakReference<FakeScreen> {
        val screen = FakeScreen()
        val timer = timerFor(screen)
        timer.schedule(600f)
        timer.dispose()
        timer.schedule(600f)
        assertFalse("never again once disposed", timer.isScheduled)
        return WeakReference(screen)
    }

    @Test fun replacedScreensCanBeCollected() {
        val old = (1..20).map { playAScreen() }
        repeat(5) { System.gc() }
        for (reference in old) assertNull(reference.get())
    }
}
