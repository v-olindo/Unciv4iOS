package com.unciv.ui.screens.pickerscreens

import com.unciv.UncivGame
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.Policy.PolicyBranchType
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.pickerscreens.policytree.PolicyBranchLayout
import com.unciv.ui.screens.pickerscreens.policytree.PolicyBranchLayout.Entry
import com.unciv.ui.screens.pickerscreens.policytree.PolicyTreeModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

@RunWith(GdxTestRunner::class)
class PolicyBranchLayoutTests {
    private fun entry(name: String, row: Int, column: Int, vararg requires: String) = Entry(name, row, column, requires.toList())

    private fun check(layout: PolicyBranchLayout) {
        val nodes = layout.nodes.values.toList()
        for ((index, a) in nodes.withIndex()) {
            assertTrue("${a.name} is inside", a.x - layout.nodeWidth / 2 >= -0.01f && a.x + layout.nodeWidth / 2 <= layout.width + 0.01f)
            assertTrue("${a.name} is inside", a.bottom >= -0.01f && a.top <= layout.height)
            for (b in nodes.drop(index + 1)) if (a.row == b.row)
                assertTrue("${a.name} and ${b.name} overlap", abs(a.x - b.x) >= layout.nodeWidth - 0.01f)
        }
        for (link in layout.links) {
            val p = link.points
            for (i in 0 until p.size - 2 step 2) {
                assertTrue("orthogonal", p[i] == p[i + 2] || p[i + 1] == p[i + 3])
                // Icons, not names: a line may pass beside a short name
                for (node in nodes) assertTrue("${link.from} > ${link.to} passes through ${node.name}",
                    max(p[i], p[i + 2]) < node.x - PolicyBranchLayout.iconSize / 2 || min(p[i], p[i + 2]) > node.x + PolicyBranchLayout.iconSize / 2 ||
                        max(p[i + 1], p[i + 3]) <= node.bottom || min(p[i + 1], p[i + 3]) >= node.top)
            }
        }
    }

    @Test
    fun branchesOfTheRealRulesets() {
        RulesetCache.loadRulesets(noMods = true)
        for (base in BaseRuleset.entries) for (branch in RulesetCache[base.fullName]!!.policyBranches.values) {
            val members = branch.policies.filter { it.policyBranchType == PolicyBranchType.Member }
            val layout = PolicyBranchLayout(members.map { Entry(it.name, it.row, it.column, it.requires.orEmpty()) }, 318f, 3)
            assertEquals(members.map { it.name }.toSet(), layout.nodes.keys)
            check(layout)
            for (policy in members) {
                val from = layout.links.filter { it.to == policy.name }.map { it.from }.toSet()
                val expected = policy.requires.orEmpty().filter { it != branch.name }.toSet()
                assertEquals(policy.name, if (expected.isEmpty()) setOf(null) else expected, from)
            }
        }
    }

    @Test
    fun lineAvoidsAPolicyBelowItsSource() =
        check(PolicyBranchLayout(listOf(entry("a", 1, 1), entry("in the way", 2, 1), entry("b", 3, 3, "a")), 318f))

    @Test
    fun packedColumnsGetAWiderCard() {
        val usual = listOf(entry("a", 1, 1), entry("b", 1, 3), entry("c", 1, 5))
        val packed = (1..9).map { entry("$it", 1, it) }
        assertTrue(PolicyBranchLayout.widthFor(usual) <= 318f)
        val layout = PolicyBranchLayout(packed, PolicyBranchLayout.widthFor(packed))
        assertTrue("Room for names", layout.nodeWidth >= 99f)
        check(layout)
    }

    @Test
    fun policiesDroppedByTheRulesetAreNotShown() {
        val testGame = TestGame()
        try {
            val civ = testGame.addCiv()
            val model = PolicyTreeModel(civ, true)
            val branch = testGame.ruleset.policyBranches["Tradition"]!!
            assertEquals(5, model.membersOf(branch).size)
            testGame.ruleset.policies.remove("Oligarchy")
            assertEquals(setOf("Aristocracy", "Legalism", "Landed Elite", "Monarchy"), model.membersOf(branch).map { it.name }.toSet())
        } finally {
            UncivGame.Current = UncivGame()  // TestGame replaces it
        }
    }

    @Test
    fun oddBranchesStillWork() {
        // Same spot twice, more columns than usual, a requirement from elsewhere
        val layout = PolicyBranchLayout(listOf(entry("a", 1, 2), entry("twin", 1, 2), entry("b", 2, 8, "a", "other branch")), 500f)
        assertNotEquals(layout.nodes["a"]!!.x, layout.nodes["twin"]!!.x)
        check(layout)
        assertTrue(PolicyBranchLayout(emptyList(), 318f).nodes.isEmpty())
    }
}
