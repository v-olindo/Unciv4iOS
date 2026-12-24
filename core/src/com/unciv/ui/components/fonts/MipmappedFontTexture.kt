package com.unciv.ui.components.fonts

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.TextureData
import com.badlogic.gdx.graphics.glutils.PixmapTextureData
import com.badlogic.gdx.utils.BufferUtils

/** A font atlas page whose mipmaps are refreshed when a batch binds it for drawing.
 * The packer retains the complete CPU image for context restoration; glyph uploads
 * update only level zero, so multiple labels can share one mipmap regeneration.
 */
internal class MipmappedFontTexture(
    private val pagePixmap: Pixmap,
    private val fontImplementation: FontImplementation
) : Texture(PixmapTextureData(pagePixmap, pagePixmap.format, true, false, true)) {
    private var mipmapsDirty = false
    private var disposed = false

    fun uploadGlyph(pixmap: Pixmap, x: Int, y: Int) = keepingBinding {
        // Bypass our draw-time bind hook: adding another glyph must not regenerate
        // mipmaps left dirty by a previous label. The packer already updated pagePixmap.
        super.bind()
        Gdx.gl.glTexSubImage2D(glTarget, 0, x, y, pixmap.width, pixmap.height,
            pixmap.glFormat, pixmap.glType, pixmap.pixels)
        mipmapsDirty = true
    }

    override fun bind() {
        super.bind()
        updateMipmaps()
    }

    override fun bind(unit: Int) {
        super.bind(unit)
        updateMipmaps()
    }

    private fun updateMipmaps() {
        if (!mipmapsDirty) return
        Gdx.gl.glGenerateMipmap(glTarget)
        mipmapsDirty = false
    }

    override fun load(data: TextureData) {
        // A full upload (including context restoration) builds mipmaps from the CPU
        // page. Do not regenerate the old GPU contents when Texture.load calls bind().
        mipmapsDirty = false
        super.load(data)
    }

    override fun reload() {
        super.reload()
        fontImplementation.configureFontTexture(this)
    }

    companion object {
        private val binding = BufferUtils.newIntBuffer(16)

        /**
         *  Runs [block], which binds a texture, and puts back the one that was there. A character appearing for the
         *  first time is uploaded in the middle of a frame, while the stage's batch keeps textures bound on several
         *  units and does not look again: without this, all that comes from one atlas is drawn from the font page.
         */
        fun <T> keepingBinding(block: () -> T): T {
            binding.clear()
            Gdx.gl.glGetIntegerv(GL20.GL_TEXTURE_BINDING_2D, binding)
            val previous = binding.get(0)
            try {
                return block()
            } finally {
                Gdx.gl.glBindTexture(GL20.GL_TEXTURE_2D, previous)
            }
        }
    }

    override fun dispose() {
        if (disposed) return
        disposed = true
        super.dispose()
        pagePixmap.dispose()
    }
}
