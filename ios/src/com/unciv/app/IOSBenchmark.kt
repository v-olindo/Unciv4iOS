package com.unciv.app

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.backends.iosrobovm.custom.HWMachine
import com.badlogic.gdx.files.FileHandle
import com.unciv.ui.screens.benchmark.BenchmarkProbe
import com.unciv.utils.GpuHints
import com.unciv.utils.NoveltyGuard
import org.robovm.apple.foundation.NSBundle
import org.robovm.apple.foundation.NSProcessInfo
import org.robovm.apple.uikit.UIDevice
import org.robovm.apple.uikit.UIScreen
import org.robovm.rt.GC
import java.io.File

/** What the benchmark wants to know about an iPhone. See docs/ios-port/Benchmark.md. */
class IOSBenchmark : BenchmarkProbe() {
    /** Launched with `--benchmark` or `--benchmark=<options>`, by simctl, devicectl or Gradle */
    override fun launchRequest() = NSProcessInfo.getSharedProcessInfo().arguments
        .firstOrNull { it == ARGUMENT || it.startsWith("$ARGUMENT=") }?.substringAfter('=', "")

    override val commit = IOSSourceRevision.COMMIT
    override val buildDate = IOSSourceRevision.BUILT

    override fun device(): Map<String, String> {
        val facts = LinkedHashMap<String, String>()
        // One by one, so that a question that fails takes no other with it
        fun note(name: String, answer: () -> Any?) { ask { answer()?.toString() }?.let { facts[name] = it } }
        val process = NSProcessInfo.getSharedProcessInfo()
        // The simulator says what it runs on, and only its environment says what it plays
        note("model") { process.environment["SIMULATOR_MODEL_IDENTIFIER"]?.let { "Simulator of $it" } ?: HWMachine.getMachineString() }
        note("ios") { UIDevice.getCurrentDevice().systemVersion }
        note("memoryMB") { process.physicalMemory / 1048576 }
        // Compiled ahead of time, so all of the game's code is in there
        note("executableMB") { File(NSBundle.getMainBundle().executablePath).length() / 1048576 }
        note("nativePixels") { UIScreen.getMainScreen().nativeBounds.let { "${it.width.toInt()}x${it.height.toInt()}" } }
        note("scale") { UIScreen.getMainScreen().scale }
        note("nativeScale") { UIScreen.getMainScreen().nativeScale }
        note("refreshRate") { UIScreen.getMainScreen().maximumFramesPerSecond }
        note("framesPerSecondLimit") { if (IOSNovelties.guard.isOff(NoveltyGuard.Novelty.Screen)) 60 else IOSLauncher.FRAMES_PER_SECOND }
        note("offSinceCrash") { IOSNovelties.guard.allOff().joinToString().ifEmpty { "nothing" } }
        note("vertexArrays") { GpuHints.current.hasVertexArrays }
        ask { UIDevice.getCurrentDevice().isBatteryMonitoringEnabled = true }
        return facts
    }

    override fun thermalState(): String? = NSProcessInfo.getSharedProcessInfo().thermalState?.name
    // -1 in the simulator
    override fun batteryPercent() = (UIDevice.getCurrentDevice().batteryLevel * 100).toInt().takeIf { it >= 0 }
    override fun batteryState(): String? = UIDevice.getCurrentDevice().batteryState?.name

    override fun footprintBytes() = IOSMemory.footprint().takeIf { it > 0 }
    override fun availableBytes() = IOSMemory.available().takeIf { it > 0 }

    override fun allocatedBytes(): Long? = GC.getTotalBytes()

    override fun collector(): Map<String, Number> = mapOf(
        "allocatedMB" to GC.getTotalBytes() / 1048576,
        "collections" to GC.getCount(),
        // Given back to the system, and not part of heapTakenMB
        "heapUnmappedMB" to GC.getUnmappedBytes() / 1048576,
        "freeSpaceDivisor" to GC.getFreeSpaceDivisor()
    )

    /** In Documents, which the Files app and a computer can see (UIFileSharingEnabled in Info.plist.xml) */
    override fun folder(): FileHandle = Gdx.files.external("Benchmarks")

    private companion object {
        const val ARGUMENT = "--benchmark"
    }
}
