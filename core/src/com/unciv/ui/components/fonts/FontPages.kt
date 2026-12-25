package com.unciv.ui.components.fonts

import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.utils.Array
import java.lang.ref.WeakReference

/**
 *  Frees the pages of fonts that are not used any more: 5 MB on the GPU and 4 MB of native memory each, and there are several.
 *
 *  A new font is made with every new skin, which is every time the main menu is opened. The old one cannot be disposed of right then, as screens and
 *  popups that are still there go on drawing with it. So its pages are freed once Java has found that nobody has the font any more.
 */
internal object FontPages {
    /** Every font holds on to its data, but the pages do not, or it would never go. More pages may be added while it is in use. */
    private class Watched(val data: WeakReference<NativeBitmapFontData>, val pages: Array<TextureRegion>)
    private val watched = ArrayList<Watched>()

    fun watch(data: NativeBitmapFontData) { watched.add(Watched(WeakReference(data), data.regions)) }

    /** Render thread only. Costs nothing if there is nothing to free. */
    fun freeUnused() {
        val iterator = watched.iterator()
        while (iterator.hasNext()) {
            val next = iterator.next()
            if (next.data.get() != null) continue
            for (region in next.pages) region.texture.dispose()
            iterator.remove()
        }
    }
}
