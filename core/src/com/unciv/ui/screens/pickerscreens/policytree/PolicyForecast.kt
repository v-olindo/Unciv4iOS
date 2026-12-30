package com.unciv.ui.screens.pickerscreens.policytree

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.logic.GameInfo
import com.unciv.logic.city.City
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.tile.Tile
import com.unciv.models.Counter
import com.unciv.models.ruleset.Policy
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.utils.Concurrency
import com.unciv.utils.launchOnGLThread
import kotlin.math.roundToInt

/**
 *  Adopting a policy makes every city assign its citizens anew, which can take one off a tile worth keeping.
 *  This tells what that move would do to the numbers in the top bar, apart from what the policy itself brings.
 *
 *  Tried out on a copy of the game: nothing is changed.
 */
class PolicyForecast private constructor(
    val yields: List<Change>,
    /** Cities whose citizens move and change those numbers by it */
    val moves: List<Move>
) {
    /** A number of the top bar as it is [now], and as it will be [after] adopting */
    class Change(val name: String, val now: Int, val after: Int)
    /** Names of what is left and what is worked instead */
    class Move(val city: String, val from: List<String>, val to: List<String>)

    companion object {
        /**
         *  Takes the copy, which is quick, and leaves the slow part to whoever calls what is returned: on any
         *  thread. Call on the thread that changes the game.
         */
        fun prepare(civ: Civilization, policy: Policy): () -> PolicyForecast {
            val copy = civ.gameInfo.clone()
            copy.achievements = null // nothing done here is achieved
            val civID = civ.civID
            val name = policy.name
            return { tryOut(copy, civID, name) }
        }

        private class Citizens(val tiles: HashSet<HexCoord>, val specialists: Counter<String>)

        private val numbers = listOf<Pair<String, (Civilization) -> Int>>(
            "Gold" to { civ -> civ.stats.statsForNextTurn.gold.roundToInt() },
            "Science" to { civ -> civ.stats.statsForNextTurn.science.roundToInt() },
            "Happiness" to { civ -> civ.getHappiness() },
            "Culture" to { civ -> civ.stats.statsForNextTurn.culture.roundToInt() },
            "Faith" to { civ -> civ.stats.statsForNextTurn.faith.roundToInt() },
        )

        private fun tryOut(game: GameInfo, civID: String, policyName: String): PolicyForecast {
            game.setTransients()
            val civ = game.getCivilization(civID)
            fun count(): List<Int> {
                civ.cache.updateCivResources()
                for (city in civ.cities) city.cityStats.update(updateCivStats = false)
                civ.updateStatsForNextTurn()
                return numbers.map { it.second(civ) }
            }
            fun citizensOf(city: City) = Citizens(HashSet(city.workedTiles),
                Counter<String>().apply { add(city.population.specialistAllocations) })
            fun put(city: City, citizens: Citizens) {
                city.workedTiles = HashSet(citizens.tiles)
                city.population.specialistAllocations.clear()
                city.population.specialistAllocations.add(citizens.specialists)
            }

            val now = count()
            val before = civ.cities.associate { it.id to citizensOf(it) }
            civ.policies.adopt(game.ruleset.policies[policyName]!!)
            val moved = civ.cities.filter { city ->
                val old = before[city.id] ?: return@filter false
                old.tiles != city.workedTiles || old.specialists != city.population.specialistAllocations
            }
            val assigned = moved.associate { it.id to citizensOf(it) }
            val after = count()
            // The same with everyone where they are today: the difference is the move's doing
            for (city in moved) put(city, before[city.id]!!)
            val unmoved = count()

            val yields = numbers.indices.filter { after[it] != unmoved[it] }
                .map { Change(numbers[it].first, now[it], after[it]) }
            if (yields.isEmpty()) return PolicyForecast(yields, emptyList())

            // Only the cities that have a part in it
            val moves = moved.mapNotNull { city ->
                val old = before[city.id]!!
                put(city, assigned[city.id]!!)
                val withMove = count()
                put(city, old)
                if (withMove == unmoved) return@mapNotNull null
                val new = assigned[city.id]!!
                Move(city.name,
                    namesOf(civ, (old.tiles - new.tiles).map { game.tileMap[it] }, old.specialists, new.specialists),
                    namesOf(civ, (new.tiles - old.tiles).map { game.tileMap[it] }, new.specialists, old.specialists))
            }
            return PolicyForecast(yields, moves)
        }

        private fun namesOf(civ: Civilization, tiles: List<Tile>, these: Counter<String>, those: Counter<String>): List<String> {
            val names = tiles.map { tile ->
                tile.naturalWonder
                    ?: tile.resource?.takeIf { civ.canSeeResource(tile.tileResource) }
                    ?: tile.getUnpillagedTileImprovement()?.name
                    ?: tile.lastTerrain.name
            }
            val specialists = these.filter { it.value > those[it.key] }.map { it.key }
            return names + specialists
        }

        private const val maxCities = 3

        /** Asks whether to adopt [policy], and says what the citizens would do about it as soon as that is known */
        fun confirm(screen: BaseScreen, civ: Civilization, policy: Policy, adopt: () -> Unit): Popup {
            val popup = Popup(screen.stage)
            popup.addGoodSizedLabel("Are you sure you want to adopt [${policy.name}]?").colspan(2).row()
            val note = Table()
            popup.add(note).colspan(2).row()
            popup.addCloseButton(Constants.cancel, KeyboardBinding.Cancel)
            popup.addOKButton("Adopt", KeyboardBinding.Confirm,
                BaseScreen.skin.get("positive", TextButton.TextButtonStyle::class.java), action = adopt)
            popup.equalizeLastTwoButtonWidths()
            popup.open(force = true)

            val tryOut = prepare(civ, policy)
            Concurrency.run("PolicyForecast") {
                // If it fails nothing is said, adopting works all the same
                val forecast = tryOut()
                if (forecast.yields.isEmpty()) return@run
                launchOnGLThread {
                    if (popup.stage == null) return@launchOnGLThread
                    forecast.addTo(note, screen.stage.width * 0.7f)
                    note.invalidateHierarchy()
                    Gdx.graphics.requestRendering()
                }
            }
            return popup
        }
    }

    private fun addTo(table: Table, width: Float) {
        fun line(text: String, color: Color = Color.WHITE, size: Int = 18) {
            val label = text.toLabel(color, size, hideIcons = true)
            label.wrap = true
            label.setAlignment(Align.center)
            table.add(label).width(width).padTop(4f).row()
        }
        table.padTop(8f)
        line("Citizens will move to other tiles:".tr(), Color.GOLD)
        for (move in moves.take(maxCities)) {
            val from = move.from.joinToString { it.tr(hideIcons = true) }
            val to = move.to.joinToString { it.tr(hideIcons = true) }
            line("${move.city.tr(hideIcons = true)}: $from → $to")
        }
        if (moves.size > maxCities) line("And in [${moves.size - maxCities}] more cities".tr())
        line(yields.joinToString("   ") { "${it.name.tr()} ${it.now.tr()} → ${it.after.tr()}" })
        line("Tiles you have locked stay worked.".tr(), Color.LIGHT_GRAY, 16)
    }
}
