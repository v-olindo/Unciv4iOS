package com.unciv.ui.screens.benchmark

import com.unciv.UncivGame
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.ui.screens.worldscreen.WorldScreen
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

/**
 *  Whether it stays fast: plays a late game on a huge map for as long as is asked for, as a player would, in real time and at the pace of the game. Goes over the map,
 *  out and in again, selects units, looks at a city, rests a while, ends the turn, and all of that again. For each minute it writes down how fast it was, what
 *  processor and GPU did, and how warm the phone was.
 *
 *  Only runs when asked for, with `scenes=endurance` or from Options > Advanced > "Full benchmark". It has no budget.
 */
internal class EnduranceScene(private val scenes: BenchmarkScenes, private val run: BenchmarkRun, private val game: UncivGame) {
    private lateinit var result: SceneResult
    private val begun by lazy { System.nanoTime() }
    private fun seconds() = (System.nanoTime() - begun) / 1e9f

    private var minute = 0
    private var frames = FrameTimes()

    suspend fun Steps.play(quality: Map3DQuality, minutes: Int) {
        result = run.begin(ID, "Endurance, $minutes minutes", quality)
        var world: WorldScreen? = scenes.run { open(result) { load("late-game") } }
        if (world != null) {
            result.facts["civilizations"] = world.gameInfo.civilizations.count { it.isAlive() && !it.isBarbarian }.toString()
            result.facts["tiles"] = world.gameInfo.tileMap.values.size.toString()
        }
        run.isNatural = true
        run.isFree = true
        seconds()
        noteMinute("at the start")
        startMinute()
        try {
            while (world != null && seconds() < minutes * 60 && result.error == null) world = round(world, minutes)
        } finally {
            run.recorder = null
            run.isFree = false
            run.isNatural = false
        }
        if (world == null && result.error == null) result.error = "A turn did not end"
        run.end(result)
    }

    /** @return the screen of the next turn */
    private suspend fun Steps.round(world: WorldScreen, minutes: Int): WorldScreen? {
        val home = scenes.centerOf(world)
        val civ = world.gameInfo.getCurrentPlayerCivilization()
        during(world, 8f) { scenes.look(world, home, -14 + 28 * it, 1f) }
        during(world, 4f) { scenes.look(world, home, 14f, 0.25f.pow(it)) }
        during(world, 6f) { scenes.look(world, home, 14 - 28 * it, 0.25f) }
        val city: Tile = civ.cities.maxByOrNull { it.population.population }?.getCenterTile() ?: home
        during(world, 4f) { scenes.look(world, city, 0f, 0.25f * 10f.pow(it)) }
        during(world, 5f) {}
        val units = civ.units.getCivUnits().toList()
        for (i in 0 until min(5, units.size)) {
            // As a tap does: it goes there and is selected
            world.mapHolder.setCenterPosition(units[(minute * 5 + i) % units.size].getTile().position)
            during(world, 1.5f) {}
        }
        // Nobody plays without a pause
        during(world, 10f) {}
        if (seconds() >= minutes * 60) return world
        // Its frames are counted apart, as `whileWaiting` and `replay`, and those of the last turn stay
        val next = scenes.run { endTurn(result, world, home.position, hasStrike = false) }
        run.recorder = frames
        return next
    }

    private suspend fun Steps.during(world: WorldScreen, length: Float, move: (Float) -> Unit) {
        val start = seconds()
        run.recorder = frames
        while (seconds() - start < length) {
            move((seconds() - start) / length)
            yield(Unit)
            scenes.tidy(world)
            if (seconds() >= (minute + 1) * 60) {
                noteMinute("minute ${minute + 1}")
                // A turn may take longer than one
                minute = max(minute + 1, (seconds() / 60).toInt())
                startMinute()
            }
        }
    }

    private fun startMinute() {
        frames = FrameTimes()
        run.recorder = frames
    }

    private fun noteMinute(name: String) {
        val facts = ArrayList<String>()
        if (frames.count > 0) {
            // Most seconds have hundreds of frames, so a stall of the computers' turn hardly shows in the average, but in the longest
            facts.add("${(frames.count / frames.totalSeconds).toInt()} fps")
            facts.add("from frame to frame ${tenths(frames.intervalAt(0.5f))} / ${tenths(frames.intervalAt(0.95f))} / ${tenths(frames.intervalAt(0.99f))} ms")
            facts.add("processor ${tenths(frames.processorAt(0.5f))} / ${tenths(frames.processorAt(0.95f))}")
            frames.gpuAt(0.5f)?.let { facts.add("GPU ${tenths(it)} / ${tenths(frames.gpuAt(0.95f)!!)}") }
            result.frames[name] = frames
        }
        BenchmarkProbe.ask { thermalState() }?.let { facts.add("thermal state $it") }
        BenchmarkProbe.ask { batteryPercent() }?.let { facts.add("battery $it%") }
        BenchmarkProbe.ask { footprintBytes() }?.let { facts.add("${BenchmarkRun.megabytes(it).toInt()} MB") }
        game.gameInfo?.let { facts.add("turn ${it.turns}") }
        result.facts[name] = facts.joinToString(", ")
        run.save()
    }

    private fun tenths(value: Float) = BenchmarkReport.tenths(value)

    companion object {
        const val ID = "endurance"
        const val USUAL_MINUTES = 10
    }
}
