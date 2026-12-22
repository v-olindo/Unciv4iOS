package com.unciv.ui.theme

import com.badlogic.gdx.Gdx
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class LeaderPortraitsTest {
    @Test
    fun `the least recently used value goes first`() {
        val gone = ArrayList<String>()
        val recent = RecentlyUsed<Int, String>(2) { gone += it }
        recent.put(1, "one")
        recent.put(2, "two")
        assertTrue(recent.touch(1))
        recent.put(3, "three")
        assertEquals(listOf("two"), gone)
        assertEquals("one", recent.peek(1))
        assertNull(recent.peek(2))
        assertFalse(recent.touch(2))
        assertEquals(2, recent.size)
    }

    @Test
    fun `looking does not count as use`() {
        val gone = ArrayList<String>()
        val recent = RecentlyUsed<Int, String>(2) { gone += it }
        recent.put(1, "one")
        recent.put(2, "two")
        recent.peek(1)
        recent.put(3, "three")
        assertEquals(listOf("one"), gone)
    }

    @Test
    fun `a replaced value is discarded once`() {
        val gone = ArrayList<String>()
        val recent = RecentlyUsed<Int, String>(2) { gone += it }
        recent.put(1, "old")
        recent.put(1, "new")
        assertEquals(listOf("old"), gone)
        assertEquals("new", recent.peek(1))
    }

    @Test
    fun `every leader of the base rulesets has a painting and a face`() {
        RulesetCache.loadRulesets(noMods = true)
        val leaders = BaseRuleset.entries.flatMap { RulesetCache[it.fullName]!!.nations.values }
            .map { it.leaderName }.filter { it.isNotEmpty() }.toSet() + LeaderPortraits.envoy
        val missing = leaders.filterNot {
            Gdx.files.internal("ExtraImages/LeaderIcons/$it.jpg").exists() && Gdx.files.internal("ExtraImages/LeaderFaces/$it.png").exists()
        }
        assertEquals(emptyList<String>(), missing)
    }

    @Test
    fun `every type of city-state of the base rulesets has a painting`() {
        RulesetCache.loadRulesets(noMods = true)
        val types = BaseRuleset.entries.flatMap { RulesetCache[it.fullName]!!.cityStateTypes.keys }.toSet()
        assertTrue(types.isNotEmpty())
        assertEquals(emptyList<String>(), types.filterNot { Gdx.files.internal("ExtraImages/LeaderIcons/City-$it.jpg").exists() })
    }
}
