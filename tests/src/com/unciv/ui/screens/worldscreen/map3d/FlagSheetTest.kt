package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.graphics.Color
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagColors
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagSheet
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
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

    @Test
    fun emblemsStandOutFromTheFieldForAllNations() {
        RulesetCache.loadRulesets(noMods = true)
        for (ruleset in RulesetCache.values) for (nation in ruleset.nations.values) {
            val (field, emblem) = FlagColors.of(nation.getOuterColor(), nation.getInnerColor())
            val contrast = FlagColors.contrast(field, emblem)
            assertTrue("${nation.name}: $contrast", contrast >= FlagColors.LEAST_CONTRAST)
        }
        // Even for a mod that gives both the same colour
        for (color in listOf(Color.BLACK, Color.WHITE, Color.GRAY)) {
            val (field, emblem) = FlagColors.of(color, color)
            assertTrue("$color", FlagColors.contrast(field, emblem) >= FlagColors.LEAST_CONTRAST)
        }
    }
}
