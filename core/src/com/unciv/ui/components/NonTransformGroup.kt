package com.unciv.ui.components

import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Group

/** Performance optimized for groups with no transform */
open class NonTransformGroup: Group(){
    init {
        isTransform = false
    }
    // Reduces need to check isTransform twice in every draw call.
    // One that is scaled after all draws as any group does: without applying the transform its children land in the corner.
    override fun draw(batch: Batch?, parentAlpha: Float) =
        if (isTransform) super.draw(batch, parentAlpha) else this.drawChildren(batch, parentAlpha)
}
