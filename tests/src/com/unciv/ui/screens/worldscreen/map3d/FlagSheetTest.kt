package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagSheet
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class FlagSheetTest {
    @Test
    fun flagsOfAnyNumberOfNationsLieApartAndOnTheTexture() {
        for (count in listOf(1, 9, 11, 64, 80, 81, 200)) {
            val sheet = FlagSheet(count)
            assertEquals("a power of two", 0, sheet.height and (sheet.height - 1))
            for (i in 0 until count) {
                assertTrue(sheet.x(i) >= FlagSheet.GAP / 2 && sheet.x(i) + FlagSheet.CELL_WIDTH + FlagSheet.GAP / 2 <= FlagSheet.WIDTH)
                assertTrue("$i of $count", sheet.y(i) >= FlagSheet.GAP / 2 && sheet.y(i) + FlagSheet.CELL_HEIGHT + FlagSheet.GAP / 2 <= sheet.height)
                for (k in 0 until i) assertTrue(sheet.x(i) != sheet.x(k) || sheet.y(i) != sheet.y(k))
                val (x, y, across, down) = sheet.cell(i)
                assertTrue(x > 0f && x + across < 1f && y < 1f && y + down > 0f && down < 0f)
            }
        }
    }
}
