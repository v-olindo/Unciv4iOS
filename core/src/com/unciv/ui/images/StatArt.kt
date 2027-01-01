package com.unciv.ui.images

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.badlogic.gdx.scenes.scene2d.utils.TextureRegionDrawable
import com.badlogic.gdx.utils.Scaling
import com.unciv.UncivGame
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toGroup
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.math.roundToInt

/**
 *  The modelled icons of gold, science, happiness and the like, see docs/ios-port/Stat-icons.md.
 *
 *  They take the place of upstream's flat ones under the same names, so nothing that shows one needs to know. A mod's own pictures are loaded later and win.
 */
object StatArt {
    private const val ART = "StatArt/"
    private const val SIGN_ART = "SignArt/"
    private const val TEXT_ART = "TextArt/"
    private const val MARKER_ART = "MapMarkers/Art "
    private val smallerSizes = listOf(72, 44)

    val isOn get() = !UncivGame.Current.settings.classicStatIcons

    /** By the path of the flat icon it stands for. Those are mostly black or white and get tinted by whoever shows them, so they cannot simply be exchanged. */
    private val painted = HashMap<String, TextureRegionDrawable>()
    /** What the flat ones were before mods were loaded */
    private val replaced = HashMap<String, TextureRegionDrawable?>()

    /** To be called with the game's own pictures, before those of mods are added */
    internal fun install(drawables: HashMap<String, TextureRegionDrawable>) {
        painted.clear()
        replaced.clear()
        if (!isOn) return
        for ((name, art) in drawables.toList()) {
            if (name.startsWith(TEXT_ART)) {
                val inText = "EmojiIcons/" + name.removePrefix(TEXT_ART)
                if (inText in drawables) drawables[inText] = art
            } else if (name.startsWith(MARKER_ART)) {
                drawables["MapMarkers/" + name.removePrefix(MARKER_ART)] = art
            } else if (name.startsWith(ART) && smallerSizes.none { name.endsWith(" $it") }) {
                val stat = name.removePrefix(ART)
                val drawable = sized(drawables, name, drawables[TEXT_ART + stat]?.region)
                drawables["StatIcons/$stat"] = drawable
                // A city that turns its production into science, gold, ...
                if ("OtherIcons/Convert$stat" in drawables) drawables["OtherIcons/Convert$stat"] = drawable
            }
        }
        for ((path, name) in signs) paint(drawables, path, find(drawables, name) ?: continue)
        // Improvements have the names they have in the rules
        for (path in drawables.keys.toList()) if (path.startsWith("ImprovementIcons/") && path !in painted)
            paint(drawables, path, find(drawables, path.removePrefix("ImprovementIcons/")) ?: continue)
        for (path in drawables.keys.toList()) if (path.startsWith("ResourceIcons/")) {
            val marker = drawables["MapMarkers/" + path.removePrefix("ResourceIcons/")]?.region ?: continue
            paint(drawables, path, SizedDrawable(arrayOf(seal(marker)), null))
        }
    }

    private fun find(drawables: HashMap<String, TextureRegionDrawable>, name: String): SizedDrawable? = when {
        SIGN_ART + name in drawables -> sized(drawables, SIGN_ART + name, null)
        else -> drawables["StatIcons/$name"] as? SizedDrawable ?: drawables[TEXT_ART + name]?.let { SizedDrawable(arrayOf(it.region), null) }
    }

    private fun sized(drawables: HashMap<String, TextureRegionDrawable>, name: String, inText: TextureRegion?): SizedDrawable {
        val regions = listOf(drawables[name]!!.region) + smallerSizes.mapNotNull { drawables["$name $it"]?.region }
        return SizedDrawable(regions.toTypedArray(), inText)
    }

    private fun paint(drawables: HashMap<String, TextureRegionDrawable>, path: String, drawable: SizedDrawable) {
        painted[path] = drawable
        replaced[path] = drawables[path]
        // [Portrait] looks there first, and leaves the colours alone
        for (type in portraitTypes) if (path.startsWith("${type}Icons/")) drawables[path.replace("Icons/", "Portraits/")] = drawable
    }

    private val portraitTypes = listOf("UnitAction", "Improvement", "Resource")

    /** To be called once mods are loaded: where one brings its own icon, that is the one to show */
    internal fun yieldToMods(drawables: HashMap<String, TextureRegionDrawable>) {
        for ((path, before) in replaced) {
            if (drawables[path] === before) continue
            val drawable = painted.remove(path)
            val portrait = path.replace("Icons/", "Portraits/")
            if (drawables[portrait] === drawable) drawables.remove(portrait)
        }
    }

    /** @return the modelled icon that stands for the flat one at [path], in its own colours, if there is one */
    fun painted(path: String?): Image? = painted[path]?.let { ImageWithCustomSize(it) }

    /** [painted], or else the flat one in [color] */
    fun paintedOr(path: String, color: Color): Image = painted(path) ?: ImageGetter.getImage(path, color)

    /** Whether it needs no disc behind it */
    fun isPainted(drawable: Drawable?) = drawable is SizedDrawable

    /** The flat icons with other names than the modelled ones, or that share one */
    val signs = mapOf(
        "UnitActionIcons/Promote" to "Promote",
        "UnitActionIcons/Upgrade" to "Upgrade",
        "UnitActionIcons/Transform" to "Upgrade",
        "UnitActionIcons/Explore" to "Explore",
        "UnitActionIcons/Fortify" to "Fortify",
        "UnitActionIcons/FortifyUntilHealed" to "Heal",
        "UnitActionIcons/Guard" to "Strength",
        "UnitActionIcons/Sleep" to "Sleep",
        "UnitActionIcons/FoundCity" to "FoundCity",
        "UnitActionIcons/Skip" to "Skip",
        "UnitActionIcons/ShowMore" to "More",
        "UnitActionIcons/MoveTo" to "Movement",
        "UnitActionIcons/Automate" to "Automate",
        "UnitActionIcons/Stop" to "Stop",
        "UnitActionIcons/StopMove" to "Stop",
        "UnitActionIcons/StopEscort" to "Stop",
        "UnitActionIcons/Escort" to "CityConnection",
        "UnitActionIcons/Swap" to "Acquire",
        "UnitActionIcons/RoadConnection" to "RoadConnection",
        "UnitActionIcons/ConstructImprovement" to "Build",
        "UnitActionIcons/Repair" to "Repair",
        "UnitActionIcons/Pillage" to "Pillage",
        "UnitActionIcons/DisbandUnit" to "Death",
        "UnitActionIcons/Paradrop" to "Paradrop",
        "UnitActionIcons/AirSweep" to "InterceptRange",
        "UnitActionIcons/SetUp" to "SetUp",
        "UnitActionIcons/HurryResearch" to "Science",
        "UnitActionIcons/HurryPolicy" to "Culture",
        "UnitActionIcons/HurryConstruction" to "Production",
        "UnitActionIcons/StartGoldenAge" to "GoldenAge",
        "UnitActionIcons/ConductTradeMission" to "Great Merchant",
        "UnitActionIcons/FoundReligion" to "Faith",
        "UnitActionIcons/EnhanceReligion" to "Faith",
        "UnitActionIcons/RemoveHeresy" to "Fire",
        "UnitActionIcons/Present" to "Present",
        "UnitActionIcons/Star" to "Star",
        "UnitActionIcons/AddInCapital" to "AddInCapital",
        "OtherIcons/Pillage" to "War",
        "OtherIcons/War" to "War",
        "OtherIcons/Diplomacy" to "Diplomacy",
        "OtherIcons/DiplomacyW" to "Diplomacy",
        "OtherIcons/DisbandUnit" to "Death",
        "OtherIcons/CrosshairB" to "Range",
        "OtherIcons/CityState" to "CityState",
        "OtherIcons/Cities" to "Cities",
        "OtherIcons/Swap" to "Acquire",
        "OtherIcons/Improvements" to "Build",
        "OtherIcons/Shield" to "Strength",
        "OtherIcons/Resources" to "Trading post",
        "OtherIcons/Question" to "Question",
        "OtherIcons/Quest" to "Quest",
        "OtherIcons/Spy" to "Spy",
        "OtherIcons/Spy_White" to "Spy",
        "OtherIcons/Espionage" to "Spy",
        "OtherIcons/Fire" to "Fire",
        "OtherIcons/Terrains" to "Terrains",
        "OtherIcons/Policies" to "Policies",
        "OtherIcons/Search" to "Lens",
        "OtherIcons/Undo" to "Undo",
        "OtherIcons/Present" to "Present",
        "OtherIcons/Star" to "Star",
        "OtherIcons/WLTKD" to "Crown",
        "OtherIcons/ExclamationMark" to "Warning",
        "NotificationIcons/PickTech" to "Science",
        "NotificationIcons/PickPolicy" to "Culture",
        "NotificationIcons/PickConstruction" to "Production",
        "NotificationIcons/FoundPantheon" to "Faith",
        "NotificationIcons/FoundReligion" to "Faith",
        "NotificationIcons/EnhanceReligion" to "Faith",
        "NotificationIcons/ReformReligion" to "Faith",
        "NotificationIcons/MoveSpies" to "Spy",
        "ImprovementIcons/Ancient ruins" to "Ruins",
        "ImprovementIcons/City ruins" to "Ruins",
        "ImprovementIcons/Barbarian encampment" to "Barbarians",
        "ImprovementIcons/City center" to "Cities",
        "ImprovementIcons/Remove Jungle" to "Remove Forest",
        "ImprovementIcons/Remove Railroad" to "Remove Road",
        "ImprovementIcons/Remove Fallout" to "Remove Marsh",
        "ImprovementIcons/Cancel improvement order" to "Stop",
        "ImprovementIcons/Pillaged" to "Fire",
    )

    /** Whether a character in text would be drawn with one of these pictures, and not with one of upstream or of a mod */
    fun isPainted(textureName: String): Boolean {
        val shown = ImageGetter.getTextRegion(textureName)
        val art = ImageGetter.getDrawableOrNull(TEXT_ART + textureName.substringAfter('/'))
        return art != null && art.region === shown
    }

    /** What stands for the mood of an empire. The flat icons only know happy and unhappy. */
    fun happinessIcon(happiness: Int, isGoldenAge: Boolean): String {
        val icon = when {
            happiness < VERY_UNHAPPY -> "VeryUnhappy"
            happiness < 0 -> "Malcontent"
            isGoldenAge -> "GoldenAge"
            happiness == 0 -> "Content"
            else -> "Happiness"
        }
        return if (ImageGetter.imageExists("StatIcons/$icon")) icon else if (happiness < 0) "Malcontent" else "Happiness"
    }

    /** The same limit as in the rules: below it units fight worse and cities stop growing */
    private const val VERY_UNHAPPY = -10

    /** A resource for the top bar: the seal that marks it on the 3D map, without its post */
    fun resource(name: String, size: Float): Actor {
        val seal = painted["ResourceIcons/$name"] ?: return ImageGetter.getResourcePortrait(name, size)
        return Image(seal, Scaling.fit).apply { setSize(size, size) }
    }

    private fun seal(marker: TextureRegion) = TextureRegion(marker, 0, 0, marker.regionWidth, (marker.regionWidth * SEAL_SHAPE).toInt())

    /** Height of the seal in widths, see tools/markers3d/tokens.py */
    private const val SEAL_SHAPE = 0.9f

    /** For what needs the player's attention */
    fun warning(): Image =
        if (ImageGetter.imageExists("StatIcons/Warning")) ImageGetter.getStatIcon("Warning")
        else ImageGetter.getImage("OtherIcons/ExclamationMark").apply { color = Color.FIREBRICK }

    /** An icon on the land: the flat ones need a dark disc behind them, the modelled ones have an outline */
    fun onLand(statName: String, size: Float, circle: String = ImageGetter.circleLocation, circleAlpha: Float = 1f): Actor {
        val icon = ImageGetter.getStatIcon(statName)
        if ((icon.drawable as? TextureRegionDrawable) is SizedDrawable) return icon.toGroup(size).apply { isTransform = false }
        return icon.surroundWithCircle(size, circleImageLocation = circle)
            .apply { this.circle.color = ImageGetter.CHARCOAL.cpy().apply { a = circleAlpha } }
    }

    /**
     *  The same thing drawn for several sizes: the smaller ones have less detail and bolder edges, and are shown pixel for pixel where possible.
     *  @param regions from large to small
     */
    internal class SizedDrawable(private val regions: Array<TextureRegion>, val inText: TextureRegion?) : TextureRegionDrawable(regions[0]) {
        private fun regionFor(pixels: Float): TextureRegion {
            for (i in regions.indices.reversed()) if (regions[i].regionWidth * 1.1f >= pixels) return regions[i]
            return regions[0]
        }

        override fun draw(batch: Batch, x: Float, y: Float, width: Float, height: Float) {
            val view = batch.projectionMatrix.`val`
            val transform = batch.transformMatrix.`val`
            val halfScreen = Gdx.graphics.backBufferWidth / 2f
            val scale = view[Matrix4.M00] * hypot(transform[Matrix4.M00], transform[Matrix4.M10]) * halfScreen
            val pixels = width * scale
            val region = regionFor(pixels)
            val size = region.regionWidth.toFloat()
            // In a turned or stretched group there are no pixels to meet
            if (pixels < 1f || abs(pixels / size - 1f) > 0.07f || transform[Matrix4.M10] != 0f || width != height)
                return batch.draw(region, x, y, width, height)
            val scaleY = view[Matrix4.M11] * transform[Matrix4.M11] * Gdx.graphics.backBufferHeight / 2f
            if (abs(scaleY / scale - 1f) > 0.01f) return batch.draw(region, x, y, width, height)
            val snapped = size / scale
            batch.draw(region, onPixel(x + (width - snapped) / 2, scale, transform[Matrix4.M03] / transform[Matrix4.M00]),
                onPixel(y + (height - snapped) / 2, scale, transform[Matrix4.M13] / transform[Matrix4.M11]), snapped, snapped)
        }

        /** The interface's camera has a corner of the screen at a whole pixel, so only the distance from there counts */
        private fun onPixel(position: Float, scale: Float, shift: Float) = ((position + shift) * scale).roundToInt() / scale - shift

        override fun draw(batch: Batch, x: Float, y: Float, originX: Float, originY: Float, width: Float, height: Float, scaleX: Float, scaleY: Float, rotation: Float) =
            batch.draw(regionFor(width * scaleX * batch.projectionMatrix.`val`[Matrix4.M00] * batch.transformMatrix.`val`[Matrix4.M00] * Gdx.graphics.backBufferWidth / 2f),
                x, y, originX, originY, width, height, scaleX, scaleY, rotation)
    }
}
