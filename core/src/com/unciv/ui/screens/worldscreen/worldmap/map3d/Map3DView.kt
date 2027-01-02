package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.models.translations.tr
import com.unciv.logic.map.tile.Tile
import com.unciv.logic.civilization.diplomacy.DiplomaticStatus
import com.badlogic.gdx.utils.Align
import com.unciv.ui.screens.worldscreen.PlateState
import com.badlogic.gdx.utils.TimeUtils
import com.unciv.ui.popups.popups
import com.unciv.ui.popups.ToastPopup
import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.graphics.glutils.FrameBuffer
import com.badlogic.gdx.graphics.glutils.HdpiUtils
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.utils.TextureRegionDrawable
import com.unciv.Constants
import com.unciv.UncivGame
import com.unciv.models.metadata.GameSettings
import com.unciv.models.ruleset.unique.UniqueType
import com.unciv.logic.lens.MapLens
import com.unciv.logic.map.HexMath
import com.unciv.logic.map.toHexCoord
import com.unciv.logic.battle.AttackLog
import com.unciv.logic.battle.CityBefore
import com.unciv.logic.map.HexCoord
import com.unciv.logic.civilization.Civilization
import com.unciv.logic.map.mapunit.MapUnit
import com.unciv.ui.components.MapArrowType
import com.unciv.ui.components.MiscArrowTypes
import com.unciv.ui.components.TintedMapArrow
import com.unciv.ui.components.tilegroups.TileGroupMap
import com.unciv.ui.components.tilegroups.WorldTileGroup
import com.unciv.ui.components.tilegroups.layers.TileLayer
import com.unciv.ui.components.widgets.UnitIconGroup
import com.unciv.ui.popups.activePopup
import com.unciv.ui.screens.worldscreen.ReplayOrder
import com.unciv.ui.screens.worldscreen.ReplayOverflow
import com.unciv.ui.screens.worldscreen.bottombar.BattleTableHelpers
import com.unciv.ui.screens.worldscreen.worldmap.WorldMapHolder
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.ShipGait
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagColors
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagTexture
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Bearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Crowd
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Individual
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Berth
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Berths
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.CityLife
import com.unciv.ui.screens.benchmark.BenchmarkRun
import com.unciv.ui.screens.benchmark.FrameMeter
import com.unciv.utils.DebugUtils
import com.unciv.utils.FramePacing
import com.unciv.utils.GpuHints
import com.unciv.utils.Log
import com.unciv.models.ruleset.nation.Nation
import com.unciv.view.CivView
import com.unciv.view.ForeignCityView
import com.unciv.view.ForeignCivView
import com.unciv.view.ForeignMapUnitView
import com.unciv.view.MapUnitView
import com.unciv.view.TileView
import kotlin.math.abs
import kotlin.math.atan
import kotlin.math.exp
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

/** Of aircraft over their city */
private const val PATROL_SIZE = 0.62f

/** A unit as it stands on the map
 *  @param isInCity It has its post before the town, at the given offset from the middle of the tile */
class Figure(val unit: ForeignMapUnitView, val tile: Int, val offsetX: Float, val offsetZ: Float, val model: UnitModel?, val isInCity: Boolean = false,
             /** Land units on water sit in a boat. While they are on their way it depends on where they have got to, not on where they are in the game. */
             val isAboard: Boolean = unit.isEmbarked()) {
    var x = 0f
    var y = 0f
    var z = 0f
    /** From the middle of its tile: [offsetX] and [offsetZ], or the [berth] of a ship in port */
    var standsX = offsetX
    var standsZ = offsetZ
    internal var berth: Berth? = null
    /** How far a ship has drawn up her sails, 0 to 1 */
    var furled = 0f
    /** Where its people stand */
    var formation: List<Vector3> = emptyList()
    /** One for each place of the model's formation */
    val people = List(model?.formation?.size ?: 0) { Individual(unit.id, it, model!!.flagBearer) }
    /** The model's formation, not quite in line. tools/models3d/studio/together.py counts on no more than this, or poles and bows would reach into the next one. */
    val looseFormation: List<Vector3> = if (model == null || people.size < 2) model?.formation ?: emptyList() else {
        val room = if (model.isBroadside) 0.04f else 0.055f
        model.formation.mapIndexed { i, at -> Vector3(at.x + people[i].asideX * room, at.y, at.z + people[i].asideZ * room) }
    }
    /** Whatever fills a tile on its own shows its best side; riders side by side would run into each other */
    val turnShare = if (people.size < 2) 0f else if (model!!.isBroadside) 0.35f else 1f
    val isAircraft = unit.isAirUnit()
    /** The way it moves, `null` if its model does not tell. See [Movements]. */
    internal val bearing by lazy(LazyThreadSafetyMode.NONE) { model?.let { Bearings.of(unit.getBaseUnit(), it) } }
    internal val leg by lazy(LazyThreadSafetyMode.NONE) { model?.gaits()?.leg ?: 1f }
    internal val wheelbase by lazy(LazyThreadSafetyMode.NONE) { model?.gaits()?.wheelbase ?: 0.4f }
    /** While it is moving or coming to rest */
    var motion: Motion? = null
    var isTurning = false
    /** Under each of its people: the height of the ground, how it rises ahead and to the left. Set by [Movements.fit]. */
    val heights = FloatArray(people.size)
    val grades = FloatArray(people.size)
    val tilts = FloatArray(people.size)
    internal val fittedX = FloatArray(people.size) { Float.NaN }
    internal val fittedZ = FloatArray(people.size)
    internal val fittedFacing = FloatArray(people.size)
    internal var fittedScale = 0f
    /** Whether [x] and [z] mean anything yet */
    var isPlaced = false
    /** Where number [i] of the group is */
    fun placeX(i: Int, unitScale: Float): Float {
        val motion = motion
        return x + formation[i].x * unitScale + if (motion == null) 0f else motion.aheadX[i]
    }
    fun placeZ(i: Int, unitScale: Float): Float {
        val motion = motion
        return z + formation[i].z * unitScale + if (motion == null) 0f else motion.aheadZ[i]
    }
    /** A ship, or people aboard one */
    val isAfloat = !isAircraft && (unit.getBaseUnit().isWaterUnit || isAboard)
    /** How long it takes to go down once [deathTime] runs */
    var sinkSeconds = Sinking.seconds(isQuick = false, speed = 1f)
    val wayDown = Sinking.wayOf(unit.getBaseUnit().unitType == "Submarine", unit.id)
    /** How far number [index] of the group is with sinking, 0 to 1 */
    fun sunk(index: Int) = when {
        !isAfloat -> 0f
        deathTime >= 0f -> ((deathTime - index * 0.08f) / (sinkSeconds - 0.10f - 0.08f * (people.size - 1))).coerceIn(0f, 1f)
        index >= fallenFrom -> (fallTime / Fight3D.QUICK_DEATH_SECONDS).coerceIn(0f, 1f)
        else -> 0f
    }
    /** Known of the player's own units only. Those who wait for their wounds to heal rest too. */
    val isAsleep = unit.tryGetMapUnitView()?.let { it.isSleeping() || it.getUnit().isFortifyingUntilHealed() } == true
    val isDugIn = !isAsleep && (unit.isFortified() || unit.isGuarding())
    /** Far out of view, and its model has not been read yet */
    var isUnread = false
    /** Improves the land it stands on */
    var isWorking = false
    /** Seconds since it has begun to cheer, or negative */
    var cheerTime = -1f
    /** Whose it was, while the player has not seen yet how it was taken */
    var heldCiv: ForeignCivView? = null
    val civ get() = heldCiv ?: unit.civ()
    /** Before the fight it is in, if any */
    var health = unit.getUnit().health
    /** How many of the group are still on their feet: as many as its health is worth, but one at least */
    val strength get() = strengthAt(health)
    private fun strengthAt(health: Int) = if (people.size < 2) people.size else MathUtils.round(people.size * health / 100f).coerceIn(1, people.size)
    /** Those from this number on have just fallen, [fallTime] seconds ago */
    var fallenFrom = Int.MAX_VALUE
        private set
    var fallTime = -1f
        private set
    fun wouldLose(damage: Int) = damage < health && strengthAt(health - damage) < strength
    fun lose(damage: Int, since: Float) {
        if (!wouldLose(damage)) return
        fallenFrom = strengthAt(health - damage)
        fallTime = since
    }
    /** Whether number [index] of the group is not there any more */
    fun isGone(index: Int) = index >= strength || index >= fallenFrom && fallTime > Fight3D.QUICK_DEATH_SECONDS
    /** Whoever is in a city is drawn smaller, not to dwarf it, but large enough to be found from afar */
    var size = if (!isInCity || model?.isUnderFlag == true && !model.isBroadside) 1f else if (isAircraft) PATROL_SIZE else 0.82f
    /** Animation of the model. "idle" and "walk" run on their own, others show the moment [clipTime]. */
    var clip = "idle"
    var clipTime = 0f
    /** Direction in degrees if it must be exactly this, for example towards an opponent */
    var heading: Float? = null
    /** Where it looks at the moment, on its way to the direction it should have */
    var facing = 0f
    /** White water behind a ship, 0 to 1 */
    var wake = 0f
    /** How much it is reddened by a blow, 0 to 1 */
    var flash = 0f
    /** Degrees an aircraft leans into its circle */
    var bank = 0f
    /** Seconds since it began to die, or negative */
    var deathTime = -1f
    var alpha = 1f
    /** Whether it is near enough to the middle of the view to be drawn in full detail */
    var isDetailed = false
    /** Whether it is drawn together with the others, see [Map3DView.gatherCrowd] */
    var isInCrowd = false
    /** From so far away that there are badges instead: 1 to be drawn, 0 not */
    var presence = 1f
    /** Whose badge stands for it from afar, `null` for none */
    var leader: Figure? = null
    /** Those with weapons it speaks for from afar, itself included */
    var groupSize = 0
    /** From the middle of the view, for choosing those */
    var distance = 0f
    /** Shown instead of the tile's own flag, which may already know how a fight ends */
    var heldFlag: UnitIconGroup? = null
    /** Its people have got out for a fight. It has no flag, and is not the unit. */
    var isEmptyBoat = false
    /** For [Crowd] */
    val crowdKey get() = unit.id * 16L + if (isEmptyBoat) 1L shl 40 else 0L

    fun stand() {
        clip = "idle"
        heading = null
        flash = 0f
        deathTime = -1f
        fallTime = -1f
        fallenFrom = Int.MAX_VALUE
        alpha = 1f
    }
}

/**
 *  Shows the world of a [WorldMapHolder] in 3D.
 *
 *  The holder keeps scroll position, zoom, selection and all game actions. This class turns them into a camera, draws the scene, places the
 *  2D labels (flags, city buttons, icons) over it, and finds the tile under a finger. See docs/ios-port/3D-architecture.md.
 */
internal class Map3DView(
    private val mapHolder: WorldMapHolder,
    private val tileGroupMap: TileGroupMap<WorldTileGroup>
) {
    private val worldScreen = mapHolder.worldScreen
    private val settings = UncivGame.Current.settings
    private val scene = Map3DScene.obtain(worldScreen.gameInfo)
    private val grid = scene.grid
    private val camera = Map3DCamera()
    private val sample = TerrainField.Sample()

    private val tileGroups: Array<WorldTileGroup>
    /** Position of the world's origin in the 2D map's coordinates */
    private val mapOriginX: Float
    private val mapOriginY: Float

    /** Holds the 2D labels, in units of [labelScale] view units, with the origin at the view's lower left */
    private val overlay = Overlay()
    private var labelScale = 1f
    /** 2D layers that shrink differently from the rest when zooming out, each with its size relative to [labelScale] */
    private class LabelLayer(val of: (WorldTileGroup) -> TileLayer, val group: Group) {
        val visibleArea = Rectangle()
        val ratio get() = group.scaleX
    }
    private val labelLayers: List<LabelLayer>
    private lateinit var flagLayer: LabelLayer
    private lateinit var cityLayer: LabelLayer
    /** Units grow a little when seen from afar, to stay recognisable */
    private var unitScale = 1f
    /** So do explosions, shots and smoke, more than they do: these last only a moment, and a whole town burns behind its name */
    private var effectScale = 1f
    /** The view is on its way to somewhere else by itself */
    private var isViewLeaving = false
    /** Extra actors attached to a tile, such as the "move here" button */
    private class Attached(val actor: Actor, val group: WorldTileGroup, var lastX: Float, var lastY: Float)
    private val attached = ArrayList<Attached>()

    private var figures: List<Figure> = emptyList()
    private lateinit var civView: CivView
    private val marches = ArrayList<March>()
    private val movements by lazy(LazyThreadSafetyMode.NONE) { Movements(scene, ::groundAt) }
    private var fight: Fight3D? = null
    /** Fights between and by other players during their turn, still to be shown. Whoever takes part in them is shown as before. */
    /** @param isLoss see [isLoss] */
    private class Staged(val fight: Fight3D, val outcome: Fight3D.Outcome, val isLoss: Boolean = false, val isWorthAVisit: Boolean = false,
                         /** A loss or a win of the player's own */
                         val isOwnOutcome: Boolean = false,
                         /** If it was a city that was attacked */
                         val city: CityBefore? = null, private val hasTakenCity: Boolean = false, val lostSight: Set<Int> = emptySet()) {
        /** In the player's own attack that is found out after this is made */
        val takesCity get() = hasTakenCity || isOwnAttack && city != null && (city.city.civ != city.owner || !city.city.getCenterTile().isCityCenter())
        private val isOwnAttack get() = outcome === UNKNOWN
        /** Whether the view may still go there. Once is enough: at the edge of the world it may not get any closer. */
        var mayGoThere = true
    }
    private val stagedFights = ArrayDeque<Staged>()
    private val stagedStrikes = ArrayDeque<AttackLog.Strike>()
    private var stillSeconds = 0f
    private var blast: Blast3D? = null
    private var hadShadowMap = false
    /** Shows damage numbers at a place on the stage */
    private val damageNumbers = DamageNumbers()
    /** Take the place of banners and soldiers when the map is seen from afar */
    private val farLabels = FarLabels()
    /** 0 where people can be seen, 1 where there are only badges */
    private var farness = 0f
    /** Not before the first picture */
    private var isFarnessKnown = false
    /** 0 while cities have their banners, 1 when they have plates */
    private var nameChange = 0f
    private var areRealmsStale = true
    private var areGroupsStale = true
    private var groupReach = 0f
    private var groupedFor = -1

    private var time = 0f
    private var lastActivityNanos = System.nanoTime()
    private var areSpritesStale = true
    private var lastScrollX = 0f
    private var lastScrollY = 0f
    private var lastZoom = 0f
    private var isCameraMoving = false
    private var lastWorldCopy = 0

    private val tmp2 = Vector2()
    private val tmp3 = Vector3()
    private val world = Matrix4()
    private val tone = Color()
    private val tone2 = Color()

    init {
        val groups = arrayOfNulls<WorldTileGroup>(grid.size)
        for ((view, group) in mapHolder.tileGroups) groups[grid.indexOf(view)] = group
        tileGroups = groups.requireNoNulls()

        val first = tileGroups[0]
        mapOriginX = first.x + first.width / 2 - grid.x[0] * MAP_UNITS_PER_WORLD_UNIT
        mapOriginY = first.y + first.height / 2 + grid.z[0] * MAP_UNITS_PER_WORLD_UNIT

        // Take over the layers that remain 2D, and the tile groups themselves since other code asks them where they are on screen
        val tileGroupParent = first.parent
        labelLayers = LABEL_LAYERS.map { LabelLayer(it, it(first).parentMapLayer!!) }
        overlay.addActor(tileGroupParent)
        // Tiles are found through the terrain. What is not a label must not swallow touches.
        overlay.touchable = Touchable.childrenOnly
        tileGroupParent.touchable = Touchable.disabled
        for (layer in labelLayers) {
            layer.group.cullingArea = layer.visibleArea
            layer.group.isTransform = true
            when (layer.group) {
                first.layerUnitFlag.parentMapLayer -> flagLayer = layer
                first.layerCityButton.parentMapLayer -> cityLayer = layer
                // Signs stand on the land instead, see [MapMarkers], and improvements can be seen
                first.layerResource.parentMapLayer, first.layerImprovement.parentMapLayer -> layer.group.isVisible = false
                // Yields too, see [MapYields]
                first.layerYield.parentMapLayer -> layer.group.isVisible = false
            }
            // Only the city buttons react to touch
            if (layer.group !== first.layerCityButton.parentMapLayer) layer.group.touchable = Touchable.disabled
            overlay.addActor(layer.group)
        }
        overlay.addActorAt(0, farLabels.lowerLayer)
        overlay.addActor(farLabels)
        overlay.addActor(damageNumbers)
        for (group in tileGroups) {
            group.layerCityButton.staysInPlace = true
            group.layerYield.isReplaced = true
            // Flags are renewed all the time, and those of units out of view are not placed. They must not turn up where the 2D map had them.
            group.layerUnitFlag.tileX = OFF_SCREEN
            group.layerUnitFlag.tileY = OFF_SCREEN
        }
        tileGroupMap.isVisible = false
        tileGroupMap.parent.addActor(overlay)
    }

    private inner class Overlay : Group() {
        override fun draw(batch: Batch, parentAlpha: Float) {
            follow()
            // Names and flags must not stand on blank paper
            if (!scene.isOpening) super.draw(batch, parentAlpha)
        }

        /** The scroll pane decides whether to draw this before it is in place. Until then, claim to be everywhere, or all labels blink
         *  whenever the map jumps, such as on the first frame of a turn. */
        fun preventCulling() {
            setPosition(-ANYWHERE, -ANYWHERE)
            setSize(2 * ANYWHERE, 2 * ANYWHERE)
        }

        /** Stay fixed to the view while the scroll pane moves its content */
        fun follow() {
            setPosition(-parent.x, -parent.y)
            setScale(labelScale / mapHolder.scaleX)
            setSize(mapHolder.width, mapHolder.height)
        }
    }

    //region Game state

    /** Call after the tile groups have been updated */
    fun update(civView: CivView) {
        if (scene.isDisposed) return
        // Automation changes the game on a thread of its own. The map stays as it was until that is done.
        if (hasBeenUpdated && worldScreen.autoPlay.autoPlayTurnInProgress) {
            isUpdateDue = true
            Gdx.graphics.requestRendering()
            return
        }
        try {
            updateScene(civView)
            hasBeenUpdated = true
            isUpdateDue = false
        } catch (ex: Throwable) {
            failOrRetry(ex)
        }
    }

    /** Whether the scene is as it was in the last [update], so that [updateSelection] will do */
    val canUpdateSelection get() = hasBeenUpdated && !isUpdateDue && !scene.isDisposed && !worldScreen.autoPlay.autoPlayTurnInProgress

    /** Instead of [update], when nothing but the marks on the tiles and the flags of units has changed */
    fun updateSelection() {
        try {
            isReachStale = true
            areColorsDue = true
            // The panels wait for a bomb that is on its way, and so does the map, see updateScene
            if (blast?.hasGoneOff == false) return
            showLens(lastViews)
            // A signpost shows more while its tile is selected
            val marked = mapHolder.selectedTile
            if (marked != markedTile && (marked?.resource != null || markedTile?.resource != null) || worldScreen.lensController.active != markedLens) updateMarkers(lastViews)
            areSpritesStale = true
            lastActivityNanos = System.nanoTime()
        } catch (ex: Throwable) {
            failOrRetry(ex)
        }
    }

    private var lastViews = emptyList<TileView>()
    private var hasBeenUpdated = false
    private var isUpdateDue = false
    private var retries = 0

    /** If another thread was changing what this was reading, it will work soon */
    private fun failOrRetry(ex: Throwable) {
        val isGameChanging = ex is ConcurrentModificationException || ex is RuntimeException && worldScreen.autoPlay.autoPlayTurnInProgress
        if (!isGameChanging || ++retries > MAX_RETRIES) return fail(ex)
        Log.error("The game changed while the 3D map was looking at it", ex)
        isUpdateDue = true
        Gdx.graphics.requestRendering()
    }

    /** The flat map takes over, so that the game can go on whatever goes wrong here */
    private fun fail(ex: Throwable) {
        rememberFailure("The 3D map has failed, falling back to 2D", ex)
        mapHolder.replaceFailed3DMap(this)
    }

    private fun updateScene(civView: CivView) {
        isReachStale = true
        areColorsDue = true
        chosenStyle = null
        if (DebugUtils.BREAK_3D_MAP_WHILE_RUNNING) throw IllegalStateException("broken on purpose")
        // Nothing is destroyed before the bomb is there. It asks for an update then.
        if (blast?.hasGoneOff == false) return
        this.civView = civView
        val views = tileGroups.map { it.tileView }
        lastViews = views
        val attacks = takeAttacks(civView.getCiv())
        arriving = attacks
        val strikes = worldScreen.gameInfo.attackLog.takeStrikes(civView.getCiv())
        fightsTaken += attacks.size
        strikesTaken += strikes.size
        if (strikes.isNotEmpty()) {
            stagedStrikes.addAll(strikes)
            holdCityHealth()
        }
        // They are staged only after the scene is up to date, but it must not show what came of them
        holdLostCities(attacks.filter { it.takesCity }.mapNotNull { it.cityBefore })
        val razed = razedUnseen()
        scene.update(worldScreen.gameInfo, views, civView, mapHolder.currentTileSetStrings, ::heldHealth, struckUnseen(), razed, sightUnseen(), isRevealHeld = isOwnBlowUnlanded || bystandersTile >= 0)
        holdDiscoveries()
        arriving = emptyList()

        stageAttacks(strikes, attacks)
        collectFigures()
        followMoves()
        noticeEvents()

        showLens(views)
        for ((tile, view) in views.withIndex()) {
            // It still belongs to whoever is about to lose it
            if (tile !in razed) takeOwner(tile, view)
            else tileGroups[tile].layerCityButton.heldCity?.let { nameFromAfar(tile, it) }
        }
        areRealmsStale = true
        updateMarkers(views)
        val lens = worldScreen.lensController.active
        scene.yields.update(views, civView, if (lens == MapLens.Yields) MapYields.Style.Large else if (settings.showTileYields) MapYields.Style.Small else MapYields.Style.Hidden)
        areSpritesStale = true
        lastActivityNanos = System.nanoTime()
    }

    /** The lens, and the grid and the reach of the selected unit */
    private fun showLens(views: List<TileView>) {
        val lensOverlay = worldScreen.lensController.overlay
        for (tile in views.indices) {
            val lensTile = if (lensOverlay.tiles.isEmpty()) null else lensOverlay[views[tile].position()]
            scene.paint.setTint(tile, lensTile?.fill)
            // That there will be no city on a mountain goes without saying
            scene.paint.setOutline(tile, lensTile?.outline, lensTile?.isHatched == true && !scene.field.isMountain(tile))
            scene.paint.setInGrid(tile, mapHolder.lensLayer.isInGrid(tile))
            scene.paint.setInRange(tile, mapHolder.lensLayer.isInRange(tile))
            tileGroups[tile].let { if (it.isMarked) it.layerMisc.hideTerrainOverlayImage() }
        }
    }

    private var markedTile: TileView? = null
    private var markedLens = MapLens.None
    private fun updateMarkers(views: List<TileView>) {
        lookFromScroll(seenFrom)
        val lens = worldScreen.lensController.active
        markedTile = mapHolder.selectedTile
        markedLens = lens
        scene.markers.update(views, civView, mapHolder.selectedTile?.let { grid.indexOf(it) } ?: -1, settings.showResourcesAndImprovements && lens != MapLens.Yields, lens == MapLens.Resources, ::isNearView)
    }

    private val nationColors = HashMap<String, Color>()
    private fun colorOf(nation: Nation) = nationColors.getOrPut(nation.name) { Borders.mapColor(nation.getOuterColor(), nation.getInnerColor(), Color()) }

    /** What the map shows of a tile from afar */
    private fun takeOwner(tile: Int, view: TileView) {
        val owner = if (scene.isExplored(tile)) view.getOwner() else null
        scene.paint.setOwner(tile, owner?.let { colorOf(it.getNation()).let { c -> tone.set(c.r, c.g, c.b, if (view.isLand) 0.46f else 0.24f) } })
        val city = if (owner != null && view.isCityCenter()) view.owningCity() else null
        isCapital[tile] = city?.isCapital() == true
        if (city == null) farLabels.removeCity(tile) else nameFromAfar(tile, city)
    }

    private fun nameFromAfar(tile: Int, city: ForeignCityView) {
        // Of those out of sight we do not know
        val health = if (tileGroups[tile].isViewable(civView)) (heldHealth(tile) ?: city.getHealth()) / city.getMaxHealth().toFloat() else 1f
        farLabels.setCity(tile, city.name, city.owningCiv().civName, city.getNationOuterColor(), city.getCivInnerColor(), city.isCapital(), city.owner() === civView.getCiv(), city.getPopulationCount(), health)
    }

    /** @param aside To make room for another one on the tile
     *  @param isNeeded Even if its model has to be read first and it is far away */
    private fun figureOf(unit: ForeignMapUnitView, tile: Int, aside: Float, isInCity: Boolean, isNeeded: Boolean = false, isAboard: Boolean = isAboardAt(unit, tile)): Figure {
        // Reading the models of a whole world takes a while, and most of it is out of sight
        if (!isNeeded && !isNearView(tile) && scene.models.isUnread(unit, isAboard)) return Figure(unit, tile, aside, 0f, null, isInCity, isAboard).also { it.isUnread = true }
        val model = scene.models.find(unit, isAboard)
        if (!isInCity) return Figure(unit, tile, aside, 0f, model, isAboard = isAboard)
        if (unit.isAirUnit()) return Figure(unit, tile, 0f, 0f, model, isInCity = true)
        val isShip = unit.getBaseUnit().isWaterUnit
        val post = garrisonPost(tile, isShip)
        // Two stand next to each other along the edge of the town, closer if there is no room
        val along = Vector2(post.y, -post.x).nor()
        val share = floatArrayOf(1f, 0.6f, 0.3f).firstOrNull { isFit(tile, isShip, post.x + along.x * aside * it, post.y + along.y * aside * it) } ?: 0.3f
        return Figure(unit, tile, post.x + along.x * aside * share, post.y + along.y * aside * share, model, isInCity = true)
    }

    /**
     *  Where the garrison stands: before the gate, between the town and the edge of the tile, so that no house hides it.
     *  Where the front is a shore or a river it moves along the edge of the town, and ships look for water.
     *  A city wall reaches further than the houses do.
     */
    private fun garrisonPost(tile: Int, isShip: Boolean): Vector2 {
        val city = tileGroups[tile].tileView.owningCity()
        val out = if (isShip) 1.25f else if (city != null && CityBuilder.isWalled(city)) 1.20f else 1f
        if (!isShip) for (post in GARRISON_POSTS) for (share in GARRISON_REACHES)
            if (isRoomForFeet(tile, post.x * out * share, post.y * out * share)) return Vector2(post).scl(out * share)
        return GARRISON_POSTS.firstOrNull { post ->
            floatArrayOf(0f, -0.22f, 0.22f).all { isFit(tile, isShip, post.x * out + it, post.y * out) && !scene.isOnRailway(tile, post.x * out + it * 0.8f, post.y * out) }
        }.let { Vector2(it ?: GARRISON_POSTS[0]).scl(if (it == null) 1f else out) }
    }

    /** Water for ships, dry land for others, at a place given from the middle of the tile */
    private fun isFit(tile: Int, isShip: Boolean, x: Float, z: Float): Boolean {
        scene.field.sample(tile, grid.x[tile] + x, grid.z[tile] + z, sample, heightOnly = true)
        return if (isShip) sample.height < -0.02f else sample.height > 0.03f && sample.river > 0.60f
    }

    /** Whether everybody of a garrison has dry ground or a quay under his feet there, and nobody stands in the town wall */
    private fun isRoomForFeet(tile: Int, x: Float, z: Float): Boolean {
        for (i in GARRISON_ROOM.indices step 2) {
            val atX = x + GARRISON_ROOM[i]
            val atZ = z + GARRISON_ROOM[i + 1]
            if (scene.isInWalls(tile, atX, atZ)) return false
            if (!isFit(tile, false, atX, atZ) && !scene.isQuay(tile, atX, atZ)) return false
        }
        return true
    }

    private fun isAboardAt(unit: ForeignMapUnitView, tile: Int) =
        unit.getBaseUnit().isLandUnit && !unit.getUnit().cache.canMoveOnWater && grid.tileMap.tileList[tile].isWater

    /** The same for somebody who has gone [progress] steps along [tiles]: into the boat where the sand ends, which may be well beyond the edge between the two tiles */
    private fun isAboardOn(unit: ForeignMapUnitView, tiles: IntArray, progress: Float): Boolean {
        val tile = tileOnWay(tiles, progress)
        if (!isAboardAt(unit, tile)) return false
        val leg = progress.toInt().coerceIn(0, max(0, tiles.size - 2))
        val other = if (tiles[leg] == tile) tiles[min(leg + 1, tiles.size - 1)] else tiles[leg]
        val away = Shore.awayFrom(progress)
        // Islands off shore are nothing to get out for
        if (away < Shore.ALWAYS_AFLOAT || isAboardAt(unit, other)) return true
        val x = grid.x[tile] + (grid.wrapNear(grid.x[other], grid.x[tile]) - grid.x[tile]) * away
        val z = grid.z[tile] + (grid.z[other] - grid.z[tile]) * away
        return scene.field.sample(tile, x, z, sample, heightOnly = true).let { sample.height < 0f }
    }

    /** Where the water's edge lies between the two, `null` if there is none or nobody has to cross it */
    private fun landingOf(fight: Fight3D, outcome: Fight3D.Outcome, fromX: Float): Landing? {
        val unit = fight.attacker?.unit ?: return null
        if (outcome.isRanged || !unit.getBaseUnit().isLandUnit || unit.getUnit().cache.canMoveOnWater) return null
        val isFromBoat = isAboardAt(unit, fight.attackFrom)
        if (isFromBoat == scene.field.isWater(fight.target)) return null
        val fromZ = grid.z[fight.attackFrom]
        val x = grid.wrapNear(grid.x[fight.target], fromX) - fromX
        val z = grid.z[fight.target] - fromZ
        val distance = Vector2.len(x, z)
        for (step in 6..SHORE_STEPS) {
            val t = step / SHORE_STEPS.toFloat()
            // The heights of both tiles meet at the edge between them
            val tile = if (t < 0.5f) fight.attackFrom else fight.target
            scene.field.sample(tile, grid.wrapNear(fromX + x * t, grid.x[tile]), fromZ + z * t, sample, heightOnly = true)
            if (sample.height > 0f == isFromBoat) return Landing(distance * t, isFromBoat, shoots = outcome.isGunpowder)
        }
        return null
    }

    /** Whoever crosses a shore gets into a boat or out of it there. @return whether anyone did */
    private fun changeAtShores(): Boolean {
        var hasChanged = false
        for (march in marches) {
            if (march.isFlight) continue
            val figure = figures.firstOrNull { it.unit.id == march.unitId } ?: continue
            if (figure.isAboard == isAboardOn(figure.unit, march.tiles, march.progress)) continue
            hasChanged = true
            splash(figure)
        }
        val fight = fight
        val attacker = fight?.attacker
        if (attacker != null && !attacker.isAircraft && attacker.deathTime < 0f && fight.attackerTile >= 0) {
            val isAboard = if (fight.time < 0f) isAboardOn(attacker.unit, fight.way, fight.wayProgress)
                else if (fight.landing != null) !fight.isAshore && isAboardAt(attacker.unit, fight.attackFrom) else isAboardAt(attacker.unit, fight.attackerTile)
            val boat = fight.boat
            if (isAboard && boat != null) { // back into it
                boat.isEmptyBoat = false
                boat.heldFlag = attacker.heldFlag
                fight.boat = null
                fight.attacker = boat
                hasChanged = true
            } else if (attacker.isAboard != isAboard) {
                if (!isAboard && fight.time >= 0f) {
                    attacker.isEmptyBoat = true
                    fight.boat = attacker
                }
                fight.attacker = figureOf(attacker.unit, attacker.tile, if (attacker.isInCity) 0f else attacker.offsetX, attacker.isInCity, isNeeded = true, isAboard = isAboard).also {
                    it.heldFlag = attacker.heldFlag
                    it.health = attacker.health
                    it.facing = attacker.facing
                }
                if (fight.boat === attacker) attacker.heldFlag = null
                hasChanged = true
                splash(attacker)
            }
        }
        if (hasChanged) collectFigures()
        return hasChanged
    }

    private fun splash(figure: Figure) {
        if (isEconomy || !camera.isVisible(figure.x, figure.z, 0.5f)) return
        for (i in 0..4) {
            val angle = i * 1.26f
            hits.add(Puff(figure.x + 0.16f * unitScale * MathUtils.cos(angle), max(0f, figure.y) + 0.01f, figure.z + 0.12f * unitScale * MathUtils.sin(angle),
                0.24f * unitScale, Puff.SPRAY, 0.55f, 0.22f, MathUtils.cos(angle) * 0.25f, MathUtils.sin(angle) * 0.2f))
        }
    }

    private var hasUnread = false
    private val seenFrom = Map3DCamera()

    /** Including what a fast finger brings into view within a few frames */
    private fun isNearView(tile: Int, margin: Float) = seenFrom.isVisible(grid.wrapNear(grid.x[tile], seenFrom.targetX), grid.z[tile], margin)
    private fun isNearView(tile: Int) = isNearView(tile, 5f)

    private var lastSeenX = Float.NaN
    private var lastSeenY = Float.NaN
    private var lastSeenZoom = 0f

    /** Whether the map has been moved since the last frame */
    private fun seesNewLand(): Boolean {
        if (lastSeenX == mapHolder.scrollX && lastSeenY == mapHolder.scrollY && lastSeenZoom == mapHolder.scaleX) return false
        lastSeenX = mapHolder.scrollX
        lastSeenY = mapHolder.scrollY
        lastSeenZoom = mapHolder.scaleX
        lookFromScroll(seenFrom)
        return true
    }

    /** Those left out by [figureOf], once they are close. @return whether there were any */
    private fun readFiguresAhead(): Boolean {
        if (scene.markers.isRoughNear()) updateMarkers(tileGroups.map { it.tileView })
        if (!hasUnread) return false
        for (figure in figures) if (figure.isUnread && isNearView(figure.tile, READ_AHEAD)) scene.models.readAhead(figure.unit, figure.isAboard)
        if (figures.none { it.isUnread && isNearView(it.tile) }) return false
        collectFigures()
        return true
    }

    /** Where somebody still stands who is going to fall in what is yet to be shown */
    private fun tilesNotTakenYet(): Set<Int> {
        if (stagedFights.isEmpty() && stagedStrikes.isEmpty() && fight == null && blast == null) return emptySet()
        val tiles = HashSet<Int>()
        for (staged in listOfNotNull(currentStaged?.takeIf { it.fight === fight && fight === stagedFight }) + stagedFights)
            if (staged.fight.defender != null || staged.takesCity) tiles.add(staged.fight.target)
        for (strike in strikesUnseen()) strike.fallen.mapTo(tiles) { indexOf(it.place) }
        return tiles
    }

    /** Whoever has moved there since is shown where they were last, or not at all if that is not known */
    private fun waitOutside(unit: ForeignMapUnitView): Figure? {
        val tile = scene.unitTiles[unit.id] ?: return null
        if (unit.isAirUnit() || !scene.isInView(tile)) return null
        lingerers[unit.id] = unit.unitHealth
        return figureOf(unit, tile, 0f, tileGroups[tile].tileView.isCityCenter())
    }

    /** In land the player has lost sight of but does not know it yet. Only who has not moved since, or it would tell more than was seen. */
    private fun lingering(unit: MapUnit?, tile: Int): ForeignMapUnitView? {
        if (unit == null || scene.unitTiles[unit.id] != tile) return null
        lingerers[unit.id] = unit.health
        return worldScreen.selectedGameView.getForeignMapUnitView(unit)
    }
    /** Their health by their id. The flat map has no flags for them, so [holdWounds] makes some. */
    private val lingerers = HashMap<Int, Int>()

    private fun collectFigures() {
        lingerers.clear()
        lookFromScroll(seenFrom)
        val newFigures = ArrayList<Figure>()
        val fight = fight
        val awaited = tilesNotTakenYet()
        for (tile in tileGroups.indices) {
            if (!scene.isExplored(tile)) continue
            val isLost = !tileGroups[tile].isViewable(civView)
            if ((isLost || scene.isRevealHeld) && !scene.isInView(tile)) continue
            val view = tileGroups[tile].tileView
            val military = if (isLost) lingering(worldScreen.gameInfo.tileMap.tileList[tile].militaryUnit, tile) else view.militaryUnit
            val civilian = if (isLost) lingering(worldScreen.gameInfo.tileMap.tileList[tile].civilianUnit, tile) else view.civilianUnit
            // Side by side when both are there
            val side = if (military != null && civilian != null) 0.28f else 0f
            fun add(unit: ForeignMapUnitView, offsetX: Float) {
                if (tile in awaited && !isInFight(unit.id) && scene.unitTiles[unit.id] != tile) {
                    waitOutside(unit)?.let(newFigures::add)
                    return
                }
                if (isInFight(unit.id) || tile == bystandersTile && unit.id != intruder || bystanders.any { it.unit.id == unit.id }) return
                val march = marches.firstOrNull { it.unitId == unit.id && !it.isFlight }
                val isAboard = if (march == null) isAboardAt(unit, tile) else isAboardOn(unit, march.tiles, march.progress)
                newFigures.add(figureOf(unit, tile, offsetX, view.isCityCenter(), isAboard = isAboard).also { it.isWorking = isWorking(it, view) })
            }
            if (civilian != null) add(civilian, -side * 2f)
            if (military != null) add(military, side)
            if (isLost) continue
            // A few of the aircraft based here. Their number is on the banner or the carrier's flag.
            view.getVisibleUnits().filter { it.isAirUnit() }.sortedByDescending { plane -> marches.any { it.unitId == plane.id } }.take(MAX_AIRCRAFT_SHOWN).forEach { if (!isNearView(tile) && scene.models.isUnread(it) || scene.models.find(it) != null) add(it, 0f) }
        }
        val fighters = ArrayList<Figure>()
        for (staged in listOfNotNull(fight) + stagedFights.map { it.fight })
            for (fighter in staged.fighters) {
                if (fighters.none { it.unit.id == fighter.unit.id }) fighters.add(fighter)
                else if (staged !== fight) fighter.heldFlag?.remove() // its turn comes later
            }
        for (bystander in bystanders) {
            newFigures.add(bystander)
            bystander.heldFlag?.let { if (it.parent == null) flagLayer.group.addActor(it) }
        }
        blast?.weapon?.let { newFigures.add(it) }
        releaseDoomed()
        for (strike in strikesUnseen()) for (figure in doomedOf(strike)) {
            newFigures.add(figure)
            figure.heldFlag?.let { if (it.parent == null) flagLayer.group.addActor(it) }
        }
        holdWounds(newFigures)
        for (fighter in fighters) {
            newFigures.add(fighter)
            // Its flag has just been replaced by one that tells the outcome
            fighter.heldFlag?.let { if (it.parent == null) flagLayer.group.addActor(it) }
        }
        for (founding in foundings) newFigures.add(founding.figure)
        fight?.boat?.let(newFigures::add)
        figures = newFigures.sortedBy { grid.z[it.tile] }
        movements.forgetOthers(figures)
        hasUnread = figures.any { it.isUnread }
        areFiguresNew = true
        areGroupsStale = true
    }

    /** Walks units to where they are now if they moved without [animateMovement] being called: other players' and automated ones */
    private fun followMoves() {
        val tileMapView = tileGroups[0].tileView.tileMapView
        // Everyone is new right after loading a game
        val isFirstLook = scene.unitTiles.isEmpty()
        // Some saves have units sharing an id. Each would be taken for the other having moved, on every update again.
        val shared = figures.groupBy { it.unit.id }.filterValues { same -> same.any { it.tile != same[0].tile } }.keys
        for (figure in figures) {
            if (isInFight(figure.unit.id) || figure.unit.id in shared || figure in bystanders || doomed.values.any { figure in it }) continue
            val lastSeen = scene.unitTiles.put(figure.unit.id, figure.tile)
            if (isFirstLook || lastSeen == figure.tile || marches.any { it.unitId == figure.unit.id }) continue
            if (figure.isAircraft) {
                // From one base to another, if both are in sight
                val base = tileGroups[lastSeen ?: continue].tileView
                if (civView.canSeeTile(base) && civView.canSeeTile(tileGroups[figure.tile].tileView)) march(figure.unit, base, listOf(tileGroups[figure.tile].tileView))
                continue
            }
            // Show only the end of the way that lies in view. How the unit got there is not ours to know.
            val way = (figure.unit.getMovementMemories().map { it.position.toHexCoord() } + figure.unit.getTile().position())
                .map { tileMapView.getTile(it) }
                .takeLastWhile { it != null && civView.canSeeTile(it) }.filterNotNull()
                .fold(ArrayList<TileView>()) { list, view -> if (list.lastOrNull() != view) list.add(view); list }
            val start = way.indexOfLast { grid.indexOf(it) == lastSeen }.coerceAtLeast(0)
            if (way.size - start >= 2) march(figure.unit, way[start], way.subList(start + 1, way.size))
            // The game does not remember every tile of whoever attacks twice in a turn
            else if (lastSeen != null && (0 until 6).any { grid.neighbors[figure.tile * 6 + it] == lastSeen } && civView.canSeeTile(tileGroups[lastSeen].tileView))
                march(figure.unit, tileGroups[lastSeen].tileView, listOf(tileGroups[figure.tile].tileView))
        }
    }

    private class Arrow(val from: Int, val to: Int, val type: MapArrowType)
    private val arrows = ArrayList<Arrow>()

    fun resetArrows() = arrows.clear()
    fun addArrow(from: TileView, to: TileView, type: MapArrowType) {
        arrows.add(Arrow(grid.indexOf(from), grid.indexOf(to), type))
    }

    private fun arrowColor(type: MapArrowType) = when (type) {
        MiscArrowTypes.UnitMoving -> PLANNED_ARROW
        MiscArrowTypes.UnitHasAttacked -> ATTACK_ARROW
        is TintedMapArrow -> type.color
        else -> PAST_ARROW
    }

    /** A unit has just been sent off, and the map should stay with it for a moment. Never longer than that takes, and never in the way of what the player does next. */
    val isMarching: Boolean get() {
        for (i in marches.indices) if (marches[i].isWatched) return true
        return false
    }

    /** Lets one of the player's units walk along a path it has already taken in the game */
    fun animateMovement(unit: ForeignMapUnitView, from: TileView, path: List<TileView>) {
        dropStagedFights()
        march(unit, from, path, isOrdered = true)
        // Only some of those at a base are shown, those in the air always
        if (unit.isAirUnit()) collectFigures()
    }

    /** Whoever gets an order while still on the way from the last one goes on from there: what is left of that way, and then the new one */
    private fun wayLeft(unitId: Int, way: IntArray): IntArray {
        val march = marches.firstOrNull { it.unitId == unitId } ?: return way
        if (march.route == null || march.isOver || march.tiles.last() != way[0]) return way
        return march.tiles.copyOfRange(min(march.progress.toInt(), march.tiles.size - 2), march.tiles.size) + way.copyOfRange(1, way.size)
    }

    private fun march(unit: ForeignMapUnitView, from: TileView, path: List<TileView>, isOrdered: Boolean = false) {
        val ordered = (listOf(from) + path).map(grid::indexOf).toIntArray()
        if (ordered.size < 2) return
        val figure = figures.firstOrNull { it.unit.id == unit.id }
        val tiles = wayLeft(unit.id, ordered)
        val xs = FloatArray(tiles.size)
        for (i in tiles.indices) xs[i] = if (i == 0) grid.x[tiles[0]] else grid.wrapNear(grid.x[tiles[i]], xs[i - 1])
        marches.removeAll { it.unitId == unit.id }
        val march = March(unit.id, xs, FloatArray(tiles.size) { grid.z[tiles[it]] }, tiles, unit.isAirUnit(), isOrdered)
        marches.add(march)
        if (tiles !== ordered && figure != null) {
            xs[0] = grid.wrapNear(figure.x, xs[1])
            march.zs[0] = figure.z
        }
        // Others are shown at the end of their way already, so nothing is known of where they stood
        movements.unitScale = unitScale
        movements.plan(march, figure, scene.facings.get(unit.id, Float.NaN), tiles.any(::isNearView), hasLandLegs = unit.getBaseUnit().isLandUnit)
        Gdx.graphics.requestRendering()
    }

    /**
     *  Call before a fight is settled in the game, to be able to show it afterwards.
     *  Then call [showFight], or [cancelFight] if nothing came of it.
     */
    fun prepareFight(attacker: ForeignMapUnitView?, attackFrom: TileView, defender: ForeignMapUnitView?, target: TileView, cityHealth: Int? = null) {
        dropStagedFights()
        endFight()
        releaseBystanders()
        fun take(unit: ForeignMapUnitView?): Figure? {
            val figure = (if (unit?.isAirUnit() == true) aircraftFigure(unit) else figures.firstOrNull { it.unit.id == unit?.id }) ?: return null
            figure.heldFlag = tileGroups[figure.tile].layerUnitFlag.getIcon(figure.unit)
            return figure
        }
        healthBefore = listOfNotNull(attacker, defender).associate { it.id to it.unitHealth }
        fight = Fight3D(take(attacker), take(defender), grid.indexOf(attackFrom), grid.indexOf(target), cityHealth,
            isOwnCity = cityHealth != null && target.owningCity()?.owningCiv()?.getCiv() == civView.getCiv())
        // If the city falls it will be gone
        if (cityHealth != null) fight?.garrison = garrisonOf(grid.indexOf(target))
        if (defender != null || cityHealth != null) holdBystanders(grid.indexOf(target), attacker?.id ?: -1)
        currentStaged = if (cityHealth == null) null else target.owningCity()?.let { Staged(fight!!, UNKNOWN, city = CityBefore(it.getCity())) }
        holdCityHealth()
        Gdx.graphics.requestRendering()
    }

    /** Whoever else is on the tile the player attacks, or is taken there without a fight. The game has them killed, captured or replaced at once. */
    private val bystanders = ArrayList<Figure>()
    /** Where they are, or -1 */
    private var bystandersTile = -1
    /** Who attacks there. Nobody else is new there until it has been seen. */
    private var intruder = -1

    private fun holdBystanders(tile: Int, attacker: Int) {
        bystandersTile = tile
        intruder = attacker
        for (figure in figures) {
            if (figure.tile != tile || figure.unit.id == attacker) continue
            figure.heldCiv = figure.unit.civ()
            if (fight?.isFighting(figure.unit.id) == true) continue
            figure.heldFlag = tileGroups[tile].layerUnitFlag.getIcon(figure.unit)
            bystanders.add(figure)
        }
    }

    /** Now the player has seen it */
    private fun releaseBystanders() {
        if (bystandersTile < 0) return
        bystandersTile = -1
        for (figure in bystanders) {
            figure.heldCiv = null
            if (figure.unit.getUnit().isDestroyed) dropFlag(figure) else releaseFlag(figure)
        }
        bystanders.clear()
        fight?.defender?.heldCiv = null
        collectFigures()
        areSpritesStale = true
        worldScreen.shouldUpdate = true
    }

    /** Taken without a blow: until whoever does it is there */
    private fun awaitArrival(): Boolean {
        if (bystandersTile < 0 || fight != null) return false
        if (marches.any { it.unitId == intruder }) return true
        releaseBystanders()
        return true
    }

    /** Of the two in the player's own fight, as they were before it */
    private var healthBefore = emptyMap<Int, Int>()

    /** A fight of the player's own whose blow has not landed yet: the game has settled it already */
    private val isOwnBlowUnlanded get() = fight?.let { it !== stagedFight && !it.isDefenderHit && it.outcome?.isWithdrawal != true } == true

    private fun heldOwnHealth(id: Int): Int? {
        val fight = fight?.takeIf { it !== stagedFight && it.outcome?.isWithdrawal != true } ?: return null
        val isHit = when (id) {
            fight.attacker?.unit?.id -> fight.isAttackerHit
            fight.defender?.unit?.id -> fight.isDefenderHit
            else -> return null
        }
        return if (isHit) null else healthBefore[id]
    }

    private fun garrisonOf(tile: Int) = figures.firstOrNull { it.tile == tile && it.isInCity && !it.isAircraft && !it.unit.isCivilian() && it.model != null }

    fun cancelFight() = endFight()

    /** @param interceptor Who struck at an attacking aircraft on its way */
    fun showFight(outcome: Fight3D.Outcome, interceptor: MapUnit? = null) {
        val fight = fight ?: return
        fight.interceptor = interceptor?.let(::interceptorFigure)
        if (outcome.damageToAttacker == 0 && outcome.damageToDefender == 0 && outcome.sweep == null) {
            val refuge = fight.defender?.let { grid.indexOf(it.unit.getTile()) } ?: fight.target
            // Taken prisoner, or there is nothing to be seen of one of them
            if (!outcome.isWithdrawal || refuge == fight.target || fight.attacker == null) {
                if (outcome.isWithdrawal && refuge != fight.target) announceWithdrawal(fight.defender, fight.target)
                val prisoner = fight.defender?.takeIf { !outcome.isWithdrawal }
                val flag = prisoner?.heldFlag
                prisoner?.heldFlag = null
                if (prisoner != null) bystanders.add(prisoner)
                endFight()
                prisoner?.heldFlag = flag
                return collectFigures()
            }
            setRefuge(fight, refuge)
        }
        begin(fight, outcome)
    }

    /** Where the defender goes before the blow lands */
    private fun setRefuge(fight: Fight3D, refuge: Int) {
        val target = fight.target
        fight.refuge = Vector2(grid.wrapNear(grid.x[refuge], grid.x[target]) - grid.x[target], grid.z[refuge] - grid.z[target])
        fight.isRefugeHidden = !civView.canSeeTile(tileGroups[refuge].tileView)
    }

    /** As it is now, or a new one if there were too many at its base for it to be shown. `null` if the player cannot know who it was. */
    private fun interceptorFigure(unit: MapUnit): Figure? {
        if (figures.none { it.unit.id == unit.id } && unit.civ != civView.getCiv() && unit.currentTile !in civView.getCiv().viewableTiles) return null
        return aircraftFigure(worldScreen.selectedGameView.getForeignMapUnitView(unit))
    }

    /** Only a few of the aircraft at a base are shown, and those far from the view may not have been read yet. Whoever flies into a fight has to be seen all the same. */
    private fun aircraftFigure(unit: ForeignMapUnitView): Figure? = Fighters.shownOrNew(figures, { it.unit.id == unit.id }, { it.model != null }) {
        val base = unit.getTile()
        figureOf(unit, grid.indexOf(base), 0f, base.isCityCenter(), isNeeded = true).also(::placeAircraft)
    }

    private fun begin(fight: Fight3D, outcome: Fight3D.Outcome) {
        val attacker = fight.attacker
        val straight = attacker?.let { wayToAttack(it, fight.attackFrom) } ?: intArrayOf(fight.attackFrom)
        val way = if (attacker == null) straight else wayLeft(attacker.unit.id, straight)
        for (fighter in fight.fighters) marches.removeAll { it.unitId == fighter.unit.id }
        val xs = FloatArray(way.size)
        for (i in way.indices) xs[i] = grid.wrapNear(grid.x[way[i]], if (i == 0) camera.targetX else xs[i - 1])
        val zs = FloatArray(way.size) { grid.z[way[it]] }
        movements.unitScale = unitScale
        val approach = if (attacker == null || attacker.isAircraft) null else movements.approach(way, xs, zs, attacker)
        val city = tileGroups[fight.target].tileView.owningCity()
        if (fight.cityHealth != null && !outcome.isRanged && city != null) {
            if (fight.garrison == null) fight.garrison = garrisonOf(fight.target)
            // Those who go out to meet them need firm ground, the ships of a port stay where they are
            val isShip = fight.garrison?.unit?.getBaseUnit()?.isWaterUnit == true
            fight.defendCity(
                if (CityBuilder.isWalled(city)) 1.18f else 1f,
                xs.last() - grid.wrapNear(grid.x[fight.target], xs.last()), grid.z[way.last()] - grid.z[fight.target]
            ) { x, z -> !isShip && isFit(fight.target, false, x, z) }
            fight.garrison?.let { guard -> marches.removeAll { it.unitId == guard.unit.id } }
        } else if (fight.garrison != null) {
            fight.garrison = null
            collectFigures()
        }
        fight.way = way
        fight.boat = null
        fight.landing = landingOf(fight, outcome, xs.last())
        fight.begin(outcome, xs, zs, grid.wrapNear(grid.x[fight.target], xs.last()), grid.z[fight.target], approach)
        Gdx.graphics.requestRendering()
    }

    /** Call before the strike is carried out in the game. @param radius In tiles */
    fun showNuke(weapon: ForeignMapUnitView, target: TileView, radius: Int) {
        dropStagedFights()
        endFight()
        showBlast(weapon, grid.indexOf(weapon.getTile()), grid.indexOf(target), radius)
    }

    private fun showBlast(weapon: ForeignMapUnitView, from: Int, to: Int, radius: Int) {
        val toX = grid.wrapNear(grid.x[to], camera.targetX)
        val figure = scene.models.find(weapon)?.let { Figure(weapon, from, 0f, 0f, it) }
        figure?.formation = ALONE
        blast = Blast3D(
            figure, grid.wrapNear(grid.x[from], toX), grid.z[from], toX, grid.z[to], scene.groundHeight(to, sample), (radius + 0.6f) * 2 * HexGrid3D.HALF_ROW,
            // The strongest of the base game is 2
            girth = 1 + 0.20f * ((weapon.getBaseUnit().getMatchingUniques(UniqueType.NuclearWeapon).maxOfOrNull { it.params[0].toInt() } ?: 1) - 1).coerceIn(0, 1)
        )
        blastTile = to
        blastReach = radius
        blast?.let(::lookUpAt)
        collectFigures()
        Gdx.graphics.requestRendering()
    }

    private val clouds = ArrayList<Mushroom>()

    /** How far up the screen the camera looks beyond its usual place, in world units. Else there would be no room for the cloud above a city in the middle. */
    private val cloudLook = Glide()

    /** What the camera will see from there */
    private val cloudCamera = Map3DCamera()
    private fun lookFromScroll(camera: Map3DCamera, ahead: Float) = lookFromScroll(camera, mapHolder.visualScrollX, mapHolder.visualScrollY - ahead * MAP_UNITS_PER_WORLD_UNIT)

    private fun lookUpAt(blast: Blast3D) {
        lookFromScroll(cloudCamera, 0f)
        if (closeUp != null || isMovedByHand() || !cloudCamera.isVisible(blast.toX, blast.toZ, 0f)) return
        val high = min(worldScreen.topBar.y - mapHolder.y, cloudCamera.gdxCamera.viewportHeight)
        val foot = cloudCamera.project(blast.toX, blast.groundY, blast.toZ, tmp2).y
        val pixels = cloudCamera.project(blast.toX, blast.groundY, blast.toZ - 1f, tmp2).y - foot
        // Never so far that the place itself comes near the lower edge, where the panels are
        val most = ((foot - high * cloudFoot) / pixels).coerceAtLeast(0f)
        val panels = worldScreen.getHudRects()
        // No further than the cloud needs. From afar there is room as it is.
        var ahead = 0f
        for (step in 0..LOOK_STEPS) {
            val next = most * step / LOOK_STEPS
            lookFromScroll(cloudCamera, next)
            // A panel at the side may reach higher
            if (step > 0 && isBehind(panels, cloudCamera.project(blast.toX, blast.groundY, blast.toZ, tmp2))) break
            ahead = next
            if (cloudHeight(blast) >= fullHeight(blast)) break
        }
        cloudLook.goTo(ahead, LOOK_UP_SECONDS)
    }

    /** How high on the screen the place of a strike is to be at least, as a share of what is below the top bar */
    private val cloudFoot get() = if (mapHolder.height > mapHolder.width) CLOUD_FOOT_UPRIGHT else CLOUD_FOOT

    /** @param at as [Map3DCamera.project] gives it, is changed */
    private fun isBehind(panels: List<Rectangle>, at: Vector2): Boolean {
        mapHolder.localToStageCoordinates(at.scl(1f / mapHolder.scaleX, 1f / mapHolder.scaleY))
        return panels.any { it.contains(at) }
    }

    /** Whether [lookUpAt] would bring the tile behind a panel, so that there is no good view of a strike on it from here */
    private fun isCloudCramped(tile: Int): Boolean {
        val x = grid.wrapNear(grid.x[tile], camera.targetX)
        val at = camera.project(x, scene.groundHeight(tile, sample), grid.z[tile], tmp2)
        // The cloud would be cut off at the side
        if (at.x !in camera.gdxCamera.viewportWidth * 0.32f..camera.gdxCamera.viewportWidth * 0.68f) return true
        at.y = min(at.y, min(worldScreen.topBar.y - mapHolder.y, camera.gdxCamera.viewportHeight) * cloudFoot)
        return isBehind(worldScreen.getHudRects(), at)
    }

    /** By fingers, the wheel or a flick */
    private fun isMovedByHand() = mapHolder.isPanning || mapHolder.isFlinging || mapHolder.isZooming()

    /** @return whether the camera is on its way there or back */
    private fun advanceCloudLook(delta: Float): Boolean {
        if (cloudLook.value == 0f && !cloudLook.isMoving) return false
        // Whoever moves the map now goes on from what is on the screen, and nothing takes them back
        if (isMovedByHand() || closeUp != null) {
            mapHolder.scrollY -= cloudLook.value * MAP_UNITS_PER_WORLD_UNIT
            mapHolder.updateVisualScroll()
            cloudLook.stop()
            return true
        }
        // Before a fight is shown it is back where it was
        if (cloudLook.target != 0f && blast == null && stagedStrikes.isEmpty() && (stagedFights.isNotEmpty() || clouds.none { it.isWorthLooking })) cloudLook.goTo(0f, LOOK_BACK_SECONDS)
        areSpritesStale = true
        return cloudLook.advance(delta)
    }

    /** From afar it would be a mere puff, so there it is larger than life, like the units */
    private fun fullHeight(blast: Blast3D): Float {
        val foot = cloudCamera.project(blast.toX, blast.groundY, blast.toZ, tmp2).y
        val rise = cloudCamera.project(blast.toX, blast.groundY + 1f, blast.toZ - Mushroom.LEAN, tmp2).y - foot
        // Even smaller where there are only names and badges, not to hide half of them
        val afar = smoothStep(FAR_FROM_ZOOM, FAR_FULL_ZOOM, mapHolder.scaleX)
        val smallest = mix(SMALLEST_CLOUD, SMALLEST_CLOUD_AFAR, afar)
        // The stronger the weapon, the higher
        // From afar all of it is small, and the difference has to be larger to be seen
        return mix(blast.girth, if (blast.girth > 1f) 1.02f else 0.82f, afar) * max(blast.radius * 1.5f, min(cloudCamera.gdxCamera.viewportHeight, cloudCamera.gdxCamera.viewportWidth) * smallest / rise / Mushroom.topOf(1f))
    }

    /** As high as it can be with its cap still on the screen as [cloudCamera] sees it, below the top bar, and between the sides. Close by it would be a pillar without a top. */
    private fun cloudHeight(blast: Blast3D): Float {
        val highest = fullHeight(blast)
        if (!cloudCamera.isVisible(blast.toX, blast.toZ, 0f)) return highest
        val ceiling = min(worldScreen.topBar.y - mapHolder.y, cloudCamera.gdxCamera.viewportHeight) * 0.97f
        fun fits(height: Float): Boolean {
            val top = height * Mushroom.topOf(blast.girth)
            val aside = height * Mushroom.WIDTH * blast.girth / 2
            // Nothing above or behind the camera can be seen, and it would be found in the wrong place
            if (blast.groundY + top * 1.3f > cloudCamera.gdxCamera.position.y) return false
            if (cloudCamera.project(blast.toX, blast.groundY + top, blast.toZ - top * Mushroom.LEAN, tmp2).y > ceiling) return false
            val left = cloudCamera.project(blast.toX - aside, blast.groundY + height, blast.toZ - height * Mushroom.LEAN, tmp2).x
            return cloudCamera.project(blast.toX + aside, blast.groundY + height, blast.toZ - height * Mushroom.LEAN, tmp2).x - left < cloudCamera.gdxCamera.viewportWidth * 0.9f
        }
        if (fits(highest)) return highest
        var low = LOWEST_CLOUD
        var high = highest
        repeat(8) { ((low + high) / 2).let { if (fits(it)) low = it else high = it } }
        return low
    }

    private fun advanceClouds(delta: Float): Boolean {
        if (clouds.isEmpty()) return false
        clouds.removeAll { !it.advance(delta) }
        areSpritesStale = true
        return true
    }

    /** @return whether a strike is being shown */
    private fun advanceBlast(delta: Float): Boolean {
        val blast = blast ?: return false
        val wasFlying = !blast.hasGoneOff
        if (!blast.advance(delta)) {
            this.blast = null
            fallingStrike = null
        }
        if (wasFlying && blast.hasGoneOff) {
            lookFromScroll(cloudCamera, cloudLook.target)
            clouds.add(blast.cloud(cloudHeight(blast)))
            putPlatesAway()
            holdCityHealth()
            collectFigures()
            worldScreen.shouldUpdate = true
        }
        // The names come back as the fireball fades: that is when one wants to see what is left of a city
        if (blast.secondsSince >= PLATES_BACK_SECONDS) showPlates()
        if (this.blast == null) {
            worldScreen.shouldUpdate = true // for what was held back
            showPlates()
            collectFigures()
        }
        areSpritesStale = true
        return true
    }

    private fun isInFight(unitId: Int) = blast?.weapon?.unit?.id == unitId ||  fight?.isFighting(unitId) == true || stagedFights.any { it.fight.isFighting(unitId) }

    /** The player lost a city by it. The view goes there, wherever that is. */
    private fun isLoss(attack: AttackLog.Entry, civ: Civilization) = attack.takesCity && attack.defenderCiv == civ

    /** The player's city or unit is lost, or a unit of theirs has beaten off an attacker for good */
    private fun isOwnOutcome(attack: AttackLog.Entry, civ: Civilization): Boolean {
        if (isLoss(attack, civ)) return true
        if (attack.defenderCiv != civ) return false
        val outcome = BattleTableHelpers.run { worldScreen.outcomeOf(attack) }
        return outcome.defenderDies || outcome.attackerDies
    }

    /** Whether the last thing the replay showed was the player's own loss or win */
    var isViewOnOwnOutcome = false
        private set

    /**
     *  For timing the replay, never in a shipped build (`-Dunciv.replayTest=true`): the recorded turn is played
     *  twice from the same view, going to every fight that involves the player and then only as the game does,
     *  and each is timed.
     */
    private inner class ReplayTest {
        private var strikes = emptyList<AttackLog.Strike>()
        private var attacks = emptyList<AttackLog.Entry>()
        private var unitTiles = emptyMap<Int, Int>()
        private var scrollX = 0f
        private var scrollY = 0f
        private var pass = 2
        private var started = 0L
        private var shownSeconds = 0f
        val isOldRule get() = pass == 0
        var visits = 0

        fun record(strikes: List<AttackLog.Strike>, attacks: List<AttackLog.Entry>, unitTiles: Map<Int, Int>, scrollX: Float, scrollY: Float) {
            if (strikes.isEmpty() && attacks.isEmpty()) return
            this.strikes = strikes
            this.attacks = attacks
            this.unitTiles = HashMap(unitTiles)
            this.scrollX = scrollX
            this.scrollY = scrollY
            pass = 0
            begin()
        }

        private fun begin() {
            started = TimeUtils.millis()
            shownSeconds = 0f
            visits = 0
        }

        fun step(delta: Float) {
            if (pass > 1) return
            if (isReplaying) {
                shownSeconds += delta
                return
            }
            println("REPLAY ${if (isOldRule) "visiting all of ours" else "as played"}: $visits visits, ${(TimeUtils.millis() - started) / 1000f} s clock, $shownSeconds s animation, ${attacks.size} fights, ${strikes.size} strikes")
            if (++pass > 1) return
            // Once more, at once, so that no card comes in between
            strikeGoneTo = null
            mapHolder.scrollX = scrollX
            mapHolder.scrollY = scrollY
            mapHolder.updateVisualScroll()
            scene.unitTiles.putAll(unitTiles)
            cheers.clear()
            begin()
            stagedStrikes.addAll(strikes)
            stage(attacks)
            collectFigures()
        }
    }

    private var strikeGoneTo: AttackLog.Strike? = null

    /** A flight across the world shows nothing and takes long: far away, the view is just there */
    private fun flyTo(tile: Int) {
        replayTest?.let { it.visits++ }
        val isFar = Vector2.len(grid.wrapNear(grid.x[tile], camera.targetX) - camera.targetX, grid.z[tile] - camera.targetZ) > FLY_NO_FURTHER
        mapHolder.panTo(tileGroups[tile].tileView.position(), immediately = isFar)
    }

    /**
     *  Whether the view goes to a fight it does not show already. Narrow on purpose: in a world war there is
     *  somebody of the player's in fights all over the map. Home, and the fall of a friend's city, are worth it.
     */
    private fun isWorthAVisit(attack: AttackLog.Entry, civ: Civilization): Boolean {
        if (replayTest?.isOldRule == true) return isOurConcern(attack, civ)
        val target = worldScreen.gameInfo.tileMap[attack.target]
        if (attack.takesCity && isFriend(attack.defenderCiv, civ)) return true
        if (attack.defender == null && !attack.isSweep && attack.defenderCiv == civ) return true // our city
        return isOurConcern(attack, civ) && isNearHome(target, civ)
    }

    private fun isWorthAVisit(strike: AttackLog.Strike, civ: Civilization): Boolean {
        val tiles = worldScreen.gameInfo.tileMap[strike.target].getTilesInDistance(strike.radius)
        val hitsUs = tiles.any { tile -> tile.getOwner() == civ || tile.getUnits().any { it.civ == civ } }
        if (replayTest?.isOldRule == true) return hitsUs
        return hitsUs && isNearHome(worldScreen.gameInfo.tileMap[strike.target], civ)
    }

    private fun isNearHome(tile: Tile, civ: Civilization) =
        civ.cities.any { it.getCenterTile().aerialDistanceTo(tile) <= HOME_TILES }

    private fun isFriend(other: Civilization, civ: Civilization) = other != civ && (other.allyCiv == civ
        || civ.getDiplomacyManager(other)?.diplomaticStatus == DiplomaticStatus.DefensivePact)

    /** By or against the player's own, or on their land */
    private fun isOurConcern(attack: AttackLog.Entry, civ: Civilization) = attack.defenderCiv == civ
        || attack.attacker?.civ == civ || worldScreen.gameInfo.tileMap[attack.target].getOwner() == civ

    private fun takeAttacks(civ: Civilization): List<AttackLog.Entry> =
        worldScreen.gameInfo.attackLog.take(civ).filter { it.damageToAttacker > 0 || it.damageToDefender > 0 || it.isSweep || it.takesCity || it.withdrew }

    /** Puts everyone who fought during the other players' turn back to where they were before, for [advanceStagedFights] to show how it went */
    private fun stageAttacks(strikes: List<AttackLog.Strike>, attacks: List<AttackLog.Entry>) {
        replayTest?.record(strikes, attacks, scene.unitTiles, mapHolder.scrollX, mapHolder.scrollY)
        stage(attacks)
    }

    /** Lands whose look before the bombs fell cannot be told from the game any more */
    private fun razedUnseen(): Set<Int> {
        val razed = stagedStrikes.flatMapTo(HashSet(heldLands.keys)) { strike -> strike.razed.map(::indexOf) }
        // A camp is gone as soon as somebody enters it
        if (isOwnBlowUnlanded) fight?.let { razed.add(it.target) }
        return razed
    }

    private fun indexOf(place: HexCoord) = worldScreen.gameInfo.tileMap[place].zeroBasedIndex

    /** Of those staged, all whose blow has not been seen yet */
    private fun fightsUnseen() = listOfNotNull(currentStaged?.takeIf { it.fight === fight && !it.fight.isDefenderHit }) + stagedFights

    /** Not in [stagedFights] yet */
    private var arriving = emptyList<AttackLog.Entry>()

    /** Tiles the player has lost sight of by something that is still to be seen */
    private fun sightUnseen(): Set<Int> {
        val sight = HashSet<Int>()
        for (strike in strikesUnseen()) sight.addAll(strike.lostSight)
        for (staged in fightsUnseen()) sight.addAll(staged.lostSight)
        for (attack in arriving) sight.addAll(attack.lostSight)
        return sight
    }

    /** Land that changes hands in something that is still to be seen */
    private val heldLands = HashMap<Int, CityBefore>()
    fun heldLand(tile: Int) = heldLands[tile]
    /** New land that the player's own attack has uncovered, but whose blow has not landed */
    fun isUnrevealed(tile: Int) = (isOwnBlowUnlanded || bystandersTile >= 0) && !scene.isExplored(tile)

    /** Cities that have been wiped out or conquered keep their plates and their land until the player sees it happen */
    private fun holdLostCities(arriving: List<CityBefore>) {
        val lost = HashMap<Int, CityBefore>()
        for (city in stagedStrikes.flatMap { it.lostCities } + fightsUnseen().filter { it.takesCity }.mapNotNull { it.city } + arriving) lost.getOrPut(indexOf(city.place)) { city }
        heldLands.clear()
        for (city in lost.values) for (place in city.lands) heldLands[indexOf(place)] = city
        for ((tile, group) in tileGroups.withIndex()) {
            val layer = group.layerCityButton
            val city = lost[tile]
            if (city == null && layer.heldCity == null) continue
            layer.heldCity = if (city != null && scene.isExplored(tile)) layer.heldCity ?: worldScreen.selectedGameView.getFormerCityView(city) else null
            layer.update(civView)
        }
    }

    /** Units that the bombs have killed, still standing where they were */
    private val doomed = HashMap<AttackLog.Strike, List<Figure>>()
    private fun doomedOf(strike: AttackLog.Strike) = doomed.getOrPut(strike) {
        val gameView = worldScreen.selectedGameView
        strike.fallen.mapNotNull { fallen ->
            val tile = worldScreen.gameInfo.tileMap[fallen.place].zeroBasedIndex
            if (!scene.isExplored(tile) || !scene.isInView(tile) || !fallen.unit.isVisibleTo(civView.getCiv())) return@mapNotNull null
            val isPair = strike.fallen.any { it !== fallen && it.place == fallen.place }
            val view = gameView.getForeignMapUnitView(fallen.unit)
            figureOf(view, tile, if (!isPair) 0f else if (view.isCivilian()) -0.56f else 0.28f, isInCity = strike.cities.any { it.place == fallen.place }).also {
                it.heldFlag = UnitIconGroup(view, 30f, fallen.health).apply { setPosition(OFF_SCREEN, OFF_SCREEN) }
                it.health = fallen.health
            }
        }
    }

    private val woundedFlags = HashMap<Int, UnitIconGroup>()
    /** The flags of those a bomb has hurt tell how they were before, until it has fallen */
    private fun holdWounds(figures: List<Figure>) {
        val health = HashMap<Int, Int>()
        for (strike in strikesUnseen()) for (unit in strike.wounded) if (unit.unit.id !in health) health[unit.unit.id] = unit.health
        for ((id, now) in lingerers) health.getOrPut(id) { now }
        if (health.isEmpty() && woundedFlags.isEmpty()) return
        val flags = woundedFlags.entries.iterator()
        while (flags.hasNext()) flags.next().let {
            if (it.key !in health) {
                it.value.remove()
                flags.remove()
            }
        }
        for (figure in figures) {
            if (figure.isAircraft || figure.heldFlag != null) continue
            val before = health[figure.unit.id] ?: continue
            val flag = woundedFlags.getOrPut(figure.unit.id) { UnitIconGroup(figure.unit, 30f, before).apply { setPosition(OFF_SCREEN, OFF_SCREEN) } }
            figure.heldFlag = flag
            figure.health = before
            if (flag.parent == null) flagLayer.group.addActor(flag)
        }
    }

    /** Those of bombs that have fallen by now are gone */
    private fun releaseDoomed() {
        if (doomed.isEmpty()) return
        val left = strikesUnseen()
        val gone = doomed.keys.filter { it !in left }
        for (strike in gone) doomed.remove(strike)!!.forEach(::dropFlag)
    }

    private fun strikesUnseen() = listOfNotNull(fallingStrike.takeIf { isBombInFlight }) + stagedStrikes

    /** What the bombs have done there is not to be seen before they fall. Whoever takes one from [stagedStrikes] sees to it that there is an update. */
    private fun struckUnseen(): Set<Int> {
        if (stagedStrikes.isEmpty()) return emptySet()
        val tiles = worldScreen.gameInfo.tileMap
        return stagedStrikes.flatMapTo(HashSet()) { strike -> tiles[strike.target].getTilesInDistance(strike.radius).map { it.zeroBasedIndex } }
    }

    internal val isBeingTimed get() = replayTest != null

    private val replayTest = if (System.getProperty("unciv.replayTest") == null) null else ReplayTest()

    private fun stage(attacks: List<AttackLog.Entry>) {
        val civ = civView.getCiv()
        isViewOnOwnOutcome = false
        if (attacks.isEmpty()) return
        val tiles = worldScreen.gameInfo.tileMap
        val gameView = worldScreen.selectedGameView
        val lastTiles = HashMap(scene.unitTiles)
        // What happened to the player comes before what others did to each other
        val shown = if (attacks.size <= MAX_STAGED) attacks else {
            val lost = attacks.filter { isLoss(it, civ) }
            val own = lost + (attacks.filter { it.defenderCiv == civ } - lost.toSet())
            val chosen = (own + (attacks - own.toSet())).take(MAX_STAGED).toSet()
            attacks.filter { it in chosen }
        }.let { chosen -> ReplayOrder.lossesLast(chosen, { isLoss(it, civ) }, { it.target }, { listOfNotNull(it.attacker, it.defender, it.interception?.interceptor) }) }
        if (shown.size < attacks.size) {
            ReplayOverflow.tell(civ, attacks, shown)
            worldScreen.shouldUpdate = true // to show the notification
        }
        var oursBefore = 0
        for (attack in shown) {
            val from = grid.indexOf(gameView.getTile(tiles[attack.from]))
            val target = grid.indexOf(gameView.getTile(tiles[attack.target]))
            fun figureOf(unit: MapUnit?, tile: Int, health: Int): Figure? {
                val view = gameView.getForeignMapUnitView(unit ?: return null)
                return figureOf(view, tile, 0f, isInCity = tiles[attack.target].isCityCenter() && tile == target, isNeeded = view.isAirUnit()).also {
                    it.heldFlag = UnitIconGroup(view, 30f, health).apply { setPosition(OFF_SCREEN, OFF_SCREEN) } // until it has a place
                    it.health = health
                }
            }
            // It came from where it was last seen, unless part of the way was out of sight
            var start = from
            val lastSeen = attack.attacker?.let { lastTiles[it.id] }
            if (lastSeen != null && lastSeen != from && !attack.attacker.baseUnit.isAirUnit()) {
                val way = wayFrom(attack.attacker.movementMemories, lastSeen, from)
                if (way != null && way.all { civView.canSeeTile(tileGroups[it].tileView) }) start = lastSeen
            }
            val fight = Fight3D(
                figureOf(attack.attacker, start, attack.attackerHealth), figureOf(attack.defender, target, attack.defenderHealth), from, target,
                if (attack.defender == null && !attack.isSweep) attack.defenderHealth else null,
                // Fights the player has no part in pass quickly
                Fight3D.speedOfOthers(shown.size) * if (isOurConcern(attack, civ)) Fight3D.speedOfOurs(oursBefore++, isLoss(attack, civ)) else FOREIGN_SPEED,
                isOwnCity = attack.defender == null && !attack.isSweep && attack.defenderCiv == civ
            )
            fight.interceptor = attack.interception?.interceptor?.let(::interceptorFigure)
            attack.attacker?.let { lastTiles[it.id] = if (attack.advances) target else from }
            if (attack.withdrew && attack.defender != null) {
                val refuge = grid.indexOf(gameView.getTile(tiles[ReplayOrder.refugeOf(attack, attacks, { it.defender }, { it.target }, now = attack.defender.getTile().position)]))
                setRefuge(fight, refuge)
                lastTiles[attack.defender.id] = refuge
            }
            stagedFights.add(Staged(fight, BattleTableHelpers.run { worldScreen.outcomeOf(attack) }, isLoss = isLoss(attack, civ), isWorthAVisit = isWorthAVisit(attack, civ),
                isOwnOutcome = isOwnOutcome(attack, civ), city = attack.cityBefore, hasTakenCity = attack.takesCity, lostSight = attack.lostSight))
        }
        stillSeconds = 0f
        holdCityHealth()
    }

    /** Begins the next fight when the last is over and the player can see it. @return whether there is something to wait for */
    private fun advanceStagedFights(delta: Float): Boolean {
        if (stagedFights.isEmpty() && stagedStrikes.isEmpty() || fight != null || blast != null) return false
        // Closing a popup draws a new frame by itself. A toast covers little and goes by itself: no reason to wait.
        if (worldScreen.popups.any { it.isVisible && it !is ToastPopup }) return false
        // The view moves to the first unit when a turn begins
        stillSeconds = if (isCameraMoving || stagedStrikes.isEmpty() && cloudLook.value != 0f) 0f else stillSeconds + delta
        if (stillSeconds < STILL_BEFORE_FIGHT) return true
        while (stagedStrikes.isNotEmpty()) {
            val strike = stagedStrikes.first()
            val gameView = worldScreen.selectedGameView
            val tiles = worldScreen.gameInfo.tileMap
            val target = grid.indexOf(gameView.getTile(tiles[strike.target]))
            // At an edge or behind a panel it would be seconds of nothing happening. A strike on us is worth
            // going to, another is let be. If it is in sight, it is brought to where there is room for all of it.
            if (strike !== strikeGoneTo && if (isInSight(target)) isCloudCramped(target) else isWorthAVisit(strike, civView.getCiv())) {
                strikeGoneTo = strike
                stillSeconds = 0f
                flyTo(target)
                return true
            }
            stagedStrikes.removeFirst()
            if (strike !== strikeGoneTo && !isInSight(target)) {
                holdCityHealth()
                worldScreen.shouldUpdate = true
                continue
            }
            fallingStrike = strike
            showBlast(gameView.getForeignMapUnitView(strike.weapon), grid.indexOf(gameView.getTile(tiles[strike.from])), target, strike.radius)
            blast?.speed = REPLAY_BLAST_SPEED
            isViewOnOwnOutcome = strike === strikeGoneTo && isWorthAVisit(strike, civView.getCiv())
            return true
        }
        while (stagedFights.isNotEmpty()) {
            val next = stagedFights.removeFirst()
            val target = next.fight.target
            // Nobody should learn from a list that a city is gone, and what concerns the player is gone to. A fight
            // of others is shown where it can be seen: at an edge or behind a panel it is seconds of nothing.
            val isSeen = isInSight(target)
            if (!isSeen && next.mayGoThere && (next.isLoss || next.isWorthAVisit)) {
                next.mayGoThere = false
                stagedFights.addFirst(next)
                stillSeconds = 0f
                flyTo(target)
                return true
            }
            // Once there, it is shown even if a button covers part of it
            if (!isSeen && (next.mayGoThere || !camera.isVisible(grid.wrapNear(grid.x[target], camera.targetX), grid.z[target], 0f))) {
                next.fight.fighters.forEach(::releaseFlag)
                continue
            }
            fight = next.fight
            stagedFight = next.fight
            currentStaged = next
            isViewOnOwnOutcome = next.isOwnOutcome
            begin(next.fight, next.outcome)
            break
        }
        holdCityHealth()
        collectFigures()
        areSpritesStale = true
        return true
    }

    /** On the screen with a margin, and not behind a button or panel: less strict than [isWellInView] */
    private fun isInSight(tile: Int): Boolean {
        val x = grid.wrapNear(grid.x[tile], camera.targetX)
        if (!camera.isVisible(x, grid.z[tile], 0f)) return false
        val at = camera.project(x, scene.groundHeight(tile, sample), grid.z[tile], tmp2)
        val width = camera.gdxCamera.viewportWidth
        val height = camera.gdxCamera.viewportHeight
        return at.x in width * 0.06f..width * 0.94f && at.y in height * 0.14f..height * 0.86f && !isCovered(tile)
    }

    /** Not at an edge or behind the buttons there */
    private fun isWellInView(tile: Int): Boolean {
        val x = grid.wrapNear(grid.x[tile], camera.targetX)
        if (!camera.isVisible(x, grid.z[tile], 0f)) return false
        val at = camera.project(x, scene.groundHeight(tile, sample), grid.z[tile], tmp2)
        val width = camera.gdxCamera.viewportWidth
        val height = camera.gdxCamera.viewportHeight
        return at.x in width * 0.25f..width * 0.75f && at.y in height * 0.30f..height * 0.72f && !isCovered(tile)
    }

    /** Whether a button or a panel lies over the units on a tile */
    private fun isCovered(tile: Int): Boolean {
        val x = grid.wrapNear(grid.x[tile], camera.targetX)
        val y = scene.groundHeight(tile, sample)
        val stage = mapHolder.stage ?: return false
        for (rise in 0..1) {
            camera.project(x, y + rise * HEAD_HEIGHT * unitScale, grid.z[tile], tmp2)
            mapHolder.localToStageCoordinates(tmp2.scl(1f / mapHolder.scaleX, 1f / mapHolder.scaleY))
            if (tmp2.x < 0f || tmp2.x > stage.width || tmp2.y < 0f || tmp2.y > worldScreen.topBar.y) return true
            val there = stage.hit(tmp2.x, tmp2.y, true) ?: continue
            if (!there.isDescendantOf(mapHolder)) return true
        }
        return false
    }

    private var stagedFight: Fight3D? = null
    /** Of the replay or, if a city is attacked, the player's own */
    private var currentStaged: Staged? = null

    val isBombInFlight get() = blast?.hasGoneOff == false
    /** A strike is being shown, from the launch until the smoke is gone */
    val isBlasting get() = blast != null

    /** Tiles whose city name is put away while a bomb goes off over them */
    private val platesHidden = ArrayList<Int>()

    private var blastTile = 0
    private var blastReach = 0
    /** With the flash, not before: a name that goes early would tell what is coming */
    private fun putPlatesAway() {
        showPlates()
        val map = worldScreen.gameInfo.tileMap
        val target = map[tileGroups[blastTile].tileView.position()]
        for (index in tileGroups.indices) {
            if (!tileGroups[index].layerCityButton.hasButton()
                || map[tileGroups[index].tileView.position()].aerialDistanceTo(target) > blastReach) continue
            tileGroups[index].layerCityButton.isPutAway = true
            platesHidden.add(index)
        }
    }

    private fun showPlates() {
        for (tile in platesHidden) tileGroups[tile].layerCityButton.isPutAway = false
        platesHidden.clear()
    }

    /** Cities in land that is not shown yet, see [Map3DScene.isRevealHeld] */
    private val undiscovered = ArrayList<Int>()
    private fun holdDiscoveries() {
        for (tile in undiscovered) tileGroups[tile].layerCityButton.isPutAway = false
        undiscovered.clear()
        if (!scene.isRevealHeld) return
        for ((tile, group) in tileGroups.withIndex()) if (group.layerCityButton.hasButton() && !scene.isExplored(tile)) {
            group.layerCityButton.isPutAway = true
            undiscovered.add(tile)
        }
    }

    /** Changes whenever the replay gets on */
    val replayStep get() = (stagedFights.size + stagedStrikes.size) * 4 + (if (fight != null) 1 else 0) + (if (blast != null) 2 else 0) +
        // And with the second the show has reached: where few frames are drawn, one fight or blast takes longer than
        // the limit that is there for a replay that got stuck
        256 * ((fight?.time?.toInt() ?: 0) + (blast?.time?.toInt() ?: 0) * 64)

    /** Whether something is yet to be shown that the empire's numbers would give away: a blow of the player's own
     *  still to land, a bomb still to land, or a city of theirs still to fall. The others' fights in the field change none. */
    val isCostUnseen get() = isOwnBlowUnlanded || isBombInFlight || stagedStrikes.isNotEmpty() || stagedFights.any { it.isLoss }
        || fight?.let { it.isOwnCity && !it.isDefenderHit && it.outcome?.advances == true } == true

    /** Fights of the others that have not been shown yet, or are being shown now */
    val hasUnseenReplay get() = stagedFights.isNotEmpty() || stagedStrikes.isNotEmpty() || (fight != null && fight === stagedFight) || isReplayedBlast
    private val isReplayedBlast get() = blast != null && fallingStrike != null

    /** A tap while the others' fights are played back: enough. @return whether there was anything to skip */
    fun skipReplay(): Boolean {
        val current = fight != null && fight === stagedFight
        if (!current && stagedFights.isEmpty() && stagedStrikes.isEmpty() && !isReplayedBlast) return false
        if (current) endFight()
        if (isReplayedBlast) {
            blast = null
            fallingStrike = null
            showPlates()
            holdCityHealth()
            collectFigures()
            areSpritesStale = true
            worldScreen.shouldUpdate = true
        }
        dropStagedFights()
        Gdx.graphics.requestRendering()
        return true
    }

    /** The player is doing something, which matters more */
    private fun dropStagedFights() {
        val hadStrikes = stagedStrikes.isNotEmpty()
        stagedStrikes.clear()
        if (hadStrikes) {
            holdCityHealth()
            collectFigures()
            worldScreen.shouldUpdate = true
        }
        if (stagedFights.isEmpty()) return
        for (staged in stagedFights) staged.fight.fighters.forEach(::releaseFlag)
        stagedFights.clear()
        endFight()
        holdCityHealth()
        collectFigures()
        areSpritesStale = true
    }

    /** The last that was taken from [stagedStrikes] */
    private var fallingStrike: AttackLog.Strike? = null
    private val citiesHeld = HashSet<Int>()
    /** Lets the banners of cities under attack show their health from before the blow */
    private fun holdCityHealth() {
        val held = HashMap<Int, Int>()
        for (strike in strikesUnseen()) for (city in strike.cities) held.getOrPut(indexOf(city.place)) { city.health }
        for (staged in listOfNotNull(fight?.takeUnless { it.isDefenderHit }) + stagedFights.map { it.fight })
            if (staged.cityHealth != null) held.getOrPut(staged.target) { staged.cityHealth }
        for (tile in citiesHeld + held.keys) tileGroups[tile].layerCityButton.heldHealth = held[tile]
        holdPopulation()
        citiesHeld.clear()
        citiesHeld.addAll(held.keys)
        // Now the walls break
        if (hasBeenUpdated) {
            scene.refreshCities(::heldHealth)
            // Whoever stood there goes with it
            if (scene.holdSight(sightUnseen())) worldScreen.shouldUpdate = true
        }
    }

    private val populationsHeld = HashSet<Int>()
    /** And what goes by it. The first attack still to be seen has found the city as it was before any of them. */
    private fun holdPopulation() {
        val held = HashMap<Int, CityBefore>()
        for (city in strikesUnseen().flatMap { it.cities } + fightsUnseen().mapNotNull { it.city }) held.getOrPut(indexOf(city.place)) { city }
        for (tile in populationsHeld + held.keys) tileGroups[tile].layerCityButton.let {
            it.heldPopulation = held[tile]?.population
            it.heldStrength = held[tile]?.defendingStrength
            it.heldBombardStrength = held[tile]?.attackingStrength
        }
        populationsHeld.clear()
        populationsHeld.addAll(held.keys)
        // The panel at the bottom may be about one of them, and was filled in before this was known
        worldScreen.bottomUnitTable.refresh()
    }

    /** The health a unit is to be told with while a bomb is yet to hurt it, else `null` */
    /** What a unit's card may tell of its health, if that is not yet what the game has */
    fun heldUnitHealth(id: Int) = heldOwnHealth(id) ?: strikesUnseen().firstNotNullOfOrNull { strike -> strike.wounded.firstOrNull { it.unit.id == id }?.health }

    private fun heldHealth(tile: Int) = tileGroups[tile].layerCityButton.heldHealth

    /** Tiles from [start] to [end], if the unit went that way this turn */
    private fun wayFrom(memories: List<MapUnit.UnitMovementMemory>, start: Int, end: Int): List<Int>? {
        val tiles = worldScreen.gameInfo.tileMap
        val way = memories.map { grid.indexOf(worldScreen.selectedGameView.getTile(tiles[it.position.toHexCoord()])) } + end
        val first = way.lastIndexOf(start)
        return if (first < 0) null else way.subList(first, way.size)
    }

    /** The tiles a unit crossed this turn before it struck */
    private fun wayToAttack(figure: Figure, attackFrom: Int): IntArray {
        if (figure.tile == attackFrom) return intArrayOf(attackFrom)
        val tileMapView = tileGroups[0].tileView.tileMapView
        val way = figure.unit.getMovementMemories().mapNotNull { memory -> tileMapView.getTile(memory.position.toHexCoord())?.let { grid.indexOf(it) } } + attackFrom
        val start = way.lastIndexOf(figure.tile)
        return if (start < 0) intArrayOf(figure.tile, attackFrom)
            else way.subList(start, way.indexOf(attackFrom).takeIf { it > start }?.plus(1) ?: way.size).toIntArray()
    }

    /** Hands over from the figures of the fight to those of the game as it is now */
    private fun endFight() {
        val fight = fight ?: return
        this.fight = null
        holdCityHealth()
        val isShown = fight.outcome != null
        for (fighter in fight.fighters) {
            releaseFlag(fighter)
            if (!isShown) continue
            // It has arrived already
            fighter.heading?.let { scene.headings.put(fighter.unit.id, it) }
            if (fighter.deathTime < 0f && !fighter.isAircraft) scene.unitTiles[fighter.unit.id] = grid.indexOf(fighter.unit.getTile())
        }
        val outcome = fight.outcome
        if (outcome != null && !outcome.attackerDies && (outcome.defenderDies || outcome.advances)) fight.attacker?.let {
            cheers[it.unit.id] = 0f
            victor = it.unit.id
        }
        else if (outcome?.attackerDies == true) fight.defender?.let { cheers[it.unit.id] = 0f }
        // Those that are in sight are put in their place right after this
        for (flag in lentFlags) flag.setPosition(OFF_SCREEN, OFF_SCREEN)
        lentFlags.clear()
        collectFigures()
        followMoves()
        areSpritesStale = true
        worldScreen.shouldUpdate = true // for what was held back
    }

    /** From here on the unit is shown with its current flag again */
    private fun releaseFlag(figure: Figure) {
        val flag = figure.heldFlag ?: return
        figure.heldFlag = null
        // Unless the tile has not been updated since, and this is still its flag
        if (tileGroups[figure.tile].layerUnitFlag.getIcon(figure.unit) !== flag) flag.remove()
        else flag.color.a = 1f
    }

    private fun dropFlag(figure: Figure) {
        flagOf(figure)?.remove()
        figure.heldFlag = null
    }

    /** @return whether a fight is on */
    private fun advanceFight(delta: Float): Boolean {
        val fight = fight ?: return false
        if (!fight.advance(delta)) {
            endFight()
            return true // draw the result
        }
        areSpritesStale = true
        val outcome = fight.outcome ?: return true
        // An air sweep that drew nobody out looks like nothing at all otherwise
        if (fight.hasFoundNobody && !fight.isToldNobody && fight !== stagedFight) {
            fight.isToldNobody = true
            announceNoInterception(fight.target)
        }
        if (fight.hasBeenIntercepted && !fight.isIntercepted) {
            fight.isIntercepted = true
            fight.attacker?.let {
                hits.add(Hit(Weapon.Bullet, it.x, it.y, it.z, isCity = false, isAtSea = true))
                if (outcome.answeredDamage <= 0) if (outcome.attackerDies) dropFlag(it) else releaseFlag(it)
            }
            announce(outcome.interceptDamage, fight.attacker, fight.attackFrom)
        }
        if (fight.hasInterceptorBeenHit && !fight.isInterceptorHit) {
            fight.isInterceptorHit = true
            fight.interceptor?.let {
                hits.add(Hit(Weapon.Bullet, it.x, it.y, it.z, isCity = false, isAtSea = true))
                announce(outcome.sweep?.damage ?: 0, it, it.tile)
            }
        }
        if (fight.isInterceptorHit && !isEconomy) fight.interceptor?.let { trailSmoke(it, delta) }
        if (fight.isIntercepted && !isEconomy) fight.attacker?.let { trailSmoke(it, delta) }
        if (fight.hasFired && !fight.isFired) {
            fight.isFired = true
            if (fight.isTorpedo) fight.attacker?.let { hits.add(Splash(it.x, it.y, it.z, 0.45f * unitScale, 0f)) }
            else if (outcome.weapon == Weapon.Shell) fight.attacker?.let { addMuzzleBlast(it, fight.defender?.x ?: grid.x[fight.target], fight.defender?.z ?: grid.z[fight.target]) }
        }
        if (!fight.isAnswered && fight.isAnswering && fight.answerProgress(0f) >= 0f) {
            fight.isAnswered = true
            fight.attacker?.let { attacker -> fight.defender?.let { addMuzzleBlast(it, attacker.x, attacker.z) } }
        }
        if (fight.isSlippingAway) fight.defender?.let { coverRetreat(it, delta * fight.pace) }
        if (fight.hasMissed && !fight.isMissed) {
            fight.isMissed = true
            missShots(fight)
            announceWithdrawal(fight.defender, fight.target)
            addPowderSmoke(fight.attacker, fight)
        } else if (!outcome.isWithdrawal && fight.hasDefenderBeenHit && !fight.isDefenderHit) {
            fight.isDefenderHit = true
            worldScreen.shouldUpdate = true // for what was held back
            // The dead have no flag, the others show what is left of them
            if (outcome.defenderDies) fight.defender?.let(::dropFlag) else fight.defender?.let(::releaseFlag)
            addHit(fight)
            if (outcome.defenderDies) fight.defender?.let { founder(it, fight, isAttacker = false) }
            addPowderSmoke(fight.attacker, fight)
            leaveTraces(fight)
            announce(outcome.damageToDefender, fight.defender, fight.target)
            if (outcome.defenderDies) fight.defender?.let(::markLoss)
            if (fight !== stagedFight) releaseBystanders()
            holdCityHealth()
            // Now it has fallen
            if (currentStaged?.let { it.takesCity && it.fight === fight } == true) {
                holdLostCities(emptyList())
                worldScreen.shouldUpdate = true
            }
        }
        if (fight.hasAttackerBeenHit && !fight.isAttackerHit) {
            fight.isAttackerHit = true
            worldScreen.shouldUpdate = true
            if (outcome.attackerDies) fight.attacker?.let(::dropFlag) else fight.attacker?.let(::releaseFlag)
            if (outcome.attackerDies) fight.attacker?.let { founder(it, fight, isAttacker = true) }
            if (!outcome.isRanged) addPowderSmoke(fight.defender, fight)
            if (fight.isAnswering) fight.attacker?.let { if (it.isAfloat && outcome.answer == Weapon.Shell && hasSolidShot(fight.defender)) hits.add(solidShotHit(it, fight.defender!!, fight)) else if (outcome.attackerDies && it.isAfloat) addFatalHit(outcome.answer, it, fight) else hits.add(Hit(outcome.answer, it.x, it.y, it.z, isCity = false, isAtSea = isShip(it))) }
            // That a missile is used up is no blow by the other side
            if (!fight.isMissile) announce(outcome.answeredDamage, fight.attacker, fight.attackFrom)
            if (outcome.attackerDies) fight.attacker?.let(::markLoss)
        }
        return true
    }

    /** Foam, bubbles and what floats up where a ship goes down */
    private fun founder(figure: Figure, fight: Fight3D, isAttacker: Boolean) {
        val model = figure.model ?: return
        if (!figure.isAfloat) return
        val scale = unitScale * figure.size
        model.outline(tmp2).scl(scale)
        // People in boats of their own go down one by one, close together
        val spread = if (figure.formation.size > 1) 1.5f else 1f
        hits.add(Foundering(
            figure.x, figure.y, figure.z, MathUtils.sinDeg(figure.facing), MathUtils.cosDeg(figure.facing), tmp2.x * spread, tmp2.y * spread,
            figure.wayDown, fight.sinkingSeconds(isAttacker), figure.unit.id, isWooden = eraOf(figure.unit) < FIRST_ERA_OF_ENGINES, speed = fight.pace
        ))
    }

    private var untilScreen = 0f
    /** Ships hide behind smoke, others raise dust */
    private fun coverRetreat(figure: Figure, delta: Float) {
        untilScreen -= delta
        val model = figure.model ?: return
        if (untilScreen > 0f || hits.size >= MAX_PUFFS) return
        untilScreen = if (isEconomy) 0.16f else 0.055f
        val behind = if (model.isBroadside) model.outline(tmp2).x * 0.42f * unitScale else 0.1f
        val x = figure.x - MathUtils.sinDeg(figure.facing) * behind
        val z = figure.z - MathUtils.cosDeg(figure.facing) * behind
        if (figure.isAfloat) hits.add(Puff(x, figure.y + 0.10f * unitScale, z, 0.86f * unitScale, Puff.SCREEN, 2.5f, 0.09f, 0.05f, 0f))
        else {
            val tile = grid.tileAt(x, z)
            if (tile >= 0) hits.add(Puff(x, groundAt(tile, x, z), z, 0.45f * unitScale, Puff.dustOf(tileGroups[tile].tileView.getBaseTerrain().name), 1.1f, 0.10f, 0.08f, 0f))
        }
    }

    /** The defender has withdrawn: shells raise water or earth where it was */
    private fun missShots(fight: Fight3D) {
        if (fight.outcome?.weapon != Weapon.Shell) return
        val isSea = scene.field.isWater(fight.target)
        val x = grid.wrapNear(grid.x[fight.target], camera.targetX)
        val z = grid.z[fight.target]
        for (i in 0..2) {
            val atX = x + (i - 1) * 0.36f * unitScale
            val atZ = z + (if (i == 1) 0.16f else -0.08f) * unitScale
            val y = groundAt(fight.target, atX, atZ)
            if (isSea) hits.add(Splash(atX, y, atZ, 0.70f * unitScale, i * 0.11f))
            else if (i == 1) hits.add(Hit(Weapon.Shell, atX, y, atZ, isCity = false))
        }
    }

    private var untilSmoke = 0f
    /** Of an aircraft that has been hit */
    private fun trailSmoke(figure: Figure, delta: Float) {
        untilSmoke -= delta
        if (untilSmoke > 0f || figure.alpha < 0.3f || hits.size >= MAX_PUFFS) return
        untilSmoke = 0.024f
        hits.add(Puff(figure.x, figure.y + 0.30f * unitScale * figure.size, figure.z, 0.15f * effectScale, Puff.EXHAUST, 1.1f, 0.10f))
    }

    /** Tells the damage over the unit or city that took it */
    private fun announce(damage: Int, figure: Figure?, tile: Int) {
        if (damage == 0) return
        val fight = fight ?: return
        val isOwn = !civView.getCiv().isSpectator() && if (figure != null) figure.unit.civ().getCiv() == civView.getCiv() else
            if (tile == fight.target) fight.isOwnCity else tileGroups[tile].tileView.owningCity()?.owningCiv()?.getCiv() == civView.getCiv()
        // Above the banner of a city, clear of the smoke
        if (figure == null) return damageNumbers.add(
            damage, isOwn, grid.x[tile], scene.groundHeight(tile, sample) + ROOF_HEIGHT, grid.z[tile] - 0.25f, lift = BANNER_HEIGHT * labelScale * cityLayer.ratio
        )
        // What an air strike has cost the plane is told at the target too: it flies home, and home may be out of sight
        if (figure === fight.attacker && figure.isAircraft && fight.attackFrom != fight.target) return damageNumbers.add(
            damage, isOwn, grid.x[fight.target] + 0.45f, scene.groundHeight(fight.target, sample), grid.z[fight.target] + 0.3f, lift = BANNER_HEIGHT * labelScale * cityLayer.ratio
        )
        // On its own flag, whatever the zoom: higher up it would lie on whoever stands behind
        val scale = labelScale * flagLayer.ratio
        damageNumbers.add(
            damage, isOwn, figure.x, figure.y + flagHeight(figure) * unitScale * figure.size, figure.z,
            lift = if (figure.isAircraft) 16f else UNIT_FLAG_SIZE * scale * 0.6f, aside = leanInFight(figure) * scale
        )
    }

    /** A unit of the player's that goes down behind a mountain would be gone without a trace */
    private fun markLoss(figure: Figure) {
        if (figure.isAircraft || figure.isInCity || civView.getCiv().isSpectator() || figure.unit.civ().getCiv() != civView.getCiv() || !isBehindLand(figure)) return
        val badge = UnitIconGroup(figure.unit, UNIT_FLAG_SIZE, health = 100) // it has a skull, no need for an empty bar
        damageNumbers.mark(badge, figure.x, figure.y, figure.z, lift = flagLift(figure))
    }

    /** How high its flag is over its feet on the screen, in view units */
    private fun flagLift(figure: Figure): Float {
        camera.project(figure.x, figure.y, figure.z, feet)
        val bottom = feet.y
        camera.project(figure.x, figure.y + flagHeight(figure) * unitScale * figure.size, figure.z, feet)
        return (feet.y - bottom).coerceAtLeast(16f)
    }

    /** A good part of it, that is, from one end to the other: with smoke over the rest nobody would see what became of it */
    private fun isBehindLand(figure: Figure): Boolean {
        val eye = camera.gdxCamera.position
        val isLong = figure.model?.isBroadside == true
        val half = (if (isLong) figure.model!!.outline(tmp2).x * 0.42f else 0.3f) * unitScale * figure.size
        val alongX = if (isLong) MathUtils.sinDeg(figure.facing) else 1f
        val alongZ = if (isLong) MathUtils.cosDeg(figure.facing) else 0f
        var hidden = 0
        for (side in -2..2) if (Hidden.isBehindLand(figure.x + side / 2f * half * alongX, figure.y + 0.15f * unitScale, figure.z + side / 2f * half * alongZ, eye.x, eye.y, eye.z, Map3DCamera.MAX_TERRAIN_HEIGHT) { x, z ->
            val tile = grid.tileAt(x, z)
            if (tile < 0) 0f else groundAt(tile, x, z)
        }) hidden++
        return Hidden.isLostFromSight(hidden, of = 5)
    }

    private fun announceWithdrawal(figure: Figure?, tile: Int) {
        val y = if (figure == null) scene.groundHeight(tile, sample) else figure.y + flagHeight(figure) * unitScale * figure.size
        damageNumbers.add("Withdrew".tr(), DamageNumbers.OTHERS_LOSS, figure?.x ?: grid.x[tile], y, figure?.z ?: grid.z[tile],
            lift = UNIT_FLAG_SIZE * labelScale * flagLayer.ratio + 14f)
    }

    private fun announceNoInterception(tile: Int) =
        damageNumbers.add("No interception".tr(), DamageNumbers.OTHERS_LOSS, grid.x[tile], scene.groundHeight(tile, sample), grid.z[tile],
            lift = UNIT_FLAG_SIZE * labelScale * flagLayer.ratio + 14f)

    private val hits = ArrayList<Effect>()

    /** Fire and smoke at the mouths of big guns */
    private fun addMuzzleBlast(shooter: Figure, toX: Float, toZ: Float) {
        val towards = Vector2(grid.wrapNear(toX, shooter.x) - shooter.x, toZ - shooter.z).nor()
        val scale = unitScale * shooter.size
        // A ship shows her side and fires fore and aft, a gun on land from its front
        val isShip = shooter.unit.getBaseUnit().isWaterUnit
        val halfLength = (shooter.model?.outline(tmp2)?.x ?: 1f) * 0.5f * scale
        val height = shooter.y + (if (isShip) 0.38f else 0.62f) * scale
        val battery = if (isShip) batteryOf(shooter) else emptyList()
        if (battery.isNotEmpty()) return fireBroadside(shooter, battery, towards, scale)
        if (isShip) for (i in 0..2) {
            val along = (1 - i) * 0.62f * halfLength
            hits.add(MuzzleBlast(shooter.x + MathUtils.sinDeg(shooter.facing) * along, height, shooter.z + MathUtils.cosDeg(shooter.facing) * along, towards.x, towards.y, scale, i * SALVO_SECONDS))
        } else hits.add(MuzzleBlast(shooter.x + towards.x * halfLength * 0.9f, height, shooter.z + towards.y * halfLength * 0.9f, towards.x, towards.y, scale * 0.85f, 0f))
    }

    /** One side of a ship that has just fired: its guns are thrown back then, see [UnitModel.recoil] */
    private class Broadside(val unit: Int, val model: UnitModel, val isPort: Boolean, val since: Float)
    private val broadsides = ArrayList<Broadside>()

    /** Of the age of sail: iron balls that do not explode, and no shells with fire behind them */
    private fun hasSolidShot(figure: Figure?) = figure != null && figure.unit.getBaseUnit().isWaterUnit && (figure.model?.battery?.isNotEmpty() == true || eraOf(figure.unit) < FIRST_ERA_OF_SHELLS)

    /** Where the guns of a ship are in her model, or about where they would be if the model of an old one does not say so. Empty for those that fire shells from turrets. */
    private fun batteryOf(shooter: Figure): List<Vector3> {
        val model = shooter.model ?: return emptyList()
        if (model.battery.isNotEmpty() || !hasSolidShot(shooter)) return model.battery
        model.outline(tmp2)
        return List(6) { Vector3((if (it < 3) 0.42f else -0.42f) * tmp2.y, 0.24f, (1 - it % 3) * 0.24f * tmp2.x) }
    }

    /** How many of them stand around each of these places */
    private fun gunsTogether(model: UnitModel?) = if (isEconomy || model == null || model.hasSwivels || model.battery.isEmpty()) 1 else GUNS_TOGETHER

    /** Gun after gun from the bow to the stern, out of the side that looks at the enemy. The bones say where each third of a side is; its guns stand side by side there. */
    private fun fireBroadside(shooter: Figure, battery: List<Vector3>, towards: Vector2, scale: Float) {
        broadsides.removeAll { time - it.since > BROADSIDE_SECONDS || it.unit == shooter.unit.id }
        broadsides.add(Broadside(shooter.unit.id, shooter.model!!, sideTowards(shooter, towards.x, towards.y) > 0f, time))
        val size = scale * if (shooter.model?.hasSwivels == true) 0.45f else 0.80f
        forEachGun(shooter, battery, towards.x, towards.y, scale, gunsTogether(shooter.model)) { x, y, z, outX, outZ, index, delay ->
            hits.add(MuzzleBlast(x, y, z, outX, outZ, size, delay, seed = index + 1, seconds = 3.2f))
        }
    }

    /** 1 for the port side of a ship, which is +x in her model, if that is the one that looks there, and -1 for the other */
    private fun sideTowards(shooter: Figure, x: Float, z: Float) = if (x * MathUtils.cosDeg(shooter.facing) - z * MathUtils.sinDeg(shooter.facing) >= 0f) 1f else -1f

    private inline fun forEachGun(shooter: Figure, battery: List<Vector3>, towardsX: Float, towardsZ: Float, scale: Float, each: Int, action: (x: Float, y: Float, z: Float, outX: Float, outZ: Float, index: Int, delay: Float) -> Unit) {
        val headX = MathUtils.sinDeg(shooter.facing)
        val headZ = MathUtils.cosDeg(shooter.facing)
        val side = sideTowards(shooter, towardsX, towardsZ)
        val guns = battery.filter { it.x * side > 0f }.sortedByDescending { it.z }
        val apart = if (guns.size > 1) abs(guns[0].z - guns[1].z) else 0.4f
        for ((i, gun) in guns.withIndex()) for (k in 0 until each) {
            val along = ShipGait.gunAlong(gun.z, apart, each, k) * scale
            val out = (abs(gun.x) + 0.10f) * side * scale
            action(shooter.x + headX * along + headZ * out, shooter.y + gun.y * scale, shooter.z + headZ * along - headX * out, headZ * side, -headX * side, i * each + k, (i * each + k) * RIPPLE_SECONDS / each)
        }
    }

    /** The iron balls of a broadside: small and dark, each from its own gun to another place along the enemy's side. Some fall short, and the sea shows it. */
    private fun addRoundShot(shooter: Figure, battery: List<Vector3>, toX: Float, toY: Float, toZ: Float, progress: (Float) -> Float) {
        val scale = unitScale * shooter.size
        val offX = grid.wrapNear(shooter.x, toX) - shooter.x
        val spanX = MathUtils.sinDeg(shooter.facing)
        val spanZ = MathUtils.cosDeg(shooter.facing)
        forEachGun(shooter, battery, toX - offX - shooter.x, toZ - shooter.z, scale, gunsTogether(shooter.model)) { x, y, z, _, _, index, delay ->
            val t = progress(delay)
            val fallsShort = index % 4 == 2
            val reach = if (fallsShort) 0.84f else 1f
            if (t <= 0f || t >= reach + 0.25f) return@forEachGun
            val place = (index * 0.618f % 1f - 0.5f) * 1.1f * scale
            val startX = x + offX
            val endX = toX + spanX * place
            val endZ = toZ + spanZ * place
            val atX = mix(startX, endX, min(t, reach))
            val atZ = mix(z, endZ, min(t, reach))
            if (t < reach) {
                // Seen for longer than it would be: a short dark streak with the ball at its end
                val before = max(0f, t - 0.07f)
                val height = mix(y, if (fallsShort) toY else toY + 0.16f * scale, t / reach) + 0.10f * t * (reach - t)
                scene.sprites.addBand(scene.softSpot, camera.gdxCamera.up, mix(startX, endX, before), height, mix(z, endZ, before), atX, height, atZ,
                    0.02f * effectScale, 0.055f * effectScale, tone.set(0.25f, 0.25f, 0.25f, 0f), tone2.set(0.12f, 0.12f, 0.13f, 0.55f), 1.2f)
                // Twice, or so soft a spot would not look like iron
                val wide = 0.075f * effectScale
                for (i in 0..1) scene.sprites.add(scene.softSpot, atX, height, atZ, wide, wide, 0f, 0f, 1.3f, tone.set(0.05f, 0.05f, 0.055f, 1f))
            } else if (fallsShort) {
                val age = (t - reach) / 0.25f
                val tall = 0.34f * scale * (1 - (2 * age - 1).pow(2)).coerceAtLeast(0f)
                scene.sprites.add(scene.puff, atX, toY + tall * 0.5f, atZ, 0.13f * scale * (1 + age), tall, 0f, 0f, 0.6f, tone.set(0.95f, 0.98f, 1f, 0.9f * (1 - age)))
            }
        }
    }

    private fun addHit(fight: Fight3D) {
        val outcome = fight.outcome ?: return
        // The water is thrown up at her side
        if (fight.isTorpedo && outcome.damageToDefender > 0) fight.defender?.let { hits.add(Splash(it.x, it.y, it.z, 1.15f * unitScale, 0f)) }
        // In close combat with a city it is the walls that are seen to suffer, people have their dust
        if (outcome.damageToDefender == 0 || outcome.weapon == Weapon.Blade || fight.cityHealth == null && outcome.weapon != Weapon.Shell && outcome.weapon != Weapon.Bomb) return
        val isSolid = outcome.weapon == Weapon.Shell && hasSolidShot(fight.attacker)
        if (isSolid) fight.defender?.takeIf { it.isAfloat }?.let { return hits.add(solidShotHit(it, fight.attacker!!, fight)).let {} }
        fight.defender?.takeIf { it.isAfloat && outcome.defenderDies }?.let { return addFatalHit(outcome.weapon, it, fight) }
        val x = fight.defender?.x ?: grid.wrapNear(grid.x[fight.target], camera.targetX)
        val z = fight.defender?.z ?: grid.z[fight.target]
        hits.add(Hit(if (isSolid) Weapon.Stone else outcome.weapon, x, groundAt(fight.target, x, z), z, isCity = fight.cityHealth != null, isAtSea = fight.cityHealth == null && scene.field.isWater(fight.target),
            clearHeight = if (fight.cityHealth != null) heightOfBanner(fight.target) else 0f, isMissile = fight.isMissile))
    }

    /** Into the side of [figure] */
    private fun solidShotHit(figure: Figure, shooter: Figure, fight: Fight3D): SolidShotHit {
        val scale = unitScale * figure.size
        val half = (figure.model?.outline(tmp2)?.x ?: 1f) * 0.5f * scale
        val balls = (batteryOf(shooter).size / 2 * gunsTogether(shooter.model)).coerceIn(2, 9)
        return SolidShotHit(figure.x, figure.y, figure.z, MathUtils.sinDeg(figure.facing), MathUtils.cosDeg(figure.facing), half, scale, balls, max(1f, fight.pace))
    }

    /** At the end of a ship that is going down first, and over soon: the other end is to be seen as it rises */
    private fun addFatalHit(weapon: Weapon, figure: Figure, fight: Fight3D) {
        val half = (figure.model ?: return).outline(tmp2).x * 0.5f * unitScale * figure.size
        val at = half * if (figure.wayDown == Sinking.Way.Stern) -0.55f else 0.55f
        hits.add(Hit(weapon, figure.x + MathUtils.sinDeg(figure.facing) * at, figure.y, figure.z + MathUtils.cosDeg(figure.facing) * at, isCity = false, isAtSea = true, haste = 1.7f * max(1f, fight.pace)))
    }

    /** Not behind a window, unless it is the card for which the camera goes there */
    private fun isNewsDue() = scene.news.isNotEmpty() && (worldScreen.activePopup == null || closeUp != null)

    /** Shows what the player's cities have achieved, once it stands on the map. What happens out of sight is not made up for later. */
    private fun celebrate() {
        if (!isNewsDue() || !isBuilt) return
        for (event in scene.news.toList()) {
            val x = grid.wrapNear(grid.x[event.cityTile], camera.targetX)
            val z = grid.z[event.cityTile]
            if (!camera.isVisible(x, z, 1f) || mapHolder.scaleX < COARSE_BELOW_ZOOM) {
                scene.news.remove(event)
                continue
            }
            val life = scene.cityLifeAt(event.cityTile) ?: continue // comes with the next frames
            scene.news.remove(event)
            val y = scene.groundHeight(event.cityTile, sample)
            // Two things at a time would be a muddle
            var delay = 0.15f
            if (event.building != null) {
                val place = life.places[event.building]
                // The camera goes there first, see MomentPopup
                if (event.isWonder) delay = 1.4f
                val atX = if (place == null) x else grid.wrapNear(place.x, camera.targetX)
                hits.add(Unveiling(atX, place?.roof ?: (y + 0.22f), place?.z ?: (z + 0.12f), if (place == null) y else groundAt(event.cityTile, atX, place.z), event.isWonder, civView.getCiv().nation.getOuterColor(), delay, camera.gdxCamera.up) {
                    // The camera may be close by for this, and then there are no names
                    if (closeUp != null) 0f else y + heightOfBanner(event.cityTile)
                })
                delay += if (event.isWonder) 3f else 0.9f
            }
            if (event.hasGrown) {
                hits.add(Growth(x, y, z, delay))
                delay += 0.6f
            }
            for ((i, tile) in event.newTiles.take(MOST_CLAIMS).withIndex())
                hits.add(Claim(grid.wrapNear(grid.x[tile], camera.targetX), scene.groundHeight(tile, sample), grid.z[tile], civView.getCiv().nation.getOuterColor(), delay + i * 0.12f))
        }
    }

    /** @return whether there is still something to be seen of one */
    private fun advanceHits(delta: Float): Boolean {
        if (hits.isEmpty()) return false
        hits.removeAll { !it.advance(delta) }
        areSpritesStale = true
        return true
    }

    //endregion
    //region Drawing

    fun draw(batch: Batch) {
        if (scene.isDisposed || mapHolder.width < 1f || mapHolder.height < 1f) return
        if (isUpdateDue) {
            if (worldScreen.autoPlay.autoPlayTurnInProgress) Gdx.graphics.requestRendering()
            else worldScreen.shouldUpdate = true
        }
        if (!hasBeenUpdated) return
        try {
            drawFrame(batch)
        } catch (ex: Throwable) {
            // Whatever it was doing, the rest of the screen needs things as it left them
            if (batch.isDrawing) batch.end()
            FrameBuffer.unbind()
            failOrRetry(ex) // before the batch binds its shader, as this frees others
            val viewport = mapHolder.stage.viewport
            HdpiUtils.glViewport(viewport.screenX, viewport.screenY, viewport.screenWidth, viewport.screenHeight)
            Gdx.gl.glDisable(GL20.GL_DEPTH_TEST)
            Gdx.gl.glDisable(GL20.GL_CULL_FACE)
            Gdx.gl.glDepthMask(true)
            Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT) // the screen has left that to the map
            Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
            batch.enableBlending()
            batch.begin()
        }
    }

    private fun drawFrame(batch: Batch) {
        // By now the first complete picture has been shown, and the driver has survived it
        if (isBuilt && !scene.isOpening) guard.running()
        // Frames may be far apart when rendering on demand; animations should not jump
        // Except while the computer plays: then whatever is still going on, such as the smoke of the last fight, should be over in time
        val isWaiting = worldScreen.isNextTurnUpdateRunning()
        val delta = min(Gdx.graphics.deltaTime, if (isWaiting) 0.5f else 0.05f)
        val isJumping = advanceJump(delta)
        scene.flight = if (!mapHolder.isScrolling()) null
            else mapHolder.scrollingDestination().let { to -> flightCamera.also { lookFromScroll(it, to.x, to.y) } }
        if (isPictureHeld()) return drawHeldPicture(batch)
        // A bomb takes as long as it should, even where building what it has destroyed takes long frames
        val clock = min(Gdx.graphics.deltaTime, 0.25f)
        val isLookingUp = advanceCloudLook(clock)
        val isInCloseUp = advanceCloseUp(delta)
        updateCamera()
        updateFarness()
        celebrate()
        val isMarching = advanceMarches(delta)
        // Who has ended the turn has seen enough of what happened before it
        if (isWaiting && (stagedFights.isNotEmpty() || stagedStrikes.isNotEmpty())) dropStagedFights()
        val isFighting = advanceFight(delta) or awaitArrival() or advanceStagedFights(delta) or advanceBlast(clock) or advanceClouds(clock) or advanceHits(delta) or damageNumbers.advance(delta, isViewLeaving) or advanceTag(delta) or advanceCheers(delta)
        replayTest?.step(delta) // right after what ends a replay, so that the second one follows before any card
        val isRingGrowing = advanceRing(delta)
        if (scene.finishGround()) {
            updateMarkers(tileGroups.map { it.tileView })
            areSpritesStale = true
            areRealmsStale = true
        }
        if (seesNewLand() && readFiguresAhead()) areSpritesStale = true
        if (changeAtShores()) areSpritesStale = true
        // Those collected since would each have a badge for one frame
        if (farness > 0f) groupArmies()
        placeFigures()
        for (figure in figures) figure.presence = if (farness == 0f || isBusy(figure)) 1f else 1f - farness
        val isTurning = steerFigures(delta) or moveFigures(delta)
        val isAnimating = partWoods(delta) || isFighting || isMarching || isTurning || isRingGrowing || isInCloseUp || isJumping || isLookingUp
        // Then units have other shadows
        if (hadShadowMap != scene.hasShadowMap) areSpritesStale = true
        hadShadowMap = scene.hasShadowMap
        // The computer needs the processor more than the waves do
        scene.isBuildingPaused = isWaiting
        val isAmbient = isAmbientActive() && !isWaiting
        festivity.update(time, isAnimating || isAmbient)
        scene.isOutlineLive = isAmbient
        // No rocket is left hanging in the air: the clock runs on until the last is out, and then once more to be rid of it
        val isEnding = isFestivalInSight && festivity.isEnding(time)
        if (isEnding || wasEnding) areSpritesStale = true
        wasEnding = isEnding
        // Where drawing is slow, ambient frames are up to a tenth of a second apart, and that is no jump
        if (isAnimating) time += delta else if (isAmbient) time += min(Gdx.graphics.deltaTime, 0.12f) else if (isEnding) time += delta
        if (isAmbient && (isSmokeInSight || isWorkInSight)) areSpritesStale = true
        updateTileColors()
        // Frames in which only the user interface has something new to show, such as how far the turn is, get the last picture again
        val isSame = isWaiting && isBuilt && !isAnimating && !areSpritesStale && !isCameraMoving && farness == lastFarness && !isUpdateDue
        lastFarness = farness
        if (areSpritesStale || isAnimating) rebuildSprites()
        placeLabels()
        placeTag()
        // The top bar has its own rule, the other buttons of the screen are stepped around
        val buttons = if (damageNumbers.hasChildren()) worldScreen.getHudRects(except = worldScreen.topBar)
            .onEach { it.setPosition(it.x - mapHolder.x, it.y - mapHolder.y) } else emptyList()
        damageNumbers.place(camera, mapHolder.width * mapHolder.scaleX, mapHolder.height * mapHolder.scaleY, worldScreen.topBar.y - mapHolder.y, buttons, if (farness < 0.5f) names else emptyList(), 1f / labelScale) { grid.wrapNear(it, camera.targetX) }

        val start = System.nanoTime()
        batch.end()
        val isUnfinished = drawScene(batch, isAnimating, isSame)
        // Then there is smoke from more chimneys
        val isNew = !isBuilt || isUnfinished || scene.isViewNew || isNewsDue()
        if (isNew) areSpritesStale = true
        isBuilt = !isUnfinished

        // What moves by itself does so at the rate of the display, too: ten pictures a second look broken beside a map that glides
        if (isNew || isAnimating || isEnding || isAmbient) Gdx.graphics.requestRendering()
        FramePacing.isAtRest = isAmbient && !(isNew || isAnimating || isEnding || isCameraMoving) && BenchmarkRun.current?.isNatural != false && !FramePacing.isMeasuring
        if (DebugUtils.SHOW_FPS) logStats(start)
        FrameMeter.current?.let { if (scene.stats.buildNanos > 4_000_000L) it.doing += " built ${scene.stats.buildNanos / 1_000_000} ms" }
        report.addFrame(isBusy = isAnimating || isCameraMoving, isBuilding = isUnfinished, System.nanoTime() - start, settings.map3dQuality, scene.stats)
    }

    private var heldSince = 0L

    /**
     *  When the map goes by itself to where next to nothing has been built yet, the last picture stays until there is something to be seen, but not for long.
     *  Else it would show bare land, or paper, and fill it before the player's eyes.
     */
    private fun isPictureHeld(): Boolean {
        val isPossible = !scene.isOpening && lastPicture != null && !Gdx.input.isTouched && !mapHolder.isFlinging && !worldScreen.isNextTurnUpdateRunning()
        val there = scene.flight ?: heldCamera.also { lookFromScroll(it) }
        if (heldSince == 0L) {
            if (!isPossible) return false
            val way = Vector2.len(grid.wrapNear(there.targetX, camera.targetX) - camera.targetX, there.targetZ - camera.targetZ)
            // The map has gone back to where it was before a card. Between there and here is half a world, and low over it nothing but a blur.
            if (closeUp?.isLeaving == true && way > FLY_NO_FURTHER) closeUp = null
            if (way < LEAP || !HeldPicture.isWorthIt(scene.bareness(there))) return false
            heldSince = System.nanoTime()
        }
        if (isPossible) {
            val isClose = mapHolder.scaleX >= COARSE_BELOW_ZOOM || closeUp != null
            val bare = scene.buildAhead(there, !isClose, isFarAway = mapHolder.scaleX < FAR_CHUNKS_BELOW_ZOOM && closeUp == null)
            if (HeldPicture.isHeld(bare, System.nanoTime() - heldSince)) return true
        }
        heldSince = 0L
        // Nobody has seen it leave, so there is no need to see it arrive
        if (!Gdx.input.isTouched) mapHolder.finishScrolling()
        scene.flight = null
        isJumping = false
        jumpLift = 0f
        areSpritesStale = true
        return false
    }
    private val heldCamera = Map3DCamera()

    private fun drawHeldPicture(batch: Batch) {
        batch.end()
        showPicture(batch, lastPicture!!)
        Gdx.graphics.requestRendering()
    }

    private var lastFarness = 0f
    private val festivity = Festivity()
    private var isFestivalInSight = false
    private var wasEnding = false
    /** Holds what was drawn last */
    private var lastPicture: FrameBuffer? = null

    /** Leaves the batch begun. @param isSame Nothing has changed since the last frame. @return whether another frame is needed to finish building the scene */
    private fun drawScene(batch: Batch, isAnimating: Boolean, isSame: Boolean): Boolean {
        val isCoarse = mapHolder.scaleX < COARSE_BELOW_ZOOM && closeUp == null
        val area = findScreenArea()
        val isEconomical = settings.map3dQuality == GameSettings.Map3DQuality.Economy
        val scale = (if (isEconomical) ECONOMY_RENDER_SCALE else 1f) * (if (DrawStages.skips(DrawStages.Stage.Size)) 0.5f else 1f)
        val width = (HdpiUtils.toBackBufferX(area.width.toInt()) * scale).toInt()
        val height = (HdpiUtils.toBackBufferY(area.height.toInt()) * scale).toInt()
        // The picture may have been given up while another screen was shown
        val isKept = isSame && lastPicture.let { it != null && it === scene.obtainSmallBuffer(width, height) }
        if (!isKept) {
            scene.models.flags.prepare(nations)
            chooseDetailed()
            gatherCrowd(isAnimating)
        }
        val isUnfinished = !isKept && scene.prepare(camera, isCoarse, isAnimating, isFarAway = mapHolder.scaleX < FAR_CHUNKS_BELOW_ZOOM && closeUp == null, zoom = if (closeUp == null) mapHolder.scaleX else Float.MAX_VALUE) { drawModels(it, isShadow = true) }

        // Economy draws small, then enlarges. The others smooth the edges on the way to the screen.
        val small = scene.obtainSmallBuffer(width, height)
        lastPicture = small
        val showsUnits = !DrawStages.skips(DrawStages.Stage.Units)
        for (i in 1 until DrawStages.repeats) {
            small.begin()
            Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT)
            scene.draw(camera, 0f, 0f, small.width.toFloat(), small.height.toFloat(), time, isCoarse, if (showsUnits) { shader -> drawModels(shader, isShadow = false) } else null, isBare = scene.isOpening, zoom = mapHolder.scaleX)
            GpuHints.current.dropDepth()
            small.end()
            val other = scene.obtainSpareBuffer(small.width, small.height)
            other.begin()
            Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT)
            scene.present(small)
            other.end()
        }
        if (!isKept) small.begin()
        if (!isKept) try {
            // All of it will be painted over. But a GPU that works tile by tile would first read the last picture back from memory, tile by tile.
            Gdx.gl.glClearColor(0f, 0f, 0f, 1f)
            Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT)
            scene.draw(camera, 0f, 0f, small.width.toFloat(), small.height.toFloat(), time, isCoarse, if (showsUnits) { shader -> drawModels(shader, isShadow = false) } else null, isBare = scene.isOpening, zoom = mapHolder.scaleX)
            GpuHints.current.dropDepth()
            if (DebugUtils.BREAK_3D_MAP_WHILE_RUNNING) throw OutOfMemoryError("broken on purpose")
        } finally {
            small.end() // Or all that follows would be drawn into it
        }
        showPicture(batch, small)
        return isUnfinished
    }

    /** Leaves the batch begun */
    private fun showPicture(batch: Batch, picture: FrameBuffer) {
        val stageViewport = mapHolder.stage.viewport
        // As above: nothing of what is on the screen will be left
        // The first thing that is drawn into the window: here it is waited for if all its buffers are still in use
        val start = System.nanoTime()
        if (coversWindow) Gdx.gl.glClear(GL20.GL_COLOR_BUFFER_BIT)
        DrawStages.windowWaitNanos = System.nanoTime() - start
        if (settings.map3dQuality != GameSettings.Map3DQuality.Economy) {
            val area = findScreenArea()
            HdpiUtils.glViewport(area.x.toInt(), area.y.toInt(), area.width.toInt(), area.height.toInt())
            scene.present(picture)
            HdpiUtils.glViewport(stageViewport.screenX, stageViewport.screenY, stageViewport.screenWidth, stageViewport.screenHeight)
            batch.begin()
            return
        }
        HdpiUtils.glViewport(stageViewport.screenX, stageViewport.screenY, stageViewport.screenWidth, stageViewport.screenHeight)
        batch.begin()
        batch.disableBlending()
        batch.color = Color.WHITE
        // Frame buffers are upside down
        batch.draw(
            picture.colorBufferTexture, mapHolder.x, mapHolder.y, mapHolder.width * mapHolder.scaleX, mapHolder.height * mapHolder.scaleY,
            0f, 0f, 1f, 1f
        )
        batch.flush()
        batch.enableBlending()
    }

    /** Whether the last frame showed everything in view */
    var isBuilt = false
        private set
    /** Whether there is a loading picture instead of the map */
    val isOpening get() = scene.isOpening
    /** Whether the last frame showed the place the camera is at, with all that is to be built and loaded there and nothing halfway between near and far. For the benchmark. */
    val isAtRest get() = isBuilt && !isOpening && heldSince == 0L && !scene.isViewNew && !scene.models.isLoading && (nameChange == 0f || nameChange == 1f)
            && farness == (if (closeUp != null) 0f else smoothStep(FAR_FROM_ZOOM, FAR_FULL_ZOOM, mapHolder.scaleX))
    /** What keeps it from being [isAtRest], in words */
    val whatGoesOn get() = listOfNotNull(
        if (isBuilt) null else "not all is built (${scene.stats.describe()})", if (isOpening) "opening" else null, if (heldSince == 0L) null else "the last picture is held",
        if (scene.isViewNew) "other land in view" else null, if (scene.models.isLoading) "models are being read" else null,
        if (nameChange == 0f || nameChange == 1f) null else "names change: $nameChange", "zoom ${mapHolder.scaleX}, farness $farness"
    ).joinToString()
    /** With the next frame, as if something had moved. For the benchmark. */
    fun redrawShadows() = scene.redrawShadows()
    /** How many there were to show since this view is there. For the benchmark. */
    var fightsTaken = 0
        private set
    var strikesTaken = 0
        private set
    val isFightShown get() = fight != null
    /** As if the screen had been touched now. For the benchmark. */
    fun noteActivity() { lastActivityNanos = System.nanoTime() }
    /** What [DrawStages.repeats] has needed. For the benchmark. */
    fun freeSpareBuffer() = scene.freeSpareBuffer()
    val stats get() = scene.stats
    val meshBytes get() = scene.meshBytes
    val textureBytes get() = scene.textureBytes
    /** What of [textureBytes] depends on how many pixels the screen has */
    val screenBufferBytes get() = lastPicture?.let { it.width * it.height * 8L } ?: 0L
    /** Meshes count twice, as libGDX keeps a copy */
    val memoryBytes get() = scene.textureBytes + 2 * scene.meshBytes

    private var measuredFrames = 0
    private var measuredNanos = 0L
    private var measuringSince = 0L

    /** Debug option "Show FPS": what the 3D scene costs, waiting for the GPU to include its work */
    private fun logStats(frameStart: Long) {
        Gdx.gl.glFinish()
        val now = System.nanoTime()
        if (measuredFrames == 0) measuringSince = now
        measuredFrames++
        measuredNanos += now - frameStart
        if (measuredFrames < 30) return
        Gdx.app.log("3D map", String.format("%s ms per frame, %s frames per second, zoom %s: %s; %s",
            measuredNanos / measuredFrames / 1_000_000f, (measuredFrames - 1) * 1e9f / (now - measuringSince), mapHolder.scaleX, scene.stats, scene.stats.describe()))
        measuredFrames = 0
        measuredNanos = 0
    }

    /** Waves, trees and waiting units stand still when nobody is looking, to save the battery */
    private fun isAmbientActive() = settings.map3dAmbientFpsNow > 0
            && (System.nanoTime() - lastActivityNanos < AMBIENT_TIMEOUT_NANOS || DebugUtils.KEEP_MAP_ALIVE)
            && worldScreen.activePopup == null

    /** The camera going close to something worth a look, see [startCloseUp] */
    private class CloseUp(
        var x: Float, var z: Float,
        /** World units from the lower to the upper edge of the view */
        val height: Float,
        /** How high the middle of what is shown is above the ground */
        val lift: Float,
        /** Where the camera is halfway around, in radians from due south */
        var direction: Float,
        val raise: Float,
        val aside: Float,
        /** Of the land the place stands on */
        val ground: Float,
        val tile: Int,
        /** To be found once its city has been built anew. Nobody knows before where it will stand. */
        var wonder: String?
    ) {
        /** Where to go instead of [x], [z] and [direction] */
        var towards: FloatArray? = null
        /** How far it has got there, 0 to 1 */
        var amount = 0f
        var isLeaving = false
        var seconds = 0f
        val yaw get() = smoothStep(0f, 1f, amount) * (direction + mix(-ORBIT_REACH, ORBIT_REACH, smoothStep(0f, ORBIT_SECONDS, seconds)))
        /** Without units and markers. They come back before the camera does. */
        val isBare get() = !isLeaving && amount > 0.35f
    }
    private var closeUp: CloseUp? = null

    /**
     *  Goes near a tile and slowly part of the way around it, until [endCloseUp].
     *  @param aside On a wide screen with a card at one side: how far right of the middle the place is to stand, as part of the width
     *  @param wonder Look at this one in particular, if the tile is a city that has it
     */
    fun startCloseUp(
        tileView: TileView, wonder: String? = null,
        /** For an upright screen with a card below: how far above the middle the place is to stand, as part of the height */
        raise: Float = 0f, aside: Float = -0.225f
    ) {
        val tile = grid.indexOf(tileView)
        val slot = tileView.owningCity()?.takeIf { wonder != null && tileView.isCityCenter() }?.let { Wonders.of(it).indexOf(wonder) } ?: -1
        // Where it stands once it is built, else where they usually do
        val place = if (slot < 0) null else scene.cityLifeAt(tile)?.places?.get(wonder)
        val x = place?.x ?: (grid.x[tile] + (if (slot < 0) 0f else CityBuilder.WONDER_X[slot]))
        val z = place?.z ?: (grid.z[tile] + (if (slot < 0) 0f else CityBuilder.WONDER_Z[slot]))
        // A tower needs more room than a low hall, which would be lost in it
        val wonderHeight = if (slot < 0) 0f else Wonders.heightOf(wonder!!) ?: 0.5f
        val landmark = if (slot < 0) tileView.naturalWonder?.let { Landmark.of(it) } else null
        val lift = if (landmark != null) landmark.top * 0.5f else if (slot >= 0) (wonderHeight * 0.5f + 0.24f).coerceAtMost(0.75f) else if (tileView.naturalWonder != null) 0.45f else 0.15f
        closeUp = CloseUp(
            x, z, if (landmark != null) heightFor(landmark, raise, aside) else if (slot < 0) 3.0f else (0.95f + wonderHeight).coerceIn(1.35f, 2.0f), lift,
            clearestDirection(tile, x, z, lift, from = if (slot < 0) 0.95f else 0.35f, aside, if (place == null) null else scene.cityLifeAt(tile), landmark?.let { it.look - ORBIT_REACH } ?: 0f), raise, aside, scene.groundHeight(tile, sample),
            tile, wonder.takeIf { slot >= 0 && place == null }
        )
        scene.wonderTile = if (slot >= 0) tile else -1
        overlay.isVisible = false
        Gdx.graphics.requestRendering()
    }

    /** How much of the world to show, as [CloseUp.height], so that a natural wonder just fits into what a card leaves free, the notch not counted */
    private fun heightFor(landmark: Landmark, raise: Float, aside: Float): Float {
        val safe = worldScreen.safeAreaBoundsInWorld()
        val steepness = MathUtils.sinDeg(Map3DCamera.CLOSE_UP_PITCH)
        val width = 2 * landmark.radius * LANDMARK_AIR
        // What is upright is seen askew, what lies flat is foreshortened
        val height = width * steepness + landmark.top * MathUtils.cosDeg(Map3DCamera.CLOSE_UP_PITCH)
        if (mapHolder.height > mapHolder.width) {
            val room = (1 - 2 * raise).coerceIn(0.3f, 1f)
            return max(width * mapHolder.height / mapHolder.width, height / room) / UPRIGHT_CLOSE_UP_DISTANCE
        }
        val room = ((0.5f + aside) * mapHolder.width - safe.x).coerceAtLeast(mapHolder.width * 0.1f) * 2
        // The lift is added to it in updateCamera
        return max(width * mapHolder.height / room, height) / WIDE_CLOSE_UP_DISTANCE - landmark.top * 0.3f
    }

    /**
     *  From where a place can be seen best: as near to the usual view from the south as possible, with no mountain or wood in the way
     *  @param from Distance at which the surroundings begin
     *  @param aside See [startCloseUp]
     *  @param life For a wonder: the city around it. Nothing high is to stand right behind it, where the two would look like one, or before it.
     */
    private fun clearestDirection(tile: Int, x: Float, z: Float, lift: Float, from: Float, aside: Float, life: CityLife? = null, /** From where it looks best */ preferred: Float = 0f): Float {
        // Beside a card it is not in the middle of the view, so it is seen from a little further around than the camera looks
        val skew = if (mapHolder.height > mapHolder.width) 0f
            else atan(-aside * mapHolder.width / mapHolder.height * 2 * MathUtils.sinDeg(Map3DCamera.FIELD_OF_VIEW / 2) / MathUtils.cosDeg(Map3DCamera.FIELD_OF_VIEW / 2) / MathUtils.cosDeg(Map3DCamera.CLOSE_UP_PITCH))
        val eye = scene.groundHeight(tile, sample) + lift
        val rise = MathUtils.sinDeg(Map3DCamera.CLOSE_UP_PITCH) / MathUtils.cosDeg(Map3DCamera.CLOSE_UP_PITCH)
        fun hiddenFrom(direction: Float): Float {
            var hidden = 0f
            // To the middle, and to either side of it
            for (side in -1..1) {
                var distance = from
                while (distance < CLEAR_VIEW_DISTANCE) {
                    val atX = x + MathUtils.sin(direction) * distance + MathUtils.cos(direction) * side * 0.3f
                    val atZ = z + MathUtils.cos(direction) * distance - MathUtils.sin(direction) * side * 0.3f
                    val at = grid.tileAt(atX, atZ)
                    if (at >= 0) {
                        val top = groundAt(at, atX, atZ) + (if (at == tile) 0f else scene.sceneryHeight(at, atX, atZ))
                        hidden += (top - eye - (distance - from * 0.5f) * rise + 0.1f).coerceIn(0f, 0.5f)
                    }
                    distance += 0.15f
                }
            }
            return hidden
        }
        val wonder = life?.solids?.filter { Vector2.len(it.x - x, it.z - z) < 0.05f }?.maxByOrNull { it.height }
        val top = wonder?.height ?: 0f
        /** How much of the height of the wonder has something right behind or before it. The upper part, which is to stand out, counts more. */
        fun inLine(direction: Float): Float {
            if (wonder == null) return 0f
            var worst = 0f
            for (other in life.solids) {
                // Towards the camera, and across
                val along = (other.x - x) * MathUtils.sin(direction) + (other.z - z) * MathUtils.cos(direction)
                val across = abs((other.x - x) * MathUtils.cos(direction) - (other.z - z) * MathUtils.sin(direction))
                if (abs(along) < 0.05f && across < 0.05f) continue
                // As seen from above at a slant, what is further back appears higher up
                val foot = other.y - wonder.y - along * rise
                val head = foot + other.height
                fun covered(from: Float) = (min(head, top) - max(foot, from)).coerceAtLeast(0f) / (top - from)
                worst = max(worst, (0.4f * covered(0f) + 0.6f * covered(0.55f * top)) * smoothStep(other.halfWidth + 0.16f, other.halfWidth + 0.03f, across))
            }
            return worst
        }
        var best = 0f
        var bestScore = Float.MAX_VALUE
        for (step in 0..DIRECTIONS * 2) {
            // 0, then further and further to both sides
            val direction = preferred + (step + 1) / 2 * (if (step % 2 == 0) 1 else -1) * MAX_DIRECTION / DIRECTIONS
            val seen = direction + skew
            val hidden = hiddenFrom(seen - ORBIT_REACH) + hiddenFrom(seen) * 2 + hiddenFrom(seen + ORBIT_REACH)
            // Where it comes to rest counts most
            val score = hidden + abs(direction - preferred) * 0.15f + inLine(seen - ORBIT_REACH) * 0.4f + inLine(seen) * 0.6f + inLine(seen + ORBIT_REACH) * 1.6f
            if (score < bestScore) {
                bestScore = score
                best = direction
            }
        }
        return best
    }

    /** A fight is on the screen or about to be. Whatever came of it is announced when it is over. */
    val isShowingFight get() = fight != null || victor in cheers
    /** The unit that has just won, whose cheering belongs to the fight */
    private var victor = -1
    /** Whether something that happened is being shown: messages about it should wait */
    val isReplaying get() = fight != null || blast != null || stagedFights.isNotEmpty() || stagedStrikes.isNotEmpty()
    /**
     *  Cards wait for it: what happened is still being shown, or the player's own unit is still on its way. Not for
     *  the winner's cheer, nor for others walking to where they are now: those go on behind a card.
     */
    val isBusy get() = isReplaying || marches.any { it.isOrdered && it.isWatched }

    fun endCloseUp() {
        closeUp?.isLeaving = true
        scene.wonderTile = -1
        overlay.isVisible = true
        Gdx.graphics.requestRendering()
    }

    /** @return whether the camera is still moving by itself */
    private fun advanceCloseUp(delta: Float): Boolean {
        val closeUp = closeUp ?: return false
        closeUp.seconds += delta
        val found = closeUp.wonder?.let { scene.cityLifeAt(closeUp.tile)?.places?.get(it) }
        if (found != null) {
            closeUp.wonder = null
            closeUp.towards = floatArrayOf(found.x, found.z, clearestDirection(closeUp.tile, found.x, found.z, closeUp.lift, from = 0.35f, closeUp.aside, scene.cityLifeAt(closeUp.tile)))
        }
        closeUp.towards?.let {
            val share = 1f - exp(-3.5f * delta)
            closeUp.x = mix(closeUp.x, it[0], share)
            closeUp.z = mix(closeUp.z, it[1], share)
            closeUp.direction = mix(closeUp.direction, it[2], share)
        }
        closeUp.amount = (closeUp.amount + delta / (if (closeUp.isLeaving) -0.45f else 1.2f)).coerceIn(0f, 1f)
        if (closeUp.isLeaving && closeUp.amount == 0f) this.closeUp = null
        areSpritesStale = true
        return closeUp.isLeaving || closeUp.seconds < ORBIT_SECONDS
    }

    private fun updateCamera() {
        val scrollX = mapHolder.visualScrollX
        val scrollY = mapHolder.visualScrollY
        val zoom = mapHolder.scaleX
        // With a finger on it or just after a flick it is the player who moves the map and sees where things go
        isViewLeaving = (scrollX != lastScrollX || scrollY != lastScrollY) && zoom == lastZoom && !Gdx.input.isTouched && !mapHolder.isFlinging
        isCameraMoving = scrollX != lastScrollX || scrollY != lastScrollY || zoom != lastZoom
        if (isCameraMoving || Gdx.input.isTouched) {
            lastScrollX = scrollX
            lastScrollY = scrollY
            lastZoom = zoom
            lastActivityNanos = System.nanoTime()
        }
        // Sprites and arrows are placed in the copy of a wrapping world that is nearest, which changes on the way around it
        if (grid.wrapWidth > 0f) {
            val copy = MathUtils.floor((scrollX - mapOriginX) / MAP_UNITS_PER_WORLD_UNIT / (grid.wrapWidth / 8))
            if (copy != lastWorldCopy) areSpritesStale = true
            lastWorldCopy = copy
        }
        // Out of proportion on the map, to be seen. On the way in they grow more slowly than the world around them, to come nearer to fitting it:
        // beside a city seen from close by, soldiers must not be as tall as its houses are high.
        // From [UNITS_GROW_ZOOM] on they do grow on the screen, or going closer would never show more of them. They stay smaller against the land than at that zoom.
        val newUnitScale = USUAL_UNIT_SCALE * zoom.coerceIn(0.5f, UNITS_GROW_ZOOM).pow(if (zoom < 1f) -0.35f else -0.95f) * (zoom / UNITS_GROW_ZOOM).coerceIn(1f, PLAYING_ZOOM / UNITS_GROW_ZOOM).pow(-0.30f)
        if (newUnitScale != unitScale) {
            unitScale = newUnitScale
            areSpritesStale = true
        }
        // When the camera goes close to a city without the zoom changing, they shrink on the way
        val nearness = closeUp?.let { smoothStep(0f, 1f, it.amount) } ?: 0f
        effectScale = mix((EFFECTS_IN_SCALE_ZOOM / zoom.coerceAtLeast(0.3f)).pow(0.7f).coerceIn(1f, MAX_EFFECT_SCALE), 1f, nearness)
        closeUp?.let {
            val amount = smoothStep(0f, 1f, it.amount)
            val viewHeight = mapHolder.height * zoom
            val usualUnits = MAP_UNITS_PER_WORLD_UNIT * zoom
            val isUpright = mapHolder.height > mapHolder.width
            // Upright there is little width: further off, or a city would not fit between the sides
            // Else that is its size where the place is, on its hill: nearer to the camera than the ground at sea level, of which the camera knows
            val steepness = MathUtils.sinDeg(Map3DCamera.CLOSE_UP_PITCH)
            val height = if (isUpright) max(it.height * UPRIGHT_CLOSE_UP_DISTANCE, UPRIGHT_CLOSE_UP_HEIGHT)
                else it.height * WIDE_CLOSE_UP_DISTANCE + 2 * MathUtils.sinDeg(Map3DCamera.FIELD_OF_VIEW / 2) / MathUtils.cosDeg(Map3DCamera.FIELD_OF_VIEW / 2) * (max(0f, it.ground) + it.lift) / steepness
            val units = mix(usualUnits, max(usualUnits, viewHeight / height), amount)
            val scrolledX = (scrollX - mapOriginX) / MAP_UNITS_PER_WORLD_UNIT
            val scrolledZ = -(mapHolder.maxY - scrollY - mapOriginY) / MAP_UNITS_PER_WORLD_UNIT
            // Ground behind it that is in line with its middle
            // Over a wonder the view aims a little high, for air above it. Upright there is air enough, and the card below.
            val aim = if (isUpright) max(min(it.lift, 0.15f), it.lift - 0.3f) else it.lift
            val behind = aim * MathUtils.cosDeg(Map3DCamera.CLOSE_UP_PITCH) / MathUtils.sinDeg(Map3DCamera.CLOSE_UP_PITCH)
            val aside = if (isUpright) 0f else -it.aside * mapHolder.width / mapHolder.height * it.height * WIDE_CLOSE_UP_DISTANCE
            // Looking at a point nearer to us lets the place stand higher on the screen
            // The height of the hill it stands on counts too, or it would end up under the top edge
            val hill = max(0f, it.ground) * MathUtils.cosDeg(Map3DCamera.CLOSE_UP_PITCH) / steepness
            val back = it.raise * viewHeight / units / MathUtils.sinDeg(Map3DCamera.CLOSE_UP_PITCH) - behind - hill
            camera.update(
                targetX = mix(scrolledX, grid.wrapNear(it.x, scrolledX) + MathUtils.cos(it.yaw) * aside + MathUtils.sin(it.yaw) * back, amount),
                targetZ = mix(scrolledZ, it.z - MathUtils.sin(it.yaw) * aside + MathUtils.cos(it.yaw) * back, amount),
                viewWidth = mapHolder.width * zoom, viewHeight = viewHeight, unitsToView = units, closeUp = amount, yaw = it.yaw
            )
            return
        }
        camera.update(
            targetX = (scrollX - mapOriginX) / MAP_UNITS_PER_WORLD_UNIT,
            targetZ = -(mapHolder.maxY - scrollY - mapOriginY) / MAP_UNITS_PER_WORLD_UNIT - cloudLook.value,
            viewWidth = mapHolder.width * zoom, viewHeight = mapHolder.height * zoom,
            unitsToView = MAP_UNITS_PER_WORLD_UNIT * zoom * (1 - JUMP_LIFT * smoothStep(0f, 1f, jumpLift)), closeUp = tiltAt(zoom)
        )
    }

    /** From beside rather than from above, the closer one comes past the usual zoom */
    private fun tiltAt(zoom: Float) = LOOKING_TILT * smoothStep(PLAYING_ZOOM, MAX_ZOOM, zoom)

    private fun updateFarness() {
        val before = farness
        val target = if (closeUp != null) 0f else smoothStep(FAR_FROM_ZOOM, FAR_FULL_ZOOM, mapHolder.scaleX)
        // Quick fingers are past all of it within a frame or two, and it should be seen to change
        val step = min(Gdx.graphics.deltaTime, 0.05f) / FAR_CHANGE_SECONDS
        // Every turn has a new view, and the map may have been far away all along
        val isAtOnce = scene.isOpening || !isFarnessKnown
        isFarnessKnown = true
        farness = if (isAtOnce || closeUp != null) target else target.coerceIn(farness - step, farness + step)
        if (farness != target) Gdx.graphics.requestRendering()
        if (farness != before) areSpritesStale = true
        scene.politicalStrength = farness
        scene.paint.isPolitical = farness > 0f && worldScreen.lensController.active == MapLens.None
        // One comes while the other goes, so there is always a name. A map may rest halfway, but not with both.
        val wanted = if (farness >= 0.5f) 1f else 0f
        nameChange = if (isAtOnce) wanted else wanted.coerceIn(nameChange - step, nameChange + step)
        if (nameChange != wanted) Gdx.graphics.requestRendering()
        farLabels.strength = NameChange.plateAt(nameChange)
        farLabels.nationStrength = if (closeUp != null) 0f else 0.85f * smoothStep(NATIONS_FROM_ZOOM, NATIONS_FULL_ZOOM, mapHolder.scaleX)
        cityLayer.group.color.a = NameChange.bannerAt(nameChange)
        cityLayer.group.isVisible = nameChange < 1f
        cityLayer.group.touchable = bannerTouch(farness)
        if (farness > 0f) groupArmies()
    }

    /** Whoever is doing something is shown from any distance */
    private fun isBusy(figure: Figure) = figure.clip != "idle" || figure.heading != null && !figure.isAircraft || figure.deathTime >= 0f || figure.cheerTime >= 0f || isInFight(figure.unit.id)

    /** Which badges stand for whom. Changes with the game and in steps with the zoom, not while the map moves. */
    private fun groupArmies() {
        val chosen = worldScreen.bottomUnitTable.selectedUnit?.id ?: -1
        val reach = Armies.reachAt(mapHolder.scaleX)
        if (!areGroupsStale && reach == groupReach && chosen == groupedFor) return
        areGroupsStale = false
        groupReach = reach
        groupedFor = chosen
        for (figure in figures) {
            figure.leader = null
            figure.groupSize = 0
        }
        // Workers and settlers of others do not matter from here
        val shown = figures.filter { !it.isAircraft && (!it.unit.isCivilian() || it.unit.tryGetMapUnitView() != null) }
        val members = shown.map {
            val unit = it.unit.getBaseUnit()
            // Out of the city before in it, whose name is there already
            val rank = if (it.unit.isCivilian()) 0 else max(unit.strength, unit.rangedStrength) + (if (it.isInCity) 1 else 1000)
            Armies.Member(it.unit.civ().civName, grid.x[it.tile], grid.z[it.tile], rank, isAlone = it.unit.id == chosen)
        }
        for ((i, leader) in Armies.leaders(members, reach, grid.wrapWidth).withIndex()) {
            shown[i].leader = shown[leader]
            if (!shown[i].unit.isCivilian()) shown[leader].groupSize++
        }
    }

    /** Names and badges in place of banners and flags */
    private fun placeFarLabels(names: MutableList<Rectangle>) {
        farLabels.setScale(1f / labelScale)
        farLabels.lowerLayer.setScale(1f / labelScale)
        if (farLabels.nationStrength > 0f) {
            if (areRealmsStale) {
                areRealmsStale = false
                val nations = HashMap<String, Nation>()
                val realms = Realm.find(grid) { tile ->
                    val owner = if (scene.isExplored(tile)) tileGroups[tile].tileView.getOwner() else null
                    if (owner == null || !owner.getNation().isMajorCiv) null else owner.civName.also { nations[it] = owner.getNation() }
                }
                farLabels.setRealms(realms) { colorOf(nations[it]!!) }
            }
            farLabels.placeNations(MAP_UNITS_PER_WORLD_UNIT * mapHolder.scaleX) { realm, out -> camera.project(grid.wrapNear(realm.x, camera.targetX), 0f, realm.z, out) }
        }
        // They come in stage coordinates
        val buttons = worldScreen.getHudRects()
        for (button in buttons) {
            button.x -= mapHolder.x
            button.y -= mapHolder.y
        }
        farLabels.arrange(names, buttons, wholeView.set(2f - mapHolder.x, 2f - mapHolder.y, worldScreen.stage.width - 4f, worldScreen.stage.height - 4f))
    }

    private val wholeView = Rectangle()

    /** 0 to 1: how far the camera has risen on its way to somewhere else on the map */
    private var jumpLift = 0f
    private val flightCamera = Map3DCamera()
    private var jumpFromX = 0f
    private var jumpFromY = 0f
    private var isJumping = false

    /** When the map moves to a unit or city by itself, the camera rises a little on the way and comes down there. Fingers move it as it is.
     *  @return whether it is still on its way */
    private fun advanceJump(delta: Float): Boolean {
        val isScrolling = mapHolder.isScrolling()
        if (isScrolling && !isJumping) {
            jumpFromX = mapHolder.scrollX
            jumpFromY = mapHolder.scrollY
        }
        isJumping = isScrolling
        if (!isScrolling && jumpLift == 0f) return false
        var wanted = 0f
        if (isScrolling) {
            val to = mapHolder.scrollingDestination()
            val whole = Vector2.dst(jumpFromX, jumpFromY, to.x, to.y)
            val left = Vector2.dst(mapHolder.scrollX, mapHolder.scrollY, to.x, to.y)
            // Not for the next tile, and in full from most of a screen away
            if (left > whole * 0.35f) wanted = smoothStep(0.25f, 0.9f, whole / min(mapHolder.width, mapHolder.height))
        }
        val step = delta * (if (wanted > jumpLift) 5f else 2.6f)
        jumpLift = if (wanted > jumpLift) min(wanted, jumpLift + step) else max(wanted, jumpLift - step)
        return true
    }

    private val screenArea = Rectangle()
    /** The part of the window covered by the map */
    /** Whether nothing will be seen of what is behind the map. Then nobody has to draw that. */
    val coversWindow: Boolean get() {
        if (!hasBeenUpdated || scene.isDisposed || !mapHolder.isVisible || mapHolder.width < 1f || mapHolder.height < 1f) return false
        val area = findScreenArea()
        return area.x <= 0f && area.y <= 0f && area.x + area.width >= Gdx.graphics.width && area.y + area.height >= Gdx.graphics.height
    }

    private fun findScreenArea(): Rectangle {
        val viewport = mapHolder.stage.viewport
        tmp2.set(mapHolder.x, mapHolder.y)
        viewport.project(tmp2)
        val left = tmp2.x
        val bottom = tmp2.y
        tmp2.set(mapHolder.x + mapHolder.width * mapHolder.scaleX, mapHolder.y + mapHolder.height * mapHolder.scaleY)
        viewport.project(tmp2)
        return screenArea.set(
            MathUtils.round(left).toFloat(), MathUtils.round(bottom).toFloat(),
            MathUtils.round(tmp2.x - left).toFloat(), MathUtils.round(tmp2.y - bottom).toFloat()
        )
    }

    /** The cities the selected aircraft can move to, marked on their names from afar */
    fun markRebaseTargets(tiles: List<com.unciv.logic.map.tile.Tile>) {
        val marked = tiles.map { it.zeroBasedIndex }.toSet()
        if (marked == farLabels.marked) return
        farLabels.marked = marked
        areSpritesStale = true
        Gdx.graphics.requestRendering()
    }

    /** Until the next update, which begins with [clearRanges] */
    fun addRange(tileView: TileView, kind: RangeRings.Kind) = scene.ranges.add(kind, grid.indexOf(tileView))
    fun clearRanges() = scene.ranges.clear()

    private fun updateTileColors() {
        scene.paint.isBlank = areUnitsHidden
        scene.isRangeHidden = isReplaying
        chosenTile = (worldScreen.tileInspectionCard.tileView ?: mapHolder.selectedTile)?.let { grid.indexOf(it) } ?: -1
        val ringedBefore = ringedTile
        ringedTile = -1
        // Those out of view are looked at when they come into view, or a frame of a large world would go through thousands of tiles for a dozen
        if (areColorsDue) for (i in tileGroups.indices) colorTile(i, ringedBefore)
        else scene.forEachTileNear(camera) { colorTile(it, ringedBefore) }
        areColorsDue = false
        if (chosenTile >= 0 && ringedTile != chosenTile) colorTile(chosenTile, ringedBefore)
        // The style of the line depends on who is chosen
        val chosenUnit = worldScreen.bottomUnitTable.selectedUnit?.getUnit()?.id ?: -1
        if (ringedTile != ringedBefore || chosenUnit != ringedUnit) {
            areSpritesStale = true
            chosenStyle = null
        }
        ringedUnit = chosenUnit
    }

    private var chosenTile = -1
    /** After an update all tiles may look different */
    private var areColorsDue = true
    private val highlight = Color()

    private fun colorTile(i: Int, ringedBefore: Int) {
        val group = tileGroups[i]
        val color = if (group.isMarked) group.layerOverlay.highlightColor ?: group.layerMisc.terrainOverlayColor else null
        if (color == null) scene.paint.setHighlight(i, null)
        // Most of it is drawn as a thin rim, so it can be stronger than the 2D map's filled shapes
        // All of it is only for the chosen tile, which looks different
        else if (i == chosenTile && color.r == 1f && color.g == 1f && color.b == 1f) {
            // Its line is drawn by itself, see addChosenTile
            scene.paint.setHighlight(i, Color.WHITE)
            ringedTile = i
        }
        else scene.paint.setHighlight(i, highlight.set(color.r, color.g, color.b, min(0.98f, color.a * 1.7f)))
    }

    private fun placeFigures() {
        val fight = fight
        for (figure in figures) {
            if (figure !== fight?.attacker && figure !== fight?.defender && figure !== fight?.garrison && figure !== fight?.interceptor && figure !== fight?.boat && figure !== blast?.weapon) placeFigure(figure)
        }
        blast?.placeWeapon()
        if (fight?.outcome == null) {
            // Nothing has begun yet, or there is no fight
            for (fighter in fight?.fighters.orEmpty()) placeFigure(fighter)
            return
        }
        fight.unitScale = unitScale
        fight.attacker?.takeIf { it.isAircraft }?.let {
            placeAircraft(it)
            // It leaves its circle once and for all, or its smoke would swing round with it
            if (fight.isMissile) {
                if (missileFight !== fight) missileStart.set(it.x, it.y, it.z)
                missileFight = fight
                fight.home.set(missileStart.x, missileStart.z)
            } else fight.home.set(it.x, it.z)
        }
        fight.interceptor?.let {
            placeFigure(it)
            if (it.isAircraft) fight.interceptorHome.set(grid.wrapNear(it.x, fight.home.x), it.z)
        }
        fight.place()
        // Away from the city it can be seen better, and has nothing to be measured against
        fight.attacker?.takeIf { it.isAircraft && it.isInCity }?.let { it.size = mix(PATROL_SIZE, 1.45f * effectScale.pow(0.5f), fight.approach) }
        if (fight.isMissile) fight.attacker?.let { it.size = mix(it.size, 1.9f * effectScale.pow(0.5f), smoothStep(0f, 0.25f, fight.missileProgress)) }
        // Small as it is, it is what matters now
        fight.interceptor?.takeIf { it.isAircraft }?.let { it.size = mix(it.size, 1.5f * effectScale.pow(0.5f), fight.pursuit) }
        fight.boat?.let {
            it.y = 0f
            it.formation = it.looseFormation
        }
        for (fighter in fight.fighters) {
            if (fighter === fight.interceptor) {
                // Comes down on the enemy from above
                if (fighter.isAircraft) fighter.y = mix(fighter.y, (fight.attacker?.y ?: fighter.y) + 0.18f + 1.1f * fight.dive, fight.pursuit)
                continue
            }
            val tile = grid.tileAt(fighter.x, fighter.z)
            // Aircraft do not follow every hill
            fighter.y = if (fighter.isAircraft) mix(fighter.y, max(0f, groundAt(fight.target, grid.x[fight.target], grid.z[fight.target])) + STRIKE_HEIGHT, fight.approach) else groundAt(if (tile < 0) fighter.tile else tile, fighter.x, fighter.z)
            if (fighter.isAircraft) fighter.y += 0.45f * fight.sweepHeight
            if (fight.isMissile && fighter === fight.attacker) {
                val ground = groundAt(fight.target, grid.x[fight.target], grid.z[fight.target])
                fighter.y = missileHeight(fight.missileProgress, ground)
            }
            fighter.formation = fighter.looseFormation
        }
    }

    private val isOccupied = BooleanArray(grid.size)
    private var arePartingsSet = false
    private fun partWoods(delta: Float): Boolean {
        isOccupied.fill(false)
        for (figure in figures) {
            if (figure.isAircraft) continue
            val tile = grid.tileAt(figure.x, figure.z)
            if (tile >= 0) isOccupied[tile] = true
        }
        // Units that have stood there since before do not make an entrance
        val step = if (arePartingsSet) delta * 5f else 1f
        arePartingsSet = true
        return scene.partWoods(isOccupied, step)
    }

    /** Aircraft circle over their base. In Economy quality they hang still. */
    private fun placeAircraft(figure: Figure) {
        val moment = if (settings.map3dQuality == GameSettings.Map3DQuality.Economy) 0f else time
        val angle = figure.unit.id * 2.4f + moment * 0.35f
        val oldX = figure.x
        val oldZ = figure.z
        // Around the name of the city, which would hide them: wide enough to pass beside it, high enough to pass above it
        val radius = 1.75f + (figure.unit.id % 3) * 0.18f
        val depth = radius * 0.74f
        val aroundX = MathUtils.cos(angle) * radius
        val aroundZ = MathUtils.sin(angle) * depth
        figure.x = grid.wrapNear(grid.x[figure.tile], camera.targetX) + aroundX
        figure.z = grid.z[figure.tile] + aroundZ
        // Clear of roofs, trees and hills
        figure.y = scene.groundHeight(figure.tile, sample) + PATROL_HEIGHT
        figure.clip = "idle"
        // Along the circle
        figure.heading = MathUtils.atan2(-MathUtils.sin(angle) * radius, MathUtils.cos(angle) * depth) * MathUtils.radiansToDegrees
        figure.formation = ALONE
        // Leans into the circle. In Economy it does not go round.
        figure.bank = if (isEconomy) 0f else 13f
        marches.firstOrNull { it.unitId == figure.unit.id && it.isFlight }?.let { flight ->
            // From its place in the circle around the old base to that around the new one
            val t = flight.progress.coerceIn(0f, 1f)
            val covered = smoothStep(0f, 1f, t)
            figure.x = grid.wrapNear(mix(flight.xs.first(), flight.xs.last(), covered) + aroundX, camera.targetX)
            figure.z = mix(flight.zs.first(), flight.zs.last(), covered) + aroundZ
            figure.y = mix(scene.groundHeight(flight.tiles.first(), sample), scene.groundHeight(flight.tiles.last(), sample), covered) + PATROL_HEIGHT
            figure.clip = "walk"
            // It leaves its circle and joins the other in a curve: the way straight on and that around add up
            val pace = 6f * t * (1 - t) / (flight.length * 0.28f).coerceIn(2.2f, 4f)
            figure.heading = MathUtils.atan2((flight.xs.last() - flight.xs.first()) * pace - MathUtils.sin(angle) * radius * 0.35f,
                (flight.zs.last() - flight.zs.first()) * pace + MathUtils.cos(angle) * depth * 0.35f) * MathUtils.radiansToDegrees
            // Large while it is under way, to be followed
            val isUnderWay = smoothStep(0f, 0.2f, t) * smoothStep(1f, 0.8f, t)
            figure.bank *= 1f - isUnderWay
            figure.size = mix(if (figure.isInCity) PATROL_SIZE else 1f, 1.1f * effectScale.pow(0.5f), isUnderWay)
        } ?: run { figure.size = if (figure.isInCity) PATROL_SIZE else 1f }
        // Its shadow moves with it. While time stands still nothing does.
        if ((figure.x != oldX || figure.z != oldZ) && camera.isVisible(figure.x, figure.z, 1f)) areSpritesStale = true
    }

    private val missileStart = Vector3()
    private var missileFight: Fight3D? = null
    /** It climbs, and comes down on its target */
    private fun missileHeight(share: Float, ground: Float) = mix(missileStart.y, ground + 0.15f, share * share) + 1.1f * MathUtils.sin(share * MathUtils.PI)

    /** Smoke all the way behind a missile, and its flame. Else it is a speck that nobody notices. */
    private fun addMissileTrail() {
        val fight = fight ?: return
        val missile = fight.attacker ?: return
        if (missileFight !== fight || fight.time < 0f) return
        val targetX = grid.wrapNear(grid.x[fight.target], missileStart.x)
        val targetZ = grid.z[fight.target]
        val ground = groundAt(fight.target, targetX, targetZ)
        val far = Vector2.len(targetX - missileStart.x, targetZ - missileStart.z).coerceAtLeast(0.1f)
        // The model floats above its place
        val lift = 0.60f * missile.size * unitScale
        val puffs = (far * if (isEconomy) 4f else 9f).toInt().coerceIn(6, if (isEconomy) 40 else 110)
        for (i in 0 until puffs) {
            val share = (i + 0.5f) / puffs
            if (share > fight.missileProgress) break
            val left = fight.trailAt(share)
            if (left <= 0f) continue
            val wide = (0.13f + 0.20f * (1 - left)) * effectScale
            val sway = 0.05f * effectScale * (1 - left) * MathUtils.sin(i * 2.7f)
            scene.sprites.add(scene.puff, mix(missileStart.x, targetX, share), missileHeight(share, ground) + lift * smoothStep(0f, 0.1f, share) + sway, mix(missileStart.z, targetZ, share) + sway,
                if (i % 2 == 0) wide else -wide, wide, 0f, 0f, 0.6f, tone.set(1f, 0.98f, 0.95f, 0.85f * left))
        }
        if (fight.missileProgress >= 1f || missile.alpha <= 0f) return
        val tail = (missile.model?.outline(tmp2)?.y ?: 0.5f) * 0.45f * missile.size * unitScale
        for (i in 0..1) {
            val wide = (0.34f - 0.16f * i) * effectScale
            scene.sprites.add(scene.softSpot, missile.x - (targetX - missileStart.x) / far * tail, missile.y + lift, missile.z - (targetZ - missileStart.z) / far * tail, wide, wide, 0f, 0f, 0.7f, tone.set(1f, 0.62f + 0.32f * i, 0.20f + 0.55f * i, 0.9f))
        }
    }

    /** White vapour behind aircraft on their way to another base, or their camouflage would do its work */
    private fun addVapour() {
        for (flight in marches) {
            if (!flight.isFlight) continue
            val figure = figures.firstOrNull { it.unit.id == flight.unitId } ?: continue
            val wayX = flight.xs.last() - flight.xs.first()
            val wayZ = flight.zs.last() - flight.zs.first()
            val far = flight.length.coerceAtLeast(0.1f)
            val t = flight.progress.coerceIn(0f, 1f)
            val now = smoothStep(0f, 1f, t)
            val strength = smoothStep(0f, 0.15f, t) * smoothStep(1f, 0.85f, t)
            val steps = if (isEconomy) 14 else 32
            for (i in 1..steps) {
                val back = 0.10f + 0.09f * i // world units behind the wings
                if (back > now * far) break
                val share = i / steps.toFloat()
                val wide = (0.09f + 0.13f * share) * effectScale
                for (side in -1..1 step 2) {
                    val aside = side * 0.17f * figure.size * unitScale
                    scene.sprites.add(
                        scene.softSpot, figure.x - (wayX * back + wayZ * aside) / far, figure.y + 0.60f * figure.size * unitScale, figure.z - (wayZ * back - wayX * aside) / far,
                        wide, wide, 0f, 0f, 0.4f, tone.set(1f, 1f, 1f, 0.75f * strength * (1f - share))
                    )
                }
            }
        }
    }

    /** Where it stands on its tile. Warships in port go to their berth once the town and its quays are built. */
    private fun standing(figure: Figure) {
        val berth = if (!figure.isInCity || figure.model == null || !figure.unit.getBaseUnit().isWaterUnit) null else scene.berths.at(figure.tile, if (figure.unit.isCivilian()) 1 else 0)
        figure.berth = berth
        figure.standsX = figure.offsetX
        figure.standsZ = figure.offsetZ
        if (berth == null) return
        // Her stern stays at the quay, however large she is drawn
        val out = Berths.GAP + (figure.model!!.outline(tmp2).x - figure.model.bow) * unitScale * figure.size
        figure.standsX = berth.x + berth.outX * out
        figure.standsZ = berth.z + berth.outZ * out
    }

    private fun placeFigure(figure: Figure) {
        if (figure.isAircraft) return placeAircraft(figure)
        val march = if (marches.isEmpty()) null else marches.firstOrNull { it.unitId == figure.unit.id }
        figure.clip = if (march == null) "idle" else "walk"
        var tile = figure.tile
        if (march == null) {
            standing(figure)
            figure.x = grid.wrapNear(grid.x[tile], camera.targetX) + figure.standsX
            figure.z = grid.z[tile] + figure.standsZ // before the houses, not among them
        } else {
            val leg = min(march.progress.toInt(), march.tiles.size - 2)
            val t = march.progress - leg
            tile = march.tileNow
            val route = march.route
            if (route == null) {
                figure.x = grid.wrapNear(mix(march.xs[leg], march.xs[leg + 1], t), camera.targetX)
                figure.z = mix(march.zs[leg], march.zs[leg + 1], t)
            } else {
                route.at(march.time - march.delay)
                // From where it stood to where it will stand: beside others, or before a city
                standing(figure)
                // Ships go straight out of their berth, not by the gate of the town
                val isOut = Vector2.len(march.startX, march.startZ) > 0.9f && figure.unit.getBaseUnit().isWaterUnit
                val leaving = if (isOut) 1f - min(1f, route.atProgress) else 1f - smoothStep(0f, 0.8f, route.atProgress)
                val arriving = if (figure.tile != march.tiles.last()) 0f else if (figure.berth != null) max(0f, route.atProgress - route.lastProgress + 1f) else smoothStep(route.lastProgress - 0.8f, route.lastProgress, route.atProgress)
                figure.x = grid.wrapNear(route.atX + march.startX * leaving + figure.standsX * arriving, camera.targetX)
                figure.z = route.atZ + march.startZ * leaving + figure.standsZ * arriving
                // Before the quay they come round and back in, stern first
                scene.headings.put(figure.unit.id, figure.berth?.takeIf { route.atProgress > route.lastProgress - BACKING }?.heading ?: (MathUtils.atan2(route.alongX, route.alongZ) * MathUtils.radiansToDegrees))
                // It waits for the last of its people
                if (march.time - march.delay > route.seconds + 0.02f && march.trail == 0f) figure.clip = "idle"
            }
        }
        figure.isPlaced = true
        figure.y = groundAt(tile, figure.x, figure.z)
        figure.formation = figure.looseFormation
        if (foundings.none { it.figure === figure }) figure.cheerTime = if (march == null) (if (cheers.isEmpty()) -1f else cheers[figure.unit.id] ?: -1f) else -1f
        else foundings.first { it.figure === figure }.let {
            figure.cheerTime = it.time
            figure.alpha = smoothStep(FOUNDING_SECONDS, FOUNDING_SECONDS - 0.5f, it.time)
        }
    }

    /** Nobody turns round in an instant, least of all a ship. @return whether anything is still turning */
    private fun steerFigures(delta: Float): Boolean {
        var isTurning = false
        for (figure in figures) {
            figure.isTurning = false
            if (figure.isEmptyBoat) continue // lies where it stopped
            val id = figure.unit.id
            val wanted = headingOf(figure)
            val before = scene.facings.get(id, Float.NaN)
            if (figure.isAfloat && !figure.isAboard) {
                // In port the sails are drawn up. So they are when galleys close in to ram: the oars are faster then, and a mast may come down.
                val drawn = if (figure.berth != null && figure.clip == "idle" || (figure.model?.oarReach ?: 0f) > 0f && isInFight(id)) 1f else 0f
                val last = if (before.isNaN()) drawn else scene.furled.get(id, drawn)
                figure.furled = if (drawn > last) min(drawn, last + delta * 0.9f) else max(drawn, last - delta * 0.7f)
                if (figure.furled != last) isTurning = true
                scene.furled.put(id, figure.furled)
            }
            if (before.isNaN()) figure.facing = wanted
            else {
                var turn = (wanted - before) % 360f
                if (turn > 180f) turn -= 360f else if (turn < -180f) turn += 360f
                val isShip = figure.unit.getBaseUnit().isWaterUnit
                val most = delta * if (figure.heading != null) 900f else if (isShip) 200f else if (figure.isAircraft) 260f else if (figure.model?.isBroadside == true) 280f else 560f
                figure.facing = if (abs(turn) <= most) wanted else before + if (turn > 0f) most else -most
                if (figure.facing != wanted) {
                    isTurning = true
                    figure.isTurning = true
                }
                if (isShip) {
                    val last = scene.wakes.get(id, 0f)
                    figure.wake = if (figure.clip == "walk") min(1f, last + delta * 5f) else max(0f, last - delta * 1.1f)
                    if (figure.wake != last) isTurning = true
                    scene.wakes.put(id, figure.wake)
                }
            }
            scene.facings.put(id, figure.facing)
        }
        if (isTurning) areSpritesStale = true
        return isTurning
    }

    /** Feet, wheels and hulls follow what has been decided above. @return whether anybody is still moving */
    private fun moveFigures(delta: Float): Boolean {
        movements.unitScale = unitScale
        if (!movements.update(figures, marches, delta, camera)) return false
        areSpritesStale = true
        return true
    }

    /** @param tile Where that is, or the tile a long leg starts or ends on: who goes by rail only remembers where they stopped, many tiles apart */
    private fun groundAt(tile: Int, x: Float, z: Float): Float {
        val near = grid.wrapNear(x, grid.x[tile])
        val there = if (Vector2.dst2(near, z, grid.x[tile], grid.z[tile]) < TILE_REACH * TILE_REACH) tile else grid.nearestTile(near, z)
        if (there < 0 || !scene.isExplored(there)) return 0f
        if (there == tile) return scene.field.surfaceHeight(tile, near, z, sample)
        return if (scene.field.sampleBeyond(near, z, sample, heightOnly = true)) max(0f, sample.height) else 0f
    }

    /** @return whether anything is still moving */
    private fun advanceMarches(delta: Float): Boolean {
        if (marches.isEmpty()) return false
        for (march in marches) {
            march.time += delta
            val route = march.route
            if (route == null) march.progress += delta / (march.length * 0.28f).coerceIn(2.2f, 4f)
            else {
                route.at(march.time - march.delay)
                march.progress = route.atProgress
            }
            stirUp(march)
        }
        // The frame after the last step still counts, to draw everyone at rest
        marches.removeAll { it.isOver }
        areSpritesStale = true
        return true
    }

    /** White water around a ship, and behind her when she is under way */
    private fun addFoam(figure: Figure, x: Float, y: Float, z: Float, alongX: Float, alongZ: Float, scale: Float) {
        figure.model?.waterline?.let {
            return SeaFoam.around(scene.shadows, scene.effects, it, x, y, z, alongX, alongZ, scale, figure.alpha * (1f - figure.sunk(0)), figure.wake, time + figure.unit.id)
        }
        val length = tmp2.x * scale
        val beam = tmp2.y * scale
        fun foam(ahead: Float, aside: Float, long: Float, wide: Float, turn: Float, alpha: Float) {
            val cos = MathUtils.cosDeg(turn)
            val sin = MathUtils.sinDeg(turn)
            scene.shadows.addFlat(
                scene.softSpot, x + alongX * ahead + alongZ * aside, y, z + alongZ * ahead - alongX * aside, long, wide,
                tone.set(0.86f, 0.95f, 1f, alpha * figure.alpha * (1f - figure.sunk(0))), alongX * cos + alongZ * sin, alongZ * cos - alongX * sin
            )
        }
        foam(0f, 0f, length * 1.14f, beam * 1.75f, 0f, 0.30f)
        val wake = figure.wake
        if (wake == 0f) return
        // Churned up by the screws, see [Wash] for what stays behind, and what the bow throws aside
        foam(-length * 0.56f, 0f, length * 0.80f, beam * 0.85f, 0f, 0.42f * wake)
        val spread = MathUtils.atan2(beam * 0.62f, length) * MathUtils.radiansToDegrees
        for (side in -1..1 step 2) {
            foam(length * 0.02f, side * beam * 0.40f, length * 1.25f, beam * 0.50f, -side * spread, 0.75f * wake)
            foam(-length * 0.85f, side * beam * 0.95f, length * 1.20f, beam * 0.45f, -side * spread, 0.34f * wake)
        }
    }

    private val overlays by lazy { tileGroups.map { it.layerOverlay } }
    private val cityButtons by lazy { tileGroups.map { it.layerCityButton } }

    private fun rebuildSprites() {
        areSpritesStale = false
        val strings = mapHolder.currentTileSetStrings
        val shadowRegion = scene.softSpot
        val sprites = scene.sprites
        scene.shadows.begin()
        sprites.begin()
        scene.outlines.begin()
        for (figure in figures) {
            if (areUnitsHidden) break
            if (figure.presence == 0f) continue
            val alpha = figure.alpha * figure.presence * (1f - smoothStep(0.25f, 0.7f, figure.sunk(0)))
            if (figure.model != null) {
                // The size of the arms held out counts too, so people get a fixed one
                val isLong = figure.model.isBroadside
                if (isLong) figure.model.outline(tmp2).scl(1.05f) else tmp2.set(0.42f, 0.34f)
                // Along the hull
                val alongX = if (isLong) MathUtils.sinDeg(figure.facing) else 1f
                val alongZ = if (isLong) MathUtils.cosDeg(figure.facing) else 0f
                for (index in figure.formation.indices) {
                    if (figure.isGone(index)) continue
                    val x = figure.placeX(index, unitScale)
                    val z = figure.placeZ(index, unitScale)
                    movements.fit(figure, index)
                    val y = figure.heights[index]
                    // It lies on a slope as they do
                    val grade = figure.grades[index]
                    val tilt = figure.tilts[index]
                    val slopeX = alongX * grade + alongZ * tilt
                    val slopeZ = alongZ * grade - alongX * tilt
                    val unitScale = unitScale * figure.size
                    // The shade under a ship is that of her hull, not of her oars
                    if (isLong) figure.model.waterline?.let { tmp2.set(it.length * 1.05f, it.half * 2.3f) }
                    if (isLong && !figure.isAircraft && figure.isAfloat) addFoam(figure, x, y + 0.015f, z, alongX, alongZ, unitScale)
                    // Close around the feet, and a longer one away from the sun
                    scene.shadows.addFlat(
                        shadowRegion, x, y + 0.02f, z, tmp2.x * unitScale, tmp2.y * unitScale, tone.set(0.02f, 0.03f, 0.08f, (if (scene.hasShadowMap) 0.30f else 0.45f) * alpha),
                        alongX, alongZ, slopeX, slopeZ
                    )
                    // The shadow map has the long one
                    if (scene.hasShadowMap) continue
                    if (isLong) {
                        val away = figure.model.height * 0.22f * unitScale
                        scene.shadows.addFlat(
                            shadowRegion, x + ShadowCasters.DIRECTION_X * away, y + 0.02f, z + ShadowCasters.DIRECTION_Z * away,
                            tmp2.x * unitScale, (tmp2.y + figure.model.height * 0.4f) * unitScale, tone.set(0.02f, 0.03f, 0.08f, 0.45f * alpha), alongX, alongZ
                        )
                        continue
                    }
                    val width = 0.40f
                    val length = figure.model.height * 0.75f + width * 0.5f
                    scene.shadows.addFlat(
                        shadowRegion, x + ShadowCasters.DIRECTION_X * length * 0.36f * unitScale, y + 0.02f, z + ShadowCasters.DIRECTION_Z * length * 0.36f * unitScale,
                        length * unitScale, width * unitScale, tone.set(0.02f, 0.03f, 0.08f, 0.45f * alpha), ShadowCasters.DIRECTION_X, ShadowCasters.DIRECTION_Z
                    )
                }
                continue
            }
            if (!settings.showPixelUnits || figure.isUnread) continue
            val civ = figure.civ
            sprites.tone.set(1f, 1f - figure.flash, 1f - figure.flash, alpha)
            sprites.addTileImage(
                strings.getUnitImageLocation(figure.unit), figure.x, figure.y, figure.z, UNIT_SPRITE_SCALE * unitScale * figure.size,
                up = 0.36f * unitScale * figure.size, towardsEye = 1.1f, civ.getInnerColor(), civ.getOuterColor()
            )
            sprites.tone.set(Color.WHITE)
        }
        // Nothing should cover those who fight
        val isFightRunning = fight?.outcome != null
        if (!areUnitsHidden) for (i in overlays.indices) {
            // One question for each tile of the world, so the rest only for those who have something
            if (!tileGroups[i].isMarked) continue
            val overlay = overlays[i]
            if (!overlay.hasCrosshair && overlay.lensMarkerImage == null) continue
            val group = tileGroups[i]
            val hasCrosshair = overlay.hasCrosshair && !isFightRunning
            val lensMarker = (overlay.lensMarkerImage as? TextureRegionDrawable)?.region
            if (!hasCrosshair && lensMarker == null) continue
            val x = grid.wrapNear(grid.x[i], camera.targetX)
            if (!camera.isVisible(x, grid.z[i], 1.5f)) continue
            val y = scene.groundHeight(i, sample)
            if (hasCrosshair) addTarget(i, x, overlay.crosshairAlpha)
            if (lensMarker != null) {
                sprites.add(lensMarker, x, y, grid.z[i], 0.5f, 0.5f, 0f, 0.45f, 2f, Color.WHITE)
            }
        }
        scene.arrows.begin()
        if (!areUnitsHidden) for (arrow in arrows) if (!isFightRunning || arrow.type != MiscArrowTypes.UnitHasAttacked) scene.arrows.add(arrow.from, arrow.to, arrowColor(arrow.type), camera.targetX)
        fight?.let(::addShotAndDust)
        val isEconomical = settings.map3dQuality == GameSettings.Map3DQuality.Economy
        addCitySmoke(isEconomical)
        addCityLife(isEconomical)
        if (!areUnitsHidden) {
            addSignsOfLife(isEconomical)
            addTraces()
            addChosenTile()
            addRingAndPath()
        }
        addVapour()
        addMissileTrail()
        for (hit in hits) hit.draw(sprites, scene.shadows, scene.softSpot, scene.puff, isEconomical, effectScale)
        for (cloud in clouds) cloud.draw(sprites, scene.shadows, scene.softSpot, scene.puff, isEconomical)
        scene.arrows.finish()
        scene.shadows.finish()
        sprites.finish()
    }

    /** Smoke from chimneys, fires in the streets, festivals. Moves with the waves like [addCitySmoke]; in Economy quality there are only the fires. */
    private fun addCityLife(isEconomical: Boolean) {
        val nearness = if (isEconomical) 0f else if (closeUp != null) 1f else smoothStep(LIFE_FROM_ZOOM, LIFE_FROM_ZOOM * 1.35f, mapHolder.scaleX)
        scene.forEachCityInView { life, offsetX ->
            if (life.isEmpty || !scene.isInView(life.tile)) return@forEachCityInView
            if (!isEconomical) isSmokeInSight = true
            life.drawSmoke(scene.sprites, scene.puff, scene.softSpot, scene.flames, offsetX, if (isEconomical) 0f else time, nearness)
        }
        isFestivalInSight = false
        scene.forEachCityInView { life, offsetX ->
            if (life.isEmpty || !scene.isInView(life.tile)) return@forEachCityInView
            if (life.isFestive && nearness > 0f) isFestivalInSight = true
            life.drawGlow(scene.sprites, scene.softSpot, offsetX, grid.x[life.tile], scene.groundHeight(life.tile, sample), grid.z[life.tile], if (isEconomical) 0f else time, nearness, if (life.isFestive) heightOfBanner(life.tile) else 0f, effectScale.pow(0.85f), camera.gdxCamera.up, festivity)
        }
    }

    //endregion
    //region Small things that make them look alive

    private fun eraOf(unit: ForeignMapUnitView) = unit.getBaseUnit().era(worldScreen.gameInfo.ruleset)?.eraNumber ?: 0
    private val isEconomy get() = settings.map3dQuality == GameSettings.Map3DQuality.Economy

    private fun isWorking(figure: Figure, tile: TileView) = figure.unit.isCivilian() && !figure.isAsleep && !figure.unit.isEmbarked() && tile.improvementInProgress != null &&
        figure.unit.hasUnique(UniqueType.BuildImprovements) && figure.model?.hasClip("attack") == true

    /** One solid thing with an engine or guns of iron, rather than people or animals */
    private fun isMachine(figure: Figure) = figure.model != null && figure.people.size == 1 && figure.model.isBroadside && !figure.unit.isCivilian() && eraOf(figure.unit) >= FIRST_ERA_OF_ENGINES
    private fun isShip(figure: Figure) = figure.isAfloat

    /** Degrees a damaged ship leans over */
    private fun leanOf(figure: Figure): Float {
        if (figure.model == null || !isShip(figure) || figure.isAircraft || figure.health >= 60) return 0f
        return (60 - figure.health) / 60f * MAX_LIST * if (figure.unit.id % 2 == 0) 1f else -1f
    }

    /** By unit id, seconds since each has begun to cheer */
    private val cheers = HashMap<Int, Float>()

    private fun advanceCheers(delta: Float): Boolean {
        var isAny = false
        if (cheers.isNotEmpty()) {
            for (id in cheers.keys.toList()) {
                // It arrives first
                if (marches.any { it.unitId == id } || isInFight(id)) continue
                val time = cheers.getValue(id) + delta
                isAny = true
                if (time <= CHEER_SECONDS) cheers[id] = time
                else {
                    cheers.remove(id)
                    if (id == victor) worldScreen.shouldUpdate = true // for what was held back
                }
            }
        }
        if (foundings.isNotEmpty()) {
            foundings.forEach { it.time += delta }
            if (foundings.removeAll { it.time > FOUNDING_SECONDS }) collectFigures()
            isAny = true
        }
        if (isAny) areSpritesStale = true
        return isAny
    }

    /** The settlers of a new city, for the moment in which the camp goes up around them */
    private class Founding(val figure: Figure) { var time = 0f }
    private val foundings = ArrayList<Founding>()

    /** Promotions and new cities, by comparing with what was there before */
    private fun noticeEvents() {
        val isFirstLook = scene.cityTiles.isEmpty() && scene.promotions.isEmpty()
        for (figure in figures) {
            val count = figure.unit.getPromotions().promotions.size
            val before = scene.promotions.put(figure.unit.id, count)
            if (before != null && count > before) cheers[figure.unit.id] = 0f
        }
        for (i in tileGroups.indices) {
            val view = tileGroups[i].tileView
            if (!view.isCityCenter() || !scene.isExplored(i) || !tileGroups[i].isViewable(civView)) continue
            if (!scene.cityTiles.add(i) || isFirstLook) continue
            val settlers = lastSettlers[i] ?: continue
            settlers.cheerTime = 0f
            foundings.add(Founding(settlers))
            val x = grid.wrapNear(grid.x[i], camera.targetX)
            // The town rises out of the dust of its building site
            for (k in 0 until if (isEconomy) 8 else 20) {
                val angle = k * 2.4f
                val out = 0.12f + 0.62f * (k / 20f)
                val px = x + MathUtils.cos(angle) * out
                val pz = grid.z[i] + MathUtils.sin(angle) * out
                hits.add(Puff(px, groundAt(i, px, pz), pz, 0.52f, Puff.dustOf("Plains"), 1.3f + 0.05f * k, 0.12f, MathUtils.cos(angle) * 0.25f, MathUtils.sin(angle) * 0.2f))
            }
        }
        if (foundings.isNotEmpty()) collectFigures()
        lastSettlers.clear()
        for (figure in figures) if (figure.unit.isCivilian() && figure.model != null && foundings.none { it.figure === figure }) lastSettlers[figure.tile] = figure
    }
    private val lastSettlers = HashMap<Int, Figure>()

    /** Dust, exhaust and spray of those on their way, and the tracks they leave. By distance, so that it looks the same at any frame rate. */
    private fun stirUp(march: March) {
        val figure = figures.firstOrNull { it.unit.id == march.unitId } ?: return
        val model = figure.model ?: return
        if (figure.isAircraft) return
        val fromX = march.lastX
        val fromZ = march.lastZ
        march.lastX = figure.x
        march.lastZ = figure.z
        val length = Vector2.len(figure.x - fromX, figure.z - fromZ)
        // At the start, or on the other side of a wrapping world
        if (fromX.isNaN() || length < 0.001f || length > 1.5f) return
        val alongX = (figure.x - fromX) / length
        val alongZ = (figure.z - fromZ) / length
        val isWater = isShip(figure)
        val half = if (model.isBroadside) model.outline(tmp2).x * 0.5f * unitScale else 0.12f * unitScale
        if (model.isTracked && !isWater) {
            var at = march.untilTrack
            while (at < length) {
                val x = fromX + alongX * (at - half * 0.5f)
                val z = fromZ + alongZ * (at - half * 0.5f)
                val tile = grid.tileAt(x, z)
                if (tile >= 0) scene.traces.addLast(Trace(Trace.Kind.Tracks, tile, x, z, alongX, alongZ, worldScreen.gameInfo.turns, model.outline(tmp2).y * unitScale))
                at += TRACK_LENGTH
            }
            march.untilTrack = at - length
            while (scene.traces.size > MAX_TRACES) scene.traces.removeFirst()
        }
        if (isEconomy || !camera.isVisible(figure.x, figure.z, 0.5f)) return
        if (isWater) leaveWash(march, figure, model, fromX, fromZ, alongX, alongZ, length)
        val motion = figure.motion
        if (motion != null && figure.bearing?.let { it.isOnFoot || it.isRidden } == true) return raiseFootfalls(march, figure, motion, alongX, alongZ)
        if (figure.bearing == Bearing.Crew) leaveRuts(march, figure, model, fromX, fromZ, alongX, alongZ, length)
        val step = if (isWater) 0.07f else if (model.isTracked) 0.10f else 0.12f
        var at = march.untilPuff
        while (at < length) {
            if (hits.size < MAX_PUFFS) addPuff(figure, march.puffs++, fromX + alongX * at, fromZ + alongZ * at, alongX, alongZ, half, isWater)
            at += step
        }
        march.untilPuff = at - length
    }

    /** With every foot or hoof that comes down: a little dust or snow, a splash in a river, a print where the ground is soft */
    private fun raiseFootfalls(march: March, figure: Figure, motion: Motion, alongX: Float, alongZ: Float) {
        if (march.steps.size != motion.size) march.steps = IntArray(motion.size) { motion.stepsOf(it) }
        val isRidden = figure.bearing!!.isRidden
        val scale = unitScale * figure.size
        for (i in figure.formation.indices) {
            val steps = motion.stepsOf(i)
            if (steps == march.steps[i] || figure.isGone(i)) continue
            march.steps[i] = steps
            val side = if (steps % 2 == 0) 1f else -1f
            val x = figure.placeX(i, unitScale) + alongZ * side * 0.07f * scale
            val z = figure.placeZ(i, unitScale) - alongX * side * 0.07f * scale
            val tile = grid.tileAt(x, z)
            if (tile < 0) continue
            val slope = figure.grades[i]
            if (movements.isFord(x, z)) {
                if (hits.size < MAX_PUFFS) for (away in -1..1 step 2)
                    hits.add(Puff(x, figure.heights[i] + 0.16f * scale, z, (if (isRidden) 0.46f else 0.36f) * scale, Puff.SPRAY, 0.42f, 0.26f, alongZ * away * 0.22f + alongX * 0.10f, -alongX * away * 0.22f + alongZ * 0.10f))
                continue
            }
            if (movements.isSoft(tile)) {
                movements.leavePrint(tile, x, z, alongX, alongZ, slope, (if (isRidden) 0.13f else 0.17f) * scale, (if (isRidden) 0.10f else 0.08f) * scale)
                if (isRidden) movements.leavePrint(tile, x - (alongX * 0.30f + alongZ * side * 0.09f) * scale, z - (alongZ * 0.30f - alongX * side * 0.09f) * scale, alongX, alongZ, slope, 0.13f * scale, 0.10f * scale)
            }
            // Not every step raises a cloud, or they would hide what makes them
            if ((steps + i) % (if (isRidden) 1 else 2) != 0 || hits.size >= MAX_PUFFS) continue
            val size = (if (isRidden) 0.34f else 0.21f) * (1f + 0.5f * motion.effort)
            hits.add(Puff(x - alongX * 0.05f * scale, figure.heights[i], z - alongZ * 0.05f * scale, size * unitScale, Puff.dustOf(tileGroups[tile].tileView.getBaseTerrain().name),
                0.75f, 0.09f, 0.05f - alongX * 0.12f, -alongZ * 0.12f))
        }
    }

    /** Behind the stern, and the two waves that spread from it */
    private fun leaveWash(march: March, figure: Figure, model: UnitModel, fromX: Float, fromZ: Float, alongX: Float, alongZ: Float, length: Float) {
        model.waterline?.let { line ->
            val scale = unitScale * figure.size
            val headX = MathUtils.sinDeg(figure.facing)
            val headZ = MathUtils.cosDeg(figure.facing)
            val stern = Froth.sternOf(line) * scale
            val lastX = march.sternX
            val lastZ = march.sternZ
            march.sternX = figure.x + headX * stern + headZ * line.aside * scale
            march.sternZ = figure.z + headZ * stern - headX * line.aside * scale
            val goneX = march.sternX - lastX
            val goneZ = march.sternZ - lastZ
            val gone = Vector2.len(goneX, goneZ)
            if (!gone.isNaN() && gone > 0.0005f && gone < 1.5f) {
                // Overlapping by more than half, or the trail would be a row of beads
                val step = (line.half * 1.5f * scale).coerceIn(0.05f, 0.30f)
                var at = march.untilTrack
                while (at < gone) {
                    if (hits.size < MAX_SEA_MARKS) Froth.behind(hits::add, scene.effects, line, lastX + goneX * at / gone, lastZ + goneZ * at / gone, goneX / gone, goneZ / gone, headX, headZ, scale, march.marks++, USUAL_SHIP_SPEED)
                    at += step
                }
                march.untilTrack = at - gone
            }
            val strokes = figure.motion?.stepsOf(0) ?: 0
            if (model.oarReach > 0f && strokes != march.strokes) {
                march.strokes = strokes
                if (strokes % 2 == 1 && hits.size < MAX_SEA_MARKS) Froth.puddles(hits::add, scene.effects, line, model.oarReach, figure.x, figure.z, headX, headZ, scale, strokes)
            }
            return
        }
        model.outline(tmp2).scl(unitScale * figure.size)
        val beam = tmp2.y
        val sternX = MathUtils.sinDeg(figure.facing) * tmp2.x * 0.44f
        val sternZ = MathUtils.cosDeg(figure.facing) * tmp2.x * 0.44f
        var at = march.untilTrack
        while (at < length) {
            val x = fromX + alongX * at - sternX
            val z = fromZ + alongZ * at - sternZ
            if (hits.size < MAX_PUFFS) {
                hits.add(Wash(x, z, alongX, alongZ, WASH_LENGTH * 6f, beam * 0.62f, 0.24f))
                val side = if (march.puffs % 2 == 0) 1f else -1f
                hits.add(Wash(x + alongZ * side * beam * 0.55f, z - alongX * side * beam * 0.55f, alongX, alongZ, WASH_LENGTH * 8f, beam * 0.26f, 0.24f))
            }
            at += WASH_LENGTH
        }
        march.untilTrack = at - length
    }

    /** Two of them, of a gun or an engine, where the ground is soft */
    private fun leaveRuts(march: March, figure: Figure, model: UnitModel, fromX: Float, fromZ: Float, alongX: Float, alongZ: Float, length: Float) {
        val half = model.outline(tmp2).y * 0.36f * unitScale
        var at = march.untilTrack
        while (at < length) {
            val x = fromX + alongX * at
            val z = fromZ + alongZ * at
            val tile = grid.tileAt(x, z)
            if (tile >= 0 && movements.isSoft(tile)) for (side in -1..1 step 2)
                movements.leavePrint(tile, x + alongZ * side * half, z - alongX * side * half, alongX, alongZ, figure.grades[0], RUT_LENGTH * 1.7f, 0.055f * unitScale)
            at += RUT_LENGTH
        }
        march.untilTrack = at - length
    }

    private fun addPuff(figure: Figure, number: Int, atX: Float, atZ: Float, alongX: Float, alongZ: Float, half: Float, isWater: Boolean) {
        val model = figure.model!!
        if (isWater) {
            // Thrown up by the bow, to both sides in turn
            val side = if (number % 2 == 0) 1f else -1f
            // Where the bow is now, as she may still be turning
            val bowX = MathUtils.sinDeg(figure.facing)
            val bowZ = MathUtils.cosDeg(figure.facing)
            // Not while she slides sideways
            if (bowX * alongX + bowZ * alongZ < 0.85f) return
            val x = atX + bowX * half * 0.90f + bowZ * side * 0.05f
            val z = atZ + bowZ * half * 0.90f - bowX * side * 0.05f
            hits.add(Puff(x, figure.y + 0.01f, z, 0.15f * unitScale, Puff.SPRAY, 0.26f, 0.30f, bowZ * side * 0.55f + bowX * 0.9f, -bowX * side * 0.55f + bowZ * 0.9f))
            return
        }
        val slot = number % figure.formation.size
        if (figure.isGone(slot)) return
        val place = figure.formation[slot]
        val side = (number * 7 % 5 - 2) * 0.07f
        val x = atX + place.x * unitScale - alongX * half + alongZ * side
        val z = atZ + place.z * unitScale - alongZ * half - alongX * side
        val tile = grid.tileAt(x, z)
        if (tile < 0) return
        if (movements.isFord(x, z)) {
            hits.add(Puff(x, figure.heights[slot], z, 0.30f * unitScale, Puff.SPRAY, 0.45f, 0.28f, alongZ * side * 3f, -alongX * side * 3f))
            return
        }
        val isDriven = model.isTracked || isMachine(figure) && figure.bearing != Bearing.Crew
        // The engine works harder up a slope
        if (isDriven && number % (if ((figure.motion?.effort ?: 0f) > 0.25f) 2 else 3) == 0) {
            hits.add(Puff(x, figure.heights[slot] + 0.26f * unitScale, z, 0.32f * unitScale, Puff.EXHAUST, 1.0f, 0.34f, 0.10f, 0f))
            return
        }
        val size = if (isDriven) 0.50f else if (figure.bearing == Bearing.Crew) 0.27f else if (model.isBroadside) 0.55f else 0.40f
        hits.add(Puff(x, groundAt(tile, x, z), z, size * unitScale, Puff.dustOf(tileGroups[tile].tileView.getBaseTerrain().name), 0.95f, 0.10f, 0.08f, 0f))
    }

    /** From the muskets or rifles of a group that has just fired */
    private fun addPowderSmoke(shooters: Figure?, fight: Fight3D) {
        if (shooters?.model == null || shooters.isAircraft || shooters.people.size < 2 || eraOf(shooters.unit) < FIRST_ERA_OF_POWDER) return
        val alongX = MathUtils.sinDeg(shooters.heading ?: return)
        val alongZ = MathUtils.cosDeg(shooters.heading ?: return)
        // Black powder made far more of it than what came later
        val isBlackPowder = eraOf(shooters.unit) < FIRST_ERA_OF_ENGINES
        for ((i, slot) in shooters.formation.withIndex()) {
            if (shooters.isGone(i)) continue
            for (k in 0 until if (isEconomy) 1 else if (isBlackPowder) 4 else 2) {
                val out = (0.40f + 0.16f * k) * unitScale
                hits.add(Puff(
                    shooters.x + slot.x * unitScale + alongX * out, shooters.y + 0.62f * unitScale, shooters.z + slot.z * unitScale + alongZ * out,
                    (if (isBlackPowder) 0.34f else 0.17f) * unitScale, Puff.POWDER, if (isBlackPowder) 2.4f + 0.2f * k else 0.8f, 0.07f, alongX * 0.12f + 0.10f, alongZ * 0.12f
                ))
            }
        }
    }

    private fun leaveTraces(fight: Fight3D) {
        val outcome = fight.outcome ?: return
        if (scene.field.isWater(fight.target)) return
        val x = fight.defender?.x ?: grid.wrapNear(grid.x[fight.target], camera.targetX)
        val z = fight.defender?.z ?: grid.z[fight.target]
        val from = Vector2(grid.wrapNear(grid.x[fight.attackFrom], x) - x, grid.z[fight.attackFrom] - z).nor()
        val turns = worldScreen.gameInfo.turns
        val kind = when (outcome.weapon) {
            Weapon.Arrow -> Trace.Kind.Arrows
            // What it does to a town is seen by its smoke
            Weapon.Shell, Weapon.Bomb -> if (fight.cityHealth == null) Trace.Kind.Crater else return
            else -> return
        }
        // A tile has one of a kind, the latest
        scene.traces.removeAll { it.kind == kind && it.tile == fight.target }
        // Beside those who stood there, or they would hide it
        val aside = if (kind == Trace.Kind.Crater) 0.36f else 0f
        scene.traces.addLast(Trace(kind, fight.target, x + aside * if (from.x < 0f) -1f else 1f, z + aside * 0.8f, from.x, from.y, turns, if (outcome.weapon == Weapon.Bomb) 1.3f else 1f))
    }

    private fun addTraces() {
        movements.drawPrints(camera)
        val now = worldScreen.gameInfo.turns
        scene.traces.removeAll { it.freshness(now) == 0f }
        for (trace in scene.traces) if (trace.kind == Trace.Kind.Crater) {
            val x = grid.wrapNear(trace.x, camera.targetX)
            if (!camera.isVisible(x, trace.z, 0.6f)) continue
            val y = groundAt(trace.tile, x, trace.z) + 0.012f
            val fresh = trace.freshness(now)
            // Scorched grass, bare earth, and the dark hole in the middle of it
            fun spot(size: Float, r: Float, g: Float, b: Float, alpha: Float) =
                scene.shadows.addFlat(scene.softSpot, x, y, trace.z, size * trace.size, size * 0.84f * trace.size, tone.set(r, g, b, alpha * fresh))
            spot(1.05f, 0.12f, 0.09f, 0.06f, 0.60f)
            spot(0.62f, 0.40f, 0.29f, 0.19f, 1f)
            spot(0.62f, 0.40f, 0.29f, 0.19f, 0.8f)
            spot(0.36f, 0.09f, 0.06f, 0.05f, 0.95f)
        }
        for (trace in scene.traces) if (trace.kind == Trace.Kind.Tracks) {
            val x = grid.wrapNear(trace.x, camera.targetX)
            if (!camera.isVisible(x, trace.z, 0.3f)) continue
            scene.shadows.addFlat(scene.tread, x, groundAt(trace.tile, x, trace.z) + 0.014f, trace.z, TRACK_LENGTH * 1.04f, trace.size * 0.92f, tone.set(0.16f, 0.12f, 0.08f, 0.55f), trace.alongX, trace.alongZ)
        }
    }

    private var isWorkInSight = false

    /** Smoke of the damaged, fires of camps, chips under tools; and what stands around those who rest or have dug in */
    private fun addSignsOfLife(isEconomical: Boolean) {
        isWorkInSight = false
        val now = if (isEconomical) 0f else time
        val scale = unitScale
        val step = (unitScale * 40).toInt()
        var signature = step
        for (figure in figures) {
            if (figure.model == null || figure.isAircraft || figure.presence < 0.5f || !camera.isVisible(figure.x, figure.z, 1.5f)) continue
            val isStanding = figure.clip == "idle" && figure.deathTime < 0f
            if (figure.health < SMOKES_BELOW_HEALTH && figure.deathTime < 0f && isMachine(figure)) {
                val damage = 1f - figure.health / 100f
                Hit.smolder(scene.sprites, scene.softSpot, scene.puff, scene.flames, figure.x, figure.y + 0.10f * scale, figure.z, now, if (damage > 0.7f) 0.56f else 0.4f, figure.unit.id, isEconomical, if (isShip(figure)) 0.75f else 0.48f)
                if (!isEconomical) isWorkInSight = true
            }
            if (!isStanding) continue
            if (figure.isWorking && !isEconomical) {
                isWorkInSight = true
                val since = WorkBeat.sinceBlow(time, figure.unit.id)
                if (since in 0f..0.55f) {
                    val x = figure.x + MathUtils.sinDeg(figure.facing) * 0.42f * scale
                    val z = figure.z + MathUtils.cosDeg(figure.facing) * 0.42f * scale
                    val t = since / 0.55f
                    val wide = (0.12f + 0.22f * t) * scale
                    scene.sprites.add(scene.puff, x, figure.y + (0.04f + 0.10f * t) * scale, z, wide, wide, 0f, 0f, 0.8f, tone.set(1f, 0.90f, 0.70f, 0.75f * (1 - t)))
                    for (i in 0..3) {
                        val angle = i * 1.7f + figure.unit.id
                        val y = figure.y + (1.5f * since - 3.6f * since * since) * scale
                        if (y > figure.y) scene.sprites.add(
                            scene.softSpot, x + MathUtils.cos(angle) * 0.5f * since, y, z + MathUtils.sin(angle) * 0.4f * since, 0.05f * scale, 0.05f * scale, 0f, 0f, 1f, tone.set(0.30f, 0.22f, 0.15f, 1f)
                        )
                    }
                }
            }
            if (figure.isInCity || isShip(figure)) continue
            if (figure.isAsleep || figure.isDugIn && !figure.unit.isCivilian()) {
                signature = (signature * 31 + figure.unit.id) * 31 + figure.tile * 2 + (if (figure.isAsleep) 1 else 0)
                signature = signature * 31 + ((figure.x - grid.x[figure.tile]) * 8).toInt()
            }
            if (figure.isAsleep) {
                val radius = roomOf(figure)
                val fire = scale * CAMP_SIZE
                val x = scene.fieldWorks.fireX(figure.tile, figure.x, radius)
                val z = scene.fieldWorks.fireZ(figure.z, radius)
                val y = groundAt(figure.tile, x, z)
                val flicker = 0.85f + 0.15f * MathUtils.sin(now * 12f + figure.unit.id)
                for (i in 0..1) scene.sprites.add(scene.puff, x + 0.012f * i, y + 0.05f * fire, z, 0.15f * fire * flicker, 0.21f * fire * flicker, 0f, 0.03f * fire, 0.7f, tone.set(1f, 0.60f + 0.28f * i, 0.16f, 0.95f))
                scene.sprites.add(scene.softSpot, x, y + 0.05f * fire, z, 0.46f * fire, 0.40f * fire, 0f, 0.02f, 0.8f, tone.set(1f, 0.62f, 0.20f, 0.32f * flicker))
                for (i in 0..3) {
                    val age = (now * 0.22f + i / 4f) % 1f
                    val wide = (0.07f + 0.17f * age) * fire
                    scene.sprites.add(scene.puff, x + 0.16f * age * age, y + (0.12f + 0.62f * age) * fire, z, wide, wide, 0f, 0f, 0.7f, tone.set(0.80f, 0.79f, 0.77f, 0.34f * (1 - age)))
                }
                if (!isEconomical) isWorkInSight = true
            }
        }
        val turns = worldScreen.gameInfo.turns
        for (trace in scene.traces) if (trace.kind != Trace.Kind.Tracks && trace.freshness(turns) > 0f) signature = (signature * 31 + trace.tile) * 31 + trace.turn
        signature = signature * 31 + (camera.targetX / 8f).toInt() // another copy of a wrapping world
        if (!scene.fieldWorks.begin(signature)) return
        for (figure in figures) {
            if (figure.model == null || figure.isAircraft || figure.presence < 0.5f || figure.isInCity || figure.clip != "idle" || isShip(figure) || !camera.isVisible(figure.x, figure.z, 1.5f)) continue
            if (figure.isAsleep) scene.fieldWorks.addCamp(figure.tile, figure.x, figure.z, roomOf(figure), scale * CAMP_SIZE, eraOf(figure.unit).let { if (figure.unit.isCivilian()) figure.unit.civ().getEraNumber() else it })
            else if (figure.isDugIn && !figure.unit.isCivilian()) scene.fieldWorks.addDefences(figure.tile, figure.x, figure.z, headingOf(figure), roomOf(figure), scale * WORKS_SIZE, eraOf(figure.unit))
        }
        for (trace in scene.traces) if (trace.kind == Trace.Kind.Crater) scene.fieldWorks.addRim(trace.tile, grid.wrapNear(trace.x, camera.targetX), trace.z, trace.size * (0.6f + 0.4f * trace.freshness(turns)))
        else if (trace.kind == Trace.Kind.Arrows) scene.fieldWorks.addArrows(trace.tile, grid.wrapNear(trace.x, camera.targetX), trace.z, trace.alongX, trace.alongZ, scale * 1.35f)
        scene.fieldWorks.finish()
    }

    /** From the middle of a group to just outside of it */
    private fun roomOf(figure: Figure): Float {
        val model = figure.model!!
        return min(0.74f, if (figure.people.size < 2 && !model.isBroadside) 0.42f else if (model.isBroadside) model.outline(tmp2).x * 0.5f * unitScale + 0.16f else 0.92f * unitScale)
    }

    private var ringUnit = -1
    /** 0 to 1, as the ring closes in on the unit just chosen */
    private var ringGrowth = 1f

    private fun advanceRing(delta: Float): Boolean {
        val chosen = worldScreen.bottomUnitTable.selectedUnit?.getUnit()?.id ?: -1
        if (chosen != ringUnit) {
            ringUnit = chosen
            ringGrowth = 0f
        }
        if (ringGrowth >= 1f) return false
        ringGrowth = min(1f, ringGrowth + delta * 4.5f)
        areSpritesStale = true
        return true
    }

    /** The chosen tile, -1 for none, and the unit that was chosen with it */
    private var ringedTile = -1
    private var ringedUnit = -1

    /** x, y and z of the places a line on the ground goes through */
    private val ringPoints = FloatArray(6 * RING_STEPS * 3)
    private val circlePoints = FloatArray((ARC_STEPS + 1) * 3)

    /** The line around the chosen tile. A unit's glints, a city's has a fine companion and breathes, both in the colour of the nation. */
    private fun addChosenTile() {
        val tile = ringedTile
        if (tile < 0) return
        val middleX = grid.wrapNear(grid.x[tile], camera.targetX)
        if (!camera.isVisible(middleX, grid.z[tile], 1.5f)) return
        if (chosenStyle == null) lookAtChosen(tile)
        layRing(tile, middleX, RING_REACH)
        scene.outlines.line(ringPoints, ringPoints.size / 3, true, chosenStyle!!)
        val inner = companionStyle ?: return
        layRing(tile, middleX, INNER_REACH)
        scene.outlines.line(ringPoints, ringPoints.size / 3, true, inner)
    }

    /** How the line around the chosen tile looks, `null` until it is asked for again after the choice or the game has changed.
     *  Kept, as finding out makes new objects, and the line is laid anew in every frame while something moves. */
    private var chosenStyle: Outlines.Style? = null
    private var companionStyle: Outlines.Style? = null

    private fun lookAtChosen(tile: Int) {
        val view = tileGroups[tile].tileView
        val chosen = worldScreen.bottomUnitTable.selectedUnit
        val isUnitThere = chosen != null && grid.indexOf(chosen.getTile()) == tile
        val city = if (view.isCityCenter()) view.owningCity() else null
        chosenStyle = when {
            isUnitThere -> styleFor(unitStyles, chosen!!.civ().getNation()) { tint -> Outlines.Style(2.2f, 8f, Color(1f, 0.99f, 0.95f, 1f), tint.apply { a = 0.75f }, shimmer = 1f, pulse = 0.35f) }
            city != null -> styleFor(cityStyles, city.owningCiv().getNation()) { tint -> Outlines.Style(1.6f, 6f, Color(1f, 0.95f, 0.80f, 1f), tint.apply { a = 0.6f }, pulse = 1f) }
            else -> PLAIN_STYLE
        }
        companionStyle = if (city == null || isUnitThere) null
            else styleFor(innerStyles, city.owningCiv().getNation()) { tint -> Outlines.Style(0.7f, 0f, tint.lerp(Color.WHITE, 0.45f).apply { a = 0.9f }) }
    }

    private val unitStyles = HashMap<String, Outlines.Style>()
    private val cityStyles = HashMap<String, Outlines.Style>()
    private val innerStyles = HashMap<String, Outlines.Style>()
    /** @param make Gets the nation's colour, brightened so that it shines on any land */
    private inline fun styleFor(styles: HashMap<String, Outlines.Style>, nation: Nation, make: (Color) -> Outlines.Style) =
        styles.getOrPut(nation.name) { make(colorOf(nation).cpy().lerp(Color.WHITE, 0.18f)) }

    /** Brackets at the corners of a tile that can be attacked
     *  @param alpha Less for one that the unit has to move for first */
    private fun addTarget(tile: Int, middleX: Float, alpha: Float) {
        layRing(tile, middleX, TARGET_REACH)
        val count = ringPoints.size / 3
        // From halfway before a corner to halfway after it
        for (corner in 0 until 6)
            scene.outlines.line(ringPoints, TARGET_LEG * 2 + 1, false, TARGET_STYLE, max(0.6f, alpha), from = (corner * RING_STEPS - TARGET_LEG + count) % count)
    }

    /** The ring follows the ground, or it would hang in the air over valleys and leave hills beside it
     *  @param reach In radii of the tile */
    private fun layRing(tile: Int, middleX: Float, reach: Float) {
        var at = 0
        for (k in 0 until 6) for (step in 0 until RING_STEPS) {
            val t = step / RING_STEPS.toFloat()
            val next = (k + 1) % 6
            val x = middleX + mix(HexGrid3D.CORNER_X[k], HexGrid3D.CORNER_X[next], t) * reach
            val z = grid.z[tile] + mix(HexGrid3D.CORNER_Z[k], HexGrid3D.CORNER_Z[next], t) * reach
            ringPoints[at++] = x
            ringPoints[at++] = groundAt(tile, x, z) + 0.02f
            ringPoints[at++] = z
        }
        // Without the kinks where a corner touches the foot of a mountain
        repeat(3) {
            val first = ringPoints[1]
            var before = ringPoints[ringPoints.size - 2]
            for (i in 1 until ringPoints.size step 3) {
                val here = ringPoints[i]
                val after = if (i + 3 < ringPoints.size) ringPoints[i + 3] else first
                ringPoints[i] = (before + 2 * here + after) / 4
                before = here
            }
        }
    }

    /** Four arcs around a place on the ground, open towards the sides
     *  @param y Its height, or NaN for one that follows the ground
     *  @param radius In world units */
    private fun addCircle(tile: Int, x: Float, y: Float, z: Float, radius: Float, style: Outlines.Style, alpha: Float) {
        for (quarter in 0 until 4) {
            for (step in 0..ARC_STEPS) {
                val angle = MathUtils.HALF_PI * (quarter + 0.11f + 0.78f * step / ARC_STEPS)
                val atX = x + MathUtils.cos(angle) * radius
                val atZ = z + MathUtils.sin(angle) * radius
                circlePoints[step * 3] = atX
                circlePoints[step * 3 + 1] = if (y.isNaN()) groundAt(tile, atX, atZ) + 0.03f else y
                circlePoints[step * 3 + 2] = atZ
            }
            scene.outlines.line(circlePoints, ARC_STEPS + 1, false, style, alpha, straight = 0.002f)
        }
    }

    /** A ring on the ground around the chosen unit, and dots along the way it is about to take */
    private fun addRingAndPath() {
        val chosen = worldScreen.bottomUnitTable.selectedUnit ?: return
        if (fight?.outcome != null) return
        val figure = figures.firstOrNull { it.unit.id == chosen.getUnit().id && !it.isEmptyBoat } ?: return
        if (figure.model != null && !figure.isAircraft) {
            val ease = 1 - (1 - ringGrowth) * (1 - ringGrowth)
            val room = if (figure.model.isBroadside) figure.model.outline(tmp2).x * 0.56f * unitScale * figure.size + 0.06f else if (figure.people.size < 2) 0.40f * unitScale + 0.06f else 0.86f * unitScale * figure.size
            val radius = 0.97f * min(0.86f, room) * mix(1.7f, 1f, ease)
            addCircle(figure.tile, figure.x, figure.y + 0.03f, figure.z, radius, UNIT_RING_STYLE, ease)
        }
        val path = mapHolder.unitMovementPaths.entries.firstOrNull { it.key.getUnit() === chosen.getUnit() }?.value ?: return
        if (path.isEmpty() || grid.indexOf(path.last()) == figure.tile || figure.isAircraft || marches.any { it.unitId == figure.unit.id }) return
        var x = figure.x
        var z = figure.z
        var tile = figure.tile
        var rest = PATH_STEP * 2.4f
        for (view in path) {
            val next = grid.indexOf(view)
            if (next == figure.tile) continue
            val nextX = grid.wrapNear(grid.x[next], x)
            val nextZ = grid.z[next]
            val length = Vector2.len(nextX - x, nextZ - z)
            var at = rest
            while (at < length) {
                val t = at / length
                val dotX = mix(x, nextX, t)
                val dotZ = mix(z, nextZ, t)
                scene.outlines.dot(dotX, groundAt(if (t < 0.5f) tile else next, dotX, dotZ) + 0.035f, dotZ, PATH_STYLE)
                at += PATH_STEP
            }
            rest = at - length
            x = nextX
            z = nextZ
            tile = next
        }
        // Where it ends
        addCircle(tile, x, Float.NaN, z, 0.27f, PATH_END_STYLE, 1f)
    }

    //endregion
    //region Fights and what is left of them

    private var isSmokeInSight = false

    /** A badly hurt city smokes and burns until it has recovered. That asks for no frames of its own: it moves with the waves, and stops with them when the player has been idle for a while. */
    /** From the ground up to where something can be seen above the name of a city, in world units. More when looking from afar, as names do not get smaller. */
    private fun heightOfBanner(tile: Int): Float {
        val ground = scene.groundHeight(tile, sample)
        val x = grid.wrapNear(grid.x[tile], camera.targetX)
        val low = camera.project(x, ground, grid.z[tile], tmp2).y
        val perUnit = (camera.project(x, ground + 1f, grid.z[tile], tmp2).y - low).coerceAtLeast(1f)
        projectBanner(tile, x, tmp2)
        return ((tmp2.y - low + BANNER_HEIGHT * labelScale * cityLayer.ratio) / perUnit).coerceAtMost(MAX_SMOKE_HEIGHT)
    }

    private fun addCitySmoke(isEconomical: Boolean) {
        isSmokeInSight = false
        for (i in tileGroups.indices) {
            if (!cityButtons[i].hasButton()) continue
            val group = tileGroups[i]
            if (!group.isViewable(civView)) continue
            val x = grid.wrapNear(grid.x[i], camera.targetX)
            if (!camera.isVisible(x, grid.z[i], 1.5f)) continue
            val city = group.tileView.owningCity() ?: continue
            val damage = 1f - (group.layerCityButton.heldHealth ?: city.getHealth()).toFloat() / city.getMaxHealth()
            if (damage < SMOKE_FROM_DAMAGE) continue
            // In Economy quality the plume stands still, like the people
            if (!isEconomical) isSmokeInSight = true
            Hit.smolder(scene.sprites, scene.softSpot, scene.puff, scene.flames, x, scene.groundHeight(i, sample), grid.z[i], if (isEconomical) 0f else time, damage, i, isEconomical, effectScale,
                height = max(1.25f * effectScale, heightOfBanner(i) + 2.1f), burnt = scene.burntHousesAt(i))
            // Soot on the town and its fields, and the glow of its fires, which are seen past its name
            val soot = smoothStep(SMOKE_FROM_DAMAGE, 0.9f, damage)
            scene.shadows.addFlat(scene.softSpot, x, scene.groundHeight(i, sample) + 0.03f, grid.z[i], 2.9f, 2.6f, tone.set(0.05f, 0.04f, 0.03f, 0.25f + 0.40f * soot))
        }
    }

    /**
     *  What is in the air between two sides.
     *  @param shooter `null` for a city
     *  @param progress How much of its way a shot has covered that was fired so many seconds after the first
     */
    private fun addVolley(shooter: Figure?, from: Int, toX: Float, toY: Float, toZ: Float, weapon: Weapon, isGunpowder: Boolean, progress: (Float) -> Float) {
        val fromX = shooter?.let { grid.wrapNear(it.x, toX) } ?: grid.wrapNear(grid.x[from], toX)
        val fromZ = shooter?.z ?: grid.z[from]
        val fromY = if (shooter != null) shooter.y + 0.62f * unitScale else scene.groundHeight(from, sample) + 0.55f
        val slots = shooter?.formation?.ifEmpty { null } ?: VOLLEY
        val far = Vector2.len(toX - fromX, toZ - fromZ).coerceAtLeast(0.1f)
        val aheadX = (toX - fromX) / far
        val aheadZ = (toZ - fromZ) / far
        // One gun with its crew fires bursts, unless it is a shell
        val isShell = weapon == Weapon.Shell
        val isSalvo = isShell && shooter?.unit?.getBaseUnit()?.isWaterUnit == true
        val battery = if (isSalvo) batteryOf(shooter!!) else emptyList()
        if (shooter != null && battery.isNotEmpty()) return addRoundShot(shooter, battery, toX, toY, toZ, progress)
        val shots = if (isSalvo) 3 else if (slots.size == 1 && weapon == Weapon.Bullet) BURST_SHOTS else 1
        val isBurst = shots == BURST_SHOTS
        // Big guns on land fire over what is in between, ships and tanks straight at it
        val isLobbed = isShell && (shooter == null || shooter.unit.getBaseUnit().isRanged() && !isSalvo)
        val startY = if (isBurst && shooter != null) shooter.y + 0.40f * unitScale else fromY
        for (slot in slots) for (shot in 0 until shots) {
            val t = progress(shot * if (isSalvo) SALVO_SECONDS else BURST_SECONDS)
            if (isBurst && t > 0f && t < 0.9f) {
                // Flickers at the muzzle
                val size = (0.26f + 0.10f * (shot % 2)) * unitScale * effectScale
                scene.sprites.add(
                    scene.softSpot, fromX + aheadX * 0.62f * unitScale, startY, fromZ + aheadZ * 0.62f * unitScale,
                    size, size, 0f, 0f, 1.8f, tone.set(1f, 0.85f, 0.45f, 0.95f)
                )
            }
            if (t <= 0f || t >= 1f && !isShell) continue
            // The guns of a ship stand fore and aft and fire one after the other, so her shells fly side by side
            val along = if (isSalvo) (1 - shot) * 0.31f * (shooter?.model?.outline(tmp2)?.x ?: 1f) * unitScale * (shooter?.size ?: 1f) else 0f
            val startX = fromX + slot.x * unitScale + MathUtils.sinDeg(shooter?.facing ?: 0f) * along
            val startZ = fromZ + slot.z * unitScale + MathUtils.cosDeg(shooter?.facing ?: 0f) * along
            val across = (startX - fromX) * -aheadZ + (startZ - fromZ) * aheadX
            val aside = if (!isSalvo || shot == 1) 0f else if (abs(across) < 0.05f) (1 - shot) * 0.42f else if (across > 0f) 0.42f else -0.42f
            val endX = toX + slot.x * 0.5f - aheadZ * aside + if (shots > 1 && !isSalvo) (shot % 3 - 1) * 0.16f else 0f
            val endZ = toZ + slot.z * 0.5f + aheadX * aside
            if (isShell) addShell(startX, startY, startZ, endX, toY + 0.4f, endZ, far, t, if (isSalvo) 0.68f else 1f, rise = if (isLobbed) SHELL_RISE else if (isSalvo) 0.20f else 0.12f)
            else if (weapon == Weapon.Arrow && !isGunpowder && mapHolder.scaleX > NEAR_ARROWS_ZOOM)
                scene.arrows.addNearArrow(startX, startY, startZ, endX, toY + 0.4f, endZ, t, 0.35f, (NEAR_ARROWS_ZOOM / mapHolder.scaleX).pow(0.85f))
            else scene.arrows.addShot(
                startX, startY, startZ, endX, toY + 0.4f, endZ,
                t, if (isGunpowder) 0.05f else 0.35f, if (isGunpowder) TRACER else ARROW_SHAFT, effectScale
            )
        }
    }

    /** Two of them side by side, of which only the foam can be seen */
    private fun addTorpedoes(fight: Fight3D, toX: Float, toZ: Float) {
        val submarine = fight.attacker ?: return
        val fromX = grid.wrapNear(submarine.x, toX)
        val far = Vector2.len(toX - fromX, toZ - submarine.z).coerceAtLeast(0.1f)
        val aheadX = (toX - fromX) / far
        val aheadZ = (toZ - submarine.z) / far
        val pieces = if (isEconomy) 10 else 22
        for (side in -1..1 step 2) {
            val now = fight.shotProgress(if (side > 0) 0.16f else 0f)
            if (now <= 0f || now > 1f + TORPEDO_WAKE) continue
            val aside = 0.13f * side * unitScale
            for (i in 0 until pieces) {
                val at = (i + 1f) / pieces
                val age = (now - at) / TORPEDO_WAKE
                if (age < 0f || age > 1f) continue
                scene.shadows.addFlat(scene.softSpot, fromX + aheadX * far * at - aheadZ * aside, submarine.y + 0.03f, submarine.z + aheadZ * far * at + aheadX * aside,
                    2.6f * far / pieces, (0.10f + 0.17f * age) * effectScale, tone.set(0.95f, 1f, 1f, 0.90f * (1 - age)), aheadX, aheadZ)
            }
            if (now >= 1f) continue
            val wide = 0.17f * effectScale
            scene.sprites.add(scene.puff, fromX + aheadX * far * now - aheadZ * aside, submarine.y + 0.05f, submarine.z + aheadZ * far * now + aheadX * aside,
                wide, wide * 0.7f, 0f, 0f, 0.4f, tone.set(1f, 1f, 1f, 0.95f))
        }
    }

    /** One dark body, the fire of its tracer right behind it, and smoke that stays in the air for a moment after it has struck */
    private fun addShell(x0: Float, y0: Float, z0: Float, x1: Float, y1: Float, z1: Float, far: Float, t: Float, share: Float, rise: Float) {
        if (t > 1f + SHELL_TRAIL) return
        val size = effectScale * share
        fun x(at: Float) = mix(x0, x1, at)
        fun y(at: Float) = mix(y0, y1, at) + rise * far * at * (1 - at)
        fun z(at: Float) = mix(z0, z1, at)
        fun band(region: TextureRegion, from: Float, to: Float, width0: Float, width1: Float, color0: Color, color1: Color, towardsEye: Float, isWhole: Boolean = false) = scene.sprites.addBand(
            region, camera.gdxCamera.up, x(from), y(from), z(from), x(to), y(to), z(to), width0, width1, color0, color1, towardsEye, isWhole
        )
        val steps = if (isEconomy) 6 else 12
        // Wider, thinner and a little darker with age
        fun widthAt(age: Float) = (0.09f + 0.21f * age) * size
        fun smokeAt(age: Float, into: Color) = into.set(0.93f - 0.12f * age, 0.92f - 0.12f * age, 0.90f - 0.11f * age, 0.90f * (1 - age))
        for (i in 0 until steps) {
            val old = (i + 1f) / steps
            val young = i / steps.toFloat()
            val from = max(0f, t - SHELL_TRAIL * old)
            val to = min(1f, t - SHELL_TRAIL * young)
            if (to <= from) continue
            band(scene.softSpot, from, to, widthAt(old), widthAt(young), smokeAt(old, tone), smokeAt(young, tone2), 1f)
        }
        if (t >= 1f) return
        val length = 0.34f * size / far
        val tail = t - length / 2
        if (tail > 0f) {
            val end = max(0f, tail - 1.5f * length)
            band(scene.softSpot, end, tail, 0.03f * size, 0.20f * size, tone.set(1f, 0.45f, 0.10f, 0f), tone2.set(1f, 0.66f, 0.22f, 0.95f), 1.4f)
            band(scene.softSpot, mix(end, tail, 0.45f), tail, 0.02f * size, 0.10f * size, tone.set(1f, 0.85f, 0.50f, 0f), tone2.set(1f, 0.97f, 0.80f, 1f), 1.5f)
        }
        band(scene.shell, max(0f, tail), min(1f, t + length / 2), 0.17f * size, 0.17f * size, tone.set(Color.WHITE), tone2.set(Color.WHITE), 1.7f, isWhole = true)
    }

    private fun addTracers(from: Figure, to: Figure, seconds: Float) {
        for (i in 0 until INTERCEPTOR_SHOTS) {
            val t = (seconds - i * 0.065f) / 0.16f
            if (t <= 0f || t >= 1f) continue
            val height = 0.30f * unitScale
            val fromX = grid.wrapNear(from.x, to.x)
            fun band(t0: Float, t1: Float, width: Float, color: Color, hidden: Color) = scene.sprites.addBand(
                scene.softSpot, camera.gdxCamera.up,
                mix(fromX, to.x, t0), mix(from.y, to.y, t0) + height, mix(from.z, to.z, t0), mix(fromX, to.x, t1), mix(from.y, to.y, t1) + height, mix(from.z, to.z, t1),
                width * 0.4f, width, hidden, color, 1.8f
            )
            band(max(0f, t - 0.35f), t, 0.11f * effectScale, tone.set(1f, 0.70f, 0.22f, 0.9f), tone2.set(1f, 0.5f, 0.1f, 0f))
            band(max(0f, t - 0.20f), t, 0.045f * effectScale, tone.set(1f, 1f, 0.85f, 1f), tone2.set(1f, 0.9f, 0.6f, 0.2f))
        }
    }

    private fun addShotAndDust(fight: Fight3D) {
        val outcome = fight.outcome ?: return
        val toX = grid.wrapNear(fight.defender?.x ?: grid.x[fight.target], camera.targetX)
        val toZ = fight.defender?.z ?: grid.z[fight.target]
        val toY = groundAt(fight.target, toX, toZ)
        if (fight.isTorpedo) addTorpedoes(fight, toX, toZ)
        else if (fight.isShooting && fight.shotProgress > 0f && fight.shotProgress < 12f)
            addVolley(fight.attacker, fight.attackFrom, toX, toY, toZ, outcome.weapon, outcome.isGunpowder, fight::shotProgress)
        val attacker = fight.attacker
        if (attacker != null && fight.isAnswering && fight.answerProgress(0f) in 0f..3f)
            addVolley(fight.defender, fight.target, grid.wrapNear(attacker.x, toX), attacker.y, attacker.z, outcome.answer, true, fight::answerProgress)
        // Tracers of whoever strikes at an aircraft on its way, and back
        val interceptor = fight.interceptor
        if (interceptor != null && attacker != null) {
            if (fight.isInterceptorFiring) addTracers(interceptor, attacker, fight.burstTime)
            if (fight.isAttackerFiring) addTracers(attacker, interceptor, fight.counterTime)
        }
        // Dust where the blow lands
        val since = fight.time - fight.impact
        if (since < 0f || since > DUST_SECONDS || outcome.damageToDefender == 0) return
        val t = since / DUST_SECONDS
        for (i in 0 until 5) {
            val direction = i * 1.256f + 0.4f
            val spread = 0.12f + 0.30f * t
            val size = 0.16f + 0.28f * t
            scene.sprites.add(
                scene.softSpot, toX + MathUtils.cos(direction) * spread, toY + 0.10f, toZ + MathUtils.sin(direction) * spread * 0.6f,
                size, size, 0f, 0.05f + 0.16f * t, 0.6f, tone.set(0.80f, 0.72f, 0.58f, 0.55f * (1 - t))
            )
        }
    }

    private fun headingOf(figure: Figure): Float {
        figure.heading?.let { return it }
        val heading = scene.headings.get(figure.unit.id, DEFAULT_HEADING)
        if (figure.clip == "walk") return heading
        figure.berth?.let { return it.heading }
        // At rest, show faces and shields rather than backs, and long things from the side
        if (figure.model?.isBroadside == true) return abs(heading).coerceIn(MIN_BROADSIDE_HEADING, MAX_BROADSIDE_HEADING) * (if (heading < 0f) -1f else 1f)
        return heading.coerceIn(-MAX_REST_HEADING, MAX_REST_HEADING)
    }

    /** Units are out of proportion to buildings, and would stand in front of what the camera has come to see */
    private val areUnitsHidden get() = closeUp?.isBare == true

    private val nations by lazy { worldScreen.gameInfo.civilizations.map { it.nation } }
    private val candidates = ArrayList<Figure>()

    /** Up close, the units nearest to the middle of the view are drawn in detail, as many as the quality setting can afford */
    private fun chooseDetailed() {
        for (figure in figures) figure.isDetailed = false
        val isClose = mapHolder.scaleX >= DETAILED_UNITS_ZOOM
        val triangles = when (settings.map3dQuality) {
            GameSettings.Map3DQuality.Full -> 120_000
            GameSettings.Map3DQuality.Balanced -> 60_000
            // Only when so few are in view that their simple shapes would be seen for what they are
            GameSettings.Map3DQuality.Economy -> if (mapHolder.scaleX >= ECONOMY_DETAIL_ZOOM) 25_000 else 0
        }
        scene.models.startFrame()
        if (!isClose || triangles == 0) return
        // The closer, the less land there is to draw
        var left = if (isCrowded) min(triangles, CROWDED_DETAIL) else (triangles * mapHolder.scaleX.coerceIn(1f, 2.5f)).toInt()
        candidates.clear()
        for (figure in figures) {
            if (figure.model == null || figure.alpha == 0f || !camera.isVisible(figure.x, figure.z, 1f)) continue
            figure.distance = abs(figure.x - camera.targetX) + abs(figure.z - camera.targetZ)
            candidates.add(figure)
        }
        candidates.sortWith(NEAREST_FIRST)
        scene.models.arePicturesWanted = mapHolder.scaleX > PLAYING_ZOOM && settings.map3dQuality != GameSettings.Map3DQuality.Economy
        scene.models.pictureBudget = if (settings.map3dQuality == GameSettings.Map3DQuality.Full) 4_000_000 else 2_000_000
        for (figure in candidates) {
            if (!scene.models.obtainDetail(figure.model!!)) continue
            scene.models.obtainPictures(figure.model)
            left -= figure.model.detailTriangles * figure.formation.size
            if (left < 0) return
            figure.isDetailed = true
        }
    }

    /** How much sun falls on it. Not all black in a wood, some of which has made way. */
    private fun sunOn(figure: Figure): Float {
        if (figure.isAircraft) return 1f
        var shade = 0f
        if (!scene.hasShadowMap) for (step in 1..3) shade += scene.shadeAt(figure.x, step * 0.17f * unitScale, figure.z) / 3
        return 1f - 0.75f * shade
    }

    private val sinking3D = Sinking()

    /** Puts [world] and the bones of its model to where number [i] of the group is now */
    private fun poseOne(figure: Figure, model: UnitModel, i: Int, turnShare: Float, lean: Float) {
        // In different poses all the same
        val isStill = settings.map3dQuality == GameSettings.Map3DQuality.Economy
        val x = figure.placeX(i, unitScale)
        val z = figure.placeZ(i, unitScale)
        val person = figure.people[i]
        val motion = figure.motion
        val moving = motion?.weight ?: 0f
        val isFalling = figure.deathTime < 0f && i >= figure.fallenFrom
        // Sinks away at the end
        val isGoingDown = figure.isAfloat && (isFalling || figure.deathTime >= 0f)
        val sinking = if (isFalling && !isGoingDown) smoothStep(Fight3D.QUICK_DEATH_SECONDS - 0.4f, Fight3D.QUICK_DEATH_SECONDS, figure.fallTime) else 0f
        val swing = if (figure.isWorking && !isStill && figure.clip == "idle") WorkBeat.swing(time, figure.unit.id + i) else -1f
        // Ships do not have to know how to sink
        if (isGoingDown) model.pose("idle", 0f)
        else if (moving >= 1f) Unit // nothing of a clip would be seen
        else if (motion != null && figure.clip == "walk") model.pose(person.clip("idle", figure.isAsleep, figure.isDugIn, model), person.loopTime(time))
        else model.pose(if (isFalling) "die" else if (swing >= 0f || figure.cheerTime >= 0f && figure.people.size > 1 && !isMachine(figure)) "attack" else person.clip(figure.clip, figure.isAsleep, figure.isDugIn, model), when {
            isFalling -> Fight3D.dieClipTime(figure.fallTime, 0)
            swing >= 0f -> swing
            figure.deathTime >= 0f -> Fight3D.dieClipTime(figure.deathTime, i)
            figure.cheerTime >= 0f -> CHEER_POSE + 0.05f * MathUtils.sin(figure.cheerTime * 14f + i * 2f)
            // Models of mods with a skeleton nobody knows
            figure.clip == "walk" -> person.loopTime(time)
            figure.clip == "idle" -> person.loopTime(if (isStill) 0f else time)
            figure.clip == "attack" -> person.strikeTime(figure.clipTime)
            else -> figure.clipTime
        })
        if (motion != null && moving > 0f && !isGoingDown) {
            motion.write(movements.step, i, person, figure.bearing!!, figure.leg)
            model.stride(movements.step, moving)
        }
        if (!isGoingDown || figure.furled > 0f) model.furl(smoothStep(0f, 1f, figure.furled))
        for (k in broadsides.indices) broadsides[k].let { if (it.unit == figure.unit.id && it.model === model) model.recoil(it.isPort, time - it.since, RIPPLE_SECONDS) }
        if (!figure.isAircraft) movements.fit(figure, i)
        world.setToTranslation(x, if (figure.isAircraft) figure.y else figure.heights[i], z)
            .rotate(Vector3.Y, figure.facing + person.turn * turnShare * (1f - moving))
        if (figure.isAircraft) {
            if (figure.bank != 0f || motion != null) world.rotate(Vector3.Z, figure.bank + (motion?.bank ?: 0f))
        } else if (!isGoingDown && !isFalling && figure.deathTime < 0f) {
            // What is long lies along the slope
            if (figure.grades[i] != 0f) world.rotate(Vector3.X, -MathUtils.atanDeg(figure.grades[i]))
            if (figure.tilts[i] != 0f) world.rotate(Vector3.Z, MathUtils.atanDeg(figure.tilts[i]))
        }
        if (figure.alpha < 1f) world.trn(0f, (figure.alpha - 1) * 0.25f, 0f)
        if (sinking > 0f) world.trn(0f, -0.22f * sinking, 0f)
        if (figure.cheerTime >= 0f) world.trn(0f, (if (isMachine(figure) || isShip(figure)) 0f else 0.15f) * unitScale * abs(MathUtils.sin(figure.cheerTime * 7.5f + i * 0.9f)), 0f)
        if (isGoingDown) {
            val scale = unitScale * figure.size
            model.outline(tmp2).scl(scale)
            sinking3D.at(figure.sunk(i), figure.wayDown, figure.unit.id + i)
            world.trn(0f, -sinking3D.depth(tmp2.x, model.height * scale), 0f)
                .translate(0f, 0f, sinking3D.ahead * tmp2.x).rotate(Vector3.X, -sinking3D.pitch).rotate(Vector3.Z, sinking3D.list)
        }
        if (lean != 0f) world.rotate(Vector3.Z, lean)
        val scale = unitScale * figure.size
        world.scale(scale * person.girth, scale * person.height, scale * person.girth)
    }

    /** All look at their opponent */
    private fun turnShareOf(figure: Figure) = if (figure.heading != null) figure.turnShare * 0.2f else figure.turnShare

    private val rounds = Rounds(CROWD_SECONDS)
    private var crowdX = 0f
    private var crowdZ = 0f

    /**
     *  From farther away than [CROWD_BELOW_ZOOM] everybody is drawn at once, from simple shapes. See [Crowd].
     *  The same from a little closer when there are very many: then only those near the middle of the view, which have all their details, are drawn one by one.
     */
    private fun gatherCrowd(isAnimating: Boolean) {
        val crowd = scene.crowd
        val zoom = mapHolder.scaleX
        var units = 0
        var people = 0
        if (zoom >= CROWD_BELOW_ZOOM && zoom < BIG_CROWD_BELOW_ZOOM) for (figure in figures) if (figure.model != null && figure.alpha > 0f && camera.isVisible(figure.x, figure.z, 1f)) {
            units++
            people += figure.formation.size
        }
        // Not back and forth with every unit that comes into view
        isCrowded = units > (if (isCrowded) CROWDED * 3 / 4 else CROWDED)
        isGathered = isCrowded || people > (if (isGathered) GATHERED_PEOPLE * 3 / 4 else GATHERED_PEOPLE)
        if (zoom >= CROWD_BELOW_ZOOM && !isGathered || closeUp != null || areUnitsHidden) {
            crowd.clear()
            rounds.reset()
            areFiguresNew = true
            for (figure in figures) figure.isInCrowd = false
            return
        }
        rounds.advance(Gdx.graphics.deltaTime)
        val isMoved = abs(camera.targetX - crowdX) > CROWD_MARGIN / 2 || abs(camera.targetZ - crowdZ) > CROWD_MARGIN / 2
        // The others keep their place in it and are not looked at in every frame
        val isFarther = zoom < (if (isCrowdFarther) FARTHER_BELOW_ZOOM + 0.05f else FARTHER_BELOW_ZOOM)
        if (isFarther != isCrowdFarther) areFiguresNew = true
        isCrowdFarther = isFarther
        if (areFiguresNew || isMoved || isGathered != wasGathered || isGathered || farness > 0f || !isCameraMoving && crowd.hasHoles) assembleCrowd()
        wasGathered = isGathered

        val isStill = settings.map3dQuality == GameSettings.Map3DQuality.Economy
        // Those who stand about take turns: nobody needs to breathe at sixty frames per second. When something else happens there are fewer.
        val isBusy = isAnimating || isCameraMoving || areFiguresNew
        var turns = if (isBusy) rounds.share(CROWD_TURNS) else 0
        val size = crowdMembers.size
        if (size > 0) nextInCrowd %= size
        for (step in 0 until size) {
            val at = (nextInCrowd + step) % size
            val figure = crowdFigures[at]
            val member = crowdMembers[at]
            val i = crowdNumbers[at]
            member.owner = figure.unit.civName
            val alpha = if (figure.isGone(i)) 0f else figure.alpha * figure.presence
            // With zoom and distance people fade and grow a little. That may take a few frames to get round.
            val isChanged = member.isStale || figure.x != member.x || figure.z != member.z || abs(figure.facing - member.facing) > 0.5f || (alpha == 0f) != (member.alpha == 0f) ||
                figure.clip != "idle" || figure.motion != null || figure.flash > 0f || figure.cheerTime >= 0f || figure.deathTime >= 0f || figure.isAircraft || figure.fallenFrom != Int.MAX_VALUE ||
                figure.isWorking && !isStill && rounds.isTurnOf(at, size)
            if (!isChanged) {
                if (isStill && alpha == member.alpha && member.scale == unitScale) continue
                if (isBusy) {
                    if (turns <= 0) continue
                    turns--
                    lastInTurn = at
                } else if (!rounds.isTurnOf(at, size)) continue
            }
            val model = figure.model!!
            val person = figure.people[i]
            val civ = figure.civ
            if (isChanged || member.sunlitAt != figure.tile) member.sunlit = sunOn(figure)
            member.sunlitAt = figure.tile
            member.x = figure.x
            member.z = figure.z
            member.facing = figure.facing
            member.alpha = alpha
            member.scale = unitScale
            poseOne(figure, model, i, turnShareOf(figure), leanOf(figure))
            if (alpha == 0f) world.setToScaling(0f, 0f, 0f)
            val colors = colorsOf(figure)
            model.poseIn(crowd, member, world, colors.first, colors.second, person, scene.models.flags.cellOf(civ.civName), figure.flash)
        }
        if (lastInTurn >= 0) nextInCrowd = lastInTurn + 1
        lastInTurn = -1
        crowd.upload()
    }

    private val crowdFigures = ArrayList<Figure>()
    private val crowdMembers = ArrayList<Crowd.Member>()
    private val crowdNumbers = com.badlogic.gdx.utils.IntArray()
    private var nextInCrowd = 0
    private var lastInTurn = -1
    private var wasGathered = false

    /** Decides who belongs to the crowd */
    private fun assembleCrowd() {
        val crowd = scene.crowd
        crowdX = camera.targetX
        crowdZ = camera.targetZ
        areFiguresNew = false
        crowdFigures.clear()
        crowdMembers.clear()
        crowdNumbers.clear()
        crowd.begin()
        var newcomers = 0
        for (figure in figures) {
            figure.isInCrowd = false
            val model = figure.model ?: continue
            if (figure.isDetailed || figure.alpha * figure.presence == 0f || !camera.isVisible(figure.x, figure.z, 1f + CROWD_MARGIN)) continue
            // Not all in one frame. Until they have joined they are drawn one by one.
            val isNew = !crowd.knows(figure.crowdKey)
            // Where they have not got the shape for this distance yet, the other will do
            val isReady = scene.models.obtainFarShape(model, isCrowdFarther)
            if (!isReady || isNew && newcomers >= MOST_NEWCOMERS) {
                areFiguresNew = true
                Gdx.graphics.requestRendering()
                if (isNew) continue
            }
            if (isNew) newcomers += figure.formation.size
            figure.isInCrowd = true
            for (i in figure.formation.indices) {
                var shape = model.farShape(figure.people[i], isCrowdFarther)
                if (!isNew) {
                    val present = crowd.shapeOf(figure.crowdKey + i)
                    if (present != null && present !== shape && present === model.farShape(figure.people[i], !isCrowdFarther)) {
                        // Changing takes as long as joining
                        if (shape == null || newcomers >= MOST_NEWCOMERS) {
                            areFiguresNew = true
                            Gdx.graphics.requestRendering()
                            shape = present
                        } else newcomers++
                    }
                }
                if (shape == null) continue
                crowdFigures.add(figure)
                crowdNumbers.add(i)
                crowdMembers.add(crowd.join(figure.crowdKey + i, shape))
            }
        }
        crowd.arrange(isAtRest = !isCameraMoving)
    }

    private var isCrowded = false
    /** So many people that those without details are drawn at once. Unlike [isCrowded] it takes no details from anybody. */
    private var isGathered = false
    /** Everybody in it has the simpler shape, or is about to get it */
    private var isCrowdFarther = false
    /** Since the crowd was last gathered, others have come, or some could not join it yet */
    private var areFiguresNew = true

    /** Ships have them as on their flags, on so much canvas and planking: lighter where they would look black, and apart where both are alike */
    private fun colorsOf(figure: Figure): Pair<Color, Color> {
        val nation = figure.civ
        val isShip = figure.model?.waterline != null
        return (if (isShip) shipColors else plainColors).getOrPut(nation.civName) { // Black sails are what one knows raiders by
            if (isShip && !nation.isBarbarian()) FlagColors.of(nation.getOuterColor(), nation.getInnerColor()) else nation.getOuterColor() to nation.getInnerColor() }
    }
    private val shipColors = HashMap<String, Pair<Color, Color>>()
    private val plainColors = HashMap<String, Pair<Color, Color>>()

    private fun drawModels(shader: ShaderProgram, isShadow: Boolean) {
        if (areUnitsHidden) return
        if (!isShadow) scene.models.bindSurface(shader)
        shader.set("u_flagSize", FlagTexture.sizeAt(mapHolder.scaleX))
        for (figure in figures) {
            val model = figure.model ?: continue
            val alpha = figure.alpha * figure.presence
            if (figure.isInCrowd || alpha == 0f || !camera.isVisible(figure.x, figure.z, 1f)) continue
            val civ = figure.civ
            if (isShadow && alpha < 0.7f) continue
            if (!isShadow) {
                val colors = colorsOf(figure)
                UnitModels.setNationColors(shader, colors.first, colors.second)
                scene.models.flags.cellOf(civ.civName).let { shader.set("u_flag", it[0], it[1], it[2], it[3]) }
            }
            shader.set("u_tint", 0.95f, 0.16f, 0.10f, figure.flash)
            shader.set("u_alpha", alpha)
            shader.set("u_sunlit", if (isShadow) 1f else sunOn(figure))
            if (alpha < 1f) Gdx.gl.glEnable(GL20.GL_BLEND)
            val turnShare = turnShareOf(figure)
            val lean = leanOf(figure)
            for (i in figure.formation.indices) {
                if (figure.isGone(i)) continue
                poseOne(figure, model, i, turnShare, lean)
                val person = figure.people[i]
                person.setOutfit(shader)
                if (!isShadow) person.setLooks(shader)
                model.draw(shader, world, figure.isDetailed && !isShadow, person.outfit)
                if (figure.isDetailed && !isShadow) scene.countDraw(model.detailTriangles, model.detailVertices) else scene.countDraw(model.triangles, model.vertices)
            }
            if (alpha < 1f) Gdx.gl.glDisable(GL20.GL_BLEND)
        }
    }

    //endregion
    //region 2D labels

    private fun placeLabels() {
        flagCrowd.settle(::placeLabels)
        keepFlagsApart()
        finishLabels()
    }

    /** @return how many flags are in view, 0 from afar, where they are badges */
    private fun placeLabels(isCrowded: Boolean): Int {
        labelScale = mapHolder.scaleX.pow(0.35f).coerceIn(0.62f, 1.15f)
        flagLayer.group.setScale(mix(FLAG_SIZE, FAR_FLAG_SIZE, farness) * if (isCrowded) CROWDED_FLAG_SIZE else 1f)
        cityLayer.group.setScale(CITY_BANNER_SIZE * mapHolder.scaleX.pow(0.15f).coerceAtMost(1f))
        overlay.follow()
        names.clear()
        flagLayout.clear()
        farLabels.begin()
        val isFar = farness >= 0.5f
        for (layer in labelLayers) {
            val scale = labelScale * layer.ratio
            layer.visibleArea.set(-150f, -100f, camera.gdxCamera.viewportWidth / scale + 300f, camera.gdxCamera.viewportHeight / scale + 200f)
        }

        val zoom = mapHolder.scaleX
        // Of all the others only those that were in view until now have to go
        placing++
        val before = placedCount
        placedCount = 0
        if (placing == 1) for (i in tileGroups.indices) place(i) else scene.forEachTileNear(camera) { place(it) }
        for (i in 0 until before) if (placedIn[lastPlaced[i]] != placing) place(lastPlaced[i])
        val swap = lastPlaced
        lastPlaced = nowPlaced
        nowPlaced = swap

        if (farness > 0f) {
            if (isFar) names.clear()
            placeFarLabels(if (isFar) names else ArrayList())
            if (isFar) for (name in names) flagLayout.addPlate(name.x, name.y, name.width, name.height)
        }

        placedFlags.begin()
        for (figure in figures) {
            placeFlag(figure)
            // Workers and settlers of others matter less than their armies
            val flag = flagOf(figure) ?: continue
            if (figure.unit.isCivilian() && figure.alpha == 1f && figure.unit.tryGetMapUnitView() == null)
                flag.color.a = settings.unitIconOpacity * smoothStep(0.55f, 1.25f, zoom).coerceAtLeast(0.35f)
        }

        placedFlags.hideOthers(flagLayer.group) { it is UnitIconGroup }
        return if (gatherFlags() && farness < 0.5f) flagsInView.size else 0
    }

    private fun finishLabels() {
        val isFar = farness >= 0.5f
        if (farness > 0f) for (figure in figures) {
            if (figure.leader !== figure || !isFar) continue
            val flag = flagOf(figure) ?: continue
            if (isAway(flag)) continue
            val scale = labelScale * flagLayer.ratio
            val nation = figure.civ
            farLabels.addArmy(figure.groupSize, (flag.x + flag.width / 2) * scale, (flag.y + flag.height / 2) * scale, flag.width / 2 * scale, nation.getOuterColor(), nation.getInnerColor())
        }
        if (farness > 0f) farLabels.placeNationNames()

        attached.removeAll { it.actor.parent == null }
        for (item in attached) {
            item.actor.moveBy(item.group.x - item.lastX, item.group.y - item.lastY)
            item.lastX = item.group.x
            item.lastY = item.group.y
        }
        overlay.preventCulling()
    }

    /** Counts frames */
    private var placing = 0
    /** The last frame in which each tile was in view */
    private val placedIn = IntArray(grid.size)
    private var lastPlaced = IntArray(256)
    private var nowPlaced = IntArray(256)
    private var placedCount = 0

    /** Puts what belongs to a tile where that is on the screen, or away if it is not in view */
    private fun place(i: Int) {
        val group = tileGroups[i]
        val x = grid.wrapNear(grid.x[i], camera.targetX)
        var labelX = OFF_SCREEN
        var labelY = OFF_SCREEN
        if (camera.isVisible(x, grid.z[i], 1.5f)) {
            val isCity = group.layerCityButton.hasButton()
            camera.project(x, scene.groundHeight(i, sample) + (if (isCity) CITY_LABEL_HEIGHT else 0f), grid.z[i], tmp2)
            labelX = tmp2.x / labelScale - group.width / 2
            labelY = tmp2.y / labelScale - group.height / 2
            if (nowPlaced.size == placedCount) nowPlaced = nowPlaced.copyOf(placedCount * 2)
            nowPlaced[placedCount++] = i
            placedIn[i] = placing
        } else if (group.x == OFF_SCREEN) return
        group.setPosition(labelX, labelY)
        for (number in labelLayers.indices) {
            val layer = labelLayers[number]
            // Those without anything to show move away too: what they are given while the tile is out of view, like the banner of a city
            // just discovered, would otherwise stand in the middle of the screen until the tile comes into view
            if (labelX == OFF_SCREEN) {
                if (layer !== flagLayer) shift(layer.of(group), OFF_SCREEN, OFF_SCREEN)
                continue
            }
            if (layer === flagLayer || layer === cityLayer || !layer.group.isVisible) continue
            shift(layer.of(group), tmp2.x / labelScale / layer.ratio - group.width / 2, tmp2.y / labelScale / layer.ratio - group.height / 2)
        }
        if (labelX == OFF_SCREEN) group.layerUnitFlag.forEachOwnedActor { it.setPosition(OFF_SCREEN, OFF_SCREEN) }
        else if (group.layerCityButton.hasButton()) {
            if (nameChange < 1f) placeCityLabels(group, i, x)
            if (farness > 0f || nameChange > 0f) {
                camera.project(x, scene.groundHeight(i, sample) + ROOF_HEIGHT * 0.6f, grid.z[i], tmp2)
                var bottom = tmp2.y
                if (nameChange < 1f) {
                    // It comes from where the banner is
                    projectBanner(i, x, tmp2)
                    bottom = mix(tmp2.y, bottom, smoothStep(0f, 1f, nameChange))
                }
                farLabels.placeCity(i, tmp2.x, bottom, isAway = group.layerCityButton.isPutAway)
            }
        }
    }

    private val flagsInView = ArrayList<UnitIconGroup>()
    private val figuresOfFlags = ArrayList<Figure>()
    private val flagCrowd = FlagCrowd()
    private val placedFlags = PlacedFlags(OFF_SCREEN)
    /** Of cities, where they are in this frame, in view units */
    val names = ArrayList<Rectangle>()
    private val flagLayout = FlagLayout()

    /** Those that can be seen. @return whether there are any */
    private fun gatherFlags(): Boolean {
        flagsInView.clear()
        figuresOfFlags.clear()
        val scale = labelScale * flagLayer.ratio
        for (figure in figures) {
            val flag = flagOf(figure) ?: continue
            if (isAway(flag) || flag.color.a < 0.05f) continue
            if (!FlagCrowd.isInView((flag.x + flag.width / 2) * scale, flag.y * scale, camera.gdxCamera.viewportWidth, camera.gdxCamera.viewportHeight)) continue
            flagsInView.add(flag)
            figuresOfFlags.add(figure)
        }
        return flagsInView.isNotEmpty()
    }

    /**
     *  They stay clear of the names of cities, and push each other aside where they would overlap, but never so far that it is unclear whose they are.
     *  The chosen unit's stays. With many of them all are smaller, but for those that are being looked at.
     */
    private fun keepFlagsApart() {
        val isCrowded = flagCrowd.isCrowded
        flagLayout.clearFlags()
        val chosen = worldScreen.bottomUnitTable.selectedUnit
        // Asks all kinds of uniques, and only changes with the game
        if (chosen != null && (chosen !== reachOf || isReachStale)) {
            reachOf = chosen
            isReachStale = false
            chosenReach = if (chosen.getRange() > 1) chosen.getRange() else chosen.getMaxMovement() + 1
        }
        val scale = labelScale * flagLayer.ratio
        for (i in flagsInView.indices) {
            val flag = flagsInView[i]
            val unit = figuresOfFlags[i].unit
            val isFull = isCrowded && (unit.id == chosen?.id || chosen != null && isFoeInReach(unit, chosen))
            val size = if (isFull) 1f / CROWDED_FLAG_SIZE else 1f
            // A flag that is scaled on its own costs a flush, so only those few are
            flag.isTransform = isFull
            flag.setOrigin(Align.center)
            flag.setScale(size)
            flagLayout.addFlag((flag.x - flag.width * (size - 1f) / 2) * scale, (flag.y - flag.height * (size - 1f) / 2) * scale,
                flag.width * size * scale, flag.height * size * scale, unit.id == chosen?.id)
        }
        flagLayout.reach = mix(1f, 2.4f, farness) // From afar a badge only has to be about the right place
        flagLayout.solve()
        for (i in flagsInView.indices) flagsInView[i].run {
            setPosition(flagLayout.x[i] / scale + width * (scaleX - 1f) / 2, flagLayout.y[i] / scale + height * (scaleY - 1f) / 2)
        }
    }

    /** An enemy that [chosen] could get at from where it stands */
    private fun isFoeInReach(unit: ForeignMapUnitView, chosen: MapUnitView): Boolean {
        if (!chosen.isMilitary() || !unit.civ().isAtWarWith(worldScreen.selectedGameView.civView)) return false
        return unit.getTile().aerialDistanceTo(chosen.getTile()) <= chosenReach
    }
    private var reachOf: MapUnitView? = null
    private var isReachStale = true
    /** How far [reachOf] could get at somebody this turn, in tiles */
    private var chosenReach = 0

    /** Of a city: the flags of units keep clear of its palace */
    private val isCapital = BooleanArray(grid.size)

    private val projection = Projection { x, y, z, out -> camera.project(grid.wrapNear(x, camera.targetX), y, z, out) }
    private val seen = Rectangle()
    private val view = Rectangle()

    /** Where the lower edge of a city's banner is: the same for every city, capital or not */
    private fun projectBanner(tile: Int, x: Float, out: Vector2) {
        camera.project(x, scene.groundHeight(tile, sample) + ROOF_HEIGHT, grid.z[tile] - 0.25f, out)
    }

    /** A city's banner rests on its roofs. Higher up it would cover the tile behind, lower down the city. */
    private fun placeCityLabels(group: WorldTileGroup, tile: Int, x: Float) {
        projectBanner(tile, x, tmp2)
        val scale = labelScale * cityLayer.ratio
        val middleX = tmp2.x
        val bottomY = tmp2.y
        val palace = if (isCapital[tile]) scene.palaceAt(tile) else null
        // The flags of units keep clear of a palace as they do of names
        if (palace != null) palace.boundsIn(projection, seen).let {
            // Up to the name, which is added below
            val height = bottomY - it.y - it.height * 0.3f
            if (height > 0f) flagLayout.addPlate(it.x + it.width * 0.15f, it.y + it.height * 0.3f, it.width * 0.7f, height)
        }
        shift(group.layerCityButton, middleX / scale - group.width / 2, bottomY / scale)
        val banner = group.layerCityButton.banner ?: return
        // Left out for want of room, or put away
        if (banner.state == PlateState.Hidden || group.layerCityButton.isPutAway) return
        val left = banner.parent.x + banner.x
        val bottom = banner.parent.y + banner.y
        val compact = if (banner.state == PlateState.Chip) banner.chipBounds else null
        names.add(if (compact == null) Rectangle(left * scale, bottom * scale, banner.width * scale, banner.height * scale)
            else Rectangle((left + compact.x) * scale, (bottom + compact.y) * scale, compact.width * scale, compact.height * scale))
        // Its name, the strength on top, the influence on a city-state and so on below, each as wide as it is
        if (compact == null) for (part in banner.children) { if (part.isVisible) flagLayout.addPlate((left + part.x) * scale, (bottom + part.y) * scale, part.width * scale, part.height * scale) }
        else flagLayout.addPlate(names.last().x, names.last().y, names.last().width, names.last().height)
    }

    private fun shift(layer: TileLayer, x: Float, y: Float) {
        // It moves by differences, so it would never come back from there
        if (!x.isFinite() || !y.isFinite()) return
        layer.moveTo(x, y)
    }

    /** Flags hover over their unit. Units in a city that have no figure line theirs up below its name instead. */
    private fun placeFlag(figure: Figure) {
        val group = tileGroups[figure.tile]
        val flag = flagOf(figure) ?: return
        if (group.x == OFF_SCREEN && figure.clip == "idle") return
        if (farness >= 0.5f && figure.leader !== figure && figure.presence < 1f) return flag.setPosition(OFF_SCREEN, OFF_SCREEN)
        if (figure.alpha < 1f) flag.color.a = figure.alpha
        // Sprites stand to one side of their tile, so that both kinds of unit fit
        val aside = if (figure.model != null) 0f else if (figure.unit.isCivilian()) -SPRITE_ASIDE * unitScale else SPRITE_ASIDE * unitScale
        val isBelowName = figure.model == null && group.layerCityButton.hasButton()
        camera.project(figure.x + aside + (if (isBelowName) 0.55f else 0f), figure.y + (if (isBelowName) 0.1f else flagHeight(figure) * unitScale * figure.size), figure.z, tmp2)
        val scale = labelScale * flagLayer.ratio
        val x = tmp2.x / scale - flag.width / 2 + leanInFight(figure)
        val y = tmp2.y / scale
        placedFlags.place(flag, x, y)
    }

    /** Flags do not get smaller with their people. Where two sides come together each leans out to its own side, or they would cover the fight. In widths of the flag layer. */
    private fun leanInFight(figure: Figure): Float {
        val fight = fight ?: return 0f
        val attacker = fight.attacker ?: return 0f
        val defender = fight.defender ?: return 0f
        if (fight.outcome == null || figure !== attacker && figure !== defender || attacker.isAircraft || defender.deathTime >= 0f || attacker.deathTime >= 0f) return 0f
        val scale = labelScale * flagLayer.ratio
        camera.project(attacker.x, attacker.y, attacker.z, feet)
        val attackerX = feet.x
        val attackerY = feet.y
        camera.project(grid.wrapNear(defender.x, attacker.x), defender.y, defender.z, feet)
        val apart = Vector2.len(feet.x - attackerX, feet.y - attackerY) / (UNIT_FLAG_SIZE * scale)
        val nearness = smoothStep(3.4f, 2.0f, apart)
        // Side by side they are out of each other's way already
        val isAttackerRight = attackerX > feet.x + 1f
        return UNIT_FLAG_SIZE * 1.15f * nearness * if ((figure === attacker) == isAttackerRight) 1f else -1f
    }

    /** Shown over a fight, though their units have gone elsewhere since, maybe out of sight */
    private val lentFlags = HashSet<UnitIconGroup>()

    private fun flagOf(figure: Figure): UnitIconGroup? {
        if (figure.deathTime >= 0f || figure.isEmptyBoat) return null
        figure.heldFlag?.let { return it }
        tileGroups[figure.tile].layerUnitFlag.getIcon(figure.unit)?.let { return it }
        // In a fight it may still be shown where it came from
        if (fight?.isFighting(figure.unit.id) != true) return null
        return tileGroups[grid.indexOf(figure.unit.getTile())].layerUnitFlag.getIcon(figure.unit)?.also { lentFlags.add(it) }
    }

    /** Out of view. New flags are put near [OFF_SCREEN], not quite there. */
    private fun isAway(flag: UnitIconGroup) = flag.x < OFF_SCREEN / 2

    /** Just over the heads. Weapons may reach higher, and mostly do. */
    private fun flagHeight(figure: Figure): Float {
        val height = figure.model?.height ?: return SPRITE_FLAG_HEIGHT
        // Vehicles and ships reach back as far as they are long, which looks like height from above
        return if (figure.model.isBroadside) height + 0.12f else if (height > GIANT_HEIGHT || figure.model.isUnderFlag) height else min(height, HEAD_HEIGHT)
    }

    /** Adds an actor that was positioned relative to [group] and keeps it there while the camera moves */
    fun attach(actor: Actor, group: WorldTileGroup) {
        attached.add(Attached(actor, group, group.x, group.y))
        overlay.addActor(actor)
    }

    //endregion
    //region Input

    /** 2D label under a point given in the holder's coordinates, if it reacts to touch */
    fun hitLabel(x: Float, y: Float): Actor? {
        if (!overlay.hasParent()) return null
        overlay.follow()
        val local = overlay.stageToLocalCoordinates(mapHolder.localToStageCoordinates(Vector2(x, y)))
        return overlay.hit(local.x, local.y, true)
    }

    /** Tile of what is seen at a point given in the holder's coordinates: a unit's flag, a unit, or else the ground with what grows on it */
    fun pickTile(x: Float, y: Float): TileView? {
        val viewX = x * mapHolder.scaleX
        val viewY = y * mapHolder.scaleY
        // Names are drawn over badges, so they come first. Beside them the nearest badge does, and what is left goes to the city.
        if (farness >= 0.5f) farLabels.cityAt(viewX, viewY, isExact = true).let { if (it >= 0) return tileGroups[it].tileView }
        pickFlag(viewX, viewY)?.let { return tileGroups[it.tile].tileView }
        if (farness >= 0.5f) farLabels.cityAt(viewX, viewY).let { if (it >= 0) return tileGroups[it].tileView }
        pickFigure(viewX, viewY)?.let { return tileGroups[it.tile].tileView }
        val point = camera.pick(viewX, viewY, tmp3) { worldX, worldZ ->
            val tile = grid.tileAt(worldX, worldZ)
            if (tile < 0) 0f else groundAt(tile, worldX, worldZ) + scene.sceneryHeight(tile, worldX, worldZ)
        }
        val tile = grid.tileAt(point.x, point.z)
        return if (tile < 0) null else tileGroups[tile].tileView
    }

    /** Whether a tap there, seen from afar, is on a city's name, or on no unit's badge: then it is about the city */
    fun isFarCityTap(x: Float, y: Float): Boolean {
        if (farness < 0.5f) return false
        val viewX = x * mapHolder.scaleX
        val viewY = y * mapHolder.scaleY
        return farLabels.cityAt(viewX, viewY, isExact = true) >= 0 || pickFlag(viewX, viewY) == null
    }

    /** Whose flag a finger is on, at a point given in the holder's coordinates */
    fun flagUnitAt(x: Float, y: Float): ForeignMapUnitView? =
        if (farness >= 0.5f) null else pickFlag(x * mapHolder.scaleX, y * mapHolder.scaleY)?.unit

    /** Where a unit shows, its flag and the figures under it, in stage coordinates */
    fun unitArea(unitId: Int): Rectangle? {
        val flag = figures.firstOrNull { it.unit.unit?.id == unitId }?.let { flagOf(it) } ?: return null
        val low = flag.localToStageCoordinates(Vector2(0f, 0f))
        val high = flag.localToStageCoordinates(Vector2(flag.width, flag.height))
        val height = high.y - low.y
        // The figures stand about two flags deep below their flag
        return Rectangle(low.x, low.y - 2 * height, high.x - low.x, 3 * height)
    }

    private var tag: BuildingTag? = null
    private var tagPlace: BuildingPlace? = null
    private var tagNeighbors = emptyList<BuildingPlace>()
    /** Of the city it belongs to, whose own name is dimmed meanwhile */
    private var tagTile = -1
    private var tagSeconds = 0f

    /** Tells the name of the wonder, palace or public building at a point given in the holder's coordinates, for a while. @return whether there is one */
    fun nameBuildingAt(x: Float, y: Float): Boolean {
        removeTag()
        if (mapHolder.scaleX < NAMES_FROM_ZOOM || farness > 0f) return false
        val viewX = x * mapHolder.scaleX
        val viewY = y * mapHolder.scaleY
        if (pickFlag(viewX, viewY) != null || pickFigure(viewX, viewY) != null) return false
        val tile = pickTile(x, y) ?: return false
        // What is tall reaches into the picture of the tile behind it
        val index = grid.indexOf(tile)
        for (at in intArrayOf(index, grid.neighbors[index * 6], grid.neighbors[index * 6 + 1], grid.neighbors[index * 6 + 2], grid.neighbors[index * 6 + 3], grid.neighbors[index * 6 + 4], grid.neighbors[index * 6 + 5])) {
            if (at < 0) continue
            val city = tileGroups[at].tileView.takeIf { it.isCityCenter() }?.owningCity() ?: continue
            val places = BuildingNames.known(city, scene.buildingPlaces(at) ?: continue)
            val names = BuildingNames.at(viewX, viewY, places, scene.allThatStandsAt(at), MAP_UNITS_PER_WORLD_UNIT * mapHolder.scaleX, projection)
            if (names.isEmpty()) continue
            tagPlace = places.getValue(names.first()).also { own -> tagNeighbors = places.values.filter { !it.isSame(own) } }
            tag = BuildingTag(names, TAG_FONT_SIZE).also { overlay.addActor(it) }
            tagSeconds = TAG_SECONDS
            tagTile = at
            Gdx.graphics.requestRendering()
            return true
        }
        return false
    }

    private fun advanceTag(delta: Float): Boolean {
        val shown = tag ?: return false
        tagSeconds -= delta
        if (tagSeconds <= 0f || closeUp != null || mapHolder.scaleX < NAMES_FROM_ZOOM) removeTag()
        else shown.color.a = (tagSeconds / TAG_FADE_SECONDS).coerceAtMost(1f)
        return true
    }

    private fun placeTag() {
        val shown = tag ?: return
        val place = tagPlace ?: return
        // Each time, as an update of the map may have made another one
        tileGroups[tagTile].layerCityButton.banner?.isDimmed = true
        camera.project(grid.wrapNear(place.x, camera.targetX), place.roof, place.z, tmp2)
        shown.isTransform = true
        shown.setScale(1f / labelScale)
        // It may lie over the name of its city, which fades for as long, but not over buttons
        val taken = (worldScreen.getHudRects() + mapHolder.getBubbleRects())
            .onEach { it.setPosition(it.x - mapHolder.x, it.y - mapHolder.y) }
        val neighbors = tagNeighbors.map { it.boundsIn(projection, Rectangle()) }
        view.set(0f, 0f, camera.gdxCamera.viewportWidth, camera.gdxCamera.viewportHeight)
        shown.setPosition(tmp2.x / labelScale, tmp2.y / labelScale)
    }

    private fun removeTag() {
        tag?.remove()
        tag = null
        tagPlace = null
        tagNeighbors = emptyList()
        if (tagTile >= 0) tileGroups[tagTile].layerCityButton.banner?.isDimmed = false
        tagTile = -1
    }

    /** Flags are small for a finger, so a touch next to one counts too, for whichever is nearest */
    private fun pickFlag(viewX: Float, viewY: Float): Figure? {
        val scale = labelScale * flagLayer.ratio
        var best: Figure? = null
        var bestDistance = Float.MAX_VALUE
        for (figure in figures) {
            val flag = flagOf(figure) ?: continue
            if (isAway(flag)) continue
            val dx = (flag.x + flag.width / 2) * scale - viewX
            val dy = (flag.y + flag.height / 2) * scale - viewY
            val distance = dx * dx + dy * dy
            val radius = flag.width / 2 * scale
            // Not upwards though: the middle of the next tile is not far
            val reach = if (dy < 0) radius * 1.1f else max(radius, min(FLAG_TOUCH_RADIUS, MAP_UNITS_PER_WORLD_UNIT * mapHolder.scaleX * 0.5f))
            if (distance > reach * reach || distance >= bestDistance) continue
            best = figure
            bestDistance = distance
        }
        return best
    }

    private val feet = Vector2()
    private val head = Vector2()
    /** The frontmost unit with a figure under this point */
    private fun pickFigure(viewX: Float, viewY: Float): Figure? {
        // They are sorted from back to front
        for (i in figures.indices.reversed()) {
            val figure = figures[i]
            if (figure.isAircraft || figure.presence < 0.5f || !camera.isVisible(figure.x, figure.z, 1f)) continue
            val isBroadside = figure.model?.isBroadside == true
            val halfWidth = (if (isBroadside) figure.model!!.footprint(headingOf(figure), tmp2).x * 0.42f else FIGURE_HALF_WIDTH) * unitScale
            val height = (if (figure.model == null) SPRITE_FLAG_HEIGHT else flagHeight(figure)) * unitScale * figure.size
            for (slot in figure.formation.ifEmpty { ALONE }) {
                val x = figure.x + slot.x * unitScale
                val z = figure.z + slot.z * unitScale
                camera.project(x, figure.y, z, feet)
                camera.project(x, figure.y + height, z, head)
                if (viewY < feet.y || viewY > head.y) continue
                if (abs(viewX - feet.x) < halfWidth * MAP_UNITS_PER_WORLD_UNIT * mapHolder.scaleX) return figure
            }
        }
        return null
    }

    /**
     *  Corrects a finger movement for perspective, so that the ground stays under the finger.
     *  Movements that do not come from a finger are left alone.
     */
    fun correctDragX(deltaX: Float) = if (Gdx.input.isTouched) deltaX * groundPerViewUnit().x else deltaX
    fun correctDragY(deltaY: Float) = if (Gdx.input.isTouched) deltaY * groundPerViewUnit().y else deltaY

    private val dragRatio = Vector2()
    private fun groundPerViewUnit(): Vector2 {
        // A finger can be faster than the first frame
        if (camera.gdxCamera.position.y <= 0f || camera.detailDepth <= 0f) return dragRatio.set(1f, 1f)
        val stagePoint = mapHolder.stage.screenToStageCoordinates(Vector2(Gdx.input.x.toFloat(), Gdx.input.y.toFloat()))
        val viewX = stagePoint.x - mapHolder.x
        // Near the top a small step covers a lot of ground; keep it controllable
        val viewY = min(stagePoint.y - mapHolder.y, camera.gdxCamera.viewportHeight * 0.85f)
        val scale = MAP_UNITS_PER_WORLD_UNIT * mapHolder.scaleX
        camera.pointAtHeight(viewX, viewY, 0f, tmp3)
        val x = tmp3.x
        val z = tmp3.z
        camera.pointAtHeight(viewX + 1f, viewY, 0f, tmp3)
        dragRatio.x = (tmp3.x - x) * scale
        camera.pointAtHeight(viewX, viewY + 1f, 0f, tmp3)
        dragRatio.y = (z - tmp3.z) * scale
        return dragRatio
    }

    //endregion

    private val footprintCamera = Map3DCamera()
    private val footprintPoint = Vector3()

    /** Puts [camera] where the map is scrolled to, which may be ahead of the last drawn frame */
    private fun lookFromScroll(camera: Map3DCamera, scrollX: Float = mapHolder.scrollX, scrollY: Float = mapHolder.scrollY) {
        val zoom = mapHolder.scaleX
        camera.update(
            targetX = (scrollX - mapOriginX) / MAP_UNITS_PER_WORLD_UNIT,
            targetZ = -(mapHolder.maxY - scrollY - mapOriginY) / MAP_UNITS_PER_WORLD_UNIT,
            viewWidth = mapHolder.width * zoom, viewHeight = mapHolder.height * zoom,
            unitsToView = MAP_UNITS_PER_WORLD_UNIT * zoom, closeUp = tiltAt(zoom)
        )
    }

    /**
     *  The ground on screen, as four corners going around it, in the 2D map's coordinates.
     *  Computed from the current scroll position, which may be ahead of the last drawn frame.
     */
    fun groundFootprint(): List<Vector2> {
        val zoom = mapHolder.scaleX
        val viewWidth = mapHolder.width * zoom
        val viewHeight = mapHolder.height * zoom
        lookFromScroll(footprintCamera)
        return listOf(Vector2(0f, 0f), Vector2(viewWidth, 0f), Vector2(viewWidth, viewHeight), Vector2(0f, viewHeight)).map {
            footprintCamera.pointAtHeight(it.x, it.y, 0f, footprintPoint)
            Vector2(mapOriginX + footprintPoint.x * MAP_UNITS_PER_WORLD_UNIT, mapOriginY - footprintPoint.z * MAP_UNITS_PER_WORLD_UNIT)
        }
    }

    /** Position of a tile's centre in the 2D map's coordinates, which scrolling still uses */
    fun mapPosition(tileView: TileView): Vector2 {
        val position = HexMath.hex2WorldCoords(tileView.position())
        return Vector2(mapOriginX + position.x * MAP_UNITS_PER_WORLD_UNIT, mapOriginY + position.y * MAP_UNITS_PER_WORLD_UNIT)
    }

    fun dispose() {
    }

    companion object {
        /** What comes of the player's own attack is not known when it is prepared */
        private val UNKNOWN = Fight3D.Outcome(0, 0, attackerDies = false, defenderDies = false, isRanged = false, advances = false, isGunpowder = false)

        private val report = PerformanceReport()
        private const val ECONOMY_DETAIL_ZOOM = 1.8f
        private const val ECONOMY_RENDER_SCALE = 0.75f

        private const val GUARD_FILE = "Map3DStart.txt"
        /** On a computer games are ended all the time while they are being worked on, so there only on demand: `-Dunciv.guard3D=true` */
        private val hasGuard by lazy {
            Gdx.app.type == Application.ApplicationType.iOS || Gdx.app.type == Application.ApplicationType.Android || System.getProperty("unciv.guard3D").toBoolean()
        }
        internal val guard = StartGuard(
            read = {
                try {
                    UncivGame.Current.files.getLocalFile(GUARD_FILE).takeIf { hasGuard && it.exists() }?.readString() ?: ""
                } catch (ex: Throwable) {
                    Log.error("Cannot read how the 3D map ended", ex)
                    ""
                }
            },
            write = { note ->
                if (hasGuard) try {
                    UncivGame.Current.files.getLocalFile(GUARD_FILE).writeString(note, false)
                } catch (ex: Throwable) { // A full disk must not end the game
                    Log.error("Cannot note how the 3D map is doing", ex)
                }
            }
        )

        /** Whether it is wanted, but the flat map is shown because something went wrong */
        val isGivenUp get() = hasFailed || guard.isBlocked

        /** Another game is loaded. What went wrong with the last one need not go wrong with this one, unless the device cannot do it at all. */
        fun forgetFailure() {
            if (!isHopeless) hasFailed = false
        }
        private var isHopeless = false

        /** The player wants to see whether it works now */
        fun tryAgain() {
            hasFailed = false
            guard.tryAgain()
        }

        /** Something else is known to have ended the last session, and is switched off now. To be called at the start: the player may not open a game this time. */
        fun excuseLastEnd() { guard.judge(isEconomy = false, isExplained = true) }

        /** How the session before ended decides whether to begin at all. @return whether to go on */
        private fun mayStart(): Boolean {
            if (guard.isSuspended) return true
            val settings = UncivGame.Current.settings
            when (guard.judge(isEconomy = settings.map3dQuality == GameSettings.Map3DQuality.Economy)) {
                StartGuard.Advice.None -> {}
                StartGuard.Advice.Economy -> {
                    Log.debug("The game ended twice in 3D, going on in Economy quality")
                    settings.map3dQuality = GameSettings.Map3DQuality.Economy
                    settings.save()
                    untold = "{The game closed by itself twice. The 3D map is now simpler, so that it needs less memory.}\n{This can be changed in Options, under Display.}"
                }
                StartGuard.Advice.Flat -> {
                    Log.debug("The game ended in 3D, going on with the flat map")
                    lastFailure = "The game ended without a trace"
                    untold = "{The game closed by itself in 3D. The flat map is shown instead.}\n{You can try 3D again in Options, under Display.}"
                }
            }
            return !guard.isBlocked
        }

        /** Frees what the 3D map keeps between world screens, for when it is switched off */
        fun releaseScene() {
            hasFailed = false
            if (guard.isBlocked) guard.tryAgain() else guard.stopped()
            Map3DScene.release()
        }

        /** For while another screen is shown that needs much memory */
        fun trimMemory() = Map3DScene.trimMemory()

        /** Not tried again every turn, but with the next game that is loaded, see [forgetFailure]. Switching the setting off and on does it too. */
        private var hasFailed = false

        /** `null` if this device cannot show it, in which case the 2D map carries on */
        fun createOrNull(mapHolder: WorldMapHolder, tileGroupMap: TileGroupMap<WorldTileGroup>): Map3DView? = if (hasFailed || !mayStart()) null else try {
            guard.starting()
            Map3DView(mapHolder, tileGroupMap)
        } catch (ex: Throwable) {
            rememberFailure("Cannot start the 3D map, falling back to 2D", ex)
            null
        }

        private fun rememberFailure(message: String, ex: Throwable) {
            // The whole story once. It may happen again with every game.
            if (ex.toString() == lastFailure) Log.error("%s, as before: %s", message, lastFailure!!) else Log.error(message, ex)
            hasFailed = true
            isHopeless = ex is UnsupportedOperationException
            lastFailure = ex.toString()
            val reason = lastFailure?.takeIf { it.startsWith(UnsupportedOperationException::class.java.name) }?.substringAfter(": ")
            untold = if (isHopeless) "{The 3D map does not work here. The flat map is shown instead.}" + (if (reason == null) "" else "\n$reason")
                else "{The 3D map has stopped working. The flat map is shown instead.}\n{3D will be tried again with the next game you load.}"
            guard.stopped()
            Map3DScene.release()
        }

        private var untold: String? = null
        /** What went wrong the last time, for the benchmark's report */
        internal var lastFailure: String? = null
            private set
        /** What the player has to be told, once for each time that it stopped working, else `null` */
        fun takeUntoldFailure(): String? {
            return untold.also { untold = null }
        }

        /** See the scale in [TileGroupMap]'s init */
        const val MAP_UNITS_PER_WORLD_UNIT = TileGroupMap.groupSize * 0.8f
        /** Models have more to show up close than tile images, which stop at 2. As close as one comes for playing. */
        const val PLAYING_ZOOM = 3.5f
        /** Whoever pinches on comes closer still, to look at people and houses. Pictures of buildings are sharp up to 6 and nearly so at 7. Beyond [PLAYING_ZOOM]
         *  the camera looks more along the ground, units grow as fast as the land, and those made in Blender get their pictures, see [UnitModels.obtainPictures]. */
        const val MAX_ZOOM = 7f
        /** How much of the way down to the view of a close-up the camera goes */
        private const val LOOKING_TILT = 0.85f
        /** At this zoom a tile is small enough for half the detail */
        private const val COARSE_BELOW_ZOOM = 0.75f
        private const val MAX_RETRIES = 30
        /** On the way out people give way to badges, banners to names, and the land takes on the colours of its owners */
        private const val FAR_FROM_ZOOM = 0.62f
        private const val FAR_FULL_ZOOM = 0.56f
        private const val FAR_CHANGE_SECONDS = 0.25f
        /** Farther out still the nations' own names appear */
        private const val NATIONS_FROM_ZOOM = 0.46f
        private const val NATIONS_FULL_ZOOM = 0.38f
        /** So much land is in view then that it has to be made of less. Nothing of what is missing would be drawn from here, see COARSE_BELOW_ZOOM. */
        internal const val FAR_CHUNKS_BELOW_ZOOM = 0.60f
        /** Beyond this the whole world is in view, and more than once */
        const val MIN_ZOOM = 0.25f
        /** How far out large maps can be seen whatever the setting says, see [WorldMapHolder.reloadMaxZoom] */
        const val STRATEGIC_ZOOM = 1 / 3f
        /** How far out of view units are when their models begin to be read, in world units. A quick finger takes some tenths of a second for the way. */
        private const val READ_AHEAD = 16f
        /** Then the player is reading, thinking or away */
        private const val AMBIENT_TIMEOUT_NANOS = 20_000_000_000L
        private val NEAREST_FIRST = Comparator<Figure> { a, b -> a.distance.compareTo(b.distance) }
        private const val MAX_AIRCRAFT_SHOWN = 2
        /** Of other players' fights per turn, at about a second each */
        private const val MAX_STAGED = 8
        /** How much farther away the camera is at the top of a jump */
        private const val JUMP_LIFT = 0.16f
        /** On a wide screen, of the height that is to be seen */
        private const val WIDE_CLOSE_UP_DISTANCE = 0.72f
        /** How much wider the view of a natural wonder is than the wonder */
        private const val LANDMARK_AIR = 1.19f
        private const val UPRIGHT_CLOSE_UP_DISTANCE = 1.4f
        /** Never nearer than this upright: what is shown must fit between the sides, wherever on its tile it stands */
        private const val UPRIGHT_CLOSE_UP_HEIGHT = 3.4f
        private const val ORBIT_SECONDS = 9f
        /** Radians to either side */
        private const val ORBIT_REACH = 0.32f
        /** Directions to try on each side for the clearest view */
        private const val DIRECTIONS = 16
        private const val MAX_DIRECTION = 2.6f
        private const val CLEAR_VIEW_DISTANCE = 3.6f
        private const val STILL_BEFORE_FIGHT = 0.3f
        /** How much faster fights go by that are none of the player's concern */
        private const val FOREIGN_SPEED = 2.5f
        /** A strike seen after the fact, not one just ordered */
        private const val REPLAY_BLAST_SPEED = 2f
        /** Where its foot is to be seen at the highest, as a share of the height of the map on the screen */
        private const val CLOUD_FOOT = 0.29f
        /** There is more room above, and the panels reach higher */
        private const val CLOUD_FOOT_UPRIGHT = 0.44f
        private const val LOOK_STEPS = 6
        private const val LOOK_UP_SECONDS = 0.6f
        private const val LOOK_BACK_SECONDS = 1.1f
        /** Of the shorter side of the map on the screen */
        private const val SMALLEST_CLOUD = 0.42f
        /** How long its foam is, as a share of its way */
        private const val TORPEDO_WAKE = 0.8f
        private const val SMALLEST_CLOUD_AFAR = 0.28f
        private const val LOWEST_CLOUD = 1.2f
        private const val PLATES_BACK_SECONDS = 1.6f
        /** This far from one of the player's cities is still home */
        private const val HOME_TILES = 6
        /** In world units. Further than this the view jumps to a lost city. */
        private const val FLY_NO_FURTHER = 14f
        /** Shorter ways bring little into view that is not there yet, world units */
        private const val LEAP = 4f
        private const val ANYWHERE = 1e6f
        private const val OFF_SCREEN = -5000f
        /** Of the ring around the chosen tile, in radii of a tile */
        private const val RING_REACH = 0.93f
        /** Of the second line around a chosen city */
        private const val INNER_REACH = 0.855f
        private const val TARGET_REACH = 0.86f
        /** Places along each of its sides where it can bend with the ground */
        private const val RING_STEPS = 8
        /** How many of those a bracket at a target reaches to each side of its corner */
        private const val TARGET_LEG = 2
        private const val ARC_STEPS = 10
        private val PLAIN_STYLE = Outlines.Style(2f, 7f, glowColor = Color(1f, 0.96f, 0.86f, 0.5f))
        private val TARGET_STYLE = Outlines.Style(2.6f, 9f, Color(1f, 0.30f, 0.24f, 1f), Color(1f, 0.12f, 0.08f, 0.8f), pulse = 1f)
        private val UNIT_RING_STYLE = Outlines.Style(1.8f, 6f, Color(1f, 0.93f, 0.66f, 1f), Color(1f, 0.80f, 0.30f, 0.6f), pulse = 0.6f)
        private val PATH_STYLE = Outlines.Style(6f, 7f, Color(1f, 0.97f, 0.86f, 1f), Color(1f, 0.90f, 0.60f, 0.35f))
        private val PATH_END_STYLE = Outlines.Style(2f, 7f, Color(1f, 0.97f, 0.84f, 1f), Color(1f, 0.90f, 0.60f, 0.55f), pulse = 0.6f)
        /** Where the choice of units in a city opens, above its banner */
        private const val CITY_LABEL_HEIGHT = 1.65f
        private const val DETAILED_UNITS_ZOOM = 0.9f
        /** Where the details have just gone, so that there is one change and not two */
        private const val CROWD_BELOW_ZOOM = 0.9f
        /** Above this zoom, simple shapes would be seen for what they are */
        private const val BIG_CROWD_BELOW_ZOOM = 1.3f
        private const val CROWDED_DETAIL = 60_000
        /** So many units in view are a crowd at the usual zoom, too. One by one, each takes a draw call or several, and as many again for the shadow map. */
        private const val CROWDED = 28
        /** So many people at the usual zoom share a draw call, apart from those in detail */
        private const val GATHERED_PEOPLE = 32
        /** World units around the view for which there is a crowd already */
        private const val CROWD_MARGIN = 0.7f
        /** How often those who stand about are posed, and how many of them in that time while there is more to do */
        private const val CROWD_SECONDS = 0.030f
        private const val CROWD_TURNS = 24
        /** People who may join it in one frame */
        private const val MOST_NEWCOMERS = 18
        /** From here on out people in the crowd are so small that a simpler shape will do */
        private const val FARTHER_BELOW_ZOOM = 0.70f
        private const val ROOF_HEIGHT = 0.64f
        /** From here on buildings can be told apart */
        private const val NAMES_FROM_ZOOM = 0.9f
        private const val TAG_FONT_SIZE = 20
        private const val TAG_SECONDS = 3.5f
        private const val TAG_FADE_SECONDS = 0.4f
        /** Between two tiles, for finding the water's edge */
        private const val SHORE_STEPS = 40
        /** With what sits on top of it */
        private const val BANNER_HEIGHT = 66f
        private const val CITY_BANNER_SIZE = 0.82f
        /** Flags are smaller than other labels so that they stay between their own unit and the one behind */
        private const val FLAG_SIZE = 0.80f
        /** From afar there are fewer, each for a whole group */
        private const val FAR_FLAG_SIZE = 1.0f
        /** See [FlagCrowd] */
        private const val CROWDED_FLAG_SIZE = 0.68f
        /** See TileLayerUnitFlag */
        private const val UNIT_FLAG_SIZE = 30f
        /** In stage units, one of which is about 0.6 pt on a phone */
        private const val FLAG_TOUCH_RADIUS = 24f
        private const val FIGURE_HALF_WIDTH = 0.24f
        /** The corners of a tile are 1 from its middle. Not much farther out the land no longer follows from that tile and those around it. */
        private const val TILE_REACH = 1.2f
        private const val HEAD_HEIGHT = 1.12f
        /** No weapon held by people reaches this high */
        private const val GIANT_HEIGHT = 1.9f
        private const val SPRITE_FLAG_HEIGHT = 0.95f
        private const val USUAL_UNIT_SCALE = 0.80f
        /** Of the last leg, in which a ship goes astern into its berth */
        private const val BACKING = 0.55f
        private const val UNITS_GROW_ZOOM = 2f
        private const val UNIT_SPRITE_SCALE = 1.45f
        private const val SPRITE_ASIDE = 0.55f
        private const val MAX_REST_HEADING = 50f
        private const val MIN_BROADSIDE_HEADING = 50f
        private const val MAX_BROADSIDE_HEADING = 75f
        private const val DEFAULT_HEADING = -25f
        private val LABEL_LAYERS = listOf<(WorldTileGroup) -> TileLayer>(
            { it.layerResource }, { it.layerImprovement }, { it.layerYield }, { it.layerMisc }, { it.layerUnitFlag }, { it.layerCityButton }
        )
        private val ALONE = listOf(Vector3())
        /** From the middle of a city, x and z. The gate is at the front; the first that is on dry land is taken. */
        private val GARRISON_POSTS = listOf(Vector2(0f, 0.82f), Vector2(0.45f, 0.74f), Vector2(-0.45f, 0.74f), Vector2(0.78f, 0.40f), Vector2(-0.78f, 0.40f), Vector2(0.85f, -0.05f), Vector2(-0.85f, -0.05f), Vector2(0.55f, -0.70f), Vector2(-0.55f, -0.70f), Vector2(0f, -0.85f))
        /** How much nearer to the town or further from it than usual, where the usual place is narrow */
        private val GARRISON_REACHES = floatArrayOf(1f, 1.08f, 0.94f, 1.16f)
        /** Where people of a garrison have their feet, x and z */
        private val GARRISON_ROOM = floatArrayOf(0f, 0f, -0.22f, 0f, 0.22f, 0f, 0f, 0.14f, 0f, -0.10f, -0.15f, 0.09f, 0.15f, 0.09f)
        private val PLANNED_ARROW = Color(0.55f, 0.80f, 1f, 0.9f)
        private val PAST_ARROW = Color(0.97f, 0.95f, 0.88f, 0.65f)
        private val ATTACK_ARROW = Color(0.90f, 0.20f, 0.15f, 0.9f)
        private const val DUST_SECONDS = 0.5f
        private const val FIRST_ERA_OF_POWDER = 3
        private const val FIRST_ERA_OF_ENGINES = 5
        /** Degrees, of a ship about to go down */
        private const val MAX_LIST = 15f
        private const val SMOKES_BELOW_HEALTH = 55
        private const val CHEER_SECONDS = 1.3f
        /** Moment of the attack clip with the arm raised */
        private const val CHEER_POSE = 0.24f
        private const val FOUNDING_SECONDS = 2.2f
        private const val TRACK_LENGTH = 0.17f
        private const val RUT_LENGTH = 0.09f
        private const val WASH_LENGTH = 0.13f
        private const val MAX_TRACES = 160
        private const val MAX_PUFFS = 90
        /** Patches of white water on top of that: some 50 behind each ship, and fleets sail together */
        private const val MAX_SEA_MARKS = 260
        /** World units a second, half way along a march */
        private const val USUAL_SHIP_SPEED = 2.2f
        private const val PATH_STEP = 0.24f
        /** Compared with what would be right for people of this size: they have to be seen */
        private const val CAMP_SIZE = 1.55f
        private const val WORKS_SIZE = 1.6f
        private const val SMOKE_FROM_DAMAGE = 0.25f
        private const val SHELL_RISE = 1.1f
        private const val INTERCEPTOR_SHOTS = 7
        /** Of a shell's way, how much of it is marked by smoke */
        private const val SHELL_TRAIL = 0.75f
        /** From here on inwards explosions and smoke are in proportion to the towns and units */
        private const val EFFECTS_IN_SCALE_ZOOM = 3.2f
        private const val MAX_SMOKE_HEIGHT = 4.5f
        private const val MAX_EFFECT_SCALE = 2.1f
        private const val LIFE_FROM_ZOOM = 0.80f
        /** Of the tiles that join a city in one turn */
        private const val MOST_CLAIMS = 6
        /** Between the guns of a ship */
        private const val SALVO_SECONDS = 0.13f
        /** Of a broadside under sail: blasts for each third of her guns, and how long after the one before the next third fires */
        private const val GUNS_TOGETHER = 3
        /** The Industrial one: until then it was balls */
        private const val FIRST_ERA_OF_SHELLS = 4
        private const val RIPPLE_SECONDS = 0.13f
        private const val BROADSIDE_SECONDS = 2.2f
        /** Of a machine gun */
        private const val BURST_SHOTS = 8
        private const val BURST_SECONDS = 0.075f
        /** Of aircraft over their base, on top of the height they have in their models */
        private const val PATROL_HEIGHT = 0.95f
        private const val STRIKE_HEIGHT = 0.30f
        /** Closer than this arrows in flight are arrows and not streaks */
        private const val NEAR_ARROWS_ZOOM = 2f
        private val ARROW_SHAFT = Color(0.20f, 0.13f, 0.08f, 1f)
        private val TRACER = Color(1f, 0.85f, 0.45f, 0.95f)
        /** What a city shoots */
        private val VOLLEY = listOf(Vector3(-0.35f, 0f, 0.1f), Vector3(0f, 0f, -0.15f), Vector3(0.35f, 0f, 0.05f))
    }
}
