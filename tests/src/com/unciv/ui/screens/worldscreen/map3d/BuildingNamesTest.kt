package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.unciv.logic.city.City
import com.unciv.logic.civilization.Civilization
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildingNames
import com.unciv.ui.screens.worldscreen.worldmap.map3d.BuildingPlace
import com.unciv.ui.screens.worldscreen.worldmap.map3d.CityProbe
import com.unciv.ui.screens.worldscreen.worldmap.map3d.HexGrid3D
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Projection
import com.unciv.ui.screens.worldscreen.worldmap.map3d.TerrainField
import com.unciv.view.GameView
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(GdxTestRunner::class)
class BuildingNamesTest {
    private val game = TestGame().apply { makeHexagonalMap(4) }
    private val owner = game.addCiv(game.ruleset.nations["Spain"]!!, isPlayer = true)
    private val city = game.addCity(owner, game.tileMap[0, 0], initialPopulation = 20).also { city ->
        for (name in listOf("Palace", "Library", "Public School", "Temple", "Market", "University", "Amphitheater", "The Great Library", "Hanging Gardens"))
            if (!city.cityConstructions.isBuilt(name)) city.cityConstructions.addBuilding(name)
    }

    private fun view(city: City, viewer: Civilization) = GameView(game.gameInfo, viewer).getForeignCityView(city)
    private val built by lazy {
        val grid = HexGrid3D(game.tileMap)
        val field = TerrainField(grid).apply { refresh(game.tileMap.tileList, { false }) {} }
        CityProbe.build(grid, field, city.getCenterTile().zeroBasedIndex, view(city, owner))
    }
    private val places: Map<String, BuildingPlace> get() = built.places

    /** From the south and above, 300 units for one of the world */
    private val projection: Projection = { x, y, z, out -> out.set(x * 300, y * 210 - z * 210, -y - z) }
    private fun at(x: Float, y: Float) = BuildingNames.at(x, y, places, built.everything, 300f, projection)
    private fun boundsOf(name: String) = places.getValue(name).boundsIn(projection, Rectangle())

    @Test
    fun `the whole of the palace is the palace, up to its roof`() {
        val palace = places.getValue("Palace")
        val base = Vector3().also { projection(palace.x, palace.ground, palace.z, it) }
        val roof = Vector3().also { projection(palace.x, palace.roof, palace.z, it) }
        // The roof hides what stands behind it, however near the middle of that is
        for (share in listOf(0.1f, 0.3f, 0.5f, 0.6f)) assertEquals("At $share", listOf("Palace"), at(base.x, base.y + (roof.y - base.y) * share))
        // Left and right of the middle as well
        val bounds = boundsOf("Palace")
        for (side in listOf(0.35f, 0.65f)) assertEquals("At $side", listOf("Palace"), at(bounds.x + bounds.width * side, base.y + (roof.y - base.y) * 0.35f))
    }

    @Test
    fun `every building can be found somewhere, and nothing where there is none`() {
        for (name in places.keys) {
            val bounds = boundsOf(name)
            var hits = 0
            for (i in 1..19) for (k in 1..19) if (name in at(bounds.x + bounds.width * i / 20, bounds.y + bounds.height * k / 20)) hits++
            assertTrue("$name is never found", hits > 0)
        }
        assertEquals(emptyList<String>(), at(-900f, 5f))
    }

    @Test
    fun `a house in front does not give the name of what is behind it`() {
        val around = built.everything.boundsIn(projection, Rectangle())
        var nameless = 0
        for (i in 1..79) for (k in 1..79) {
            val x = around.x + around.width * i / 80
            val y = around.y + around.height * k / 80
            val first = built.everything.touch(x, y, 0f, projection) ?: continue
            val isNamed = places.values.any { place -> place.touch(x, y, 0f, projection).let { it != null && it.depth <= first.depth + 1e-5f } }
            assertEquals("At $x, $y", isNamed, at(x, y).isNotEmpty())
            if (!isNamed) nameless++
        }
        assertTrue("There are houses", nameless > 100)
    }

    @Test
    fun `one building may stand for several`() {
        assertTrue(places.getValue("Library").isSame(places.getValue("Public School")))
        val bounds = boundsOf("Library")
        val found = HashSet<Set<String>>()
        for (i in 1..19) for (k in 1..19) at(bounds.x + bounds.width * i / 20, bounds.y + bounds.height * k / 20).takeIf { "Library" in it }?.let { found.add(it.toSet()) }
        assertEquals(setOf(setOf("Library", "Public School")), found)
    }

    @Test
    fun `of the cities of others only wonders and the palace have names`() {
        val other = game.addCiv()
        assertTrue(BuildingNames.known(view(city, owner), places).keys.containsAll(listOf("Palace", "Library", "The Great Library")))
        assertEquals(setOf("Palace", "The Great Library", "Hanging Gardens"), BuildingNames.known(view(city, other), places).keys)
    }

    @Test
    fun `a name covers nothing that is to be read`() {
        val building = Rectangle(100f, 100f, 60f, 80f)
        val out = Vector2()
        val anywhere = Rectangle(-500f, -500f, 2000f, 2000f)
        fun spot(taken: List<Rectangle>, neighbors: List<Rectangle> = emptyList(), within: Rectangle = anywhere) =
            BuildingNames.spotFor(50f, 20f, 10f, building, 130f, 180f, taken, neighbors, within, out)
        fun room() = Rectangle(out.x, out.y, 50f, 20f)
        assertEquals("Above", spot(emptyList()))
        assertEquals("A short stem below it", Vector2(105f, 200f), out)
        // A taller building beside it: as high as needed to stay clear
        val palace = Rectangle(140f, 90f, 100f, 130f)
        assertEquals("Above", spot(emptyList(), listOf(palace)))
        assertEquals(Vector2(105f, 220f), out)
        // Too tall: at least still above its own
        assertEquals("Above", spot(emptyList(), listOf(Rectangle(140f, 90f, 100f, 900f))))
        // The name of the city is there
        val plate = Rectangle(60f, 185f, 140f, 80f)
        assertEquals("Below", spot(listOf(plate)))
        assertTrue(!room().overlaps(plate) && !room().overlaps(building))
        // A low one leaves room above it, but the stem would run across it
        assertEquals("Below", spot(listOf(Rectangle(60f, 185f, 140f, 12f))))
        // And a button where it would go next
        val button = Rectangle(90f, 60f, 80f, 30f)
        assertEquals("Right", spot(listOf(plate, button)))
        assertTrue(!room().overlaps(plate) && !room().overlaps(button) && !room().overlaps(building))
        // At the edge of what can be seen it moves along
        assertEquals("Above", spot(emptyList(), within = Rectangle(120f, 0f, 200f, 400f)))
        assertEquals(120f, out.x, 0f)
        assertEquals("Below", spot(emptyList(), within = Rectangle(0f, 0f, 300f, 200f)))
    }

    @Test
    fun `no house is as high as the Eiffel Tower`() {
        for (tech in game.ruleset.technologies.keys) if (!owner.tech.isResearched(tech)) owner.tech.addTechnology(tech, false)
        /** Seen from the side: up is up */
        val sideways: Projection = { x, y, z, out -> out.set(x, y, z) }
        fun build(at: com.unciv.logic.map.HexCoord, wonder: String): CityProbe.Built {
            val city = game.addCity(owner, game.tileMap[at], initialPopulation = 26)
            city.cityConstructions.addBuilding(wonder)
            val grid = HexGrid3D(game.tileMap)
            val field = TerrainField(grid).apply { refresh(game.tileMap.tileList, { false }) {} }
            return CityProbe.build(grid, field, city.getCenterTile().zeroBasedIndex, view(city, owner))
        }
        fun top(place: BuildingPlace) = place.boundsIn(sideways, Rectangle()).let { it.y + it.height }
        val paris = build(com.unciv.logic.map.HexCoord.of(4, 0), "Eiffel Tower")
        assertEquals("Nothing is higher", top(paris.places.getValue("Eiffel Tower")), top(paris.everything), 0.001f)
    }
}
