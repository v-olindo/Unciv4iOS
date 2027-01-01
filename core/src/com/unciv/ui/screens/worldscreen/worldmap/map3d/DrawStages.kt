package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  What the benchmark leaves out of the picture to find out what it costs, and what it saw while the picture was drawn. Never used in a game: then nothing is left out.
 */
object DrawStages {
    enum class Stage(val label: String) {
        /** One colour instead of textures, water and light. Its triangles are still drawn. */
        GroundShading("ground in one colour"),
        /** The picture is copied to the screen as it is */
        Smoothing("edges not smoothed"),
        /** Roads, fields and borders */
        Decals("no roads and borders"),
        /** Buildings, streets and rails in the same colours, but without relief, roughness and reflections */
        Materials("buildings without physical materials"),
        /** Trees, buildings, animals, smoke */
        Scenery("no trees and buildings"),
        Units("no units"),
        /** Half as many pixels each way, so a quarter of all */
        Size("a quarter of the pixels"),
        /** Buttons, names and flags. Left out by the benchmark itself. */
        Interface("no interface")
    }

    private val skipped = HashSet<Stage>()
    private var isAnySkipped = false
    /** How often the 3D picture is drawn and smoothed for one frame. More often than once, the GPU has too much to do to save power, and shows what it can. */
    var repeats = 1

    fun skips(stage: Stage) = isAnySkipped && stage in skipped

    fun use(stages: Collection<Stage>, repeats: Int) {
        skipped.clear()
        skipped.addAll(stages)
        isAnySkipped = skipped.isNotEmpty()
        this.repeats = repeats
    }

    fun reset() = use(emptyList(), 1)

    /** How long the last frame waited until the screen had a buffer free to draw into */
    @JvmField var windowWaitNanos = 0L
}
