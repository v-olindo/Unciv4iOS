package com.unciv.ui.components.feel

import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.utils.Align
import com.unciv.GUI

/** Panels ease in instead of popping up. They take touches from the first frame. */
object Appear {
    const val SECONDS = 0.16f
    private const val FROM_SCALE = 0.95f

    /** Fades and grows [group] in, call once when it has been sized and placed */
    fun play(group: Group) {
        if (!GUI.isTouchPlatform) return
        group.isTransform = true
        group.setOrigin(Align.center)
        group.setScale(FROM_SCALE)
        group.color.a = 0f
        group.addAction(Actions.sequence(
            Actions.parallel(
                Actions.fadeIn(SECONDS, Interpolation.pow2Out),
                Actions.scaleTo(1f, 1f, SECONDS, Interpolation.pow2Out)
            ),
            Actions.run { group.isTransform = false }
        ))
    }
}
