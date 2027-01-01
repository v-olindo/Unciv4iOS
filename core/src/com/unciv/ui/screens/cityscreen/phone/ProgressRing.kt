package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.utils.Align
import com.unciv.ui.images.ImageGetter

/**
 *  How far something has come, as a ring filled clockwise from the top. Short strokes of one texture, nothing allocated while drawing.
 *  @param share From 0 to 1
 *  @param next Where it will be after this turn, drawn paler
 */
class ProgressRing(private val share: Float, private val next: Float, private val color: Color, private val thickness: Float) : Actor() {
    private val dot: TextureRegion = ImageGetter.getWhiteDotDrawable().region

    override fun draw(batch: Batch, parentAlpha: Float) {
        val radius = (width - thickness) / 2
        val length = MathUtils.PI2 * radius / STROKES + 0.8f
        val filled = MathUtils.round(share.coerceIn(0f, 1f) * STROKES)
        val coming = MathUtils.round(next.coerceIn(0f, 1f) * STROKES)
        for (i in 0 until STROKES) {
            val angle = 90f - (i + 0.5f) * 360f / STROKES
            when {
                i < filled -> batch.setColor(color.r, color.g, color.b, color.a * parentAlpha)
                i < coming -> batch.setColor(color.r, color.g, color.b, color.a * parentAlpha * 0.5f)
                else -> batch.setColor(0f, 0f, 0f, 0.55f * parentAlpha)
            }
            val centerX = x + width / 2 + MathUtils.cosDeg(angle) * radius
            val centerY = y + height / 2 + MathUtils.sinDeg(angle) * radius
            batch.draw(dot, centerX - length / 2, centerY - thickness / 2, length / 2, thickness / 2, length, thickness, 1f, 1f, angle + 90f)
        }
        batch.color = Color.WHITE
    }

    companion object {
        private const val STROKES = 48

        /** @param content Something [contentSize] wide to stand in the middle of a ring of [size] */
        fun around(content: Actor, contentSize: Float, size: Float, share: Float, next: Float, color: Color, thickness: Float = 5f) = Group().apply {
            touchable = Touchable.disabled
            setSize(size, size)
            content.setSize(contentSize, contentSize)
            content.setPosition(size / 2, size / 2, Align.center)
            addActor(content)
            addActor(ProgressRing(share, next, color, thickness).also { it.setSize(size, size) })
        }
    }
}
