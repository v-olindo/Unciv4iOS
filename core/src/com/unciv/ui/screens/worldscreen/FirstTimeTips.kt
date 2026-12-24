package com.unciv.ui.screens.worldscreen

import com.unciv.models.TutorialTrigger

/**
 *  What a game loaded late in its course has had for ages is no news to anybody: its first-time tips are only
 *  for what becomes true while it is being played. Kept here because every turn brings a new [WorldScreen].
 */
object FirstTimeTips {
    /** From here on a game counts as well under way */
    private const val LATE_TURN = 30

    private var gameId = ""
    private var isLate = false
    private val looked = HashSet<TutorialTrigger>()
    private val oldNews = HashSet<TutorialTrigger>()

    /** @return whether [gameId] was already well under way when it was first seen */
    fun isLateGame(gameId: String, turn: Int): Boolean {
        if (gameId != this.gameId) {
            this.gameId = gameId
            isLate = turn > LATE_TURN
            looked.clear()
            oldNews.clear()
        }
        return isLate
    }

    /** Whether [trigger] may bring its tip: not if it was true already at the first look at a late game */
    fun isNews(gameId: String, turn: Int, trigger: TutorialTrigger, isTrue: () -> Boolean): Boolean {
        if (!isLateGame(gameId, turn)) return true
        if (looked.add(trigger) && isTrue()) oldNews.add(trigger)
        return trigger !in oldNews
    }
}
