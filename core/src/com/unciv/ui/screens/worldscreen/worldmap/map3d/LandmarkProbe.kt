package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Lets tests look into the models of natural wonders */
object LandmarkProbe {
    /** @param triangles From close by, at the usual distance, from high above. @param isSound No triangle asks for a vertex that is not there */
    class Found(val triangles: List<Int>, val vertices: List<Int>, val isSound: Boolean, val radius: Float, val top: Float, val plants: Int)

    fun look(name: String): Found? {
        val model = Landmark.of(name) ?: return null
        val levels = List(Landmark.LEVELS) { model.level(it) }
        for (i in levels.indices) model.forget(i)
        return Found(
            levels.map { it.indices.size / 3 }, levels.map { it.x.size },
            levels.all { level -> level.indices.all { (it.toInt() and 0xFFFF) < level.x.size } }, model.radius, model.top, model.plants.size
        )
    }

    fun heightAt(name: String, x: Float, z: Float) = Landmark.of(name)!!.heightAt(x, z)
}
