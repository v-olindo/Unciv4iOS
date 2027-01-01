package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.TextureRegion
import com.badlogic.gdx.math.MathUtils
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen

/**
 *  A HUD button that is only its icon, 45pt each way on a phone. What it is called shows while it is held, see [HudHint].
 *  The holder around it reacts to taps, as with [HudChip].
 *
 *  @param mark A few characters in the lower right corner, such as the turns a research still takes
 *  @param progress From 0 to 1, drawn as a ring around the icon
 *  @param isCalling Gold, like the turn button: something here waits to be chosen
 *  @param isActive What the button turns on is on. Its icon should be dark then
 */
class HudIcon(icon: Actor, mark: String? = null, progress: Float? = null, isCalling: Boolean = false, isActive: Boolean = false) : Group() {
    companion object {
        const val size = 68f
        private const val iconSize = 34f
    }

    init {
        touchable = Touchable.disabled
        setSize(size, size)
        val strings = BaseScreen.skinStrings
        val background = Table()
        background.background =
            if (isActive) strings.getUiBackground("WorldScreen/Minimap/LensChipActive", strings.roundedEdgeRectangleSmallShape, Color.WHITE)
            else if (isCalling) strings.getUiBackground("MainMenuScreen/MenuButtonPrimary", strings.roundedEdgeRectangleSmallShape,
                strings.getNamedColor("brass-200", Color.GOLD))
            else strings.getUiBackground("WorldScreen/Minimap/LensChip", strings.roundedEdgeRectangleSmallShape,
                strings.skinConfig.baseColor)
        background.setSize(size, size)
        addActor(background)

        // With a ring around it the icon is smaller
        val inner = if (progress != null) iconSize - 8f else iconSize
        // Portraits are groups that don't follow a new size, so scale them
        val naturalSize = icon.width.takeIf { it > 0f } ?: inner
        (icon as? Group)?.isTransform = true
        icon.setSize(naturalSize, naturalSize)
        icon.setOrigin(naturalSize / 2, naturalSize / 2)
        icon.setScale(inner / naturalSize)
        icon.setPosition(size / 2, size / 2, Align.center)
        // Light icons would be lost on gold: they get the dark disc the turn button gives them
        if (isCalling) {
            val disc = ImageGetter.getCircle(strings.getNamedColor("teal-600", Color.DARK_GRAY), inner + 14f)
            disc.setPosition(size / 2, size / 2, Align.center)
            addActor(disc)
        }
        if (progress != null) {
            val ring = ProgressRing(progress)
            ring.setSize(size - 18f, size - 18f)
            ring.setPosition(size / 2, size / 2, Align.center)
            addActor(ring)
        }
        addActor(icon)

        if (mark != null) {
            val label = mark.toLabel(Color.WHITE, 15, Align.center)
            // The badge stays small at the large font sizes, too
            if (label.prefHeight > 22f) label.setFontScale(label.fontScaleX * 22f / label.prefHeight)
            val badge = Table()
            badge.background = strings.getUiBackground("WorldScreen/HudIcon/Mark", strings.roundedEdgeRectangleSmallShape, ImageGetter.CHARCOAL)
            badge.add(label).pad(0f, 4f, 0f, 4f)
            badge.pack()
            badge.setSize(maxOf(badge.width, 20f), 19f)
            badge.setPosition(size - 3f, 3f, Align.bottomRight)
            addActor(badge)
        }
    }

    /** A thin ring of short straight strokes, filled clockwise from the top. All strokes come from one texture: one batch, nothing allocated. */
    internal class ProgressRing(private val progress: Float, private val thickness: Float = 3.5f) : Actor() {
        private val dot: TextureRegion = ImageGetter.getWhiteDotDrawable().region
        private val done = BaseScreen.skinStrings.getNamedColor("good", Color.CYAN)
        private val left = Color(1f, 1f, 1f, 0.25f)

        override fun draw(batch: Batch, parentAlpha: Float) {
            val radius = width / 2
            val length = MathUtils.PI2 * radius / strokes + 0.5f
            val filled = MathUtils.round(progress.coerceIn(0f, 1f) * strokes)
            for (i in 0 until strokes) {
                val angle = 90f - (i + 0.5f) * 360f / strokes
                val color = if (i < filled) done else left
                batch.setColor(color.r, color.g, color.b, color.a * parentAlpha)
                val centerX = x + radius + MathUtils.cosDeg(angle) * radius
                val centerY = y + radius + MathUtils.sinDeg(angle) * radius
                batch.draw(dot, centerX - length / 2, centerY - thickness / 2, length / 2, thickness / 2,
                    length, thickness, 1f, 1f, angle + 90f)
            }
            batch.color = Color.WHITE
        }

        private companion object { const val strokes = 40 }
    }
}

/** The name of a [HudIcon], below it for a moment after it has been held */
object HudHint {
    private const val name = "HudHint"

    fun show(anchor: Actor, text: String) {
        val stage = anchor.stage ?: return
        stage.root.findActor<Actor>(name)?.remove()
        val strings = BaseScreen.skinStrings
        val hint = Table()
        hint.name = name
        hint.touchable = Touchable.disabled
        // A message is paper, see Design-system.md
        hint.background = strings.getUiBackground("General/Tooltip", strings.roundedEdgeRectangleSmallShape, Color.LIGHT_GRAY)
        hint.add(text.toLabel(strings.getNamedColor("text-on-paper", ImageGetter.CHARCOAL), 16, hideIcons = true)).pad(8f, 14f, 8f, 14f)
        hint.pack()
        val corner = anchor.localToStageCoordinates(com.badlogic.gdx.math.Vector2(0f, 0f))
        hint.setPosition(corner.x.coerceAtMost(stage.width - hint.width - 4f), corner.y - 4f, Align.topLeft)
        stage.addActor(hint)
        hint.addAction(Actions.sequence(Actions.delay(1.8f), Actions.fadeOut(0.2f), Actions.removeActor()))
    }
}
