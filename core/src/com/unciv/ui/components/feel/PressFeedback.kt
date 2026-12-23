package com.unciv.ui.components.feel

import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Action
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.InputListener
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.utils.Align

/**
 *  Every button gives way a little under the finger and springs back. Added once to a stage as a
 *  capture listener, so buttons need nothing of their own. The press is instant, only the way back
 *  is animated, and neither delays the button's action.
 */
class PressFeedback : InputListener() {
    companion object {
        const val PRESSED_SCALE = 0.95f
        const val RELEASE_SECONDS = 0.14f

        /** The button [actor] belongs to, `null` if it is not part of one or it can't be pressed */
        fun findButton(actor: Actor?): Button? {
            var current = actor
            while (current != null && current !is Button) current = current.parent
            return (current as Button?)?.takeUnless { it.isDisabled }
        }
    }

    private var pressed: Button? = null
    /** The way back that may still be running, only this is ours to stop */
    private var spring: Action? = null

    override fun touchDown(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int): Boolean {
        if (pointer != 0) return false
        val target = findButton(event.target) ?: return false
        release()
        spring?.let { target.removeAction(it) }
        pressed = target
        target.isTransform = true
        target.setOrigin(Align.center)
        target.setScale(PRESSED_SCALE)
        return true // so we hear of the release
    }

    override fun touchUp(event: InputEvent, x: Float, y: Float, pointer: Int, button: Int) = release()

    private fun release() {
        val target = pressed ?: return
        pressed = null
        spring = Actions.sequence(
            Actions.scaleTo(1f, 1f, RELEASE_SECONDS, Interpolation.pow2Out),
            Actions.run { target.isTransform = false }
        ).also { target.addAction(it) }
    }
}
