package com.unciv.ui.screens.victoryscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.math.MathUtils.lerp
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.WidgetGroup
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.logic.civilization.Civilization
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.victoryscreen.VictoryScreenCivGroup.DefeatedPlayerStyle
import org.jetbrains.annotations.VisibleForTesting
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sqrt

data class DataPoint<T>(val x: T, val y: T, val civ: Civilization)

/**
 *  Moves [wanted] positions, sorted ascending, apart until [gap] lies between neighbors, staying within
 *  [min] and [max]. Where there is not room for all of them, the gap shrinks.
 */
fun spreadApart(wanted: List<Float>, gap: Float, min: Float, max: Float): List<Float> {
    if (wanted.isEmpty()) return wanted
    val space = if (wanted.size == 1) gap else minOf(gap, (max - min) / (wanted.size - 1))
    val result = wanted.toMutableList()
    var lowest = min
    for (i in result.indices) {
        result[i] = maxOf(result[i], lowest)
        lowest = result[i] + space
    }
    var highest = max
    for (i in result.indices.reversed()) {
        result[i] = minOf(result[i], highest)
        highest = result[i] - space
    }
    return result
}

class LineChart(
    private val viewingCiv: Civilization
) : WidgetGroup() {

    private val axisLineWidth = 2f
    private val axisColor = Color.WHITE
    private val axisLabelColor = axisColor
    private val axisLabelStyle by lazy { Label.LabelStyle(Fonts.font, axisLabelColor) } // lazy due to unit tests instantiating this without initializing font or skin
    private val axisToLabelPadding = 5f
    private val chartLineWidth = 3f
    private val orientationLineWidth = 1f
    private val orientationLineColor = Color.LIGHT_GRAY
    private val endLabelGap = 14f
    /** Closer than this two names overlap */
    private val smallestNameGap = 15f
    private val labelledFrom = 4
    private val crowdedFrom = 8

    /** This should not be changed lightly. There's code (e.g. for generating the labels) that
     * assumes multiples of 10. Also please note, that the real number of labels is `maxLabels + 1`
     * as `0` is not counted. */
    private val maxLabels = 10

    private var xLabels = emptyList<Int>()
    private var yLabels = emptyList<Int>()
    private var xLabelsAsLabels = emptyList<Label>()
    private var yLabelsAsLabels = emptyList<Label>()

    private var dataPoints = emptyList<DataPoint<Int>>()
    private var selectedCiv = viewingCiv

    /** The names at the ends of the lines: where they are, for taps */
    private var endLabels = emptyList<Pair<Civilization, Float>>()
    /** Width kept free right of the lines for the names */
    private var endLabelWidth = 0f

    //region Layout kludge
    private var preparedForWidth = 0f
    private var preparedForHeight = 0f

    override fun getMinWidth() = maxLabels * (21f + axisToLabelPadding) // 21f ~= "99".toLabel().prefWidth
    override fun getMinHeight() = maxLabels * (18f + axisToLabelPadding) // 18f ~= "99".toLabel().prefHeight
    override fun getPrefWidth() = if (hasChildren()) width else minWidth
    override fun getPrefHeight() = if (hasChildren()) height else minHeight

    override fun validate() {
        if (preparedForWidth != width || preparedForHeight != height)
            prepareForDraw() // Pre-Layout kluge this was called instead of invalidate in update
        super.validate()
    }
    //endregion

    fun update(newData: List<DataPoint<Int>>, newSelectedCiv: Civilization) {
        selectedCiv = newSelectedCiv

        dataPoints = newData
        updateLabels(dataPoints)
        preparedForWidth = 0f
        invalidate()
    }

    private fun updateLabels(newData: List<DataPoint<Int>>) {
        xLabels = generateLabels(newData, false)
        yLabels = generateLabels(newData, true)

        xLabelsAsLabels = xLabels.map { Label(it.tr(), axisLabelStyle) }
        yLabelsAsLabels = yLabels.map { Label(it.tr(), axisLabelStyle) }
    }

    @VisibleForTesting
    fun generateLabels(value: List<DataPoint<Int>>, yAxis: Boolean): List<Int> {
        if (value.isEmpty()) return listOf(0)
        val minLabelValue = getPrevNumberDivisibleByPowOfTen(value.minOf { if (yAxis) it.y else it.x })
        val maxLabelValue = getNextNumberDivisibleByPowOfTen(value.maxOf { if (yAxis) it.y else it.x })
        var stepSizePositive = ceil(maxLabelValue.toFloat() / maxLabels).toInt()

        return when {
            minLabelValue < 0 -> {
                var stepSizeNegative = ceil(-minLabelValue.toFloat() / maxLabels).toInt()
                val maxStep = max(stepSizePositive, stepSizeNegative)
                val stepCountNegative = floor(minLabelValue / maxStep.toDouble()).toInt()
                stepSizeNegative = if (abs(stepCountNegative) < 2) abs(minLabelValue) else maxStep
                val stepCountPositive = ceil(maxLabelValue / maxStep.toDouble()).toInt()
                stepSizePositive = if (abs(stepCountPositive) < 2) abs(maxLabelValue) else maxStep

                (stepCountNegative until 0).map { (it * stepSizeNegative) } +
                    if (maxLabelValue != 0)
                    (0 until stepCountPositive + 1).map { (it * stepSizePositive) }
                    else listOf(0)
            }
            maxLabelValue != 0 -> {
                // `maxLabels + 1` because we want to end at `maxLabels * stepSize`.
                if (minLabelValue < stepSizePositive)
                    (0 until maxLabels + 1).map { (it * stepSizePositive) }
                else {
                    stepSizePositive = ceil((maxLabelValue-minLabelValue).toFloat() / maxLabels).toInt()
                    (0 until maxLabels + 1).map { minLabelValue + (it * stepSizePositive) }
                }
            }
            else -> listOf(0, 1) // line along 0
        }
    }

    /**
     *  Returns the next number of power 10, with maximal step <= 100.
     *  Examples: 0 => 0, 3 => 10, 97 => 100, 567 => 600, 123321 => 123400
     */
    private fun getNextNumberDivisibleByPowOfTen(value: Int): Int {
        if (value == 0) return 0
        val numberOfDigits = ceil(log10(abs(value).toDouble())).toInt().coerceIn(2,3)
        val oneWithZeros = 10.0.pow(numberOfDigits - 1)
        // E.g., 3 => 10^(2-1) = 10 ; ceil(3 / 10) * 10 = 10
        //     567 => 10^(3-1) = 100 ; ceil(567 / 100) * 100 = 600
        //  123321 => 10^(3-1) = 100 ; ceil(123321 / 100) * 100 = 123400
        return (ceil(value / oneWithZeros) * oneWithZeros).toInt()
    }

    /**
     *  Returns the previous number of power 10, with maximal step <= 100.
     *  Examples: 0 => 0, -3 => -10, 97 => 90, 567 => 500, 123321 => 123300
     */
    private fun getPrevNumberDivisibleByPowOfTen(value: Int): Int {
        if (value == 0) return 0
        val numberOfDigits = ceil(log10(abs(value).toDouble())).toInt().coerceIn(2,3)
        val oneWithZeros = 10.0.pow(numberOfDigits - 1)
        // E.g., 3 => 10^(2-1) = 10 ; floor(3 / 10) * 10 = 0
        //     567 => 10^(3-1) = 100 ; floor(567 / 100) * 100 = 500
        //  123321 => 10^(3-1) = 100 ; floor(123321 / 100) * 100 = 123300
        return (floor(value / oneWithZeros) * oneWithZeros).toInt()
    }

    private fun prepareForDraw() {
        clearChildren()
        endLabels = emptyList()

        if (xLabels.isEmpty() || yLabels.isEmpty()) return

        val lastTurnDataPoints = getLastTurnDataPoints()

        val labelHeight = yLabelsAsLabels.first().height
        val widestYLabelWidth = yLabelsAsLabels.maxOf { it.width }
        // We assume here that all labels have the same height. We need to deduct the height of
        // a label from the available height, because otherwise the label on the top would
        // overrun the height since the (x,y) coordinates define the bottom left corner of the
        // Label.
        val yAxisLabelMaxY = height - labelHeight
        // This is to account for the x axis and its labels which are below the lowest point
        val xAxisLabelsHeight = labelHeight
        val zeroYAxisLabelHeight = labelHeight
        val yAxisLabelMinY =
                xAxisLabelsHeight + axisToLabelPadding + axisLineWidth / 2 - zeroYAxisLabelHeight / 2
        val yAxisLabelYRange = yAxisLabelMaxY - yAxisLabelMinY

        // We draw the y-axis labels first. They will take away some space on the left of the
        // widget which we need to consider when drawing the rest of the graph.
        var yAxisLowestOrientationLinePosition = 0f // Lowest orientation line in pixels
        var zeroAxisYPosition = 0f // Pixel position of zero axis
        yLabels.forEachIndexed { index, value ->
            val label = yLabelsAsLabels[index] // we assume yLabels.size == yLabelsAsLabels.size
            val yPos = yAxisLabelMinY + index * (yAxisLabelYRange / (yLabels.size - 1))
            label.setPosition((widestYLabelWidth - label.width) / 2, yPos)
            addActor(label)

            // Draw y-axis orientation lines and x-axis
            val zeroIndex = value == 0
            val labelAdjustedYPos = yPos + labelHeight / 2
            drawLine(
                widestYLabelWidth + axisToLabelPadding + axisLineWidth,
                labelAdjustedYPos,
                width,
                labelAdjustedYPos,
                if (zeroIndex) axisColor else orientationLineColor,
                if (zeroIndex) axisLineWidth else orientationLineWidth
            )
            if (value <= 0) {
                if (zeroIndex) zeroAxisYPosition = labelAdjustedYPos
                yAxisLowestOrientationLinePosition = min(yAxisLowestOrientationLinePosition, labelAdjustedYPos)
            }
        }

        // Draw x-axis labels
        val lastXAxisLabelWidth = xLabelsAsLabels.last().width
        val xAxisLabelMinX =
                widestYLabelWidth + axisToLabelPadding + axisLineWidth / 2
        val names = createEndLabels(lastTurnDataPoints.keys)
        endLabelWidth = if (names.isEmpty()) 0f
            else (names.values.maxOf { it.prefWidth } + endLabelGap).coerceAtMost(width * 0.25f)
        val rightMargin = max(lastXAxisLabelWidth / 2, endLabelWidth)
        val xAxisLabelMaxX = width - rightMargin
        val xAxisLabelXRange = xAxisLabelMaxX - xAxisLabelMinX
        xLabelsAsLabels.forEachIndexed { index, label ->
            val xPos = xAxisLabelMinX + index * (xAxisLabelXRange / (xLabels.size - 1))
            label.setPosition(xPos - label.width / 2, 0f)
            // Numbers that would run into each other are left out, their lines stay
            val spacing = xAxisLabelXRange / (xLabels.size - 1).coerceAtLeast(1)
            val every = ceil((xLabelsAsLabels.last().width + 4f) / spacing).toInt().coerceAtLeast(1)
            if (index % every == 0) addActor(label)

            // Draw x-axis orientation lines and y-axis
            drawLine(
                xPos,
                labelHeight + axisToLabelPadding + axisLineWidth,
                xPos,
                height,
                if (index > 0) orientationLineColor else axisColor,
                if (index > 0) orientationLineWidth else axisLineWidth
            )
        }

        // Draw line charts for each color
        val linesMinX = widestYLabelWidth + axisToLabelPadding + axisLineWidth
        val linesMaxX = width - rightMargin
        val linesMinY = yAxisLowestOrientationLinePosition + labelHeight + axisToLabelPadding + axisLineWidth
        val linesMaxY = height - labelHeight / 2
        val minXLabel = xLabels.min()
        val minYLabel = yLabels.min()
        val scaleX = (linesMaxX - linesMinX) / (xLabels.max() - minXLabel)
        val scaleY = (linesMaxY - linesMinY) / (yLabels.max() - minYLabel)
        val negativeOrientationLineYPosition = yAxisLabelMinY + labelHeight / 2
        val negativeScaleY = (negativeOrientationLineYPosition - zeroAxisYPosition) / if (minYLabel < 0) minYLabel else 1
        val sortedPoints = dataPoints.sortedBy { it.x }
        val pointsByCiv = sortedPoints.groupBy { it.civ }

        // By default the players with the highest points will be drawn last (i.e. they will overlap others).
        val civIterationOrder =
            pointsByCiv.keys.sortedBy { lastTurnDataPoints[it]!!.y }
            .toMutableList()
        // We want the current player civ to be drawn last, so it is never overlapped by another player.
        // (The current player might be a spectator - but the spectator has no data points).
        if (civIterationOrder.remove(viewingCiv))
            civIterationOrder.add(viewingCiv)
        if (civIterationOrder.remove(selectedCiv))
            civIterationOrder.add(selectedCiv)
        // With many civilizations the other lines step back, so the chosen one and your own can be followed
        val isCrowded = pointsByCiv.size > crowdedFrom
        val lineEnds = HashMap<Civilization, Pair<Float, Float>>()
        for (civ in civIterationOrder) {
            val points = pointsByCiv[civ]!!
            val scaledPoints : List<DataPoint<Float>> = points.map {
                val y = if (it.y >= 0f) linesMinY + (it.y - minYLabel) * scaleY
                    else zeroAxisYPosition + it.y * negativeScaleY
                DataPoint(linesMinX + (it.x - minXLabel) * scaleX, y, it.civ)
            }
            // Probably nobody can tell the difference of one pixel, so that seems like a reasonable epsilon.
            val simplifiedScaledPoints = douglasPeucker(scaledPoints, 1f)
            // Draw a background line for the selected civ. We need to do this before all other
            // lines of the selected civ, but after all lines of other civs.
            // Your own keeps it while another is looked at: some nations' lines are nearly black
            if (civ == selectedCiv || civ == viewingCiv) {
                val selectedCivBackgroundColor =
                    if (useActualColor(civ)) civ.nation.getInnerColor() else Color.LIGHT_GRAY
                for (i in 1 until simplifiedScaledPoints.size) {
                    val a = simplifiedScaledPoints[i - 1]
                    val b = simplifiedScaledPoints[i]
                    drawLine(
                        a.x, a.y, b.x, b.y,
                        selectedCivBackgroundColor, chartLineWidth * 3
                    )
                }
            }
            // The lighter of its two colors: navy lines vanish on this background
            var civLineColor = if (useActualColor(civ)) readable(civ.nation.getOuterColor(), civ.nation.getInnerColor()) else Color.DARK_GRAY
            val isMarked = civ == selectedCiv || civ == viewingCiv
            if (isCrowded && !isMarked) civLineColor = civLineColor.cpy().apply { a = 0.55f }
            val lineWidth = if (civ == viewingCiv) chartLineWidth * 2 else chartLineWidth
            simplifiedScaledPoints.lastOrNull()?.let { lineEnds[civ] = it.x to it.y }
            for (i in 1 until simplifiedScaledPoints.size) {
                val a = simplifiedScaledPoints[i - 1]
                val b = simplifiedScaledPoints[i]
                drawLine(a.x, a.y, b.x, b.y, civLineColor, lineWidth)

                // Draw the selected Civ icon on its last datapoint
                if (i == simplifiedScaledPoints.size - 1 && selectedCiv == civ && selectedCiv in lastTurnDataPoints) {
                    val selectedCivIcon = VictoryScreenCivGroup.getCivImageAndColors(selectedCiv, viewingCiv, DefeatedPlayerStyle.REGULAR).first
                    selectedCivIcon.apply {
                        setPosition(b.x, b.y, Align.center)
                        setSize(33f, 33f) // Dead Civs need this
                    }
                    addActor(selectedCivIcon)
                }
            }
        }

        placeEndLabels(names, lineEnds, linesMaxX, linesMinY, linesMaxY)

        preparedForWidth = width
        preparedForHeight = height
    }

    private fun createEndLabels(civs: Collection<Civilization>): Map<Civilization, Label> {
        if (civs.size <= labelledFrom) return emptyMap()
        return civs.associateWith { civ ->
            val name = if (useActualColor(civ)) civ.civName else Constants.unknownNationName
            val color = if (useActualColor(civ)) readable(civ.nation.getOuterColor(), civ.nation.getInnerColor()) else Color.LIGHT_GRAY
            val fontSize = if (civ == viewingCiv || civ == selectedCiv) 17 else 14
            name.toLabel(color, fontSize, hideIcons = true).apply { setEllipsis(true) }
        }
    }

    /** Of the two colors of a nation the one that can be read on the dark background */
    private fun readable(outer: Color, inner: Color): Color {
        fun light(color: Color) = 0.3f * color.r + 0.6f * color.g + 0.1f * color.b
        return if (light(outer) >= light(inner)) outer else inner
    }

    private fun placeEndLabels(
        names: Map<Civilization, Label>, lineEnds: Map<Civilization, Pair<Float, Float>>,
        linesMaxX: Float, minY: Float, maxY: Float
    ) {
        // Names on top of each other can't be read: where there is not room for all, your own, the chosen one
        // and the leaders keep theirs. The list beside the chart has everyone
        val room = ((maxY - minY - 12f) / smallestNameGap).toInt() + 1
        val civs = names.keys.filter { it in lineEnds }
            .sortedWith(compareByDescending<Civilization> { it == viewingCiv || it == selectedCiv }
                .thenByDescending { lineEnds[it]!!.second })
            .take(room.coerceAtLeast(2))
            .sortedBy { lineEnds[it]!!.second }
        val ys = spreadApart(civs.map { lineEnds[it]!!.second }, 18f, minY + 12f, maxY)
        val x = linesMaxX + endLabelGap
        endLabels = civs.zip(ys)
        for ((civ, y) in endLabels) {
            val label = names[civ]!!
            val end = lineEnds[civ]!!
            label.setSize(width - x, label.prefHeight)
            label.setPosition(x, y - label.height / 2)
            // Leads the eye from a line to a name that had to move, or whose line ends early
            drawLine(end.first, end.second, x - 3f, y, label.style.fontColor.cpy().apply { a = 0.6f }, 1f)
            addActor(label)
        }
    }

    /** @return The civilization whose name is at this spot of the chart, if any */
    fun getCivAt(x: Float, y: Float): Civilization? {
        if (x < width - endLabelWidth) return null
        return endLabels.minByOrNull { abs(it.second - y) }?.takeIf { abs(it.second - y) <= 22f }?.first
    }

    private fun useActualColor(civ: Civilization) : Boolean {
        return viewingCiv.isSpectator() ||
            viewingCiv.isDefeated() ||
            viewingCiv.victoryManager.hasWon() ||
            viewingCiv == civ ||
            viewingCiv.knows(civ) ||
            civ.isDefeated()
    }

    private fun getLastTurnDataPoints(): MutableMap<Civilization, DataPoint<Int>> {
        val lastDataPoints = mutableMapOf<Civilization, DataPoint<Int>>()
        for (dataPoint in dataPoints) {
            if (!lastDataPoints.containsKey(dataPoint.civ) || lastDataPoints[dataPoint.civ]!!.x < dataPoint.x) {
                lastDataPoints[dataPoint.civ] = dataPoint
            }
        }
        return lastDataPoints
    }

    private fun drawLine(x1: Float, y1: Float, x2: Float, y2: Float, lineColor: Color, width: Float) {

        val line = ImageGetter.getLine(x1, y1, x2, y2, width)
        line.color = lineColor
        addActor(line)

        val edgeRounding = ImageGetter.getCircle(lineColor, width)
        edgeRounding.setPosition(x1 - width / 2f, y1 - width / 2f)
        addActor(edgeRounding)
    }

    private fun douglasPeucker(points: List<DataPoint<Float>>, epsilon: Float): List<DataPoint<Float>> {
        if (points.size < 3) {
            return points
        }

        val dMax = FloatArray(points.size)
        var index = 0
        var maxDistance = 0.0f

        // Find the point with the maximum distance from the line segment
        for (i in 1 until points.lastIndex) {
            val distance = perpendicularDistance(points[i], points[0], points.last())
            dMax[i] = distance

            if (distance > maxDistance) {
                index = i
                maxDistance = distance
            }
        }

        // If the maximum distance is greater than epsilon, recursively simplify
        val resultList: MutableList<DataPoint<Float>> = mutableListOf()
        if (maxDistance > epsilon) {
            val recursiveList1 = douglasPeucker(points.subList(0, index + 1), epsilon)
            val recursiveList2 = douglasPeucker(points.subList(index, points.size), epsilon)

            resultList.addAll(recursiveList1.subList(0, recursiveList1.lastIndex))
            resultList.addAll(recursiveList2)
        } else {
            resultList.add(points.first())
            resultList.add(points.last())
        }

        return resultList
    }

    // Calculates the perpendicular distance between a point and a line segment
    private fun perpendicularDistance(
        point: DataPoint<Float>,
        start: DataPoint<Float>,
        end: DataPoint<Float>
    ): Float {
        val x = point.x
        val y = point.y
        val x1 = start.x
        val y1 = start.y
        val x2 = end.x
        val y2 = end.y

        val a = x - x1
        val b = y - y1
        val c = x2 - x1
        val d = y2 - y1

        val dot = a * c + b * d
        val lenSq = c * c + d * d
        val param = if (lenSq == 0.0f) 0.0f else dot / lenSq

        val xx = if (param < 0) x1 else if (param > 1) x2 else x1 + param * c
        val yy = if (param < 0) y1 else if (param > 1) y2 else y1 + param * d

        val dx = x - xx
        val dy = y - yy

        return sqrt((dx * dx + dy * dy).toDouble()).toFloat()
    }

    fun getTurnAt(x: Float): IntRange? {
        if (xLabels.isEmpty() || xLabelsAsLabels.isEmpty() || yLabelsAsLabels.isEmpty()) return null
        val widestYLabelWidth = yLabelsAsLabels.maxOf { it.width }
        val linesMinX = widestYLabelWidth + axisToLabelPadding + axisLineWidth
        val linesMaxX = width - max(xLabelsAsLabels.last().width / 2, endLabelWidth)
        if (linesMinX.compareTo(linesMaxX) == 0) return (xLabels.first()..xLabels.last())
        val ratio = (x - linesMinX) / (linesMaxX - linesMinX)
        val turn = lerp(xLabels.first().toFloat(), xLabels.last().toFloat(), ratio).toInt().coerceAtLeast(1)
        return (getPrevNumberDivisibleByPowOfTen(turn-1)..getNextNumberDivisibleByPowOfTen(turn+1))
    }
}
