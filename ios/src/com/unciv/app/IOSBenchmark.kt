package com.unciv.app

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.backends.iosrobovm.custom.HWMachine
import com.badlogic.gdx.files.FileHandle
import com.unciv.ui.screens.benchmark.BenchmarkProbe
import org.robovm.apple.foundation.NSProcessInfo
import org.robovm.apple.uikit.UIDevice
import org.robovm.apple.uikit.UIScreen

/** What the benchmark wants to know about an iPhone. See docs/ios-port/Benchmark.md. */
class IOSBenchmark : BenchmarkProbe() {
    /** Launched with `--benchmark` or `--benchmark=<options>`, by simctl, devicectl or Gradle */
    override fun launchRequest() = NSProcessInfo.getSharedProcessInfo().arguments
        .firstOrNull { it == ARGUMENT || it.startsWith("$ARGUMENT=") }?.substringAfter('=', "")

    override val commit = IOSSourceRevision.COMMIT
    override val buildDate = IOSSourceRevision.BUILT

    override fun device(): Map<String, String> {
        val device = UIDevice.getCurrentDevice()
        device.isBatteryMonitoringEnabled = true
        val screen = UIScreen.getMainScreen()
        val process = NSProcessInfo.getSharedProcessInfo()
        // The simulator says what it runs on, and only its environment says what it plays
        val simulated = process.environment["SIMULATOR_MODEL_IDENTIFIER"]?.toString()
        return linkedMapOf(
            "model" to (if (simulated == null) HWMachine.getMachineString() else "Simulator of $simulated"),
            "ios" to device.systemVersion,
            "memoryMB" to (process.physicalMemory / 1048576).toString(),
            "nativePixels" to "${screen.nativeBounds.width.toInt()}x${screen.nativeBounds.height.toInt()}",
            "scale" to screen.scale.toString(),
            "nativeScale" to screen.nativeScale.toString(),
            "refreshRate" to screen.maximumFramesPerSecond.toString(),
            "framesPerSecondLimit" to IOSLauncher.FRAMES_PER_SECOND.toString()
        )
    }

    override fun thermalState(): String? = NSProcessInfo.getSharedProcessInfo().thermalState?.name
    // -1 in the simulator
    override fun batteryPercent() = (UIDevice.getCurrentDevice().batteryLevel * 100).toInt().takeIf { it >= 0 }
    override fun batteryState(): String? = UIDevice.getCurrentDevice().batteryState?.name
    override fun footprintBytes() = IOSMemory.footprint().takeIf { it > 0 }
    override fun availableBytes() = IOSMemory.available().takeIf { it > 0 }

    /** In Documents, which the Files app and a computer can see (UIFileSharingEnabled in Info.plist.xml) */
    override fun folder(): FileHandle = Gdx.files.external("Benchmarks")

    private companion object {
        const val ARGUMENT = "--benchmark"
    }
}
