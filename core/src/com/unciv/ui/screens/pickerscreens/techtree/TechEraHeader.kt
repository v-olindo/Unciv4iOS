package com.unciv.ui.screens.pickerscreens.techtree

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.ui.Widget
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener
import com.unciv.ui.components.extensions.colorFromRGB
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import kotlin.math.max
import kotlin.math.min

/** The row of era names above the tree. It follows the tree sideways only, and a name stays readable while its era is in view. */
class TechEraHeader(private val model: TechTreeModel, private val canvas: TechTreeCanvas, private val view: TechTreeView) : Widget() {
    private val strings = BaseScreen.skinStrings
    private val dot = ImageGetter.getWhiteDotDrawable().region
    private val brass = strings.getNamedColor("brass-200", Color.WHITE)
    private val brassLine = strings.getNamedColor("brass-600", colorFromRGB(156, 116, 56))
    private val ink = strings.getNamedColor("ink-850", Color.BLACK)
    private val eras = canvas.layout.eras.map { band ->
        val isCurrent = band.era == model.civ.tech.era.name
        val label = band.era.toLabel(if (isCurrent) brass else Color.WHITE, 18, hideIcons = true)
        label.pack()
        Era(band, label, TechTreeCanvas.eraColor(model, band.era).lerp(ink, if (isCurrent) 0.68f else 0.82f), isCurrent)
    }

    private class Era(val band: TechTreeLayout.EraBand, val label: com.badlogic.gdx.scenes.scene2d.ui.Label, val color: Color, val isCurrent: Boolean)

    init {
        addListener(object : ClickListener() {
            override fun clicked(event: InputEvent, x: Float, y: Float) {
                eras.firstOrNull { x >= startOf(it) && x < endOf(it) }?.let { view.showEra(it.band) }
            }
        })
    }

    override fun getPrefHeight() = 38f

    /** A tap on an era's name may miss the low band a little, above it */
    override fun hit(x: Float, y: Float, touchable: Boolean): Actor? =
        super.hit(x, y, touchable) ?: this.takeIf { isVisible && x >= 0f && x < width && y >= height && y < 72f }

    private fun startOf(era: Era) = era.band.x * canvas.zoom + canvas.offsetX - view.visualScrollX
    private fun endOf(era: Era) = era.band.right * canvas.zoom + canvas.offsetX - view.visualScrollX

    override fun draw(batch: Batch, parentAlpha: Float) {
        validate()
        batch.setColor(ink.r, ink.g, ink.b, parentAlpha)
        batch.draw(dot, x, y, width, height)
        val visible = eras.filter { endOf(it) > 0f && startOf(it) < width }
        for (era in visible) {
            val from = max(0f, startOf(era))
            val to = min(width, endOf(era))
            batch.setColor(era.color.r, era.color.g, era.color.b, parentAlpha)
            batch.draw(dot, x + from, y, to - from, height)
            if (era.isCurrent) {
                batch.setColor(brass.r, brass.g, brass.b, parentAlpha)
                batch.draw(dot, x + from, y, to - from, 4f)
            }
            batch.setColor(brassLine.r, brassLine.g, brassLine.b, parentAlpha)
            if (startOf(era) > 0f) batch.draw(dot, x + from, y, 1.5f, height)
        }
        batch.setColor(brassLine.r, brassLine.g, brassLine.b, parentAlpha)
        batch.draw(dot, x, y, width, 1.5f)
        batch.flush()  // or the clipping hides what was drawn before
        if (!clipBegin(x, y, width, height)) return
        for (era in visible) {
            val label = era.label
            // As far left as the view allows, but never out of its own era
            val left = max(12f, startOf(era) + 12f).coerceAtMost(endOf(era) - 12f - label.width)
            // In a very narrow era the name would run over its neighbours
            if (endOf(era) - startOf(era) < label.width + 8f) continue
            label.setPosition(x + left, y + (height - label.height) / 2)
            label.draw(batch, parentAlpha)
        }
        batch.flush()
        clipEnd()
    }
}
