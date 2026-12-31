package com.unciv.ui.components.feel

import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.actions.TemporalAction
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.utils.Align
import com.unciv.GUI
import com.unciv.logic.civilization.Civilization
import kotlin.math.roundToInt

/**
 *  The numbers of the top bar, as the player last saw them. A changed one counts from the old to the
 *  new value while its icon swells once. It outlives the world screen, which is new every turn.
 */
class StatMemory {
    companion object {
        const val COUNT_SECONDS = 0.7f
        private const val PULSE_SCALE = 1.25f

        /** A game that has been loaded or newly started is another one, whatever its id: its numbers
         *  are simply there. Online every turn arrives as a new file, and counting goes on. */
        fun keyOf(civ: Civilization): String {
            val game = civ.gameInfo
            val which = if (game.gameParameters.isOnlineMultiplayer) "" else System.identityHashCode(game.lineage).toString()
            return "${game.gameId}/${civ.civID}/$which"
        }
    }

    private var game: String? = null
    private val shown = HashMap<String, Int>()

    /** Forgets everything when [gameAndCiv] is not what was remembered */
    fun startGame(gameAndCiv: String) {
        if (gameAndCiv == game) return
        game = gameAndCiv
        shown.clear()
    }

    /** What the player has seen last, `null` if nothing of this game yet */
    fun seen(stat: String) = shown[stat]

    /** For a value that is shown without a count */
    fun remember(stat: String, value: Int) { shown[stat] = value }

    /** @return the value to count from, `null` if [value] is what the player has already seen */
    fun changedFrom(stat: String, value: Int): Int? {
        val old = shown[stat]
        if (old == null) shown[stat] = value
        return old?.takeIf { it != value }
    }

    /** Puts [value] into [label], with a count-up and a pulse of [icon] if it changed */
    fun show(stat: String, value: Int, label: Label, icon: Actor, format: (Int) -> String) {
        val from = changedFrom(stat, value)
        if (from == null || !GUI.isTouchPlatform) {
            shown[stat] = value
            label.setText(format(value))
            return
        }
        label.setText(format(from))
        label.addAction(object : TemporalAction(COUNT_SECONDS, Interpolation.pow2Out) {
            private var last = from
            override fun update(percent: Float) {
                // Remembered as we go: the bar may be rebuilt before we're done
                val current = if (percent >= 1f) value else (from + (value - from) * percent).roundToInt()
                if (current == last) return
                last = current
                shown[stat] = current
                label.setText(format(current))
            }
        })
        icon.setOrigin(Align.center)
        icon.setScale(PULSE_SCALE)
        icon.addAction(Actions.scaleTo(1f, 1f, COUNT_SECONDS, Interpolation.swingOut))
    }
}
