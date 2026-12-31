package com.unciv.ui.images

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.ui.Image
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
    private const val TEXT_ART = "TextArt/"
    private const val MARKER_ART = "MapMarkers/Art "
    private val smallerSizes = intArrayOf(72, 44)

    val isOn get() = !UncivGame.Current.settings.classicStatIcons

    /** To be called with the game's own pictures, before those of mods are added */
    internal fun install(drawables: HashMap<String, TextureRegionDrawable>) {
        if (!isOn) return
        for ((name, art) in drawables.toList()) {
            if (name.startsWith(TEXT_ART)) {
                val inText = "EmojiIcons/" + name.removePrefix(TEXT_ART)
                if (inText in drawables) drawables[inText] = art
            } else if (name.startsWith(MARKER_ART)) {
                drawables["MapMarkers/" + name.removePrefix(MARKER_ART)] = art
            } else if (name.startsWith(ART) && smallerSizes.none { name.endsWith(" $it") }) {
                val stat = name.removePrefix(ART)
                val regions = listOf(art.region) + smallerSizes.toList().mapNotNull { drawables["$name $it"]?.region }
                val drawable = SizedDrawable(regions.toTypedArray(), drawables[TEXT_ART + stat]?.region)
                drawables["StatIcons/$stat"] = drawable
                // A city that turns its production into science, gold, ...
                if ("OtherIcons/Convert$stat" in drawables) drawables["OtherIcons/Convert$stat"] = drawable
            }
        }
    }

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
        val marker = if (isOn) ImageGetter.getDrawableOrNull("MapMarkers/$name")?.region else null
        if (marker == null) return ImageGetter.getResourcePortrait(name, size)
        val seal = TextureRegion(marker, 0, 0, marker.regionWidth, (marker.regionWidth * SEAL_SHAPE).toInt())
        return Image(TextureRegionDrawable(seal), Scaling.fit).apply { setSize(size, size) }
    }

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
            batch.draw(region, onPixel(x + (width - snapped) / 2, scale, transform[Matrix4.M03]),
                onPixel(y + (height - snapped) / 2, scale, transform[Matrix4.M13]), snapped, snapped)
        }

        /** The interface's camera has a corner of the screen at a whole pixel, so only the distance from there counts */
        private fun onPixel(position: Float, scale: Float, shift: Float) = ((position + shift) * scale).roundToInt() / scale - shift

        override fun draw(batch: Batch, x: Float, y: Float, originX: Float, originY: Float, width: Float, height: Float, scaleX: Float, scaleY: Float, rotation: Float) =
            batch.draw(regionFor(width * scaleX * batch.projectionMatrix.`val`[Matrix4.M00] * batch.transformMatrix.`val`[Matrix4.M00] * Gdx.graphics.backBufferWidth / 2f),
                x, y, originX, originY, width, height, scaleX, scaleY, rotation)
    }
}
