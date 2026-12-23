package com.unciv.ui.theme

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.unciv.models.UncivSound
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.input.ActivationTypes
import com.unciv.ui.components.input.clearActivationActions
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.popups.ToastPopup
import com.unciv.utils.Haptics

/** A short message at the top. Replaces an earlier one, where [ToastPopup]s alone would queue up. */
fun Actor.showReason(reason: String) {
    val stage = stage ?: return
    for (toast in stage.actors.filterIsInstance<ToastPopup>()) toast.close()
    ToastPopup(reason, stage)
}

/** Dims an actor that isn't a [Button] with a style, and says why when it is tapped */
fun Actor.dimWithReason(reason: String, alpha: Float = 0.45f) {
    color.a = alpha
    touchable = Touchable.enabled
    clearActivationActions(ActivationTypes.Tap)
    onActivation(UncivSound.Silent) {
        Haptics.light()
        showReason(reason)
    }
}

/** Looks [disabled][disable], but says why when it is tapped. Not for a button that will be enabled again. */
fun Button.disableWithReason(reason: String) {
    disable()
    // Really disabled buttons don't get taps
    isDisabled = false
    dimWithReason(reason, alpha = 1f)
}
