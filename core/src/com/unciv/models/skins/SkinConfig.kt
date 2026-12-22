package com.unciv.models.skins

import com.badlogic.gdx.graphics.Color
import com.unciv.Constants

class SkinConfig(initialCapacity: Int) {
    var baseColor: Color = Color(0x004085bf)
    var clearColor: Color = Color(0x000033ff)
    var defaultVariantTint: Color? = null
    var fallbackSkin: String? = Constants.defaultFallbackSkin
    var skinVariants: HashMap<String, SkinElement> = HashMap(initialCapacity)

    /** Size of this skin's nine-patches on screen, in stage units per pixel. 0.5 means they are drawn at twice the resolution. */
    var imageScale: Float = 1f
    /** Font asset for all text, unless the user picked a font. `null`: the system font. */
    var textFont: String? = null
    /** Font asset for headings and large numerals. `null`: same as other text. */
    var displayFont: String? = null
    /** Image asset tiled behind every screen, including the unsafe areas around it. `null`: plain [clearColor]. */
    var backdrop: String? = null
    /** Image asset tiled over unexplored parts of the 2D map. `null`: plain [clearColor]. */
    var mapPaper: String? = null
    /** Named colors: those of this skin, and replacements for the ones in Skin.json */
    var colors: HashMap<String, Color> = HashMap()

    constructor() : this(16)  // = HashMap.DEFAULT_INITIAL_CAPACITY which is private

    /** Skin element, read from UI SKin json
     *
     *  **Immutable** */
    class SkinElement {
        val image: String? = null
        val tint: Color? = null
        val alpha: Float? = null
        val foregroundColor: Color? = null
        val iconColor: Color? = null
    }

    fun clone() = SkinConfig(skinVariants.size).also { it.updateConfig(this) }

    /** 'Merges' [other] into **`this`**
     *
     *  [baseColor], [clearColor], and [defaultVariantTint] are overwritten with clones from [other].
     *  [fallbackSkin] is overwritten with [other]'s value.
     *  [skinVariants] with the same key are copied and overwritten, new [skinVariants] are added. */
    fun updateConfig(other: SkinConfig) {
        baseColor = other.baseColor.cpy()
        clearColor = other.clearColor.cpy()
        defaultVariantTint = other.defaultVariantTint?.cpy()
        fallbackSkin = other.fallbackSkin
        skinVariants.putAll(other.skinVariants)
        // Leave these alone when a mod only changes a few elements of an existing skin
        if (other.imageScale != 1f) imageScale = other.imageScale
        textFont = other.textFont ?: textFont
        displayFont = other.displayFont ?: displayFont
        backdrop = other.backdrop ?: backdrop
        mapPaper = other.mapPaper ?: mapPaper
        colors.putAll(other.colors)
    }
}
