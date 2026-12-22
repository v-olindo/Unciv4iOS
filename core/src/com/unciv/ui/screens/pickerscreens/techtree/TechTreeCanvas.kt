package com.unciv.ui.screens.pickerscreens.techtree

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Widget
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.badlogic.gdx.utils.Align
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.colorFromRGB
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow
import kotlin.math.sqrt

/**
 *  Draws the whole tech tree as one actor.
 *
 *  Cards are not actors: they would be thousands. What a card shows is created when it first comes into view and drawn in
 *  layers (all backgrounds, then all icons, then all text), so that the textures change rarely.
 *
 *  Below [overviewZoom] cards show only their icon and name, in large type.
 */
class TechTreeCanvas(private val model: TechTreeModel, val layout: TechTreeLayout) : Widget() {
    companion object {
        const val overviewZoom = 0.7f
        private const val cornerRadius = 10f
        private const val portraitSize = 46f
        private const val iconSize = 28f
        private const val iconPitch = 33f
        private const val maxIcons = 5
        private const val inner = 9f
        private const val textX = 68f

        fun eraColor(model: TechTreeModel, era: String): Color = model.ruleset.eras[era]?.getColor() ?: Color.WHITE.cpy()
    }

    var zoom = 1f
        set(value) {
            field = value
            invalidateHierarchy()
        }

    var selected: String? = null
        set(value) {
            field = value
            updateHighlight()
        }

    /** While searching: only these stay bright */
    var matches: Set<String>? = null

    /** Techs still missing for the selected one */
    private var path: Set<String> = emptySet()
    private var highlightedLinks: List<TechTreeLayout.Link> = emptyList()

    private val strings = BaseScreen.skinStrings
    private val brass = strings.getNamedColor("brass-200", Color.GOLD)
    private val brassLine = strings.getNamedColor("brass-600", colorFromRGB(156, 116, 56))
    private val muted = strings.getNamedColor("text-muted", Color.LIGHT_GRAY)
    private val ground = strings.getNamedColor("ink-900", Color.BLACK)
    private val lockedLine = muted.cpy().lerp(ground, 0.55f)
    private val availableLine = strings.getNamedColor("teal-300", Color.GREEN)
    private val queuedLine = colorFromRGB(127, 178, 204)
    private val badgeText = strings.getNamedColor("text-on-brass", Color.BLACK)

    // UiElementDocsWriter reads the source, so these paths are written out
    private val backgrounds: Map<TechTreeModel.State, Drawable> = mapOf(
        TechTreeModel.State.Researched to strings.getUiBackground("TechPickerScreen/Card/Researched", strings.roundedEdgeRectangleMidShape, colorFromRGB(133, 104, 20)),
        TechTreeModel.State.Researching to strings.getUiBackground("TechPickerScreen/Card/Researching", strings.roundedEdgeRectangleMidShape, colorFromRGB(72, 147, 175)),
        TechTreeModel.State.Queued to strings.getUiBackground("TechPickerScreen/Card/Queued", strings.roundedEdgeRectangleMidShape, colorFromRGB(14, 92, 86)),
        TechTreeModel.State.Available to strings.getUiBackground("TechPickerScreen/Card/Available", strings.roundedEdgeRectangleMidShape, colorFromRGB(28, 130, 0)),
        TechTreeModel.State.Locked to strings.getUiBackground("TechPickerScreen/Card/Locked", strings.roundedEdgeRectangleMidShape, ImageGetter.CHARCOAL),
    )
    private val selection: Drawable =
        strings.getUiBackground("TechPickerScreen/Card/Selected", strings.roundedEdgeRectangleMidBorderShape, Color.GOLD)

    private val dot: TextureRegion = ImageGetter.getWhiteDotDrawable().region
    private val circle: Drawable = ImageGetter.getCircleDrawable()
    private val tick: Image = ImageGetter.getImage("OtherIcons/Checkmark")
    private val eraColors = layout.eras.associate { it.era to eraColor(model, it.era).lerp(Color.WHITE, 0.15f) }
    private val curves = layout.links.associateWith(::roundCorners)
    private val contents = HashMap<String, CardContent>()
    private val overviewContents = HashMap<String, OverviewContent>()
    private val orderLabels = HashMap<Int, Label>()

    private val orderFontScale = "".toLabel(fontSize = 20).fontScaleX

    private val oldTransform = Matrix4()
    private val transform = Matrix4()
    private val view = Rectangle()

    override fun getPrefWidth() = layout.width * zoom
    override fun getPrefHeight() = layout.height * zoom

    // A small tree is centered in the space it has
    val offsetX get() = max(0f, (width - layout.width * zoom) / 2)
    val offsetY get() = max(0f, (height - layout.height * zoom) / 2)

    /** The card at a point of this actor */
    fun cardAt(x: Float, y: Float) = layout.cardAt((x - offsetX) / zoom, (y - offsetY) / zoom)

    /** Call after the research queue or the known techs changed */
    fun update() {
        contents.clear()  // turns, crossed out wonders
        overviewContents.clear()
        updateHighlight()
    }

    private fun updateHighlight() {
        val selected = selected
        path = if (selected == null) emptySet() else model.pathTo(selected).toHashSet()
        highlightedLinks = when {
            selected == null -> emptyList()
            // Known techs or techs out of reach only show their direct neighbours
            path.isEmpty() -> layout.links.filter { it.to == selected }
            else -> layout.links.filter { it.to in path }
        }
    }

    //region Contents

    private fun updateView() {
        view.set(-10_000f, -10_000f, 1_000_000f, 1_000_000f)
        (parent as? TechTreeView)?.let {
            view.set((it.visualScrollX - offsetX) / zoom, (height - it.visualScrollY - it.height - offsetY) / zoom, it.width / zoom, it.height / zoom)
        }
    }

    private fun cardsNear(margin: Float) = layout.cards.values.filter {
        it.right > view.x - margin && it.x < view.x + view.width + margin &&
            it.y + it.height > view.y - margin && it.y < view.y + view.height + margin
    }

    /** Prepares what the next frames show. Not possible in [draw]: new glyphs change textures the batch is using. */
    override fun act(delta: Float) {
        super.act(delta)
        validate()
        updateView()
        for (card in cardsNear(300f)) {
            if (zoom < overviewZoom) overviewContents.getOrPut(card.name) { createOverview(card.name) }
            else contents.getOrPut(card.name) { createContent(card.name) }
        }
        if (orderLabels.size < model.queue.size)
            for (order in 1..model.queue.size) orderLabels.getOrPut(order) { order.tr().toLabel(badgeText, 20, Align.center) }
    }

    /** Everything a card shows in full size, positions relative to the card */
    private class CardContent(val portrait: Actor, val name: Label, val turns: Label?, val icons: List<Actor>, val more: Label?)
    private class OverviewContent(val portrait: Actor, val name: Label)

    private fun createContent(name: String): CardContent {
        val isMuted = model.stateOf(name) == TechTreeModel.State.Locked
        val unlocks = model.unlocks[name]
        val shown = if (unlocks.size > maxIcons) unlocks.take(maxIcons - 1) else unlocks
        val label = name.toLabel(if (isMuted) muted else Color.WHITE, 20, hideIcons = true)
        fit(label, layout.cards[name]!!.width - textX - inner, 26f, 15)
        return CardContent(
            withoutTransform(ImageGetter.getTechIconPortrait(name, portraitSize)),
            label,
            if (model.isDone(name)) null
            else Label(model.turnsText(name), "".toLabel(if (isMuted) muted else Color.WHITE, 16).style).apply {
                setFontScale("".toLabel(fontSize = 16).fontScaleX)
                setAlignment(Align.center)
                setSize(textX - 4f, 20f)
            },
            shown.map { withoutTransform(it.createIcon(iconSize)) },
            if (shown.size == unlocks.size) null
            else "+${(unlocks.size - shown.size).tr()}".toLabel(brass, 18).apply { setSize(iconSize, iconSize); setAlignment(Align.center) }
        )
    }

    private fun createOverview(name: String): OverviewContent {
        // The text font: at this size labels would get the display font, which is wider and gets muddy when scaled down
        val label = name.toLabel(if (model.stateOf(name) == TechTreeModel.State.Locked) muted else Color.WHITE, hideIcons = true)
        val normalScale = label.fontScaleX
        val card = layout.cards[name]!!
        val space = card.width - 2 * inner - 50f
        // Two lines, but never a break within a word
        val longest = name.tr(hideIcons = true).split(' ').maxOf { it.toLabel(hideIcons = true).prefWidth }
        label.setFontScale(normalScale * min(1.9f, space / longest))
        label.wrap = true
        label.setSize(space, card.height - 8f)
        label.setAlignment(Align.left)
        return OverviewContent(withoutTransform(ImageGetter.getTechIconPortrait(name, 46f)), label)
    }

    /** Groups with a transform of their own would ignore the one of this canvas, as they are not its children */
    private fun withoutTransform(actor: Actor): Actor {
        if (actor is Group) {
            if (actor.scaleX == 1f && actor.scaleY == 1f && actor.rotation == 0f) actor.isTransform = false
            for (child in actor.children) withoutTransform(child)
        }
        return actor
    }

    /** Shrinks a one-line label to its space, down to [minSize], then cuts it off */
    private fun fit(label: Label, width: Float, height: Float, minSize: Int) {
        if (label.prefWidth > width) {
            val smallest = "".toLabel(fontSize = minSize).fontScaleX
            label.setFontScale(max(smallest, label.fontScaleX * width / label.prefWidth))
        }
        label.setEllipsis(true)
        label.setSize(width, height)
    }

    /** Straight pieces of a line with rounded corners, as x1, y1, x2, y2 */
    private fun roundCorners(link: TechTreeLayout.Link): FloatArray {
        val p = link.points
        val result = ArrayList<Float>()
        var x = p[0]
        var y = p[1]
        fun lineTo(toX: Float, toY: Float) {
            result += listOf(x, y, toX, toY)
            x = toX
            y = toY
        }
        for (i in 2 until p.size - 2 step 2) {
            val cornerX = p[i]
            val cornerY = p[i + 1]
            val before = max(abs(cornerX - p[i - 2]), abs(cornerY - p[i - 1]))
            val after = max(abs(cornerX - p[i + 2]), abs(cornerY - p[i + 3]))
            val radius = min(cornerRadius, min(before, after) / 2)
            val inX = MathUtils.clamp(cornerX - p[i - 2], -1f, 1f) * radius
            val inY = MathUtils.clamp(cornerY - p[i - 1], -1f, 1f) * radius
            val outX = MathUtils.clamp(p[i + 2] - cornerX, -1f, 1f) * radius
            val outY = MathUtils.clamp(p[i + 3] - cornerY, -1f, 1f) * radius
            lineTo(cornerX - inX, cornerY - inY)
            for (step in 1..4) {
                val t = step / 4f
                // Quadratic curve with the corner as its control point
                val a = (1 - t) * (1 - t)
                val b = t * t
                lineTo(cornerX - inX * a + outX * b, cornerY - inY * a + outY * b)
            }
        }
        lineTo(p[p.size - 2], p[p.size - 1])
        return result.toFloatArray()
    }

    //endregion
    //region Drawing

    override fun draw(batch: Batch, parentAlpha: Float) {
        validate()
        updateView()

        oldTransform.set(batch.transformMatrix)
        transform.set(oldTransform).translate(x + offsetX, y + offsetY, 0f).scale(zoom, zoom, 1f)
        batch.transformMatrix = transform

        drawEras(batch, parentAlpha)
        drawLinks(batch, parentAlpha)
        val visible = cardsNear(20f)
        drawBackgrounds(batch, parentAlpha, visible)
        if (zoom < overviewZoom) drawOverviewCards(batch, parentAlpha, visible)
        else drawFullCards(batch, parentAlpha, visible)
        drawOrder(batch, parentAlpha, visible)

        batch.color = Color.WHITE
        batch.transformMatrix = oldTransform
    }

    private fun alphaOf(card: TechTreeLayout.Card, parentAlpha: Float) =
        if (matches?.contains(card.name) == false) parentAlpha * 0.3f else parentAlpha

    private fun drawEras(batch: Batch, parentAlpha: Float) {
        for ((index, era) in layout.eras.withIndex()) {
            if (era.right < view.x || era.x > view.x + view.width) continue
            val color = eraColors[era.era]!!
            batch.setColor(color.r, color.g, color.b, parentAlpha * if (index % 2 == 0) 0.05f else 0.03f)
            batch.draw(dot, era.x, view.y, era.width, view.height)
            if (index == 0) continue
            batch.setColor(brassLine.r, brassLine.g, brassLine.b, parentAlpha * 0.55f)
            batch.draw(dot, era.x, view.y, 1f / zoom, view.height)
        }
    }

    private fun drawLinks(batch: Batch, parentAlpha: Float) {
        val thickness = 2.5f / zoom.pow(0.6f)
        // Those that matter more go on top
        for (color in arrayOf(lockedLine, brassLine, availableLine, queuedLine))
            for (link in layout.links)
                if (colorOf(link) === color) drawLink(batch, link, color, if (color === queuedLine) thickness * 1.5f else thickness, parentAlpha)
        for (link in highlightedLinks) drawLink(batch, link, ground, thickness * 2.8f, parentAlpha)
        for (link in highlightedLinks) drawLink(batch, link, brass, thickness * 1.6f, parentAlpha)
    }

    private fun colorOf(link: TechTreeLayout.Link) = when {
        model.isDone(link.to) -> brassLine
        !model.isFreePick && model.orderOf(link.to) != null -> queuedLine
        model.isDone(link.from) -> availableLine
        else -> lockedLine
    }

    private fun drawLink(batch: Batch, link: TechTreeLayout.Link, color: Color, thickness: Float, parentAlpha: Float) {
        if (link.maxX < view.x || link.minX > view.x + view.width || link.maxY < view.y || link.minY > view.y + view.height) return
        batch.setColor(color.r, color.g, color.b, parentAlpha)
        val curve = curves[link]!!
        for (i in curve.indices step 4) {
            val x1 = curve[i]
            val y1 = curve[i + 1]
            val dx = curve[i + 2] - x1
            val dy = curve[i + 3] - y1
            when {
                dy == 0f -> batch.draw(dot, min(x1, x1 + dx), y1 - thickness / 2, abs(dx), thickness)
                dx == 0f -> batch.draw(dot, x1 - thickness / 2, min(y1, y1 + dy), thickness, abs(dy))
                else -> {
                    // A little longer, to close the wedge between two directions
                    val length = sqrt(dx * dx + dy * dy)
                    val extra = thickness * 0.2f
                    batch.draw(dot, x1 - extra, y1 - thickness / 2, extra, thickness / 2, length + 2 * extra, thickness,
                        1f, 1f, MathUtils.atan2(dy, dx) * MathUtils.radiansToDegrees)
                }
            }
        }
    }

    private fun drawBackgrounds(batch: Batch, parentAlpha: Float, visible: List<TechTreeLayout.Card>) {
        for (card in visible) {
            batch.setColor(1f, 1f, 1f, alphaOf(card, parentAlpha))
            backgrounds[model.stateOf(card.name)]!!.draw(batch, card.x, card.y, card.width, card.height)
        }
        val progressCard = model.current?.let { layout.cards[it.name] }
        if (progressCard != null && !model.isFreePick) drawProgress(batch, parentAlpha, progressCard)

        batch.setColor(1f, 1f, 1f, parentAlpha)
        for (card in visible)
            if (card.name == selected) selection.draw(batch, card.x - 4f, card.y - 4f, card.width + 8f, card.height + 8f)
    }

    private fun drawProgress(batch: Batch, parentAlpha: Float, card: TechTreeLayout.Card) {
        val width = card.width - 16f
        val share = model.progress(card.name) / max(1, model.cost(card.name)).toFloat()
        batch.setColor(0f, 0f, 0f, parentAlpha * 0.4f)
        batch.draw(dot, card.x + 8f, card.y + 4f, width, 4f)
        batch.setColor(brass.r, brass.g, brass.b, parentAlpha)
        batch.draw(dot, card.x + 8f, card.y + 4f, width * share, 4f)
    }

    private fun Actor.drawAt(batch: Batch, x: Float, y: Float, alpha: Float) {
        setPosition(x, y)
        draw(batch, alpha)
    }

    private fun drawFullCards(batch: Batch, parentAlpha: Float, visible: List<TechTreeLayout.Card>) {
        for (card in visible) {
            val content = contents[card.name] ?: continue
            // Icons are white discs: at full strength they would outshine the cards that matter now
            val alpha = alphaOf(card, parentAlpha) * if (model.stateOf(card.name) == TechTreeModel.State.Locked) 0.6f else 1f
            content.portrait.drawAt(batch, card.x + inner, card.y + card.height - 7f - content.portrait.height, alpha)
            for ((index, icon) in content.icons.withIndex())
                icon.drawAt(batch, card.x + textX + index * iconPitch, card.y + 13f, alpha)
            if (content.turns == null) {
                tick.setSize(18f, 18f)
                tick.color = brass
                tick.drawAt(batch, card.x + inner + (portraitSize - 16f) / 2, card.y + 9f, alphaOf(card, parentAlpha))
            }
        }
        for (card in visible) {
            val content = contents[card.name] ?: continue
            val alpha = alphaOf(card, parentAlpha)
            content.name.drawAt(batch, card.x + textX, card.y + card.height - 34f, alpha)
            content.turns?.drawAt(batch, card.x + 1f, card.y + 9f, alpha)
            content.more?.drawAt(batch, card.x + textX + content.icons.size * iconPitch, card.y + 13f, alpha)
        }
    }

    private fun drawOverviewCards(batch: Batch, parentAlpha: Float, visible: List<TechTreeLayout.Card>) {
        for (card in visible) {
            val content = overviewContents[card.name] ?: continue
            val alpha = alphaOf(card, parentAlpha) * if (model.stateOf(card.name) == TechTreeModel.State.Locked) 0.6f else 1f
            content.portrait.drawAt(batch, card.x + inner, card.centerY - content.portrait.height / 2, alpha)
        }
        for (card in visible)
            overviewContents[card.name]?.name?.drawAt(batch, card.x + inner + 55f, card.y + 4f, alphaOf(card, parentAlpha))
    }

    /** Numbers of queued techs, on the upper left corner of their cards */
    private fun drawOrder(batch: Batch, parentAlpha: Float, visible: List<TechTreeLayout.Card>) {
        if (model.isFreePick || model.queue.size < 2) return
        val size = if (zoom < overviewZoom) 46f else 32f
        for (card in visible) {
            val order = model.orderOf(card.name) ?: continue
            val alpha = alphaOf(card, parentAlpha)
            val x = card.x - size * 0.4f
            val y = card.y + card.height - size * 0.6f
            batch.setColor(ground.r, ground.g, ground.b, alpha)
            circle.draw(batch, x - 2f, y - 2f, size + 4f, size + 4f)
            batch.setColor(brass.r, brass.g, brass.b, alpha)
            circle.draw(batch, x, y, size, size)
        }
        for (card in visible) {
            val order = model.orderOf(card.name) ?: continue
            val label = orderLabels[order] ?: continue
            label.setFontScale(orderFontScale * size / 32f)
            label.setSize(size, size)
            label.drawAt(batch, card.x - size * 0.4f, card.y + card.height - size * 0.6f, alphaOf(card, parentAlpha))
        }
    }

    //endregion
}
