package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Lets tests look into the models of world wonders made in Blender */
object MonumentProbe {
    /** @param triangles From close by and at the usual distance, when finished. @param atStage The same from close by at each stage of its building. @param isSound Nothing asks for what is not there */
    class Found(val triangles: List<Int>, val atStage: List<Int>, val isSound: Boolean, val smallBytes: Long, val largeBytes: Long, val hasUnfinished: Boolean)

    fun look(name: String): Found? {
        val model = Monument.of(name) ?: return null
        val levels = List(Monument.LEVELS) { model.level(it) }
        fun count(level: Monument.Level, stage: Int) = level.parts.filter { stage in it.from..it.to }.sumOf { it.count }
        return Found(
            levels.map { count(it, Monument.DONE) }, (1..Monument.DONE).map { count(levels[0], it) },
            levels.all { level -> level.indices.all { (it.toInt() and 0xFFFF) < level.x.size } && level.parts.sumOf { it.count } == level.indices.size / 3 },
            model.pictures(512).sumOf { it.bytes }, model.pictures(1024).sumOf { it.bytes },
            (1 until Monument.DONE).all { Wonders.unfinished(name, it) != null } && Wonders.model(name) != null
        )
    }
}
