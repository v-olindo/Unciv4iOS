package com.unciv.utils

import com.unciv.models.metadata.GameSettings
import com.unciv.models.metadata.GameSettings.Map3DQuality

/**
 *  Which quality the 3D map begins with. [GameSettings] says Balanced, which is right for a device nobody has measured.
 *
 *  Full is for those that are known to keep the rate of their display with it: the iPhone 16 Pro did in every view of the benchmark, with the GPU done after
 *  6 to 7 of 8.3 ms (docs/ios-port/Device-pass-1-performance.md). The Pro Max has the same chip and hardly more pixels, and those of the year after are quicker.
 *  All others are left alone until somebody has run the benchmark on them, which also offers the quality it recommends.
 */
object MapQualityByDevice {
    private val FULL = setOf(
        "iPhone17,1", "iPhone17,2", // 16 Pro, 16 Pro Max: A18 Pro
        "iPhone18,1", "iPhone18,2"  // 17 Pro, 17 Pro Max: A19 Pro
    )

    /** @param model As the device calls itself, `null` if it does not say */
    fun runsFull(model: String?) = model in FULL

    /**
     *  Once for each installation, also one from before there was such a rule. Whatever the player chooses afterwards stays.
     *  Somebody who had chosen Balanced before cannot be told from somebody who had never looked, and gets the better picture. Economy was chosen for a reason.
     *  @return whether anything has changed that has to be saved
     */
    fun decide(settings: GameSettings, model: String?): Boolean {
        if (settings.isMap3DQualityDecided) return false
        settings.isMap3DQualityDecided = true
        if (runsFull(model) && settings.map3dQuality == Map3DQuality.Balanced) settings.map3dQuality = Map3DQuality.Full
        return true
    }
}
