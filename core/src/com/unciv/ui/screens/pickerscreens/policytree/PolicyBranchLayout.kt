package com.unciv.ui.screens.pickerscreens.policytree

import kotlin.math.max

/**
 *  Where the policies of one branch go below its header, and the lines between them.
 *
 *  Pure geometry in stage units, y pointing up, the origin at the lower left. See docs/ios-port/Tech-tree.md.
 */
class PolicyBranchLayout(policies: List<Entry>, val width: Float, rowCount: Int = 0) {
    /** @property requires policies in the same branch, empty if the branch itself is enough */
    class Entry(val name: String, val row: Int, val column: Int, val requires: Collection<String>)

    /** @property x center of the node, @property top its upper edge */
    class Node(val name: String, val row: Int, val column: Int, val x: Float, val top: Float) {
        val bottom get() = top - nodeHeight
    }

    /** @property from `null` for the header of the branch, @property points corners as x, y pairs */
    class Link(val from: String?, val to: String, val points: FloatArray)

    companion object {
        const val iconSize = 58f
        const val nameHeight = 44f // two lines of readable text
        const val nodeHeight = iconSize + nameHeight
        const val rowGap = 20f
        private const val defaultColumns = 5

        private const val leastNodeWidth = 100f

        /** Distance of the closest two policies in a row, in columns, at most 2 */
        private fun closestColumns(spots: List<Pair<Int, Int>>) = spots.groupBy({ it.first }, { it.second }).values
            .flatMap { row -> row.sorted().zipWithNext { a, b -> b - a } }.filter { it > 0 }.minOrNull()?.coerceAtMost(2) ?: 2

        /** Width that leaves room for all names. More than usual for mods with many or tightly packed columns. */
        fun widthFor(policies: List<Entry>): Float {
            val first = minOf(1, policies.minOfOrNull { it.column } ?: 1)
            val columns = max(defaultColumns, (policies.maxOfOrNull { it.column } ?: 0) - first + 1)
            val closest = closestColumns(policies.map { it.row to it.column })
            return (columns - 1 + closest) * leastNodeWidth / closest
        }

        /** Rows a branch needs */
        fun rowsOf(policies: List<Entry>) = if (policies.isEmpty()) 0 else policies.maxOf { it.row } - policies.minOf { it.row } + 1
    }

    /** What a node may use without touching its neighbours, which are two columns away or more in the base rulesets */
    val nodeWidth: Float
    val height: Float
    val nodes: Map<String, Node>
    val links: List<Link>

    init {
        val firstRow = policies.minOfOrNull { it.row } ?: 0
        val firstColumn = minOf(1, policies.minOfOrNull { it.column } ?: 1)
        // Two policies on the same spot: the second one moves right
        val used = HashSet<Pair<Int, Int>>()
        val spots = policies.map { policy ->
            val row = policy.row - firstRow
            var column = policy.column - firstColumn
            while (!used.add(row to column)) column++
            Triple(policy, row, column)
        }
        val columns = max(defaultColumns, (spots.maxOfOrNull { it.third } ?: 0) + 1)
        // columns - 1 steps between centers, and half a node at both ends
        val nodeColumns = closestColumns(spots.map { it.second to it.third })
        val pitch = width / (columns - 1 + nodeColumns)
        nodeWidth = pitch * nodeColumns

        val rows = max(rowCount, rowsOf(policies))
        height = rows * (nodeHeight + rowGap)
        nodes = spots.associate { (policy, row, column) ->
            policy.name to Node(policy.name, row, column, nodeWidth / 2 + column * pitch,
                height - rowGap - row * (nodeHeight + rowGap))
        }
        links = policies.flatMap { policy -> route(policy, used) }
    }

    private fun route(policy: Entry, used: Set<Pair<Int, Int>>): List<Link> {
        val to = nodes[policy.name]!!
        val sources = policy.requires.mapNotNull { nodes[it] }.filter { it.row < to.row }
        if (sources.isEmpty()) return listOf(Link(null, policy.name, line(width / 2, height, to.x, to.top, to.top + rowGap / 2)))
        return sources.map { from ->
            // Bend right above the target, unless something is in the way below the source
            val isBlocked = (from.row + 1 until to.row).any { it to from.column in used }
            val bend = if (isBlocked) from.bottom - rowGap / 2 else to.top + rowGap / 2
            Link(from.name, policy.name, line(from.x, from.bottom, to.x, to.top, bend))
        }
    }

    private fun line(x1: Float, y1: Float, x2: Float, y2: Float, bend: Float) =
        if (x1 == x2) floatArrayOf(x1, y1, x2, y2) else floatArrayOf(x1, y1, x1, bend, x2, bend, x2, y2)
}
