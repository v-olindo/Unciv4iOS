package com.unciv.app.desktop

import com.badlogic.gdx.Gdx
import com.unciv.UncivGame
import com.unciv.logic.files.UncivFiles
import com.unciv.logic.city.City
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.utils.Concurrency
import java.io.File

/**
 *  Puts the game into a wanted state for screenshots: loads a save, opens a city, changes its queue, gold or health, and measures how much of the
 *  window no panel covers. Only there when `scripts/ui-sim.sh` started the game. Reads commands, one per line, from a file at [path] and then deletes it.
 */
class SimDriver(path: String) {
    private val order = File(path)
    private var chosen: City? = null

    fun beforeFrame() {
        if (!order.exists()) return
        val lines = order.readLines()
        order.delete()
        for (line in lines) try { run(line.trim()) } catch (ex: Throwable) { println("SIMDRIVER $line: $ex"); ex.printStackTrace() }
        File(order.path + ".done").writeText("ok")
        Gdx.graphics.requestRendering()
    }

    private fun run(line: String) {
        val word = line.substringBefore(' ')
        val rest = line.substringAfter(' ', "")
        val game = UncivGame.Current
        if (word == "load") {
            val info = UncivFiles.gameInfoFromString(File(rest).readText())
            Concurrency.run { game.loadGame(info) }
            return
        }
        if (word == "set") {
            val (name, value) = rest.split(' ')
            val field = game.settings.javaClass.getDeclaredField(name).apply { isAccessible = true }
            field.set(game.settings, when (field.type) {
                Boolean::class.java -> value.toBoolean()
                Int::class.java -> value.toInt()
                Float::class.java -> value.toFloat()
                else -> value
            })
            return
        }
        if (word == "static") { // class field value
            val (cls, name, value) = rest.split(' ')
            val field = Class.forName(cls).getDeclaredField(name).apply { isAccessible = true }
            field.set(null, when (field.type) { Boolean::class.java -> value.toBoolean(); Int::class.java -> value.toInt(); else -> field.type.enumConstants?.first { it.toString() == value } ?: value })
            return
        }
        if (word == "mock") {
            Class.forName("com.unciv.ui.screens.cityscreen.phone.CityLayoutMockups").getDeclaredField("shown").set(null, rest.ifEmpty { null })
            return
        }
        if (word == "measure") {
            val stage = game.screen!!.stage
            val b = (stage.viewport as com.unciv.ui.screens.basescreen.SafeAreaViewport).drawingBounds
            val taken = Array(220) { BooleanArray(220) }
            for (actor in stage.actors) {
                val n = actor.javaClass.simpleName
                if (!actor.isVisible || n in setOf("StillView", "CityLand", "CityMapHolder", "ThemeBackdrop") || actor.width <= 0f || actor.width >= b.width && actor.height >= b.height) continue
                for (i in 0 until 220) for (k in 0 until 220) {
                    val x = b.x + (i + 0.5f) * b.width / 220; val y = b.y + (k + 0.5f) * b.height / 220
                    if (x >= actor.x && x < actor.x + actor.width && y >= actor.y && y < actor.y + actor.height) taken[i][k] = true
                }
            }
            println("SIMDRIVER $rest free ${100 - taken.sumOf { r -> r.count { it } } * 100 / (220 * 220)}%")
            return
        }
        val info = game.gameInfo!!
        val civ = info.getCurrentPlayerCivilization()
        val city = chosen?.takeIf { it.civ.gameInfo === info } ?: civ.getCapital()!!
        when (word) {
            "list" -> for (it in civ.cities) println("SIMDRIVER ${it.name} pop ${it.population.population} buildings ${it.cityConstructions.builtBuildings.size} queue ${it.cityConstructions.constructionQueue}")
            "city" -> { chosen = civ.cities.first { it.name == rest }; println("SIMDRIVER chose $rest") }
            "open" -> {
                while (game.screen !is WorldScreen) game.popScreen()
                game.pushScreen { CityScreen((game.worldScreen!!).selectedGameView.getCityView(city)) }
            }
            "gold" -> civ.addGold(rest.toInt() - civ.gold)
            "puppet" -> city.isPuppet = rest.toBoolean()
            "health" -> city.health = rest.toInt()
            "clear" -> city.cityConstructions.constructionQueue.clear()
            "queue" -> { for (it in rest.split(',')) city.cityConstructions.constructionQueue.add(it.trim()) }
            "progress" -> { val (n, p) = rest.split('='); city.cityConstructions.inProgressConstructions[n] = p.toInt() }
            "free" -> repeat(rest.toInt()) { city.workedTiles = city.workedTiles.drop(1).toHashSet() }
            "resist" -> city.setFlag(com.unciv.logic.city.CityFlags.Resistance, rest.toInt())
            "enemy" -> { // a hostile unit next to the city
                val enemy = info.getCivilization("Barbarians")
                for (tile in city.getCenterTile().neighbors.filter { it.isLand && it.militaryUnit == null && !it.isImpassible() }.take(rest.toInt()))
                    enemy.units.placeUnitNearTile(tile.position, "Catapult")
            }
        }
    }
}
