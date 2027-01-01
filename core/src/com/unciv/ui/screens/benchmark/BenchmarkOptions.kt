package com.unciv.ui.screens.benchmark

import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.utils.ScreenOrientation

/** What to run. See docs/ios-port/Benchmark.md for the words of [parse]. */
class BenchmarkOptions(
    /** Empty: only the one that is set in the options */
    val qualities: List<Map3DQuality> = emptyList(),
    /** Empty: all */
    val scenes: Set<String> = emptySet(),
    /** Of each camera path. The path stays the same, fewer frames take larger steps. */
    val frames: Int = USUAL_FRAMES,
    /** How far the game's clock goes on with each measured frame, however long it took */
    val stepMillis: Int = USUAL_STEP,
    /** Only where the game can turn the screen */
    val orientation: ScreenOrientation? = null,
    /** End the game when done, for scripts */
    val exits: Boolean = false,
    val shot: String? = null,
    /** The whole list so many times without restarting the game, to see what stays in memory */
    val rounds: Int = 1,
    /** Skips what is left of a replay after so many frames, where drawing is slow */
    val replayFrames: Int = Int.MAX_VALUE,
    /** Of [EnduranceScene] */
    val minutes: Int = EnduranceScene.USUAL_MINUTES
) {
    companion object {
        /** Five seconds at the 30 frames per second of the iOS build */
        const val USUAL_FRAMES = 150
        const val USUAL_STEP = 33
        val ALL = listOf(Map3DQuality.Economy, Map3DQuality.Balanced, Map3DQuality.Full)

        /**
         *  Words separated by commas: `all`, `economy`, `balanced`, `full`, `portrait`, `landscape`, `exit`, `scenes=early+late`, `frames=60`, `step=50`, `rounds=2` or `repeat=2`, `minutes=5`.
         *  Unknown ones are ignored: whoever starts it on a phone cannot see an error message.
         */
        fun parse(text: String): BenchmarkOptions {
            val words = text.split(',', ' ', '\n').map { it.trim() }.filter { it.isNotEmpty() }
            fun value(name: String) = words.firstOrNull { it.startsWith("$name=") }?.substringAfter('=')
            fun has(word: String) = words.any { it.equals(word, ignoreCase = true) }
            return BenchmarkOptions(
                if (has("all")) ALL else ALL.filter { has(it.name) },
                value("scenes")?.split('+')?.toSet() ?: emptySet(),
                (value("frames")?.toIntOrNull() ?: USUAL_FRAMES).coerceIn(10, 10000),
                (value("step")?.toIntOrNull() ?: USUAL_STEP).coerceIn(5, 50),
                if (has("portrait")) ScreenOrientation.Portrait else if (has("landscape")) ScreenOrientation.Landscape else null,
                has("exit"),
                value("shot"),
                ((value("rounds") ?: value("repeat"))?.toIntOrNull() ?: 1).coerceIn(1, 30),
                value("replay")?.toIntOrNull()?.coerceAtLeast(1) ?: Int.MAX_VALUE,
                (value("minutes")?.toIntOrNull() ?: EnduranceScene.USUAL_MINUTES).coerceIn(1, 60)
            )
        }
    }
}
