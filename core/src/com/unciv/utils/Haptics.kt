package com.unciv.utils

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.unciv.UncivGame

/** Short taps of the phone's vibration motor. Does nothing on devices without one. */
object Haptics {
    fun light() {
        // On Android this would need a permission
        if (Gdx.app?.type != Application.ApplicationType.iOS) return
        if (!UncivGame.Current.settings.haptics) return
        Gdx.input.vibrate(Input.VibrationType.LIGHT)
    }
}
