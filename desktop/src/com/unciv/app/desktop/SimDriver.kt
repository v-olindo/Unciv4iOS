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

    private val waiting = ArrayDeque<String>()
    private var pause = 0
    private var isLoading = false

    /** One order at a time, with some frames between them for the game to react */
    fun beforeFrame() {
        if (waiting.isEmpty() && pause == 0) {
            if (!order.exists()) return
            waiting += order.readLines()
            order.delete()
        }
        Gdx.graphics.requestRendering()
        if (isLoading) {
            if (UncivGame.Current.screen !is WorldScreen) return
            isLoading = false
            pause = 40 // The land is built over some frames
        }
        if (pause > 0) {
            if (--pause == 0 && waiting.isEmpty()) File(order.path + ".done").writeText("ok")
            return
        }
        val line = waiting.removeFirst().trim()
        try { run(line) } catch (ex: Throwable) { println("SIMDRIVER $line: $ex"); ex.printStackTrace() }
        pause = if (line.startsWith("wait ")) line.drop(5).toInt() else if (line == "open" || line.startsWith("click") || line.startsWith("tile")) 15 else 1
    }

    private fun run(line: String) {
        val word = line.substringBefore(' ')
        val rest = line.substringAfter(' ', "")
        val game = UncivGame.Current
        if (word == "load") {
            val info = UncivFiles.gameInfoFromString(File(rest).readText())
            while (game.screen is CityScreen) game.popScreen()
            if (game.screen is WorldScreen) game.goToMainMenu()
            Concurrency.run { game.loadGame(info) }
            isLoading = true
            return
        }
        if (word == "wait") return // that many frames, see above
        if (word == "options") {
            val world = game.worldScreen!!
            while (game.screen !is WorldScreen) game.popScreen()
            world.openOptionsPopup()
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
        if (word == "click") { // on the first visible label with this text, through the stage as a finger would
            val stage = game.screen!!.stage
            fun find(actor: com.badlogic.gdx.scenes.scene2d.Actor): com.badlogic.gdx.scenes.scene2d.Actor? = when {
                !actor.isVisible -> null
                actor is com.badlogic.gdx.scenes.scene2d.ui.Label && actor.text.toString().trim().let { if (rest.startsWith("~")) it.startsWith(rest.drop(1)) else it == rest } -> actor
                actor is com.badlogic.gdx.scenes.scene2d.Group -> actor.children.reversed().firstNotNullOfOrNull { find(it) }
                else -> null
            }
            val label = find(stage.root) ?: return println("SIMDRIVER no \"$rest\"")
            val at = stage.stageToScreenCoordinates(label.localToStageCoordinates(com.badlogic.gdx.math.Vector2(label.width / 2, label.height / 2)))
            stage.touchDown(at.x.toInt(), at.y.toInt(), 0, 0)
            stage.touchUp(at.x.toInt(), at.y.toInt(), 0, 0)
            return
        }
        if (word == "tile") { // taps the nth tile in some state, e.g. "tile WORKABLE 2"
            val screen = game.screen as CityScreen
            val groups = CityScreen::class.java.getDeclaredField("tileGroups").apply { isAccessible = true }.get(screen) as List<*>
            val (state, n) = rest.split(' ').take(2)
            val of = groups.filterIsInstance<com.unciv.ui.components.tilegroups.CityTileGroup>().filter { it.tileState.name == state || state == "WORKED" && it.tileState.name == "WORKABLE" && it.tileView.isWorked() }
            val group = of[n.toInt()]
            val land = screen.stage.actors.first { it.javaClass.simpleName == "CityLand" }
            val find = land.javaClass.declaredMethods.first { it.name == "find" && it.parameterCount == 3 }.apply { isAccessible = true }
            val at = screen.stage.stageToScreenCoordinates((find.invoke(land, game.gameInfo!!.tileMap[group.tileView.position()], 0f, 0f) as com.badlogic.gdx.math.Vector2).cpy())
            repeat(rest.split(' ').getOrNull(2)?.toInt() ?: 1) {
                screen.stage.touchDown(at.x.toInt(), at.y.toInt(), 0, 0)
                screen.stage.touchUp(at.x.toInt(), at.y.toInt(), 0, 0)
            }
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
            stage.actors.firstOrNull { it.javaClass.simpleName == "CityLand" && it.isVisible }?.let {
                val width = it.javaClass.getDeclaredMethod("getTileWidth").apply { isAccessible = true }.invoke(it) as Float * 874f.let { w -> if (b.width > b.height) w else 402f } / b.width
                println("SIMDRIVER $rest tiles ${"%.0f x %.0f".format(width * 0.75f, width * 0.866f * 0.9f)} pt apart")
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
                // As after leaving the cities
                val layout = Class.forName("com.unciv.ui.screens.cityscreen.phone.PhoneCityLayout")
                layout.getDeclaredField("drawer").apply { isAccessible = true }.set(null, null)
                layout.getDeclaredField("mode").apply { isAccessible = true }.set(null, com.unciv.ui.screens.cityscreen.phone.TileMode.None)
                game.pushScreen { CityScreen((game.worldScreen!!).selectedGameView.getCityView(city)) }
            }
            "fort" -> { // a building that needs a tile, as some mods have
                val building = info.ruleset.buildings[rest]!!
                var type: Class<*>? = building.javaClass
                while (type != null) {
                    type.declaredFields.firstOrNull { it.name == "improvementToCreate\$delegate" }?.apply { isAccessible = true }?.set(building, lazyOf("Farm"))
                    type = type.superclass
                }
            }
            "foreign" -> { // what a spy sees
                info.gameParameters.espionageEnabled = true
                while (game.screen !is WorldScreen) game.popScreen()
                game.pushScreen { CityScreen((game.worldScreen!!).selectedGameView.getCityView(info.getCities().first { it.civ != civ && it.civ.isMajorCiv() && civ.hasExplored(it.getCenterTile()) })) }
            }
            "state" -> println("SIMDRIVER ${city.name} worked ${city.workedTiles.size} locked ${city.lockedTiles.size} specialists ${city.population.getNewSpecialists()} manual ${city.manualSpecialists} focus ${city.getCityFocus()} avoid ${city.avoidGrowth} puppet ${city.isPuppet} razed ${city.isBeingRazed} sold ${city.hasSoldBuildingThisTurn}")
            "queued" -> println("SIMDRIVER queue ${city.cityConstructions.constructionQueue} gold ${civ.gold} built ${city.cityConstructions.builtBuildings.size} tiles ${city.tiles.size}")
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
