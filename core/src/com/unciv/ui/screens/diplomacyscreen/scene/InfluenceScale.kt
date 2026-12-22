package com.unciv.ui.screens.diplomacyscreen.scene

import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.diplomacy.DiplomacyManager
import kotlin.math.max
import kotlin.math.roundToInt

/** The numbers for a horizontal scale with marks on it */
class RelationScale(val min: Float, val max: Float, val value: Float, val marks: List<Mark>) {
    /** @param label Untranslated, can be empty */
    class Mark(val value: Float, val label: String)

    /** 0 to 1 */
    fun position(value: Float) = ((value - min) / (max - min)).coerceIn(0f, 1f)

    companion object {
        /** Attitude of a major civilization. The marks are where the level changes. */
        fun forOpinion(opinion: Float) = RelationScale(-100f, 100f, opinion,
            listOf(-80f, -40f, -15f, 15f, 40f, 80f).map { Mark(it, "") })

        const val friendAt = 30f
        const val allyAt = 60f

        /** Our influence with [cityState]. To become its ally we need 60, and more than who is its ally now. */
        fun forInfluence(cityState: Civilization, viewer: Civilization): RelationScale {
            val influence = cityState.getDiplomacyManager(viewer)!!.getInfluence()
            val ally = cityState.allyCiv?.takeIf { it != viewer }
            val allyInfluence = ally?.let { cityState.getDiplomacyManager(it)!!.getInfluence() }
            return forInfluence(influence, allyInfluence)
        }

        fun forInfluence(influence: Float, allyInfluence: Float?): RelationScale {
            val marks = arrayListOf(Mark(0f, ""), Mark(friendAt, "Friend"))
            // One of the two would cover the other's label, and the higher one is what counts
            marks += Mark(max(allyAt, allyInfluence ?: 0f), "Ally")
            val highest = max(100f, marks.last().value * 1.15f)
            return RelationScale(DiplomacyManager.MINIMUM_INFLUENCE, max(highest, influence), influence, marks)
        }

        /** How much more influence makes us friends or allies, or `null` if we are already allied */
        fun toNextLevel(influence: Float, allyInfluence: Float?, isAlly: Boolean): Pair<Int, String>? = when {
            isAlly -> null
            influence < friendAt -> (friendAt - influence).roundToInt().coerceAtLeast(1) to "Friend"
            else -> {
                val goal = if (allyInfluence == null || allyInfluence < allyAt) allyAt else allyInfluence + 1
                (goal - influence).roundToInt().coerceAtLeast(1) to "Ally"
            }
        }
    }
}
