package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group

/**
 *  Which flags have been given a place in this frame. All others are put out of sight: a flag may lose its unit in many ways (a new one is made when its tile is
 *  updated, its unit waits for a fight to be shown, or has gone), and wherever it was then, it would stay on the screen while the map moves on below it.
 */
class PlacedFlags(private val away: Float) {
    private val placed = HashSet<Actor>()

    fun begin() = placed.clear()

    fun place(flag: Actor, x: Float, y: Float) {
        // The place of what is far behind the camera, or on a tile that has none, is no number
        if (!x.isFinite() || !y.isFinite()) return
        flag.setPosition(x, y)
        placed.add(flag)
    }

    /** To be called once all have their place */
    fun hideOthers(group: Group, isFlag: (Actor) -> Boolean) {
        val children = group.children
        for (i in 0 until children.size) {
            val actor = children[i]
            if (actor !in placed && isFlag(actor)) actor.setPosition(away, away)
        }
    }
}
