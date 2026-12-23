package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import org.junit.Assert.assertSame
import org.junit.Test

class CardHitOrderTest {
    private fun actor() = Actor().apply { setBounds(0f, 0f, 100f, 100f) }

    /** An opened notification used to move the icon column to the front for good, over a card's close button */
    @Test fun aCardKeepsItsTapsFromAColumnThatWasBroughtForward() {
        val stage = Group()
        val banner = actor()
        val card = actor()
        val column = actor()
        stage.addActor(column)
        stage.addActor(banner)
        stage.addActor(card)
        column.toFront()
        assertSame(column, stage.hit(50f, 50f, false))

        column.moveJustBelow(card)

        assertSame(card, stage.hit(50f, 50f, false))
        card.remove()
        assertSame("still above the banner", column, stage.hit(50f, 50f, false))
    }
}
