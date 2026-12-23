package com.unciv.utils

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Input
import com.badlogic.gdx.utils.Timer
import com.unciv.UncivGame

/**
 *  Short taps of the phone's vibration motor, through libGDX's [Input.vibrate]: the iOS backend turns the
 *  types into UIKit impact feedback. Does nothing on other platforms, and nothing when switched off.
 *
 *  - [light]: something was picked up or ordered - a unit, a move, a button
 *  - [medium]: something was done - the turn ends, an attack lands
 *  - [heavy]: something was decided - a unit destroyed, a city taken
 *  - [celebrate]: a heavy tap with a lighter one after it, for the great moments
 */
object Haptics {
    fun light() = tap(Input.VibrationType.LIGHT)
    fun medium() = tap(Input.VibrationType.MEDIUM)
    fun heavy() = tap(Input.VibrationType.HEAVY)

    fun celebrate() {
        heavy()
        Timer.schedule(object : Timer.Task() {
            override fun run() = medium()
        }, 0.12f)
    }

    private fun tap(type: Input.VibrationType) {
        // On Android this would need a permission
        if (Gdx.app?.type != Application.ApplicationType.iOS) return
        if (!UncivGame.Current.settings.haptics) return
        Gdx.input.vibrate(type)
    }
}
