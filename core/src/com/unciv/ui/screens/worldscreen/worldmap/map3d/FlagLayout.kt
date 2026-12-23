package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import kotlin.math.abs

/**
 * Finds room for the flags of units: wholly clear of the plates of cities, which are drawn over them, and as far as possible clear of each other.
 * All in screen units. Use: [clear], [addPlate] and [addFlag] for each, [solve], then read [x] and [y].
 */
class FlagLayout {
    private val plates = ArrayList<Rectangle>()
    private var plateCount = 0
    var count = 0
        private set
    /** Left and lower edge of each flag, in the order they were added */
    var x = FloatArray(32)
        private set
    var y = FloatArray(32)
        private set
    private var size = FloatArray(32)
    private var height = FloatArray(32)
    private var homeX = FloatArray(32)
    private var homeY = FloatArray(32)
    private var fixed = -1

    private var foundX = 0f
    private var foundY = 0f
    private var foundDistance = 0f

    fun clear() {
        plateCount = 0
        clearFlags()
    }

    fun clearFlags() {
        count = 0
        fixed = -1
    }

    /** One part of what belongs to a city: the bar with its name, the tab on it... */
    fun addPlate(x: Float, y: Float, width: Float, height: Float) {
        if (!(width > 0f && height > 0f) || !x.isFinite() || !y.isFinite()) return
        if (plateCount == plates.size) plates.add(Rectangle())
        plates[plateCount++].set(x, y, width, height)
    }

    /** @param flagHeight those of civilians are taller than wide. @param isFixed other flags make room for this one */
    fun addFlag(flagX: Float, flagY: Float, flagWidth: Float, flagHeight: Float, isFixed: Boolean) {
        if (count == x.size) {
            val more = count * 2
            x = x.copyOf(more)
            y = y.copyOf(more)
            size = size.copyOf(more)
            height = height.copyOf(more)
            homeX = homeX.copyOf(more)
            homeY = homeY.copyOf(more)
        }
        val isPlaced = flagX.isFinite() && flagY.isFinite() && flagWidth.isFinite() && flagHeight.isFinite()
        if (isFixed && isPlaced) fixed = count
        x[count] = flagX
        y[count] = flagY
        height[count] = flagHeight
        size[count++] = flagWidth
    }

    /** @param mostPushed How far a flag can be moved for others, in widths */
    fun solve(mostPushed: Float = MOST_PUSHED) {
        for (i in 0 until count) {
            if (!isPlaced(i)) continue
            leavePlates(i)
            homeX[i] = x[i]
            homeY[i] = y[i]
        }
        if (count < 2) return
        repeat(ROUNDS) {
            for (i in 0 until count) if (isPlaced(i)) for (j in i + 1 until count) if (isPlaced(j)) pushApart(i, j)
            for (i in 0 until count) {
                if (!isPlaced(i)) continue
                val most = size[i] * mostPushed
                x[i] = x[i].coerceIn(homeX[i] - most, homeX[i] + most)
                y[i] = y[i].coerceIn(homeY[i] - most, homeY[i] + most)
                // Last, or they would be pushed back below a plate
                leavePlates(i)
            }
        }
    }

    /** One that is nowhere stays there, and takes nobody along */
    private fun isPlaced(i: Int) = x[i].isFinite() && y[i].isFinite() && size[i].isFinite() && height[i].isFinite()

    private fun pushApart(i: Int, j: Int) {
        val apart = (size[i] + size[j]) / 2 * FLAGS_APART
        val dx = x[j] + size[j] / 2 - x[i] - size[i] / 2
        val dy = y[j] + height[j] / 2 - y[i] - height[i] / 2
        if (abs(dx) >= apart || abs(dy) >= apart) return
        val distance = Vector2.len(dx, dy)
        if (distance >= apart) return
        val push = (apart - distance) / (if (i == fixed || j == fixed) 1f else 2f)
        val alongX = if (distance < apart * 0.02f) 1f else dx / distance
        val alongY = if (distance < apart * 0.02f) 0f else dy / distance
        if (i != fixed) {
            x[i] -= alongX * push
            y[i] -= alongY * push
        }
        if (j != fixed) {
            x[j] += alongX * push
            y[j] += alongY * push
        }
    }

    /** To the nearest place where no part of any plate is in the way: the edges of what is there now, then where those edges cross */
    private fun leavePlates(i: Int) {
        if (!isCovered(i, x[i], y[i])) return
        val gap = gap(i)
        foundDistance = Float.MAX_VALUE
        for (k in 0 until plateCount) {
            val plate = plates[k]
            if (!isNear(i, plate)) continue
            consider(i, plate.x - size[i] - gap, y[i])
            consider(i, plate.x + plate.width + gap, y[i])
            consider(i, x[i], plate.y - height[i] - gap)
            consider(i, x[i], plate.y + plate.height + gap)
        }
        if (foundDistance == Float.MAX_VALUE) for (k in 0 until plateCount) for (l in 0 until plateCount) {
            if (!isNear(i, plates[k]) || !isNear(i, plates[l])) continue
            for (side in 0..3) consider(
                i,
                if (side and 1 == 0) plates[k].x - size[i] - gap else plates[k].x + plates[k].width + gap,
                if (side and 2 == 0) plates[l].y - height[i] - gap else plates[l].y + plates[l].height + gap
            )
        }
        if (foundDistance == Float.MAX_VALUE) return
        x[i] = foundX
        y[i] = foundY
    }

    /** The chosen unit has a ring around its flag */
    private fun gap(i: Int) = size[i] * (if (i == fixed) 0.14f else 0.05f)

    private fun isNear(i: Int, plate: Rectangle): Boolean {
        val reach = size[i] * 2
        return x[i] < plate.x + plate.width + reach && x[i] + size[i] > plate.x - reach && y[i] < plate.y + plate.height + reach && y[i] + height[i] > plate.y - reach
    }

    private fun consider(i: Int, newX: Float, newY: Float) {
        val distance = Vector2.len(newX - x[i], newY - y[i])
        if (distance >= foundDistance || isCovered(i, newX, newY)) return
        foundDistance = distance
        foundX = newX
        foundY = newY
    }

    private fun isCovered(i: Int, atX: Float, atY: Float): Boolean {
        val gap = gap(i) * 0.9f
        for (k in 0 until plateCount) {
            val plate = plates[k]
            if (atX < plate.x + plate.width + gap && atX + size[i] > plate.x - gap && atY < plate.y + plate.height + gap && atY + height[i] > plate.y - gap) return true
        }
        return false
    }

    companion object {
        /** Between the middles of two flags, in widths, and how far one can be moved for it */
        const val FLAGS_APART = 1.06f
        const val MOST_PUSHED = 0.55f
        private const val ROUNDS = 6
    }
}
