package com.unciv.utils

import com.unciv.models.metadata.GameSettings
import com.unciv.models.translations.tr

enum class ScreenOrientation(val description: String)  {
    Landscape("Landscape (fixed)"),
    Portrait("Portrait (fixed)"),
    Auto("Auto (sensor adjusted)");

    override fun toString(): String {
        return description.tr()
    }
}

interface ScreenMode {
    fun getId(): Int
    fun hasUserSelectableSize(): Boolean = false
}

data class SafeInsets(
    val left: Int = 0,
    val top: Int = 0,
    val right: Int = 0,
    val bottom: Int = 0
) {
    fun applyTo(width: Int, height: Int) = SafeArea(
        x = left,
        y = bottom,
        width = width - left - right,
        height = height - top - bottom
    )
}

data class SafeArea(
    val x: Int,
    val y: Int,
    val width: Int,
    val height: Int
)

interface PlatformDisplay {
    fun applySettings(settings: GameSettings) {}
    fun setScreenMode(id: Int, settings: GameSettings) {}
    fun getScreenModes(): Map<Int, ScreenMode> = hashMapOf()

    fun hasCutout(): Boolean = false
    fun setCutout(enabled: Boolean) {}

    fun hasOrientation(): Boolean = false
    fun setOrientation(orientation: ScreenOrientation) {}

    fun hasUserSelectableSize(id: Int): Boolean = false

    fun hasSystemUiVisibility(): Boolean = false
    fun setSystemUiVisibility(hide: Boolean) {}

    fun getSafeInsets() = SafeInsets()
    fun isEdgeToEdgeEnabled(): Boolean = false
    /** `true` on phone-sized screens, where the world screen HUD uses a more compact, touch-friendly layout */
    fun isPhoneSized(): Boolean = false
    /** iOS Low Power Mode: nothing should move on its own, see [com.unciv.models.metadata.GameSettings.isContinuousRenderingNow] */
    fun isLowPowerMode(): Boolean = false
}

object Display {
    lateinit var platform: PlatformDisplay

    fun applySettings(settings: GameSettings) = platform.applySettings(settings)

    fun hasOrientation() = platform.hasOrientation()
    fun setOrientation(orientation: ScreenOrientation) { platform.setOrientation(orientation) }

    fun hasCutout() = platform.hasCutout()
    fun setCutout(enabled: Boolean) { platform.setCutout(enabled) }

    fun getScreenModes() = platform.getScreenModes()
    fun setScreenMode(id: Int, settings: GameSettings) { platform.setScreenMode(id, settings) }

    fun hasUserSelectableSize(id: Int) = platform.hasUserSelectableSize(id)

    fun hasSystemUiVisibility() = platform.hasSystemUiVisibility()
    fun setSystemUiVisibility(hide: Boolean) = platform.setSystemUiVisibility(hide)

    fun getSafeInsets() = platform.getSafeInsets()
    fun isEdgeToEdgeEnabled() = platform.isEdgeToEdgeEnabled()
    // The skin asks this, and is also set up by tests that have no platform
    fun isPhoneSized() = ::platform.isInitialized && platform.isPhoneSized()
    fun isLowPowerMode() = ::platform.isInitialized && platform.isLowPowerMode()
    fun getSafeArea(width: Int, height: Int) = getSafeInsets().applyTo(width, height)
}
