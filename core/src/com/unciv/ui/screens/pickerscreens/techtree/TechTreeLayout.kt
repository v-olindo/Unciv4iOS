package com.unciv.ui.screens.pickerscreens.techtree

import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/**
 *  Where everything in the tech tree goes: cards, era bands and the lines between cards.
 *
 *  Pure geometry in stage units at zoom 1, y pointing up. See docs/ios-port/Tech-tree.md.
 *
 *  Lines never merge with those of another tech: each tech has one exit (the middle of its right side) and its own lane
 *  in the gap behind its column, and lines into a tech arrive at different heights.
 */
class TechTreeLayout(techs: List<Tech>, private val metrics: Metrics = Metrics()) {

    class Tech(val name: String, val column: Int, val row: Int, val era: String, val prerequisites: Collection<String>)

    class Metrics(
        val cardWidth: Float = 250f,
        val cardHeight: Float = 88f,
        val rowGap: Float = 16f,
        val margin: Float = 24f,
        val minColumnGap: Float = 64f,
        val maxColumnGap: Float = 180f,
        val laneDistance: Float = 12f,
        val portDistance: Float = 11f,
    )

    /** @property column index among the columns in use, @property row index from the top */
    class Card(val name: String, val era: String, val column: Int, val row: Int, val x: Float, val y: Float, val width: Float, val height: Float) {
        val right get() = x + width
        val centerX get() = x + width / 2
        val centerY get() = y + height / 2
    }

    /** @property points corners of the orthogonal line as x, y pairs, from the prerequisite to the tech */
    class Link(val from: String, val to: String, val points: FloatArray) {
        val minX = points.filterIndexed { i, _ -> i % 2 == 0 }.minOrNull()!!
        val maxX = points.filterIndexed { i, _ -> i % 2 == 0 }.maxOrNull()!!
        val minY = points.filterIndexed { i, _ -> i % 2 == 1 }.minOrNull()!!
        val maxY = points.filterIndexed { i, _ -> i % 2 == 1 }.maxOrNull()!!
    }

    class EraBand(val era: String, val x: Float, val width: Float) {
        val right get() = x + width
    }

    /** Vertical part of one tech's lines within a gap. [start] is where it is entered from the left. */
    private class Lane(val start: Float) {
        val ends = ArrayList<Float>()
        val low get() = min(start, ends.minOrNull() ?: start)
        val high get() = max(start, ends.maxOrNull() ?: start)
        var x = 0f
    }

    private class Spot(val tech: Tech, val column: Int, val row: Int)

    /** A line before lanes have their x: heights at which it runs, and the lanes between them */
    private class Route(val from: Spot, val to: Spot, val heights: FloatArray, val lanes: List<Lane>)

    val cards: Map<String, Card>
    val links: List<Link>
    val eras: List<EraBand>
    val width: Float
    val height: Float

    private val rowCount: Int
    private val columnCount: Int
    private val rowPitch = metrics.cardHeight + metrics.rowGap

    init {
        val spots = placeTechs(techs)
        columnCount = (spots.values.maxOfOrNull { it.column } ?: -1) + 1
        rowCount = (spots.values.maxOfOrNull { it.row } ?: -1) + 1
        height = 2 * metrics.margin + max(0f, rowCount * rowPitch - metrics.rowGap)

        // Gap i is left of column i, so there is one more gap than columns
        val lanes = List(columnCount + 1) { LinkedHashMap<String, Lane>() }
        val routes = route(spots, lanes)

        val gapWidths = lanes.mapIndexed { index, gap ->
            val needed = if (gap.isEmpty()) 0f else 2 * laneMargin + (gap.size - 1) * metrics.laneDistance
            val least = if (index == 0 || index == columnCount) metrics.margin else metrics.minColumnGap
            needed.coerceIn(least, max(least, metrics.maxColumnGap))
        }
        val columnX = FloatArray(columnCount + 1)
        var x = 0f
        for (index in 0..columnCount) {
            x += gapWidths[index]
            columnX[index] = x
            placeLanes(lanes[index].values.toList(), x - gapWidths[index], gapWidths[index])
            if (index < columnCount) x += metrics.cardWidth
        }
        width = x

        cards = spots.values.associateTo(LinkedHashMap()) {
            it.tech.name to Card(it.tech.name, it.tech.era, it.column, it.row, columnX[it.column],
                centerOf(it.row) - metrics.cardHeight / 2, metrics.cardWidth, metrics.cardHeight)
        }
        links = routes.map(::toLink)
        eras = placeEras(spots, gapWidths, columnX)
    }

    /** The card at a point. Gaps between cards count as part of the nearest one, up to [slop] away. */
    fun cardAt(x: Float, y: Float, slop: Float = metrics.rowGap / 2): Card? = cards.values.firstOrNull {
        x >= it.x - slop && x <= it.right + slop && y >= it.y - slop && y <= it.y + it.height + slop
    }

    //region Techs

    /** Closes unused columns, and moves techs that share a spot with another one to a free row below it */
    private fun placeTechs(techs: List<Tech>): Map<String, Spot> {
        val columns = techs.map { it.column }.distinct().sorted().withIndex().associate { it.value to it.index }
        val firstRow = techs.minOfOrNull { it.row } ?: 0
        val used = HashSet<Pair<Int, Int>>()
        val result = LinkedHashMap<String, Spot>()
        for (tech in techs) {
            val column = columns[tech.column]!!
            var row = tech.row - firstRow
            while (!used.add(column to row)) row++
            result[tech.name] = Spot(tech, column, row)
        }
        return result
    }

    private fun centerOf(row: Int) = height - metrics.margin - metrics.cardHeight / 2 - row * rowPitch

    private fun placeEras(spots: Map<String, Spot>, gapWidths: List<Float>, columnX: FloatArray): List<EraBand> {
        val eraOfColumn = arrayOfNulls<String>(columnCount)
        for (spot in spots.values) if (eraOfColumn[spot.column] == null) eraOfColumn[spot.column] = spot.tech.era
        fun boundary(column: Int) = when (column) {
            0 -> 0f
            columnCount -> width
            else -> columnX[column] - gapWidths[column] / 2
        }
        val result = ArrayList<EraBand>()
        var start = 0
        for (column in 1..columnCount) {
            if (column < columnCount && eraOfColumn[column] == eraOfColumn[start]) continue
            result += EraBand(eraOfColumn[start]!!, boundary(start), boundary(column) - boundary(start))
            start = column
        }
        return result
    }

    //endregion
    //region Lines

    private fun route(spots: Map<String, Spot>, lanes: List<LinkedHashMap<String, Lane>>): List<Route> {
        val occupied = spots.values.mapTo(HashSet()) { it.column to it.row }
        fun isFree(from: Spot, to: Spot, row: Int) =
            (from.column + 1 until to.column).none { it to row in occupied }
        val guttersUsed = HashMap<Int, Int>()

        val result = ArrayList<Route>()
        for (to in spots.values) {
            val sources = to.tech.prerequisites.distinct().mapNotNull { spots[it] }.filter { it !== to }
            val ports = portsOf(to, sources)
            for (from in sources) {
                val start = centerOf(from.row)
                val end = centerOf(to.row) + ports[from]!!
                fun lane(gap: Int, key: String, laneStart: Float, laneEnd: Float) =
                    lanes[gap].getOrPut(key) { Lane(laneStart) }.also { it.ends += laneEnd }

                val name = from.tech.name
                val forward = to.column > from.column
                result += when {
                    forward && from.row == to.row && isFree(from, to, from.row) ->
                        Route(from, to, floatArrayOf(start), emptyList())
                    // Along the row of the prerequisite, then up or down right before the tech
                    forward && isFree(from, to, from.row) ->
                        Route(from, to, floatArrayOf(start, end), listOf(lane(to.column, name, start, end)))
                    // Up or down first, then along the row of the tech
                    forward && isFree(from, to, to.row) ->
                        Route(from, to, floatArrayOf(start, end), listOf(lane(from.column + 1, name, start, end)))
                    // Cards in the way on both rows, or a tech that is not to the right of its prerequisite
                    else -> {
                        val goesUp = to.row < from.row
                        val gutterRow = if (goesUp) from.row else from.row + 1  // the gutter above this row
                        val use = guttersUsed[gutterRow] ?: 0
                        guttersUsed[gutterRow] = use + 1
                        val gutter = centerOf(gutterRow) + rowPitch / 2 + (use % 3 - 1) * metrics.rowGap / 4
                        Route(from, to, floatArrayOf(start, gutter, end), listOf(
                            lane(from.column + 1, name, start, gutter),
                            lane(to.column, "$name>$gutterRow>$use", gutter, end)
                        ))
                    }
                }
            }
        }
        return result
    }

    /** Heights relative to the middle of [to] at which lines arrive. The middle belongs to the tech in the same row. */
    private fun portsOf(to: Spot, sources: List<Spot>): Map<Spot, Float> {
        // The nearest gets the innermost port, so that lines from further away don't have to cross it
        val above = sources.filter { it.row < to.row }.sortedByDescending { it.row }
        val below = sources.filter { it.row > to.row }.sortedBy { it.row }
        val most = max(above.size, below.size)
        val distance = min(metrics.portDistance, (metrics.cardHeight / 2 - 8f) / max(1, most))
        val ports = HashMap<Spot, Float>()
        for (source in sources) if (source.row == to.row) ports[source] = 0f
        for ((index, source) in above.withIndex()) ports[source] = (index + 1) * distance
        for ((index, source) in below.withIndex()) ports[source] = -(index + 1) * distance
        return ports
    }

    /** Gives [lanes] their x, in the order with the fewest crossings that moving single lanes around can find */
    private fun placeLanes(lanes: List<Lane>, gapX: Float, gapWidth: Float) {
        if (lanes.isEmpty()) return
        // Going down: the lower ones turn first. Going up: the higher ones do.
        val order = lanes.sortedBy { if (it.ends.average() < it.start) it.start else -it.start }.toMutableList()

        fun cost() = order.indices.sumOf { left -> (left + 1 until order.size).sumOf { crossings(order[left], order[it]) } }
        var best = cost()
        var improved = best > 0
        while (improved) {
            improved = false
            for (from in order.indices) for (to in order.indices) {
                if (from == to) continue
                order.add(to, order.removeAt(from))
                val new = cost()
                if (new < best) {
                    best = new
                    improved = best > 0
                } else order.add(from, order.removeAt(to))
            }
        }

        val distance = if (order.size == 1) 0f
            else min(metrics.laneDistance, (gapWidth - 2 * laneMargin) / (order.size - 1)).coerceAtLeast(1f)
        val firstX = gapX + (gapWidth - distance * (order.size - 1)) / 2
        for ((index, lane) in order.withIndex()) lane.x = firstX + index * distance
    }

    /** How often two lanes' lines cross if [left] is left of [right] */
    private fun crossings(left: Lane, right: Lane) =
        left.ends.count { it > right.low && it < right.high } +
            (if (right.start > left.low && right.start < left.high) 1 else 0)

    private fun toLink(route: Route): Link {
        val points = ArrayList<Float>()
        points += cards[route.from.tech.name]!!.right
        points += route.heights[0]
        for ((index, lane) in route.lanes.withIndex()) {
            if (abs(route.heights[index + 1] - route.heights[index]) < 0.5f) continue
            points += lane.x
            points += route.heights[index]
            points += lane.x
            points += route.heights[index + 1]
        }
        points += cards[route.to.tech.name]!!.x
        points += route.heights.last()
        return Link(route.from.tech.name, route.to.tech.name, points.toFloatArray())
    }

    //endregion

    private companion object {
        /** Between a card and the first lane */
        const val laneMargin = 18f
    }
}
