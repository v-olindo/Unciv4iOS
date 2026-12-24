package com.unciv.ui.screens.worldscreen.moments

import com.unciv.logic.map.HexCoord

/** Milestones worth celebrating, in the order they are shown when several come together */
enum class MomentKind {
    Victory,
    Defeat,
    /** The gravest news there is short of the end: [Moment.place] names who took it, [Moment.number] is 1 for our capital */
    CityLost,
    /** A settler, a worker or a great person of ours in enemy hands: [Moment.place] names the unit that took them,
     *  [Moment.number] is 1 if they were killed instead */
    CivilianLost,
    /** A city the player has had burnt down: done as ordered, so told quietly */
    CityRazed,
    WarDeclared,
    CityCaptured,
    /** Won back, or freed for its founder: [Moment.place] then names who it was returned to */
    CityLiberated,
    WonderBuilt,
    CityFounded,
    NaturalWonderFound,
    GreatPersonBorn,
    TechResearched,
    EraEntered,
    GoldenAgeBegun,
    GoldenAgeEnded,
    PolicyBranchCompleted,
    PantheonFounded,
    ReligionFounded,
    ReligionEnhanced,
    WonderLost,
}

/**
 *  Something that happened to the player's civilization
 *
 *  @property subject name of the technology, wonder, civilization, ...
 *  @property place name of the city, if there is one
 *  @property location where to look
 *  @property number for example turns of a golden age
 */
data class Moment(
    val kind: MomentKind,
    val subject: String = "",
    val place: String = "",
    val location: HexCoord? = null,
    val number: Int = 0,
    /** Who else, where one card tells of several */
    val others: List<String> = emptyList(),
)

enum class MomentSetting {
    Full,
    /** One toast for all */
    Brief,
    Off;

    /** Moments that still deserve a toast */
    fun toasts(moments: List<Moment>): List<Moment> = when (this) {
        Full -> emptyList()
        Brief -> moments
        // Not knowing about a war can cost a city
        Off -> moments.filter { it.kind == MomentKind.WarDeclared }
    }
}

/** Moments waiting to be shown one after the other */
class MomentQueue(moments: Collection<Moment>) {
    private val moments = ordered(moments)
    private var index = 0

    val current: Moment? get() = moments.getOrNull(index)
    val size get() = moments.size
    /** 1-based */
    val position get() = index + 1
    val hasNext get() = index < moments.lastIndex

    /** @return `false` if that was the last one */
    fun next(): Boolean {
        index++
        return current != null
    }

    fun skipAll() {
        index = moments.size
    }

    companion object {
        /** Sorted, without duplicates. The end of the game makes everything else unimportant. */
        fun ordered(moments: Collection<Moment>): List<Moment> {
            val sorted = moments.distinct().sortedBy { it.kind.ordinal }
            val end = sorted.firstOrNull { it.kind == MomentKind.Victory || it.kind == MomentKind.Defeat }
            return if (end != null) listOf(end) else sorted
        }
    }
}
