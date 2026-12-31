package com.unciv.ui.screens.benchmark

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.unciv.UncivGame

/**
 *  What only the platform can tell the benchmark. Everything may be unknown (`null`): then it is missing from the results, and nothing else changes.
 *  Launchers put their own in [current] before the game starts.
 */
open class BenchmarkProbe {
    /** What to run right after the start, see [BenchmarkOptions.parse]; `null` for a normal start. The same every time it is asked. */
    open fun launchRequest(): String? = null

    /** The git commit the game was built from */
    open val commit: String? = null
    open val buildDate: String? = null

    /** What stays the same for a whole run, by name: model, version of the system, screen */
    open fun device(): Map<String, String> = emptyMap()

    /** Nominal, Fair, Serious or Critical */
    open fun thermalState(): String? = null
    /** 0 to 100 */
    open fun batteryPercent(): Int? = null
    open fun batteryState(): String? = null
    /** All memory the system counts against the app, not only Java's */
    open fun footprintBytes(): Long? = null
    /** What else is known about Java's collector, by name. Totals since the start of the game. */
    open fun collector(): Map<String, Number> = emptyMap()
    /** Bytes that Java objects have been made of since the start: by this thread or, where the platform cannot tell them apart, by all. Asked twice in each measured frame. */
    open fun allocatedBytes(): Long? = null
    /** How much more it may take before the system ends it */
    open fun availableBytes(): Long? = null

    /** Where results go, and where a file called [START_FILE] starts a run */
    open fun folder(): FileHandle = UncivGame.Current.files.getLocalFile("Benchmarks")

    companion object {
        var current = BenchmarkProbe()

        /** A file with this name in [folder] starts a run with the next start of the game, once. It may contain options. */
        const val START_FILE = "start.txt"

        /** A failing question to the system must never end a run */
        inline fun <T> ask(question: BenchmarkProbe.() -> T?): T? = try { current.question() } catch (ex: Throwable) {
            Gdx.app?.error("Benchmark", "The system does not answer", ex)
            null
        }
    }
}
