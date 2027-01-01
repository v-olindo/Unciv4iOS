package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.Constants
import com.unciv.logic.battle.CityCombatant
import com.unciv.logic.city.CityFlags
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.unciv.logic.trade.Trade
import com.unciv.logic.trade.TradeOffer
import com.unciv.logic.trade.TradeOfferType
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PlayerType
import com.unciv.logic.files.UncivFiles
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.Player
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 *  Not a test: writes a save with cities, wonders and improvements laid out as a small text file says, for looking at the 3D map.
 *
 *  `SHOWCASE_SPEC=spec.txt SHOWCASE_OUT=android/assets/SaveFiles/Autosave ./gradlew :tests:test --tests '*ShowcaseMaker*'`
 *  (absolute paths). One thing per line, places as column and row from the middle of the map:
 *
 *      size 24 18 Grassland
 *      terrain 1 2 Coast             (then features, natural wonder)
 *      river 1 2 b                   (b, l, r: bottom, bottom left, bottom right)
 *      city 0 0 Rome 12 1 Walls, Temple, The Pyramids     (nation, or nation:name of the city, population, era 0-8, buildings)
 *      claim 0 0 2                    (all land up to this far from the city there belongs to it)
 *      land 3 2 Farm Wheat           (improvement or -, resource or -, then road, rail, torn (up by enemies), pillaged; _ stands for a blank)
 *      land 3 3 Mine - building 2    (not finished yet: turns that are left; "laying 2": a road; after "pillaged": in repair)
 *      unit 0 1 Rome Warrior
 *      state 0 0 health=60 resisting festive puppet razed founder=Greece work=The_Great_Library done=70    (of a city; health in percent, done in production or, with a %, as part of it)
 *      trade Rome China              (one sends the other a luxury for gold)
 *      war Rome China
 *      player Rome                   (instead of a spectator)
 *      war Rome China
 */
@RunWith(GdxTestRunner::class)
class ShowcaseMaker {
    @Test
    fun make() {
        val spec = System.getenv("SHOWCASE_SPEC")
        assumeTrue(spec != null)
        val lines = File(spec!!).readLines().map { it.substringBefore('#').trim() }.filter { it.isNotEmpty() }.map { it.split(Regex("\\s+")) }
        val game = TestGame()
        val size = lines.first { it[0] == "size" }
        game.makeRectangularMap(size[2].toInt(), size[1].toInt())
        val map = game.tileMap
        map.mapParameters.apply {
            shape = MapShape.rectangular
            mapSize = MapSize(size[1].toInt(), size[2].toInt())
            type = "Perlin"
        }
        for (tile in map.values) tile.baseTerrain = size[3]
        map.setTransients(game.ruleset)
        fun tileAt(line: List<String>): Tile? = map.values.firstOrNull { it.getColumn() == line[1].toInt() && it.getRow() == line[2].toInt() }
        for (line in lines) if (line[0] == "terrain") tileAt(line)?.run {
            baseTerrain = line[3]
            for (feature in line.drop(4).map { it.replace('_', ' ') }) if (game.ruleset.terrains[feature]!!.type.name == "NaturalWonder") naturalWonder = feature else addTerrainFeature(feature)
        }
        for (line in lines) if (line[0] == "river") tileAt(line)?.run {
            if ('b' in line[3]) hasBottomRiver = true
            if ('l' in line[3]) hasBottomLeftRiver = true
            if ('r' in line[3]) hasBottomRightRiver = true
        }
        map.setTransients(game.ruleset)

        val civs = LinkedHashMap<String, Civilization>()
        val watcher = game.addCiv(game.ruleset.nations[Constants.spectator]!!, isPlayer = true)
        fun civ(name: String) = civs.getOrPut(name) { game.addCiv(game.ruleset.nations[name.replace('_', ' ')]!!) }
        for (line in lines) if (line[0] == "city") {
            val owner = civ(line[3].substringBefore(':'))
            val era = game.ruleset.eras.values.first { it.eraNumber == line[5].toInt() }.name
            // Up to one technology of the era wanted
            for (tech in game.ruleset.technologies.values) if (game.ruleset.eras[tech.era()]!!.eraNumber < line[5].toInt()) if (!owner.tech.isResearched(tech.name)) owner.tech.addTechnology(tech.name, false)
            game.ruleset.technologies.values.first { it.era() == era }.let { if (!owner.tech.isResearched(it.name)) owner.tech.addTechnology(it.name, false) }
            val city = game.addCity(owner, tileAt(line)!!, initialPopulation = line[4].toInt())
            if (':' in line[3]) city.name = line[3].substringAfter(':').replace('_', ' ')
            for (building in line.drop(6).joinToString(" ").split(",").map { it.trim() }) if (building.isNotEmpty()) city.cityConstructions.addBuilding(building)
        }
        for (line in lines) if (line[0] == "state") tileAt(line)!!.getCity()!!.run {
            fun value(name: String) = line.firstOrNull { it.startsWith("$name=") }?.substringAfter('=')?.replace('_', ' ')
            value("health")?.let { health = CityCombatant(this).getMaxHealth() * it.toInt() / 100 }
            if ("resisting" in line) setFlag(CityFlags.Resistance, 10)
            if ("festive" in line) setFlag(CityFlags.WeLoveTheKing, 10)
            isPuppet = "puppet" in line
            isBeingRazed = "razed" in line
            value("founder")?.let { foundingCivObject = civ(it) }
            value("work")?.let {
                cityConstructions.constructionQueue.clear()
                cityConstructions.constructionQueue.add(it)
                cityConstructions.inProgressConstructions[it] = (value("done") ?: "20").let { done ->
                    if (done.endsWith("%")) done.dropLast(1).toInt() * game.ruleset.buildings[it]!!.let { wonder -> if (wonder.cost > 0) wonder.cost else game.ruleset.technologies[wonder.requiredTech]!!.column!!.wonderCost } / 100 else done.toInt()
                }
            }
        }
        for (line in lines) if (line[0] == "claim") tileAt(line)?.run {
            val city = getCity()!!
            for (tile in getTilesInDistance(line[3].toInt())) if (tile.getOwner() == null) city.expansion.takeOwnership(tile)
        }
        for (line in lines) if (line[0] == "land") tileAt(line)?.run {
            if (line[4] != "-") { setTileResource(line[4].replace("_", " ")); resourceAmount = 2 }
            if (line[3] != "-") improvement = line[3].replace('_', ' ')
            if ("road" in line) roadStatus = RoadStatus.Road
            if ("rail" in line) roadStatus = RoadStatus.Railroad
            if ("pillaged" in line) improvementIsPillaged = true
            if ("laying" in line) queueImprovement("Road", line[line.indexOf("laying") + 1].toInt())
            if ("torn" in line) roadIsPillaged = true
            // Followed by the turns that are left: "half built" things
            if ("building" in line) {
                val name = if (improvementIsPillaged) Constants.repair else improvement!!
                if (!improvementIsPillaged) improvement = null
                queueImprovement(name, line[line.indexOf("building") + 1].toInt())
            }
        }
        for (line in lines) if (line[0] == "unit") game.addUnit(line[4].replace('_', ' '), civ(line[3]), tileAt(line)!!)
        for (tile in map.values) for (civ in game.gameInfo.civilizations) tile.setExplored(civ, true)
        for (first in civs.values) for (second in civs.values) if (first != second && !first.knows(second)) first.diplomacyFunctions.makeCivilizationsMeet(second)

        for (line in lines) if (line[0] == "war") civ(line[1]).getDiplomacyManager(civ(line[2]))!!.declareWar()
        for (line in lines) if (line[0] == "trade") civ(line[1]).getDiplomacyManager(civ(line[2]))!!.run {
            val trade = Trade().apply {
                ourOffers.add(TradeOffer("Silk", TradeOfferType.Luxury_Resource, duration = 30))
                theirOffers.add(TradeOffer("Gold per turn", TradeOfferType.Gold_Per_Turn, 5, 30))
            }
            diplomaticStatus = DiplomaticStatus.Peace
            otherCivDiplomacy().diplomaticStatus = DiplomaticStatus.Peace
            trades.add(trade)
            otherCivDiplomacy().trades.add(trade.reverse())
        }

        for (line in lines) if (line[0] == "war") civ(line[1]).getDiplomacyManager(civ(line[2]))!!.declareWar()

        val info = game.gameInfo
        info.currentPlayer = watcher.civID
        info.currentPlayerCiv = watcher
        info.gameParameters.players = arrayListOf(Player(Constants.spectator, PlayerType.Human)).apply { for (civ in civs.values) add(Player(civ.nation.name, PlayerType.AI)) }
        lines.firstOrNull { it[0] == "player" }?.let { line ->
            val player = civ(line[1])
            player.playerType = PlayerType.Human
            watcher.playerType = PlayerType.AI
            info.currentPlayer = player.civID
            info.currentPlayerCiv = player
            info.gameParameters.players = arrayListOf(Player(player.nation.name, PlayerType.Human)).apply { for (civ in civs.values) if (civ != player) add(Player(civ.nation.name, PlayerType.AI)) }
        }
        val out = File(System.getenv("SHOWCASE_OUT"))
        out.parentFile.mkdirs()
        out.writeText(UncivFiles.gameInfoToString(info))
    }
}
