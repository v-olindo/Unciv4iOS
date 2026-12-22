package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.unciv.models.metadata.GameSettings.Map3DQuality

/**
 *  Logs once per session and quality level how fast the 3D map runs on this device.
 *
 *  With rendering on demand most frames are apart because nothing needed drawing. So only the time between frames that directly follow each
 *  other counts: while a finger is on the map or units move. That time cannot be shorter than the frame rate limit of the platform allows.
 */
class PerformanceReport(private val log: (String) -> Unit = { Gdx.app.log("3D map", it) }) {
    private val reported = HashSet<Map3DQuality>()
    private var quality: Map3DQuality? = null
    private val intervals = FloatArray(FRAMES)
    private var count = 0
    private var cpuNanos = 0L
    private var wasBusy = false

    /**
     *  @param isBusy Whether the next frame will follow at once
     *  @param isBuilding Leaves out frames that spent their time on building the scene
     *  @param drawNanos Time until all 3D drawing was handed to the driver, which may include waiting for it
     */
    fun addFrame(isBusy: Boolean, isBuilding: Boolean, drawNanos: Long, quality: Map3DQuality, stats: Any, interval: Float = Gdx.graphics.deltaTime) {
        if (quality in reported) return
        if (quality != this.quality) {
            this.quality = quality
            count = 0
            cpuNanos = 0
            wasBusy = false
        }
        val counts = wasBusy && isBusy && !isBuilding
        wasBusy = isBusy
        if (!counts) return
        intervals[count++] = interval
        cpuNanos += drawNanos
        if (count < FRAMES) return
        reported.add(quality)
        intervals.sort()
        log("quality $quality: ${millis(intervals.average().toFloat())} ms between frames on average, " +
            "${millis(intervals[FRAMES * 95 / 100])} ms at worst in 95%, ${millis(cpuNanos / 1e9f / FRAMES)} ms to issue the 3D drawing. " +
            "Screen ${Gdx.graphics.backBufferWidth}x${Gdx.graphics.backBufferHeight}. Last frame: $stats")
    }

    private fun millis(seconds: Float) = (seconds * 10000).toInt() / 10f

    companion object {
        const val FRAMES = 90
    }
}
