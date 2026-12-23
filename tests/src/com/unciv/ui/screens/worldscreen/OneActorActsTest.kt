package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.unciv.ui.screens.worldscreen.minimap.OneActorActs
import org.junit.Assert.assertEquals
import org.junit.Test

class OneActorActsTest {
    /** The lens chips sit in the minimap's holder and fade in: left out of act() they stayed invisible */
    @Test fun theAnimatedActorsChildrenFadeInAndTheOthersStayStill() {
        val bar = Group()
        val chips = Group().apply { color.a = 0f; addAction(Actions.fadeIn(0.1f)) }
        bar.addActor(chips)
        val other = Actor().apply { color.a = 0f; addAction(Actions.fadeIn(0.1f)) }
        val holder = object : OneActorActs() {
            override val animated: Actor = bar
        }
        holder.addActor(bar)
        holder.addActor(other)

        holder.act(1f)

        assertEquals(1f, chips.color.a, 0f)
        assertEquals(0f, other.color.a, 0f)
    }
}
