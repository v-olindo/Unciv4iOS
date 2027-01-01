package com.unciv.logic.map.mapunit

import yairm210.purity.annotations.Readonly

/**
 *  What a unit would give up if it were moved now. Moving a unit ends all of these, so a single stray tap must not do it.
 *  See docs/ios-port/Worker-flow.md.
 */
data class BusyWork(
    val kind: Kind,
    /** Of the improvement, when [kind] is [Kind.Working] */
    val improvement: String? = null,
    /** Turns of work left, when [kind] is [Kind.Working] */
    val turnsLeft: Int = 0
) {
    enum class Kind { Working, SetUp, Healing, Fortified, Sleeping, Automated, Exploring }

    companion object {
        @Readonly
        fun of(unit: MapUnit): BusyWork? {
            val tile = unit.getTile()
            val inProgress = tile.getTileImprovementInProgress()
            // As in UnitTurnManager: whoever can build what is in progress is working on it, whatever else it says it does
            if (inProgress != null && !unit.isEmbarked() && !tile.isMarkedForCreatesOneImprovement()
                    && unit.canBuildImprovement(inProgress))
                return BusyWork(Kind.Working, inProgress.name, tile.turnsToImprovement)
            return when {
                unit.isSetUpForSiege() -> BusyWork(Kind.SetUp)
                unit.isSleepingUntilHealed() || unit.isFortifyingUntilHealed() -> BusyWork(Kind.Healing)
                unit.isFortified() || unit.isGuarding() -> BusyWork(Kind.Fortified)
                unit.isSleeping() -> BusyWork(Kind.Sleeping)
                unit.isAutomated() || unit.isAutomatingRoadConnection() -> BusyWork(Kind.Automated)
                unit.isExploring() -> BusyWork(Kind.Exploring)
                else -> null
            }
        }
    }
}

/**
 *  A move of a busy unit that has been offered and waits for a yes.
 *  @param shownAt When the offer appeared, in milliseconds
 *
 *  Not a data class: its hashCode would call `Boolean.hashCode(boolean)`, which RoboVM does not have.
 */
class PendingBusyMove(val unitId: Int, val x: Int, val y: Int, val shownAt: Long, val bySecondTap: Boolean) {
    /** Too soon after the offer appeared to have been meant: the second half of a double tap, or a shaking finger */
    fun isTooSoon(now: Long) = now - shownAt < ARM_DELAY_MS

    fun isDestination(x: Int, y: Int) = this.x == x && this.y == y

    /** Whether a tap on the destination itself says yes. Not where it has another meaning, such as selecting who stands there. */
    fun isConfirmedByTap(unitId: Int?, x: Int, y: Int, now: Long) =
        bySecondTap && unitId == this.unitId && isDestination(x, y) && !isTooSoon(now)

    companion object {
        const val ARM_DELAY_MS = 350L
        /** A tap this soon after the map was still moving stops the map and does nothing else */
        const val SETTLE_MS = 150L

        fun isStoppingTheMap(touchDownAt: Long, lastMapMotionAt: Long) = touchDownAt - lastMapMotionAt < SETTLE_MS
    }
}
