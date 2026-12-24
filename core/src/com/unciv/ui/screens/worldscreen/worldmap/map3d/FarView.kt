package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.unciv.ui.theme.ThemeStyles
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sqrt

/*
 *  The map seen from so far away that soldiers would be specks: who owns what, where the cities are and where armies gather.
 */

/** For the layer with the banners of cities, which covers all of the map: the banners themselves can be touched while they are there, but never what is
 *  between them, or no tap would reach the ground. @param farness 0 near, 1 from afar, where the names are found by [FarLabels.cityAt] */
fun bannerTouch(farness: Float): Touchable = if (farness < 0.5f) Touchable.childrenOnly else Touchable.disabled

/** How a city's banner gives way to its plate. One comes while the other goes, so that its name can be read all the time. @param change 0 banner, 1 plate */
object NameChange {
    fun bannerAt(change: Float) = 1f - smoothStep(0.4f, 1f, change)
    fun plateAt(change: Float) = smoothStep(0f, 0.6f, change)
}

/** Where the name of a city can go when seen from afar: above it, below, to the right or to the left */
object NamePlaces {
    /** @param last Where it was, or -1 if it had to be left out
     *  @param isFree Whether there is room at a place, and as much more around it
     *  @return the place it has now, or -1. It moves only if it must, or if there is plenty of room above again. */
    inline fun choose(last: Int, isFree: (place: Int, margin: Float) -> Boolean): Int {
        if (last > 0 && isFree(0, ROOM_TO_RETURN)) return 0
        if (last >= 0 && isFree(last, 0f)) return last
        for (place in 0 until COUNT) if (place != last && isFree(place, if (last < 0) ROOM_TO_RETURN else 0f)) return place
        return -1
    }

    /** @param x,y The edge of the city's roofs, in the middle */
    fun set(bounds: Rectangle, place: Int, x: Float, y: Float, width: Float, height: Float) {
        when (place) {
            0 -> bounds.set(x - width / 2, y, width, height)
            1 -> bounds.set(x - width / 2, y - height - BESIDE, width, height)
            2 -> bounds.set(x + BESIDE, y - height * 0.6f, width, height)
            else -> bounds.set(x - width - BESIDE, y - height * 0.6f, width, height)
        }
    }

    fun isWhole(bounds: Rectangle, screen: Rectangle) =
        bounds.x >= screen.x && bounds.y >= screen.y && bounds.x + bounds.width <= screen.x + screen.width && bounds.y + bounds.height <= screen.y + screen.height

    const val COUNT = 4
    const val ROOM_TO_RETURN = 3f
    private const val BESIDE = 9f
}

/** Where the name of a nation can go: about the middle of its land, moved up, down or aside, and smaller if it must be */
object NationPlaces {
    private val SCALES = floatArrayOf(1f, 0.8f, 0.62f)
    private val UP = floatArrayOf(0f, 0.8f, -0.8f, 1.6f, -1.6f)
    private val ACROSS = floatArrayOf(0f, 0.2f, -0.2f, 0.4f, -0.4f)
    val COUNT = SCALES.size * UP.size * ACROSS.size
    fun scaleAt(place: Int) = SCALES[place / (UP.size * ACROSS.size)]
    fun acrossAt(place: Int) = ACROSS[place / UP.size % ACROSS.size]
    fun upAt(place: Int) = UP[place % UP.size]

    /**
     *  @param last Where it was, -1 for nowhere. There it stays as long as it can be read whole, unless there is plenty of room in the middle again.
     *  @param blockers What it must not touch, the first [count] of them
     *  @param taken Gets the place of its letters
     *  @return -1 if there is no room for it anywhere
     */
    fun choose(last: Int, x: Float, y: Float, width: Float, height: Float, blockers: List<Rectangle>, count: Int, screen: Rectangle, taken: Rectangle): Int {
        fun isFree(place: Int, margin: Float): Boolean {
            val scale = scaleAt(place)
            // Above and below the letters there is some room in the font
            taken.set(x + acrossAt(place) * width - width * scale / 2, y + (upAt(place) - 0.36f * scale) * height, width * scale, 0.72f * height * scale)
            if (!NamePlaces.isWhole(taken, screen)) return false
            for (i in 0 until count) {
                val b = blockers[i]
                if (b.x < taken.x + taken.width + margin && b.x + b.width + margin > taken.x && b.y < taken.y + taken.height + margin && b.y + b.height + margin > taken.y) return false
            }
            return true
        }
        if (last != 0 && isFree(0, 8f)) return 0
        if (last >= 0 && isFree(last, 0f)) return last
        for (place in 0 until COUNT) if (isFree(place, 3f)) return place
        return -1
    }
}

/** Units of a nation close to each other, shown as one badge with their number */
object Armies {
    /** @param rank Who speaks for the group: the highest does
     *  @param isAlone Keeps a badge of its own and takes no one in */
    class Member(val nation: String, val x: Float, val z: Float, val rank: Int, val isAlone: Boolean = false)

    /**
     *  Finds groups by where they are on the map and not on the screen, so that they stay the same while it moves.
     *  @param reach How far from the badge the members of its group may be
     *  @param wrapWidth See [HexGrid3D.wrapWidth]
     *  @return for each member the one whose badge stands for it, maybe its own
     */
    fun leaders(members: List<Member>, reach: Float, wrapWidth: Float): IntArray {
        val result = IntArray(members.size) { it }
        val heads = ArrayList<Int>()
        for (i in members.indices.sortedByDescending { members[it].rank }) {
            val member = members[i]
            if (member.isAlone) continue
            var nearest = -1
            var least = reach * reach
            for (head in heads) {
                val other = members[head]
                if (other.nation != member.nation) continue
                var dx = abs(other.x - member.x)
                if (wrapWidth > 0f) dx = min(dx, abs(wrapWidth - dx))
                val dz = other.z - member.z
                val distance = dx * dx + dz * dz
                if (distance > least) continue
                least = distance
                nearest = head
            }
            if (nearest >= 0) result[i] = nearest else heads.add(i)
        }
        return result
    }

    /** Groups change in steps while zooming, not all the time. @return the distance to use for [leaders] */
    fun reachAt(zoom: Float): Float {
        val step = ceil(ln(zoom) / ln(STEP))
        return REACH / (Map3DView.MAP_UNITS_PER_WORLD_UNIT * STEP.pow(step))
    }

    private const val STEP = 1.18f
    /** On the screen, in view units: a little more than two badges */
    private const val REACH = 66f
}

/** The land of a nation that lies together, for writing its name across it */
internal class Realm(val nation: String, val x: Float, val z: Float, val width: Float) {
    companion object {
        /** @param ownerOf Whose a tile is as far as the player knows, `null` for nobody
         *  @return the largest piece of each nation's land */
        fun find(grid: HexGrid3D, ownerOf: (tile: Int) -> String?): List<Realm> {
            val largest = LinkedHashMap<String, IntArray>()
            val isSeen = BooleanArray(grid.size)
            val queue = IntArray(grid.size)
            for (start in 0 until grid.size) {
                val owner = if (isSeen[start]) continue else ownerOf(start) ?: continue
                var end = 1
                queue[0] = start
                isSeen[start] = true
                var next = 0
                while (next < end) {
                    val tile = queue[next++]
                    for (k in 0 until 6) {
                        val neighbor = grid.neighbors[tile * 6 + k]
                        if (neighbor < 0 || isSeen[neighbor] || ownerOf(neighbor) != owner) continue
                        isSeen[neighbor] = true
                        queue[end++] = neighbor
                    }
                }
                if (end > (largest[owner]?.size ?: MIN_TILES)) largest[owner] = queue.copyOf(end)
            }
            return largest.map { (nation, tiles) ->
                val first = grid.x[tiles[0]]
                fun x(tile: Int) = grid.wrapNear(grid.x[tile], first)
                val middleX = tiles.sumOf { x(it).toDouble() }.toFloat() / tiles.size
                val middleZ = tiles.sumOf { grid.z[it].toDouble() }.toFloat() / tiles.size
                val spread = sqrt(tiles.sumOf { ((x(it) - middleX) * (x(it) - middleX)).toDouble() }.toFloat() / tiles.size)
                Realm(nation, middleX, middleZ, spread * 3.2f)
            }
        }

        /** Less is for its cities to tell */
        private const val MIN_TILES = 24
    }
}

/**
 *  Names of cities and nations and the numbers of the armies, drawn over the map from afar in place of the banners.
 *  Positions are in view units, from the lower left. Everything that can be is kept from one frame to the next.
 */
internal class FarLabels : Group() {
    private class City(val key: String, name: String, val outer: Color, val inner: Color, val isCapital: Boolean, val isOwn: Boolean, var population: Int) {
        val label: Label = name.toLabel(inner, CITY_FONT_SIZE, hideIcons = true).apply { pack() }
        val plate: Drawable = BaseScreen.skinStrings.getUiBackground("", BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, outer)
        val rim: Drawable = BaseScreen.skinStrings.getUiBackground("", BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, inner)
        val width = label.width + 2 * PAD + (if (isCapital) STAR else 0f)
        var health = 1f
        val at = Vector2()
        val bounds = Rectangle()
        var rank = 0
        /** Those that were there in the last frame stay, or names would come and go as the map moves */
        var isShown = false
        /** Not drawn, but its place stays its own */
        var isAway = false
        /** One of [NamePlaces] */
        var place = 0
    }
    private class Nation(val realm: Realm, text: String, color: Color) {
        val at = Vector2()
        val label: Label = text.toLabel(color, NATION_FONT_SIZE).apply { pack() }
        val shade: Label = text.toLabel(SHADE, NATION_FONT_SIZE).apply { pack() }
        val fullWidth = label.width
        val fullHeight = label.height
        /** One of [NationPlaces], -1 where it could not be read whole */
        var place = 0
    }

    private val cities = HashMap<Int, City>()
    private val inView = ArrayList<City>()
    private val inViewTiles = ArrayList<Int>()
    private var nations: List<Nation> = emptyList()
    private val counts = HashMap<Int, Label>()
    private val pill = BaseScreen.skinStrings.getUiBackground("", BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, PILL)
    private val star = ImageGetter.getDrawable("OtherIcons/Star")
    private val dot = ImageGetter.getCircleDrawable()
    private val white = ImageGetter.getWhiteDotDrawable()
    private val aircraft = ImageGetter.getDrawable("OtherIcons/Aircraft")
    private val frame = BaseScreen.skinStrings.getUiBackground("", BaseScreen.skinStrings.roundedEdgeRectangleSmallShape, Color.WHITE)

    /** Tiles of the cities the selected aircraft can move to: framed, with an aircraft on them */
    var marked: Set<Int> = emptySet()

    private var armyCount = 0
    private var armyX = FloatArray(32)
    private var armyY = FloatArray(32)
    private var armySize = IntArray(32)
    private var armyOuter = arrayOfNulls<Color>(32)
    private var armyInner = arrayOfNulls<Color>(32)
    private var armyRadius = 0f

    /** 0 while the banners are there, 1 when these have replaced them */
    var strength = 0f
    /** Of the names of nations, which come later */
    var nationStrength = 0f
    private var unitsPerWorldUnit = 1f

    /** What lies below the badges: the names of nations, written across the land, and a disc for each badge */
    val lowerLayer: Group = object : Group() {
        override fun draw(batch: Batch, parentAlpha: Float) {
            applyTransform(batch, computeTransform())
            drawNations(batch, parentAlpha)
            drawDiscs(batch, parentAlpha * strength)
            resetTransform(batch)
        }
    }.apply { touchable = Touchable.disabled }

    init {
        touchable = Touchable.disabled
    }

    /** Call when the game has changed, for every city the player knows. @param health 0 to 1 */
    fun setCity(tile: Int, name: String, nation: String, outer: Color, inner: Color, isCapital: Boolean, isOwn: Boolean, population: Int, health: Float) {
        val key = "$name/$nation/$isCapital/$isOwn"
        val city = cities[tile]?.takeIf { it.key == key } ?: City(key, name, outer, inner, isCapital, isOwn, population).also { cities[tile] = it }
        city.population = population
        city.health = health
    }

    fun removeCity(tile: Int) {
        if (cities.isNotEmpty()) cities.remove(tile)
    }

    /** @param colorOf How a nation is painted on this map */
    fun setRealms(realms: List<Realm>, colorOf: (nation: String) -> Color) {
        nations = realms.sortedByDescending { it.width }.map { realm -> Nation(realm, realm.nation.tr(hideIcons = true).uppercase().toList().joinToString(" "), colorOf(realm.nation).cpy().lerp(Color.WHITE, 0.72f)) }
    }

    fun begin() {
        inView.clear()
        inViewTiles.clear()
        armyCount = 0
    }

    /** @param x,y Where the lower edge of its name rests, in the middle */
    fun placeCity(tile: Int, x: Float, y: Float, isAway: Boolean = false) {
        val city = cities[tile] ?: return
        city.isAway = isAway
        city.at.set(x, y)
        city.bounds.set(x - city.width / 2, y, city.width, HEIGHT)
        inView.add(city)
        inViewTiles.add(tile)
    }

    /** Drops names that would cover others: capitals stay, then the player's own cities, then the large ones. @param taken gets the places of those that are left
     *  @param buttons No name goes under them
     *  @param screen Nor beyond it: a name is there whole or not at all */
    fun arrange(taken: MutableList<Rectangle>, buttons: List<Rectangle>, screen: Rectangle) {
        this.buttons = buttons
        this.screen.set(screen)
        for ((index, city) in inView.withIndex()) city.rank = (if (inViewTiles[index] in marked) 1000 else 0) +
            (if (city.isOwn) 200 else 0) + (if (city.isCapital) 100 else 0) + city.population + (if (city.isShown) 25 else 0)
        for (i in inView.indices) {
            // The best of those left. There are few, and sorting would need another list for the tiles.
            var best = i
            for (j in i + 1 until inView.size) if (inView[j].rank > inView[best].rank) best = j
            if (best != i) {
                val city = inView[best]
                inView[best] = inView[i]
                inView[i] = city
                val tile = inViewTiles[best]
                inViewTiles[best] = inViewTiles[i]
                inViewTiles[i] = tile
            }
            val city = inView[i]
            city.place = NamePlaces.choose(city.place) { place, margin ->
                NamePlaces.set(city.bounds, place, city.at.x, city.at.y, city.width, HEIGHT)
                isFree(i, city.bounds, margin)
            }
            city.isShown = city.place >= 0
            NamePlaces.set(city.bounds, max(0, city.place), city.at.x, city.at.y, city.width, HEIGHT)
            if (city.isShown) taken.add(city.bounds)
        }
    }

    private var buttons: List<Rectangle> = emptyList()
    private val screen = Rectangle()

    /** Of the names that matter more than number [i], and of buttons */
    private fun isFree(i: Int, bounds: Rectangle, margin: Float): Boolean {
        if (!NamePlaces.isWhole(bounds, screen)) return false
        for (k in buttons.indices) if (buttons[k].overlaps(bounds)) return false
        for (k in 0 until i) {
            val other = inView[k]
            if (other.isShown && bounds.x < other.bounds.x + other.bounds.width + margin && bounds.x + bounds.width + margin > other.bounds.x &&
                bounds.y < other.bounds.y + other.bounds.height + margin && bounds.y + bounds.height + margin > other.bounds.y) return false
        }
        return true
    }

    private fun scaleOf(nation: Nation) = (nation.realm.width * unitsPerWorldUnit * 0.80f / nation.fullWidth).coerceIn(0.42f, 1.15f)

    /** Names of nations make way for everything else. Call after all of that has its place. */
    fun placeNationNames() {
        if (nationStrength <= 0f) return
        blockerCount = 0
        for (button in buttons) block(button.x, button.y, button.width, button.height)
        for (city in inView) if (city.isShown) {
            val bar = if (city.health < 1f) 8f else 0f // below the name
            block(city.bounds.x, city.bounds.y - bar, city.bounds.width, city.bounds.height + bar)
        }
        for (i in 0 until armyCount) {
            val around = armyRadius + 3f
            block(armyX[i] - around, armyY[i] - around, 2 * around + (if (armySize[i] > 1) armyRadius * 0.8f else 0f), 2 * around)
        }
        // Large ones first, and none across another
        for (nation in nations) {
            val scale = scaleOf(nation)
            val width = nation.fullWidth * scale
            val height = nation.fullHeight * scale
            if (nation.at.x < -width || nation.at.x > screen.x + screen.width + width) {
                nation.place = -1
                continue
            }
            nation.place = NationPlaces.choose(nation.place, nation.at.x, nation.at.y, width, height, blockers, blockerCount, screen, taken)
            if (nation.place >= 0) block(taken.x, taken.y, taken.width, taken.height)
        }
    }

    private val taken = Rectangle()
    private val blockers = ArrayList<Rectangle>()
    private var blockerCount = 0
    private fun block(x: Float, y: Float, width: Float, height: Float) {
        if (blockerCount == blockers.size) blockers.add(Rectangle())
        blockers[blockerCount++].set(x, y, width, height)
    }

    /** @param x,y Middle of the badge of its leader
     *  @param radius Of that badge */
    fun addArmy(size: Int, x: Float, y: Float, radius: Float, outer: Color, inner: Color) {
        if (armyCount == armyX.size) {
            armyX = armyX.copyOf(armyCount * 2)
            armyY = armyY.copyOf(armyCount * 2)
            armySize = armySize.copyOf(armyCount * 2)
            armyOuter = armyOuter.copyOf(armyCount * 2)
            armyInner = armyInner.copyOf(armyCount * 2)
        }
        armyRadius = radius
        armyOuter[armyCount] = outer
        armyInner[armyCount] = inner
        armyX[armyCount] = x
        armyY[armyCount] = y
        armySize[armyCount++] = size
    }

    /** Tile of the city whose name or mark is under this point, or -1. @param isExact Only the plate itself, without the room for the finger around it */
    fun cityAt(x: Float, y: Float, isExact: Boolean = false): Int {
        for (i in inView.indices) {
            val city = inView[i]
            val isHit = if (isExact) city.isShown && city.bounds.contains(x, y) else if (city.isShown) city.bounds.let { x > it.x - 6f && x < it.x + it.width + 6f && y > it.y - 8f && y < it.y + it.height + 8f }
                else Vector2.dst2(x, y, city.at.x, city.at.y) < 15f * 15f
            if (isHit) return inViewTiles[i]
        }
        return -1
    }

    /** @param project Gives the place of a nation's middle on the screen */
    fun placeNations(unitsPerWorldUnit: Float, project: (Realm, Vector2) -> Unit) {
        this.unitsPerWorldUnit = unitsPerWorldUnit
        for (nation in nations) project(nation.realm, nation.at)
    }

    private fun drawNations(batch: Batch, parentAlpha: Float) {
        if (nationStrength <= 0f) return
        for (nation in nations) {
            if (nation.place < 0) continue
            val scale = scaleOf(nation) * NationPlaces.scaleAt(nation.place)
            val left = nation.at.x + NationPlaces.acrossAt(nation.place) * nation.fullWidth * scaleOf(nation) - nation.fullWidth * scale / 2
            val bottom = nation.at.y + NationPlaces.upAt(nation.place) * nation.fullHeight * scaleOf(nation) - nation.fullHeight * scale / 2
            write(batch, nation.shade, scale, left + 1.5f, bottom - 1.5f, nationStrength * parentAlpha * 0.75f)
            write(batch, nation.label, scale, left, bottom, nationStrength * parentAlpha)
        }
    }

    private fun write(batch: Batch, label: Label, scale: Float, x: Float, y: Float, alpha: Float) {
        val wanted = scale * NATION_FONT_SIZE / FULL_FONT_SIZE
        if (abs(label.fontScaleX - wanted) > 0.001f) {
            label.setFontScale(wanted)
            label.pack()
        }
        label.setPosition(x, y)
        label.draw(batch, alpha)
    }

    /** What lies under something would shine through while that is still half transparent, so it comes last */
    private fun rimAt(alpha: Float) = alpha * alpha * alpha * alpha

    override fun draw(batch: Batch, parentAlpha: Float) {
        val alpha = strength * parentAlpha
        if (alpha <= 0f) return
        applyTransform(batch, computeTransform())
        // Under the names, whose first letters they would hide
        for (i in 0 until armyCount) {
            val size = armySize[i]
            if (size < 2) continue
            val left = armyX[i] + armyRadius * 0.55f
            val bottom = armyY[i] - armyRadius * 1.15f
            val label = counts.getOrPut(size) { size.tr().toLabel(Color.WHITE, COUNT_FONT_SIZE).apply { pack() } }
            val width = max(label.width + 8f, 17f)
            batch.setColor(1f, 1f, 1f, alpha)
            pill.draw(batch, left, bottom, width, 17f)
            label.setPosition(left + (width - label.width) / 2, bottom + (17f - label.height) / 2)
            label.draw(batch, alpha)
        }
        // The most important ones last
        for (i in inView.indices.reversed()) {
            val city = inView[i]
            if (city.isAway) continue
            val isMarked = inViewTiles[i] in marked
            if (!city.isShown) {
                if (isMarked) drawAircraftBadge(batch, alpha, city.at.x, city.at.y)
                else {
                    paint(batch, dot, city.inner, alpha, city.at.x - 6f, city.at.y - 6f, 12f, 12f)
                    paint(batch, dot, city.outer, alpha, city.at.x - 4f, city.at.y - 4f, 8f, 8f)
                }
                continue
            }
            val b = city.bounds
            if (isMarked) {
                paint(batch, frame, ThemeStyles.rebaseColor, alpha * 0.45f, b.x - 9f, b.y - 9f, b.width + 18f, b.height + 18f)
                paint(batch, frame, ThemeStyles.rebaseColor, alpha, b.x - 5f, b.y - 5f, b.width + 10f, b.height + 10f)
            }
            batch.setColor(1f, 1f, 1f, rimAt(alpha))
            city.rim.draw(batch, b.x - 1.5f, b.y - 1.5f, b.width + 3f, b.height + 3f)
            batch.setColor(1f, 1f, 1f, alpha)
            city.plate.draw(batch, b.x, b.y, b.width, b.height)
            var x = b.x + PAD
            if (city.isCapital) {
                paint(batch, star, city.inner, alpha, x, b.y + (b.height - STAR + 3f) / 2, STAR - 3f, STAR - 3f)
                x += STAR
            }
            city.label.setPosition(x, b.y + (b.height - city.label.height) / 2)
            city.label.draw(batch, alpha)
            if (city.health < 1f) {
                paint(batch, white, SHADE, alpha, b.x, b.y - 7f, b.width, 5f)
                paint(batch, white, if (city.health > 0.5f) HEALTHY else HURT, alpha, b.x + 1f, b.y - 6f, (b.width - 2f) * city.health, 3f)
            }
            if (isMarked) drawAircraftBadge(batch, alpha, b.x - 2f, b.y + b.height + 2f)
        }
        batch.color = Color.WHITE
        resetTransform(batch)
    }

    private fun drawAircraftBadge(batch: Batch, alpha: Float, x: Float, y: Float) {
        paint(batch, dot, SHADE, alpha, x - 13f, y - 13f, 26f, 26f)
        paint(batch, dot, ThemeStyles.rebaseColor, alpha, x - 11.5f, y - 11.5f, 23f, 23f)
        paint(batch, aircraft, SHADE, alpha, x - 8f, y - 8f, 16f, 16f)
    }

    /** Badges are half transparent once their unit has moved, and on land of their own colour they would be lost */
    private fun drawDiscs(batch: Batch, alpha: Float) {
        if (alpha <= 0f) return
        for (i in 0 until armyCount) {
            fun disc(color: Color, radius: Float, alpha: Float) = paint(batch, dot, color, alpha, armyX[i] - radius, armyY[i] - radius, 2 * radius, 2 * radius)
            disc(SHADE, armyRadius + 3f, rimAt(alpha))
            disc(armyInner[i]!!, armyRadius + 1.5f, rimAt(alpha))
            disc(armyOuter[i]!!, armyRadius - 0.5f, alpha)
        }
        batch.color = Color.WHITE
    }

    private fun paint(batch: Batch, drawable: Drawable, color: Color, alpha: Float, x: Float, y: Float, width: Float, height: Float) {
        batch.setColor(color.r, color.g, color.b, color.a * alpha)
        drawable.draw(batch, x, y, width, height)
    }

    companion object {
        private const val CITY_FONT_SIZE = 17
        private const val NATION_FONT_SIZE = 44
        private const val COUNT_FONT_SIZE = 14
        private const val FULL_FONT_SIZE = com.unciv.ui.components.fonts.Fonts.ORIGINAL_FONT_SIZE
        private const val HEIGHT = 23f
        private const val PAD = 7f
        private const val STAR = 17f
        private val PILL = Color(0.06f, 0.07f, 0.10f, 0.92f)
        private val SHADE = Color(0.05f, 0.05f, 0.06f, 0.85f)
        private val HEALTHY = Color(0.35f, 0.85f, 0.30f, 1f)
        private val HURT = Color(0.95f, 0.30f, 0.20f, 1f)
    }
}
