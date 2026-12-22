package com.unciv.ui.screens.worldscreen.worldmap.map3d.benchmark

import com.unciv.logic.GameInfo
import com.unciv.logic.GameStarter
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.civilization.PlayerType
import com.unciv.logic.map.HexCoord
import com.unciv.logic.map.MapParameters
import com.unciv.logic.map.MapShape
import com.unciv.logic.map.MapSize
import com.unciv.logic.map.MapType
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.logic.map.tile.Tile
import com.unciv.models.metadata.GameParameters
import com.unciv.models.metadata.GameSetupInfo
import com.unciv.models.metadata.Player
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.sin

/**
 *  The small world the 3D benchmark flies over. Always the same, so that results of different devices and versions can be compared:
 *  a coast with a deep sea, a mountain range, woods, a desert and a cold north, five grown cities with their fields and roads, and two armies.
 */
class BenchmarkWorld {
    val game: GameInfo
    /** Goes to meet [defender] */
    val attacker: MapUnit
    val defender: MapUnit
    val capital: Tile

    private val rome: Civilization
    private val egypt: Civilization

    init {
        val parameters = GameParameters().apply {
            players = arrayListOf(Player(ROME, PlayerType.Human), Player(EGYPT, PlayerType.AI))
            numberOfCityStates = 0
            noBarbarians = true
        }
        val map = MapParameters().apply {
            shape = MapShape.rectangular
            mapSize = MapSize(COLUMNS, ROWS)
            type = MapType.pangaea
            worldWrap = false
            seed = 3
        }
        game = GameStarter.startNewGame(GameSetupInfo(parameters, map), isRemembered = false)
        game.achievements = null
        game.gameId = GAME_ID
        rome = game.getCivilization(ROME)
        egypt = game.getCivilization(EGYPT)

        for (tile in game.tileMap.values) shape(tile)
        for ((column, row) in MOUNTAINS) tile(column, row).baseTerrain = "Mountain"
        tile(-3, 5).run { baseTerrain = "Mountain"; naturalWonder = "Mount Fuji" }
        game.tileMap.setTransients(game.ruleset, false)

        for (civ in listOf(rome, egypt))
            for (technology in game.ruleset.technologies.values)
                if (game.ruleset.eras[technology.era()]!!.eraNumber <= LAST_ERA && !civ.tech.isResearched(technology.name))
                    civ.tech.addTechnology(technology.name, false)
        if (!rome.knows(egypt)) rome.diplomacyFunctions.makeCivilizationsMeet(egypt)

        found(rome, 0, 0, 16, "Walls", WONDER, "Library", "Market")
        found(rome, 6, -2, 9, "Walls", "Library")
        found(rome, 3, -7, 7, "Granary")
        found(egypt, 7, 3, 11, "Walls", "Library")
        found(egypt, 12, -4, 6)
        capital = tile(0, 0)
        for (tile in game.tileMap.values) improve(tile)
        for ((name, column, row) in RESOURCES) tile(column, row).setTileResource(name)
        for (column in 0..12) tile(column, if (column < 7) -1 else -2).addRoad()
        for (row in -7..0) tile(3, row).addRoad()
        for (row in -2..3) tile(7, row).addRoad()

        for (tile in game.tileMap.values) tile.setExplored(rome, true)
        attacker = place(rome, "Swordsman", 2, -2)
        defender = place(egypt, "Spearman", 3, -2)
        for ((name, column, row) in ROMANS) place(rome, name, column, row)
        for ((name, column, row) in EGYPTIANS) place(egypt, name, column, row)

        for (civ in game.civilizations) {
            civ.popupAlerts.clear()
            civ.notifications.clear()
        }
        game.currentPlayer = ROME
    }

    private fun tileOrNull(column: Int, row: Int): Tile? {
        val latitude = 2 * row + (column and 1)
        return game.tileMap.getIfTileExistsOrNull((latitude - column) / 2, (latitude + column) / 2)
    }

    /** Counted from the middle of the map */
    fun tile(column: Int, row: Int) = tileOrNull(column, row)!!

    private fun shape(tile: Tile) {
        for (unit in tile.getUnits().toList()) unit.destroy(true)
        val column = tile.position.y - tile.position.x
        val latitude = tile.position.x + tile.position.y
        val z = latitude * 0.866f
        val x = column * 1.5f
        val shore = -3.2f - z * 0.45f + sin(z * 0.9f) * 1.1f
        val patches = sin(x * 0.7f + z * 0.4f)
        val clumps = sin(x * 1.9f - z * 1.3f)
        tile.naturalWonder = null
        tile.setTileResource(null as String?)
        tile.removeImprovement()
        tile.hasBottomRiver = false
        tile.hasBottomLeftRiver = false
        tile.hasBottomRightRiver = false
        tile.baseTerrain = when {
            x < shore - 5 -> "Ocean"
            x < shore -> "Coast"
            latitude > 16 -> "Snow"
            latitude > 12 -> "Tundra"
            latitude < -9 && x > 6 -> "Desert"
            patches > 0.4f -> "Plains"
            else -> "Grassland"
        }
        tile.setTerrainFeatures(when {
            x < shore -> emptyList()
            clumps > 0.82f -> listOf("Hill")
            tile.baseTerrain == "Desert" || tile.baseTerrain == "Snow" -> emptyList()
            clumps < -0.65f -> listOf(if (latitude < -5) "Jungle" else "Forest")
            else -> emptyList()
        })
    }

    private fun found(civ: Civilization, column: Int, row: Int, population: Int, vararg buildings: String) {
        val tile = tile(column, row)
        tile.setTerrainFeatures(emptyList())
        val city = civ.addCity(tile.position)
        city.population.setPopulation(population)
        for (building in buildings)
            if (!city.cityConstructions.isBuilt(building)) city.cityConstructions.addBuilding(building)
        // What a city has around it once it has grown
        for (near in tile.getTilesInDistance(2))
            if (near.getOwner() == null) city.expansion.takeOwnership(near)
    }

    private fun improve(tile: Tile) {
        val city = tile.owningCity ?: return
        if (tile.isWater || tile.isCityCenter() || tile.baseTerrain == "Mountain") return
        val choice = abs(tile.position.x * 7 + tile.position.y * 3) % 5
        val improvement = when {
            "Hill" in tile.terrainFeatures -> "Mine"
            "Forest" in tile.terrainFeatures -> if (choice < 2) "Lumber mill" else return
            tile.terrainFeatures.isNotEmpty() || choice == 4 -> return
            choice == 3 -> "Trading post"
            else -> "Farm"
        }
        tile.setImprovementBasic(improvement)
        city.civ.setLastSeenImprovement(tile.position, improvement)
        rome.setLastSeenImprovement(tile.position, improvement)
    }

    private fun Tile.addRoad() {
        if (isLand && baseTerrain != "Mountain") setRoadStatus(RoadStatus.Road, rome)
    }

    private fun place(civ: Civilization, name: String, column: Int, row: Int): MapUnit {
        val tile = tile(column, row)
        return game.tileMap.placeUnitNearTile(tile.position, name, civ)!!.apply { currentMovement = getMaxMovement().toFloat() }
    }

    companion object {
        /** Games with this id are never saved */
        const val GAME_ID = "3d3d3d3d-0000-4000-8000-000000000001"
        const val WONDER = "The Pyramids"
        private const val ROME = "Rome"
        private const val EGYPT = "Egypt"
        private const val COLUMNS = 30
        private const val ROWS = 20
        /** Renaissance */
        private const val LAST_ERA = 3

        private val MOUNTAINS = listOf(1 to 3, 2 to 3, 3 to 3, 4 to 2, 0 to 4, 3 to 4, -1 to 4, 5 to 4, 1 to 4, 9 to 6, 10 to 6, 11 to -8)
        /** With herds of animals to draw */
        private val RESOURCES = listOf(Triple("Cattle", 2, 1), Triple("Sheep", 5, 0), Triple("Horses", 4, -4), Triple("Deer", 8, -1), Triple("Wheat", -1, 1), Triple("Wine", 1, -4), Triple("Fish", -4, 0))
        private val ROMANS = listOf(
            Triple("Horseman", 2, -3), Triple("Archer", 1, -1), Triple("Catapult", 1, -2), Triple("Worker", 4, -1), Triple("Pikeman", 5, -3),
            Triple("Knight", 6, -4), Triple("Crossbowman", 7, -3), Triple("Worker", 2, -6), Triple("Swordsman", 1, 1), Triple("Settler", -1, 2),
            Triple("Trireme", -4, -1), Triple("Caravel", -6, 0), Triple("Work Boats", -4, 1), Triple("Warrior", 3, 0)
        )
        private val EGYPTIANS = listOf(
            Triple("War Chariot", 4, -2), Triple("Archer", 4, -3), Triple("Spearman", 6, 1), Triple("Longswordsman", 6, 2), Triple("Trebuchet", 8, 2),
            Triple("Worker", 9, 2), Triple("Musketman", 10, -3), Triple("Horseman", 9, 0)
        )
    }
}
