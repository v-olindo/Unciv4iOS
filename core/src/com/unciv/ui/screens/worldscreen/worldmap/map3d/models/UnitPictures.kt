package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.glutils.KTXTextureData
import com.unciv.utils.Log

/**
 *  Colours and relief of units that were modelled and baked in Blender, see tools/models3d/studio: `<model>.ktx` and `<model>-relief.ktx`, in ASTC as the materials of buildings are.
 *  The same colours are in the corners of the model, coarser, for devices that do not take them.
 */
internal object UnitPictures {
    private var isRefused = false
    const val FADE_SECONDS = 0.35f
    /** Of one unit: three people of 512 x 512 in colour, half of that for relief */
    const val USUAL_BYTES = 585_000

    /** Render thread only. Reading them takes no unpacking. @param model without its extension matters not. */
    fun load(model: FileHandle): Array<Texture>? {
        if (isRefused || Gdx.graphics?.supportsExtension("GL_KHR_texture_compression_astc_ldr") != true) return null
        val textures = ArrayList<Texture>()
        try {
            while (Gdx.gl.glGetError() != 0) { /* not ours */ }
            for (end in arrayOf(".ktx", "-relief.ktx")) textures.add(Texture(KTXTextureData(model.sibling(model.name() + end), false)).apply {
                setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
            })
            val error = Gdx.gl.glGetError()
            if (error == 0) return textures.toTypedArray()
            Log.error("This device refuses the pictures of units: %s", error)
        } catch (ex: Throwable) {
            Log.error("Cannot load the pictures of ${model.name()}", ex)
        }
        for (texture in textures) texture.dispose()
        isRefused = true
        return null
    }

    /** 16 for each 6 x 6 pixels, and a third more for mipmaps */
    fun bytesOf(texture: Texture) = texture.width * texture.height * 16 / 27
}
