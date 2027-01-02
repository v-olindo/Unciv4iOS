package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.utils.IntMap
import com.unciv.Constants
import com.unciv.logic.map.tile.RoadStatus
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Bearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Step
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModel
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** A unit on its way over the map */
internal class March(
    val unitId: Int, val xs: FloatArray, val zs: FloatArray, val tiles: IntArray, val isFlight: Boolean,
    /** The player has just sent it there */
    val isOrdered: Boolean
) {
    val length get() = Vector2.len(xs.last() - xs.first(), zs.last() - zs.first())
    /** Steps along [tiles] */
    var progress = 0f
    /** Under its feet */
    val tileNow: Int get() = tileOnWay(tiles, progress)
    /** `null` for those in the air */
    var route: Route? = null
    /** Seconds since the order. For the first [delay] of them it turns towards where it is going. */
    var time = 0f
    var delay = 0f
    /** For which its [route] waits until the last of the group has come */
    var trail = 0f
    /** Where it stood, from the middle of the first tile */
    var startX = 0f
    var startZ = 0f
    /** Distance until it stirs up the next cloud and leaves the next piece of track */
    var untilPuff = 0f
    var untilTrack = 0f
    var lastX = Float.NaN
    var lastZ = 0f
    /** Of a ship: where her stern was, which draws the wake */
    var sternX = Float.NaN
    var sternZ = 0f
    var puffs = 0
    /** Patches of white water, and strokes of the oars, that a ship has left behind */
    var marks = 0
    var strokes = 0
    /** Footfalls of each of the group that have left a print */
    var steps = IntArray(0)

    /** Whether the map should stay with it. What the player taps never waits for that. */
    val isWatched get() = if (route == null) !isOver else time < Route.watchedFor(tiles.size - 1) && !isOver

    val isOver: Boolean get() = route?.let { time >= delay + it.seconds + trail } ?: (progress >= tiles.size - 1)
}

/** Churned water that a ship leaves behind: it stays where it is, spreads and is gone */
internal class Wash(private val x: Float, private val z: Float, private val alongX: Float, private val alongZ: Float, private val long: Float, private val wide: Float, private val strength: Float) : Effect {
    private var time = 0f

    override fun advance(delta: Float): Boolean {
        time += delta
        return time < SECONDS
    }

    override fun draw(sprites: BillboardBatch, ground: BillboardBatch, dot: TextureRegion, puff: TextureRegion, isEconomical: Boolean, far: Float) {
        val t = time / SECONDS
        // As the whole trail fades evenly it needs no more than this at its fresh end
        val alpha = strength * smoothStep(0f, 0.08f, t) * (1 - t) * (1 - t)
        ground.addFlat(dot, x, 0.014f, z, long * (1f + 0.25f * t), wide * (0.85f + 1.5f * t), color.set(0.88f, 0.96f, 1f, alpha), alongX, alongZ)
    }

    companion object {
        const val SECONDS = 1.5f
        private val color = Color()
    }
}

/**
 *  How units get over the land: their way and pace, how each figure stands on the ground, and the [Motion] of those who are moving.
 *  Poses follow in [com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Gaits]. See `docs/ios-port/Unit-locomotion.md`.
 */
internal class Movements(private val scene: Map3DScene, private val groundAt: GroundAt) : Footing {
    /** Not a lambda, as those would make an object of every number */
    fun interface GroundAt {
        fun height(tile: Int, x: Float, z: Float): Float
    }

    private val grid = scene.grid
    private val motions = IntMap<Motion>()
    val step = Step()
    private val sample = TerrainField.Sample()
    var unitScale = 1f

    /** Somebody is moving, or coming to rest */
    val isAny get() = motions.size > 0

    //region The way there

    /** @param figure as it stands now, if it is shown. [facing]: where it looks. */
    fun plan(march: March, figure: Figure?, facing: Float, isSeen: Boolean, hasLandLegs: Boolean) {
        if (march.isFlight) return
        val bearing = figure?.bearing ?: if (hasLandLegs) Bearing.Warband else Bearing.Ship
        val tiles = march.tiles
        if (figure != null) {
            // It may stand beside others, before a city, or still be on the way from its last move
            val x = grid.wrapNear(figure.x, march.xs[0]) - march.xs[0]
            val z = figure.z - march.zs[0]
            if (figure.isPlaced && Vector2.len(x, z) < 2f) {
                march.startX = x
                march.startZ = z
            }
        }
        val land = if (!isSeen || bearing == Bearing.Ship) null else landOn(tiles, bearing)
        val route = Route(march.xs, march.zs, Bearings.rampOf(bearing), Route.secondsFor(tiles.size - 1, bearing.secondsPerTile, unitScale), Route.longestFor(unitScale),
            land, Bearings.uphill(bearing), Bearings.downhill(bearing))
        march.route = route
        march.trail = if ((figure?.people?.size ?: 1) > 1) bearing.straggling else 0f
        route.at(0f)
        if (!facing.isNaN()) march.delay = Route.delayFor(Route.turnBetween(facing, MathUtils.atan2(route.alongX, route.alongZ) * MathUtils.radiansToDegrees), TURN_SPEED)
    }

    private fun landOn(tiles: IntArray, bearing: Bearing) = object : Route.Land {
        override fun height(x: Float, z: Float): Float {
            val tile = grid.tileAt(x, z)
            return if (tile < 0) 0f else groundAt.height(tile, x, z)
        }
        override fun going(progress: Float) = goingAt(tiles, progress, bearing)
    }

    /** To the place it attacks from, a little brisker than on a march, and straight on from there. `null` if it is there already. [xs] and [zs] begin where it stands afterwards. */
    fun approach(way: IntArray, xs: FloatArray, zs: FloatArray, attacker: Figure): Route? {
        if (way.size < 2) return null
        val bearing = attacker.bearing ?: Bearing.Warband
        if (attacker.isPlaced) {
            val x = grid.wrapNear(attacker.x, xs[0])
            if (Vector2.len(x - xs[0], attacker.z - zs[0]) < 2f) {
                xs[0] = x
                zs[0] = attacker.z
            }
        }
        return Route(xs, zs, Bearings.rampOf(bearing), 0.8f * Route.secondsFor(way.size - 1, bearing.secondsPerTile, unitScale), Route.longestFor(unitScale) * 0.8f,
            if (bearing == Bearing.Ship) null else landOn(way, bearing), Bearings.uphill(bearing), Bearings.downhill(bearing), goesOn = true)
    }

    private fun goingAt(tiles: IntArray, progress: Float, bearing: Bearing): Float {
        val leg = min(progress.toInt(), tiles.size - 2)
        val here = tileOnWay(tiles, progress)
        val from = grid.tileMap.tileList[tiles[leg]]
        val to = grid.tileMap.tileList[tiles[leg + 1]]
        val isRoad = from.getUnpillagedRoad() != RoadStatus.None && to.getUnpillagedRoad() != RoadStatus.None
        if (isRoad) return 1.2f
        val heavy = if (bearing == Bearing.Crew) 1.3f else 1f
        var going = 1f - 0.42f * heavy * roughOf(here)
        // Through the water of a river that runs between the two
        val away = abs(progress - leg - 0.5f)
        if (away < 0.22f) {
            for (k in 0 until 6) if (grid.neighbors[tiles[leg] * 6 + k] == tiles[leg + 1] && scene.field.hasRiverOn(tiles[leg], k)) going *= 0.7f
        }
        return going
    }

    /** Where they have to go one behind the other: on bridges, and more or less on roads */
    private fun columnAt(march: March): Float {
        val route = march.route ?: return 0f
        val tile = march.tileNow
        if (route.lastProgress < 1f || grid.tileMap.tileList[tile].getUnpillagedRoad() == RoadStatus.None) return 0f
        val away = abs(route.atProgress - MathUtils.floor(route.atProgress) - 0.5f)
        return if (away < 0.32f && scene.field.hasRiver(tile)) 1f else 0.6f
    }

    /** How heavy the ground of a tile is to get along on, 0 to 1 */
    fun roughOf(tile: Int): Float {
        val there = grid.tileMap.tileList[tile]
        if (there.getUnpillagedRoad() != RoadStatus.None) return 0f
        var rough = when (there.baseTerrain) {
            "Snow" -> 0.55f
            "Desert" -> 0.40f
            "Tundra" -> 0.15f
            else -> 0f
        }
        val features = there.terrainFeatures
        for (i in features.indices) rough = max(rough, when (features[i]) {
            "Marsh" -> 0.95f
            "Jungle" -> 0.70f
            Constants.forest -> 0.45f
            else -> 0f
        })
        return rough
    }

    //endregion
    //region On the ground

    /** Where number [i] of a figure stands: how high, and how the ground lies under what is long. Remembered until it moves. */
    override fun fit(figure: Figure, i: Int) {
        val x = figure.placeX(i, unitScale)
        val z = figure.placeZ(i, unitScale)
        val bearing = figure.bearing
        val isLong = bearing != null && bearing.isLong && !figure.isAfloat
        if (figure.fittedX[i] == x && figure.fittedZ[i] == z && (!isLong || abs(figure.fittedFacing[i] - figure.facing) < 0.5f && figure.fittedScale == unitScale)) return
        figure.fittedX[i] = x
        figure.fittedZ[i] = z
        figure.fittedFacing[i] = figure.facing
        if (i == figure.people.size - 1) figure.fittedScale = unitScale
        // Through a river they wade, engines a little less deep than people
        val bridge = bridgeAt(figure, x, z)
        val wading = if (figure.isAircraft || figure.isAfloat || !bridge.isNaN()) 0f else smoothStep(0.62f, 0.30f, riverAt(x, z)) * (if (isLong) 0.10f else 0.15f) * unitScale * figure.size
        val middle = heightAt(figure, x, z) - wading
        figure.heights[i] = middle
        figure.grades[i] = 0f
        figure.tilts[i] = 0f
        if (!isLong || figure.isAircraft) return
        val scale = unitScale * figure.size
        val isAnimal = bearing.isRidden && bearing != Bearing.Chariot
        // Legs even out small bumps, which wheels do not
        val reach = figure.wheelbase * (if (isAnimal) 0.85f else 0.5f) * scale
        val half = (if (isAnimal) 0.10f else 0.17f) * scale
        val alongX = MathUtils.sinDeg(figure.facing)
        val alongZ = MathUtils.cosDeg(figure.facing)
        val front = heightAt(figure, x + alongX * reach, z + alongZ * reach)
        val back = heightAt(figure, x - alongX * reach, z - alongZ * reach)
        figure.grades[i] = ((front - back) / (2 * reach)).coerceIn(-0.75f, 0.75f)
        // On top of a rise it rests on that, over a dip on its ends
        figure.heights[i] = if (isAnimal) middle else max((front + back) / 2 - wading, middle - 0.02f * scale)
        // Horses keep upright on a slope that falls away to the side, more or less
        val share = if (isAnimal) 0.3f else 0.85f
        val left = heightAt(figure, x + alongZ * half, z - alongX * half)
        val right = heightAt(figure, x - alongZ * half, z + alongX * half)
        figure.tilts[i] = ((left - right) / (2 * half) * share).coerceIn(-0.45f, 0.45f)
    }

    private fun heightAt(figure: Figure, x: Float, z: Float): Float {
        val tile = grid.tileAt(x, z)
        val ground = groundAt.height(if (tile >= 0) tile else figure.tile, x, z)
        val way = if (figure.isAircraft || figure.isAfloat) Float.NaN else scene.wayAt(tile, x, z)
        // Where a road was cut into the land its surface lies on that
        return if (way.isNaN()) ground else max(ground, way)
    }

    /** 0 in the middle of a river, 1 away from any */
    private fun riverAt(x: Float, z: Float): Float {
        val tile = grid.tileAt(x, z)
        if (tile < 0 || !scene.field.hasRiver(tile)) return 1f
        scene.field.sample(tile, grid.wrapNear(x, grid.x[tile]), z, sample, heightOnly = true)
        return sample.river
    }

    /** Whether there is water of a river at a place, not deep enough to stop anybody */
    fun isFord(x: Float, z: Float) = riverAt(x, z) < 0.52f && scene.bridgeAt(grid.tileAt(x, z), x, z).isNaN()

    /** Height of the bridge under a place, or no number */
    private fun bridgeAt(figure: Figure, x: Float, z: Float): Float = if (figure.isAircraft || figure.isAfloat) Float.NaN else scene.bridgeAt(grid.tileAt(x, z), x, z)

    /** A foot, a hoof or a stretch of a wheel's rut in soft ground */
    private class Print(val x: Float, val y: Float, val z: Float, val alongX: Float, val alongZ: Float, val slope: Float, val long: Float, val wide: Float, val isOnSnow: Boolean)
    private val prints = ArrayDeque<Print>()

    /** Deep enough to be seen for the rest of the turn */
    fun isSoft(tile: Int): Boolean {
        val there = grid.tileMap.tileList[tile]
        if (there.getUnpillagedRoad() != RoadStatus.None) return false
        return there.baseTerrain == "Snow" || there.baseTerrain == "Desert" || there.baseTerrain == "Tundra" || "Marsh" in there.terrainFeatures
    }

    fun leavePrint(tile: Int, x: Float, z: Float, alongX: Float, alongZ: Float, slope: Float, long: Float, wide: Float) {
        if (prints.size >= MOST_PRINTS) prints.removeFirst()
        prints.addLast(Print(x, groundAt.height(tile, x, z), z, alongX, alongZ, slope, long, wide, grid.tileMap.tileList[tile].baseTerrain == "Snow"))
    }

    /** They are part of the shadows on the ground, so they cost no draw call. The oldest ones are fading. */
    fun drawPrints(camera: Map3DCamera) {
        for (i in prints.indices) {
            val print = prints[i]
            val x = grid.wrapNear(print.x, camera.targetX)
            if (!camera.isVisible(x, print.z, 0.2f)) continue
            val alpha = 0.62f * min(1f, (i + MOST_PRINTS - prints.size) / 40f + 0.1f)
            if (print.isOnSnow) tone.set(0.30f, 0.40f, 0.56f, alpha) else tone.set(0.24f, 0.17f, 0.10f, alpha)
            scene.shadows.addFlat(scene.softSpot, x, print.y + 0.012f, print.z, print.long, print.wide, tone, print.alongX, print.alongZ, print.alongX * print.slope, print.alongZ * print.slope)
        }
    }
    private val tone = Color()

    //endregion

    /** @return whether anybody is still moving. Those out of sight are not looked at. */
    fun update(figures: List<Figure>, marches: List<March>, delta: Float, camera: Map3DCamera): Boolean {
        for (n in figures.indices) {
            val figure = figures[n]
            figure.motion = null
            if (figure.isEmptyBoat || figure.model == null) continue
            val isGoing = figure.clip == "walk"
            var motion = motions.get(figure.unit.id)
            if (motion == null && !isGoing && !(figure.isTurning && figure.clip == "idle" && !figure.isAircraft && !figure.isAsleep && !figure.isDugIn)) continue
            if (!camera.isVisible(figure.x, figure.z, 1.5f)) {
                if (motion != null) motions.remove(figure.unit.id)
                continue
            }
            val bearing = figure.bearing ?: continue
            if (motion == null || motion.size != figure.people.size) {
                motion = Motion(figure.people.size)
                motions.put(figure.unit.id, motion)
            }
            var march: March? = null
            for (k in marches.indices) if (marches[k].unitId == figure.unit.id) march = marches[k]
            figure.motion = motion
            val rough = if (figure.isAfloat || figure.isAircraft) 0f else roughOf(march?.tileNow ?: figure.tile)
            motion.update(figure, delta, unitScale, figure.leg, bearing, rough, march?.route, (march?.time ?: 0f) - (march?.delay ?: 0f), if (march == null) 0f else columnAt(march), this)
            if (motion.isOver) {
                motions.remove(figure.unit.id)
                figure.motion = null
            }
        }
        return motions.size > 0
    }

    /** Whoever is not shown any more */
    fun forgetOthers(figures: List<Figure>) {
        if (motions.size == 0) return
        val ids = motions.keys().toArray()
        for (k in 0 until ids.size) if (figures.none { it.unit.id == ids[k] }) motions.remove(ids[k])
    }

    companion object {
        const val TURN_SPEED = 520f
        private const val MOST_PRINTS = 220
    }
}
