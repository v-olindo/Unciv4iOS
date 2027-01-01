package com.unciv.ui.screens.worldscreen.moments

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Stage
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Landmark

/** A round picture of a natural wonder, made by tools/landmarks3d/medals.py. Its texture is there as long as the card is. */
internal class LandmarkMedal private constructor(private val path: String, size: Float) : Actor() {
    private var texture: Texture? = null
    private var region: TextureRegion? = null

    init { setSize(size, size) }

    override fun setStage(stage: Stage?) {
        super.setStage(stage)
        if (stage != null) return
        texture?.dispose()
        texture = null
        region = null
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        val picture = region ?: Texture(Gdx.files.internal(path), true).let {
            it.setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
            texture = it
            TextureRegion(it).also { made -> region = made }
        }
        batch.setColor(color.r, color.g, color.b, color.a * parentAlpha)
        batch.draw(picture, x, y, originX, originY, width, height, scaleX, scaleY, rotation)
    }

    companion object {
        /** `null` if there is none: those of mods */
        fun of(wonder: String, size: Float): LandmarkMedal? {
            val path = "${Landmark.FOLDER}/${wonder.replace("'", "")}.png"
            return if (Gdx.files.internal(path).exists()) LandmarkMedal(path, size) else null
        }
    }
}
