package com.unciv.ui.screens.diplomacyscreen.scene

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.Stage
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.Widget
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.models.ruleset.nation.Nation
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.getRelativeLuminance
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.theme.LeaderMood
import com.unciv.ui.theme.LeaderPortraits
import com.unciv.ui.theme.LivingPortrait
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.ThemeTextures

/**
 *  The leader of a [nation]: a framed painting, or below [paintingSize] the face in a ring of the nation's color.
 *  City-states are a painting of the place, and a coin with walls where that would be too small.
 *  A leader for whom a mod has `LeaderIcons/<leader>` in an atlas is a coin with that image inside.
 *
 *  See [LeaderPortraits] for where the paintings come from. A large painting is alive where there are files for that, see [LivingPortrait].
 */
class LeaderFigure(private val nation: Nation, private val size: Float) : Widget() {
    private val portrait = "LeaderIcons/${nation.leaderName}"
        .takeIf { nation.leaderName.isNotEmpty() && ImageGetter.imageExists(it) }?.let { ImageGetter.getDrawable(it) }
    private val circle = ImageGetter.getCircleDrawable()
    private val dot = ImageGetter.getWhiteDotDrawable()
    private val painting = if (portrait == null) LeaderPortraits.getName(nation) else null
    private val isSmall = size < paintingSize
    private val face = if (painting != null && isSmall) LeaderPortraits.getFace(painting) else null
    private val living = if (painting != null && !isSmall) LivingPortrait(painting, this) else null

    /** What the face shows, for leaders whose painting can do that. Owners set it; the first one is there at once, later ones in a moment. */
    var mood = LeaderMood.Calm
        set(value) {
            field = value
            living?.mood = value
        }
    // Each type of city-state is known for something. Types from mods get plain walls.
    private val file = if (!nation.isCityState) "Leader"
        else "City${nation.cityStateType}".takeIf { ThemeTextures.get("Theme/${it}Fill.png") != null } ?: "City"
    private val fillTexture = ThemeTextures.get("Theme/${file}Fill.png")
    private val inkTexture = ThemeTextures.get("Theme/${file}Ink.png")

    private val rimTexture = ThemeTextures.get("Theme/CoinRim.png")

    private val metal = Color(BaseScreen.skinStrings.getNamedColor("brass-400", Color(0.84f, 0.68f, 0.38f, 1f))).lerp(Color.WHITE, 0.15f)
    private val ground = Color(nation.getOuterColor())
    private val fill: Color
    private val ink: Color

    init {
        // The figure has to be lighter than its lines, or it looks like a negative
        val inner = Color(nation.getInnerColor())
        if (inner.getRelativeLuminance() >= ground.getRelativeLuminance()) {
            fill = inner.lerp(Color.WHITE, 0.25f)
            ink = Color(ground).lerp(Color.BLACK, 0.35f)
        } else {
            fill = Color(ground).lerp(Color.WHITE, 0.45f)
            ink = inner
        }
        setSize(size, size)
    }

    override fun getPrefWidth() = size
    override fun getPrefHeight() = size

    override fun act(delta: Float) {
        super.act(delta)
        if (painting != null && !isSmall) LeaderPortraits.load(painting)
        living?.act()
    }

    override fun setStage(stage: Stage?) {
        super.setStage(stage)
        if (stage == null) living?.leaveStage()
    }

    /** @return `false` if there is none, or it is not loaded */
    private fun drawPainting(batch: Batch, alpha: Float): Boolean {
        if (painting == null) return false
        val texture = face ?: LeaderPortraits.peek(painting)?.takeUnless { isSmall } ?: return false
        fun set(color: Color) = batch.setColor(color.r, color.g, color.b, alpha)
        fun layer(shape: Drawable, color: Color, inset: Float) {
            set(color)
            shape.draw(batch, x + inset, y + inset, width - 2 * inset, height - 2 * inset)
        }
        val inset: Float
        if (face != null) {
            layer(circle, nation.getOuterColor(), 0f)
            layer(circle, metal, width * 0.05f)
            inset = width * 0.075f
        } else {
            layer(dot, PaperInk.text, 0f)
            layer(dot, metal, 2f)
            // Cities of one type share a painting: their color tells them apart
            layer(dot, if (nation.isCityState) nation.getInnerColor() else PaperInk.text, 7f)
            inset = 9f
        }
        val tint = LeaderPortraits.getTint(painting, nation)
        val side = width - 2 * inset
        if (living == null || !living.draw(batch, texture, x + inset, y + inset, side, height - 2 * inset, tint, alpha)) {
            set(tint)
            batch.draw(texture, x + inset, y + inset, side, height - 2 * inset)
        }
        batch.setColor(Color.WHITE)
        return true
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        validate()
        val alpha = parentAlpha * color.a
        if (drawPainting(batch, alpha)) return
        fun disc(color: Color, inset: Float) {
            batch.setColor(color.r, color.g, color.b, alpha)
            circle.draw(batch, x + inset, y + inset, width - 2 * inset, height - 2 * inset)
        }
        // The rim covers the edge of the disc
        if (rimTexture == null) disc(metal, 0f)
        disc(ground, width * 0.03f)
        if (rimTexture != null) {
            batch.setColor(metal.r, metal.g, metal.b, alpha)
            batch.draw(rimTexture, x, y, width, height)
        }
        if (portrait != null) {
            // Portraits are square, so they get the largest square inside
            val side = width * 0.66f
            batch.setColor(1f, 1f, 1f, alpha)
            portrait.draw(batch, x + (width - side) / 2, y + (height - side) / 2, side, side)
        } else {
            val side = width * (if (nation.isCityState) 0.72f else 0.88f)
            val left = x + (width - side) / 2 - if (nation.isCityState) 0f else width * 0.02f
            val bottom = y + (height - side) / 2 + height * (if (nation.isCityState) 0.05f else 0f)
            fun print(texture: Texture?, color: Color) {
                if (texture == null) return
                batch.setColor(color.r, color.g, color.b, alpha)
                batch.draw(texture, left, bottom, side, side)
            }
            print(fillTexture, fill)
            print(inkTexture, ink)
        }
        batch.setColor(Color.WHITE)
    }

    companion object {
        /** Whether there is a face to show in lists instead of the nation's emblem */
        fun hasFace(nation: Nation) = LeaderPortraits.getName(nation)?.let { LeaderPortraits.getFace(it) } != null
    }
}

/** From this size up a leader is shown as a painting. The faces for less are 192 pixels, enough for a 3x screen. */
private const val paintingSize = 110f

/** The colors for text on the paper of the scene */
internal object PaperInk {
    private val skinStrings get() = BaseScreen.skinStrings
    val text: Color get() = skinStrings.getNamedColor("text-on-paper", Color(0.17f, 0.13f, 0.07f, 1f))
    val muted: Color get() = text.cpy().lerp(Color(0.89f, 0.8f, 0.6f, 1f), 0.3f)
    val good: Color get() = skinStrings.getNamedColor("good-on-paper", Color(0.1f, 0.38f, 0.2f, 1f))
    val bad: Color get() = skinStrings.getNamedColor("bad-on-paper", Color(0.6f, 0.2f, 0.08f, 1f))
    fun background() = skinStrings.getUiBackground("DiplomacyScreen/Scene",
        skinStrings.roundedEdgeRectangleMidShape, Color(0.89f, 0.8f, 0.6f, 1f))
}

/** A horizontal scale with a pointer. Made for paper. */
class RelationScaleBar(private val scale: RelationScale, private val barWidth: Float, private val style: PanelStyle) : Widget() {
    private val dot = ImageGetter.getWhiteDotDrawable()
    private val circle = ImageGetter.getCircleDrawable()
    private val barHeight = 14f
    private val labels = scale.marks.filter { it.label.isNotEmpty() }.map { mark ->
        mark to style.text(mark.label, style.small - 3, PaperInk.muted, hideIcons = true)
    }
    private val labelHeight = if (labels.isEmpty()) 0f else labels.first().second.prefHeight

    override fun getPrefWidth() = barWidth
    override fun getPrefHeight() = barHeight + 12f + labelHeight

    override fun draw(batch: Batch, parentAlpha: Float) {
        val alpha = parentAlpha * color.a
        fun set(color: Color, a: Float = 1f) = batch.setColor(color.r, color.g, color.b, a * alpha)
        val bottom = y + labelHeight + 6f
        set(PaperInk.text)
        dot.draw(batch, x, bottom, width, barHeight)
        val zero = scale.position(0f)
        val here = scale.position(scale.value)
        val inner = width - 4f
        set(Color(0.93f, 0.86f, 0.7f, 1f))
        dot.draw(batch, x + 2f, bottom + 2f, inner, barHeight - 4f)
        // Filled from neutral to where we are
        set(if (scale.value < 0f) PaperInk.bad else PaperInk.good)
        dot.draw(batch, x + 2f + inner * minOf(zero, here), bottom + 2f, inner * kotlin.math.abs(here - zero), barHeight - 4f)
        set(PaperInk.text)
        for (mark in scale.marks) dot.draw(batch, x + 1f + inner * scale.position(mark.value), bottom - 3f, 2f, barHeight + 6f)
        dot.draw(batch, x + 0.5f + inner * zero, bottom - 3f, 3f, barHeight + 6f)
        val center = x + 2f + inner * here
        circle.draw(batch, center - 12f, bottom + barHeight / 2 - 12f, 24f, 24f)
        set(Color(0.98f, 0.93f, 0.8f, 1f))
        circle.draw(batch, center - 9f, bottom + barHeight / 2 - 9f, 18f, 18f)
        for ((mark, label) in labels) {
            val labelX = (x + inner * scale.position(mark.value) - label.prefWidth / 2).coerceIn(x, (x + width - label.prefWidth).coerceAtLeast(x))
            label.setBounds(labelX, y, label.prefWidth, labelHeight)
            label.draw(batch, parentAlpha)
        }
        batch.setColor(Color.WHITE)
    }
}

/** The paper strip at the top of a popup: who speaks, and what they say. A tap opens their Civilopedia page. */
class LeaderStrip(
    civ: Civilization,
    private val style: PanelStyle,
    val stripWidth: Float,
    /** Coin above the text, where there is no room for them side by side */
    private val stacked: Boolean = false,
    mood: LeaderMood = LeaderMood.Calm
) : Table() {
    private val texts = Table()
    private val textWidth: Float
    private val leader: LeaderFigure

    init {
        background = PaperInk.background()
        val figureSize = if (style.isPhone) 150f else 120f
        textWidth = stripWidth - if (stacked) 48f else figureSize + 70f
        leader = LeaderFigure(civ.nation, figureSize)
        leader.mood = mood
        val figure = add(leader).size(figureSize).pad(4f, 6f, 4f, if (stacked) 6f else 16f)
        if (stacked) figure.row()
        else figure.top() // A long speech scrolls: beside its middle, the face would be cut in half at first
        texts.defaults().width(textWidth).left()
        addText(civ.getLeaderDisplayName(), 26, PaperInk.text)
        add(texts).growX().left().padTop(6f).padBottom(6f)
        touchable = Touchable.enabled
        onClick { UncivGame.Current.screen?.openCivilopedia(civ.nation.makeLink()) }
    }

    private fun addText(text: String, size: Int, color: Color) =
        texts.add(style.wrapped(text, size, color, hideIcons = true).aligned()).padBottom(4f).row()

    fun setTopic(text: String, isGood: Boolean) = addText(text, style.body, if (isGood) PaperInk.good else PaperInk.bad)

    /** Each call adds a paragraph */
    fun say(text: String) {
        if (text.isEmpty()) return
        texts.add(style.wrapped("\u201C" + text.tr() + "\u201D", style.body, PaperInk.text).aligned()).padBottom(4f).row()
    }

    private fun Label.aligned() = apply { setAlignment(if (stacked) Align.center else Align.left) }

    companion object {
        /**
         *  @param mood What their face shows while they say it, see [LeaderMoods]
         *  @return `null` if the player prefers the classic look
         */
        fun create(screen: BaseScreen, civ: Civilization, maxWidth: Float = 720f, mood: LeaderMood = LeaderMood.Calm): LeaderStrip? {
            if (UncivGame.Current.settings.useClassicDiplomacyScreen) return null
            val isPortrait = screen.isPortrait()
            val style = PanelStyle(isPortrait)
            return LeaderStrip(civ, style, (screen.stage.width * 0.84f).coerceAtMost(maxWidth), isPortrait && style.isPhone, mood)
        }
    }
}
