package com.unciv.ui.screens.pickerscreens

import com.unciv.UncivGame
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.screens.pickerscreens.techtree.TechQueue
import com.unciv.ui.screens.pickerscreens.techtree.TechSearch
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeLayout
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeLayout.Tech
import com.unciv.ui.screens.pickerscreens.techtree.TechTreeModel
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

@RunWith(GdxTestRunner::class)
class TechTreeTests {
    private fun tech(name: String, column: Int, row: Int, vararg prerequisites: String, era: String = "A") =
        Tech(name, column, row, era, prerequisites.toList())

    private class Segment(val x1: Float, val y1: Float, val x2: Float, val y2: Float) {
        val isHorizontal get() = y1 == y2
    }

    private fun TechTreeLayout.Link.segments() = (0 until points.size / 2 - 1).map {
        Segment(points[2 * it], points[2 * it + 1], points[2 * it + 2], points[2 * it + 3])
    }

    /** Lines are orthogonal, start and end at their cards, and pass through no card */
    private fun checkLinks(layout: TechTreeLayout) {
        for (link in layout.links) {
            val from = layout.cards[link.from]!!
            val to = layout.cards[link.to]!!
            assertEquals(from.right, link.points[0], 0.01f)
            assertEquals(from.centerY, link.points[1], 0.01f)
            assertEquals(to.x, link.points[link.points.size - 2], 0.01f)
            assertTrue("arrives at the card", abs(link.points.last() - to.centerY) < to.height / 2)
            for (part in link.segments()) {
                assertTrue("${link.from} > ${link.to} is orthogonal", part.x1 == part.x2 || part.y1 == part.y2)
                for (card in layout.cards.values) assertTrue(
                    "${link.from} > ${link.to} passes through ${card.name}",
                    max(part.x1, part.x2) <= card.x + 0.01f || min(part.x1, part.x2) >= card.right - 0.01f ||
                        max(part.y1, part.y2) <= card.y || min(part.y1, part.y2) >= card.y + card.height
                )
            }
        }
    }

    /** No two techs' lines may lie on top of each other, or one could not tell them apart */
    private fun checkNoOverlap(layout: TechTreeLayout) {
        val parts = layout.links.flatMap { link -> link.segments().map { link to it } }
        for ((index, a) in parts.withIndex()) for (b in parts.drop(index + 1)) {
            if (a.first.from == b.first.from || a.second.isHorizontal != b.second.isHorizontal) continue
            val s = a.second
            val t = b.second
            val overlaps = if (s.isHorizontal)
                abs(s.y1 - t.y1) < 1f && min(max(s.x1, s.x2), max(t.x1, t.x2)) - max(min(s.x1, s.x2), min(t.x1, t.x2)) > 0.5f
            else
                abs(s.x1 - t.x1) < 1f && min(max(s.y1, s.y2), max(t.y1, t.y2)) - max(min(s.y1, s.y2), min(t.y1, t.y2)) > 0.5f
            assertTrue("${a.first.from} > ${a.first.to} covers ${b.first.from} > ${b.first.to}", !overlaps)
        }
    }

    @Test
    fun linesOfTheRealTreesAreClean() {
        RulesetCache.loadRulesets(noMods = true)
        for (base in BaseRuleset.entries) {
            val ruleset = RulesetCache[base.fullName]!!
            val techs = ruleset.technologies.values.map { Tech(it.name, it.column!!.columnNumber, it.row, it.era(), it.prerequisites) }
            val layout = TechTreeLayout(techs)
            assertEquals(techs.size, layout.cards.size)
            assertEquals(techs.sumOf { it.prerequisites.size }, layout.links.size)
            assertEquals(techs.map { it.era }.distinct(), layout.eras.map { it.era })
            checkLinks(layout)
            checkNoOverlap(layout)
        }
    }

    @Test
    fun straightLineStaysStraight() {
        val layout = TechTreeLayout(listOf(tech("a", 0, 1), tech("b", 1, 1, "a")))
        assertEquals(4, layout.links.single().points.size)
    }

    @Test
    fun longLineGoesAroundCards() {
        val layout = TechTreeLayout(listOf(
            tech("a", 0, 1), tech("in the way", 1, 1), tech("b", 2, 1, "a"),
            tech("also", 1, 2), tech("c", 2, 2, "a")
        ))
        checkLinks(layout)
        checkNoOverlap(layout)
    }

    @Test
    fun twoTechsWithSwappedRowsKeepTheirLinesApart() {
        val layout = TechTreeLayout(listOf(
            tech("a", 0, 1), tech("b", 0, 2), tech("c", 1, 1, "a", "b"), tech("d", 1, 2, "a", "b")
        ))
        checkLinks(layout)
        checkNoOverlap(layout)
    }

    @Test
    fun parallelLinesDoNotCross() {
        val layout = TechTreeLayout(listOf(
            tech("a", 0, 1), tech("b", 0, 2), tech("c", 1, 3, "a"), tech("d", 1, 4, "b")
        ))
        val (a, b) = listOf("a", "b").map { name -> layout.links.first { it.from == name }.points[2] }
        assertTrue("The lower one turns first", b < a)
    }

    @Test
    fun oddRulesetsStillWork() {
        // Same spot twice, a column nobody uses, a prerequisite in the same column, one to the right, and one that doesn't exist
        val layout = TechTreeLayout(listOf(
            tech("a", 0, 1), tech("twin", 0, 1), tech("b", 5, 1, "a", "late", "missing", era = "B"),
            tech("same column", 5, 2, "b", era = "B"), tech("late", 9, 7, "a", era = "A")
        ))
        assertNotEquals(layout.cards["a"]!!.y, layout.cards["twin"]!!.y)
        assertEquals(1, layout.cards["b"]!!.column)
        assertEquals(listOf("A", "B", "A"), layout.eras.map { it.era })
        assertEquals(4, layout.links.size)
        checkLinks(layout)

        val empty = TechTreeLayout(emptyList())
        assertTrue(empty.cards.isEmpty() && empty.eras.isEmpty())
    }

    @Test
    fun manyColumnsAndRows() {
        val techs = (0 until 40).flatMap { column -> (1..25).map { row ->
            val prerequisites = if (column == 0) emptyArray() else arrayOf("${column - 1}/$row", "${column - 1}/${(row * 7 + column) % 25 + 1}")
            tech("$column/$row", column, row, *prerequisites.distinct().toTypedArray(), era = "${column / 5}")
        } }
        val layout = TechTreeLayout(techs)
        assertEquals(8, layout.eras.size)
        checkLinks(layout)
    }

    @Test
    fun cardAtFindsCards() {
        val layout = TechTreeLayout(listOf(tech("a", 0, 1), tech("b", 1, 2, "a")))
        for (card in layout.cards.values) assertEquals(card, layout.cardAt(card.centerX, card.centerY))
        assertEquals(null, layout.cardAt(layout.cards["b"]!!.centerX, layout.cards["a"]!!.centerY))
    }

    @Test
    fun queueAppendsOnlyWhatIsMissing() {
        assertEquals(listOf("a", "b", "c"), TechQueue.append(listOf("a"), listOf("a", "b", "c")))
        assertEquals(listOf("b", "a"), TechQueue.append(listOf("b"), listOf("a", "b")))
        assertEquals(mapOf("b" to 1, "a" to 2), TechQueue.order(listOf("b", "a")))
    }

    @Test
    fun removingFromTheQueueTakesDependentsAlong() {
        val prerequisites = mapOf("b" to listOf("a"), "c" to listOf("b"), "d" to emptyList())
        fun remove(tech: String) = TechQueue.remove(listOf("a", "d", "b", "c"), tech) { prerequisites[it].orEmpty() }
        assertEquals(listOf("d"), remove("a"))
        assertEquals(listOf("a", "d"), remove("b"))
        assertEquals(listOf("a", "d", "b"), remove("c"))
        assertEquals(listOf("a", "d", "b", "c"), remove("not queued"))
    }

    @Test
    fun searchRanksAndIgnoresCaseAndAccents() {
        val search = TechSearch(listOf(
            TechSearch.Entry(1, "Machinery", false, listOf("Longbowman", "Crossbowman")),
            TechSearch.Entry(2, "Archery", false, listOf("Archer")),
            TechSearch.Entry(3, "Archery", true, listOf("Archery")),
            TechSearch.Entry(4, "Construction", false, listOf("Composite Bowman")),
            TechSearch.Entry(5, "Theology", false, listOf("Église", "Temple")),
        ))
        fun find(text: String) = search.find(text).map { it.item }
        assertEquals("A unit is found by the name of the one it replaces", listOf(1), find("crossbow"))
        assertEquals(listOf(3, 2), find("arch"))
        assertEquals(listOf(2, 3), find("Archer"))
        assertEquals("Words before parts of words", listOf(4, 1), find("bowman"))
        assertEquals(listOf(5), find("egli"))
        assertTrue(find("  ").isEmpty())
        assertTrue(find("xyz").isEmpty())
    }

    @Test
    fun turnsOfQueuedTechsAddUp() {
        val testGame = TestGame()
        try {
            testGame.makeHexagonalMap(3)
            val civ = testGame.addCiv(isPlayer = true)
            testGame.addCity(civ, testGame.getTile(0, 0), initialPopulation = 5)
            civ.tech.addTechnology("Agriculture")
            civ.updateStatsForNextTurn()
            val queue = listOf("Pottery", "Mining", "Archery")
            val alone = TechTreeModel(civ).let { model -> queue.map { model.turnsText(it).filter(Char::isDigit).toInt() } }
            civ.tech.techsToResearch = ArrayList(queue)
            val model = TechTreeModel(civ)
            val queued = queue.map { model.turnsText(it).filter(Char::isDigit).toInt() }
            assertEquals(alone[0], queued[0])
            assertTrue("$alone $queued", queued[1] > alone[1] && queued[2] > queued[1])
            assertEquals("Not in the queue", model.turnsText("Animal Husbandry"), civ.tech.turnsToTech("Animal Husbandry") + Fonts.turn)
        } finally {
            UncivGame.Current = UncivGame()  // other tests rely on it
        }
    }
}
