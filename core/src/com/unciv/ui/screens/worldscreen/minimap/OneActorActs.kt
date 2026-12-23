package com.unciv.ui.screens.worldscreen.minimap

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Table

/**
 *  A table of which only [animated] runs its actions. The minimap has a great many actors and nothing
 *  to animate, but what is beside it does: an actor left out here never moves, and one that was about
 *  to fade in stays invisible.
 */
abstract class OneActorActs : Table() {
    protected abstract val animated: Actor

    override fun act(delta: Float) = animated.act(delta)
}
