package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.ArrayPoolProbe
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertSame
import org.junit.Before
import org.junit.Test

class ArrayPoolTest {
    @Before
    fun begin() = ArrayPoolProbe.clear()

    @Test
    fun `what one has given back is used by the next one`() {
        val first = ArrayPoolProbe()
        first.write(5000, 1f)
        val array = first.array
        first.release()
        val second = ArrayPoolProbe()
        second.write(5000, 2f)
        assertSame(array, second.array)
    }

    @Test
    fun `two at the same time never share memory`() {
        val first = ArrayPoolProbe()
        val second = ArrayPoolProbe()
        first.write(3000, 1f)
        second.write(3000, 2f)
        assertNotSame(first.array, second.array)
        // Nor does one that goes on after giving up what it had
        first.release()
        second.write(3000, 2f)
        first.write(10, 3f)
        assertNotSame(first.array, second.array)
    }

    @Test
    fun `old contents do not show`() {
        val fresh = ArrayPoolProbe()
        fresh.write(3000, 4f)
        val wanted = fresh.fingerprint()
        val dirty = ArrayPoolProbe()
        dirty.write(9000, 7f)
        dirty.release()
        val reused = ArrayPoolProbe()
        reused.write(3000, 4f)
        assertEquals(3000, reused.size)
        assertEquals(wanted, reused.fingerprint())
    }

    @Test
    fun `it can begin anew after giving back`() {
        val writer = ArrayPoolProbe()
        writer.write(100, 1f)
        writer.release()
        assertEquals(0, writer.size)
        writer.write(200, 1f)
        assertEquals(200, writer.size)
    }

    @Test
    fun `large arrays are kept for those who need them`() {
        val large = ArrayPoolProbe()
        large.write(300_000, 1f)
        val array = large.array
        large.release()
        // Not lent to one with little to write
        ArrayPoolProbe().write(10, 1f)
        val next = ArrayPoolProbe()
        next.write(300_000, 1f)
        assertSame(array, next.array)
        next.release()
        // Nor given up for all the small ones that come back
        val many = List(1200) { ArrayPoolProbe().apply { write(5000, 1f) } }
        for (small in many) small.release()
        val last = ArrayPoolProbe()
        last.write(300_000, 1f)
        assertSame(array, last.array)
    }
}
