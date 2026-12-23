package com.unciv.ui.components

import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.components.extensions.NameFit
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class NameFitTest {
    /** Narrowest space of the unit and battle cards, and a generous width per letter at normal size */
    private val space = 140f
    private val letter = 14f

    @Test fun theLongestUnitNamesFitOnTwoLinesWithoutBeingCut() {
        RulesetCache.loadRulesets(noMods = true)
        val names = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!.units.keys
        for (name in names.sortedByDescending { it.length }.take(10)) {
            val width = name.length * letter
            val longestWord = name.split(' ').maxOf { it.length } * letter
            val fit = NameFit.of(width, longestWord, space)
            assertTrue("$name: a word is wider than the card", longestWord * fit.scale <= space + 0.1f)
            assertTrue("$name needs a third line", width * fit.scale <= space * (if (fit.isWrapped) 2 else 1) + 0.1f)
            assertTrue("$name gets unreadably small: ${fit.scale}", fit.scale >= 0.5f)
        }
    }
}
