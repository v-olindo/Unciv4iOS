package com.unciv.ui.screens.worldscreen.moments

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.InputEvent
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.actions.Actions
import com.badlogic.gdx.scenes.scene2d.actions.TemporalAction
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Container
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.utils.ClickListener
import com.badlogic.gdx.utils.Align
import com.unciv.UncivGame
import com.unciv.logic.civilization.Civilization
import com.unciv.models.UncivSound
import com.unciv.models.translations.tr
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.audio.SoundPlayer
import com.unciv.ui.components.extensions.setFontColor
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.KeyCharAndCode
import com.unciv.ui.components.input.KeyboardBinding
import com.unciv.ui.components.input.keyShortcuts
import com.unciv.ui.components.input.onActivation
import com.unciv.ui.components.input.ActivationTypes
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.popups.Popup
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.theme.ThemeStyles
import com.unciv.ui.theme.withTrueIcons
import com.unciv.utils.Haptics
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

/** Shows [moments][MomentQueue] one after the other. A tap anywhere goes on. */
internal class MomentPopup(private val worldScreen: WorldScreen, private val civ: Civilization, private val queue: MomentQueue) : Popup(worldScreen, Scrollability.None) {
    private companion object {
        /** Taps right after the card appears were meant for what was there before */
        const val ignoreTapsMillis = 250L
        val closeUpKinds = setOf(MomentKind.WonderBuilt, MomentKind.NaturalWonderFound, MomentKind.CityFounded, MomentKind.CityCaptured)
    }

    private var shownAt = 0L
    private val dimming = background

    init {
        innerTable.background = null
        innerTable.pad(0f)
        innerTable.defaults().pad(0f)
        addListener(object : ClickListener() {
            override fun clicked(event: InputEvent, x: Float, y: Float) {
                if (event.target.firstAscendant(Button::class.java) == null) next()
            }
        })
        onActivation(ActivationTypes.Keystroke, UncivSound.Silent) { next() }
        for (key in arrayOf(KeyCharAndCode.BACK, KeyCharAndCode.RETURN)) keyShortcuts.add(key)
        keyShortcuts.add(KeyboardBinding.NextTurnAlternate)
        // Nothing may be left behind when the screen's other popups had to wait
        closeListeners.add {
            worldScreen.shouldUpdate = true
            worldScreen.mapHolder.map3d?.endCloseUp()
        }
        showCurrent()
        open()
    }

    private fun next() {
        if (System.currentTimeMillis() - shownAt < ignoreTapsMillis) return
        if (queue.next()) showCurrent() else close()
    }

    private fun skipAll() {
        queue.skipAll()
        close()
    }

    private fun showCurrent() {
        val moment = queue.current ?: return
        val content = MomentContent.of(moment, civ, worldScreen, ::skipAll)
        shownAt = System.currentTimeMillis()

        innerTable.clearChildren()
        val stage = worldScreen.stage
        innerTable.add(MomentCard(content, !queue.hasNext, min(620f, stage.width - 32f))).row()
        val footer = Table()
        footer.background = BaseScreen.skinStrings.getUiBackground("WorldScreen/Moment/Footer", BaseScreen.skinStrings.roundedEdgeRectangleShape, Color(0.05f, 0.1f, 0.12f, 0.9f))
        footer.add("Tap to continue".toLabel(BaseScreen.skinStrings.getNamedColor("text-muted", Color.LIGHT_GRAY), 18)).pad(8f)
        if (queue.size > 1)
            footer.add("${queue.position.tr()}/${queue.size.tr()}".toLabel(fontSize = 18)).pad(8f, 20f, 8f, 8f)
        if (queue.hasNext) {
            val skip = "Skip all".toTextButton()
            skip.onClick { skipAll() }
            footer.add(skip).padLeft(20f)
        }
        innerTable.add(footer).minHeight(50f).padTop(12f)
        invalidateHierarchy()
        if (this.stage != null) {
            innerTable.pack()
            validate()
        }

        SoundPlayer.play(content.sound)
        Haptics.light()
        val music = UncivGame.Current.musicController
        content.music?.let { (prefix, moods) -> music.chooseTrack(prefix, moods, MusicTrackChooserFlags.setSpecific) }
        content.voice?.let { music.playVoice(it) }
        showOnMap(moment)
    }

    /** On the 3D map the camera goes to where it happened, and close to what can be seen there, with the card to the side */
    private fun showOnMap(moment: Moment) {
        val mapHolder = worldScreen.mapHolder
        val map3d = mapHolder.map3d ?: return
        moment.location?.let { mapHolder.setCenterPosition(it, selectUnit = false) }
        val tile = moment.location?.let { location -> mapHolder.tileGroups.keys.firstOrNull { it.position() == location } }
        val isCloseUp = tile != null && moment.kind in closeUpKinds && worldScreen.stage.width > worldScreen.stage.height
        if (isCloseUp) map3d.startCloseUp(tile!!, wonder = moment.subject) else map3d.endCloseUp()
        // Do not dim what the camera is showing
        background = if (isCloseUp) null else dimming
        if (isCloseUp) right().padRight(max(24f, worldScreen.stage.width * 0.05f)) else center().padRight(0f)
        invalidate()
    }
}

/** A parchment that unrolls to show one moment. Its animations end by themselves, so that rendering can go idle. */
internal class MomentCard(content: MomentContent, showButton: Boolean, cardWidth: Float) : Container<Table>() {
    private companion object {
        const val unrollSeconds = 0.35f
        const val rollHeight = 16f
    }

    private val strings = BaseScreen.skinStrings
    private val paper = strings.getUiBackground("WorldScreen/Moment/Card", strings.roundedEdgeRectangleShape, Color(0.93f, 0.87f, 0.74f, 1f))
    private val roll = strings.getUiBackground("WorldScreen/Moment/Roll", strings.roundedEdgeRectangleSmallShape, Color(0.75f, 0.64f, 0.42f, 1f))
    private val ink = ThemeStyles.textColorOn("WorldScreen/Moment/Card", Color(0.17f, 0.13f, 0.07f, 1f))
    private val fadedInk = strings.getNamedColor("brass-800", ink)
    private val table = Table()
    private val textWidth = cardWidth - 64f

    /** Shown part of the height, 0 to 1 */
    private var unrolled = 0f

    init {
        actor = table
        fillX()
        width(cardWidth - 48f)
        pad(26f, 24f, 24f, 24f)
        table.touchable = Touchable.childrenOnly
        touchable = Touchable.enabled

        table.add(content.kicker.toText(18, fadedInk)).width(textWidth).padBottom(6f).row()
        val art = Container(content.art).size(content.art.width, content.art.height)
        art.isTransform = true
        table.add(art).padBottom(8f).row()
        table.add(content.title.toText(38, ink)).width(textWidth).row()
        table.add(Flourish()).size(min(360f, textWidth), 16f).pad(2f, 0f, 8f, 0f).row()
        content.count?.let { (number, unit) ->
            val label = "".toText(26, ink, isWrapped = false)
            table.add(label).padBottom(6f).row()
            addAction(CountUp(label, number, unit, ink))
        }
        for (line in content.lines) table.add(line.toText(18, ink)).width(textWidth).padBottom(4f).row()
        if (content.icons.isNotEmpty()) table.add(icons(content.icons)).padTop(4f).row()
        if (content.quote.isNotBlank()) table.add(content.quote.toText(16, fadedInk)).width(textWidth).padTop(8f).row()
        // The button leaves for something else, so it has to wait for the last card
        if (showButton) content.button?.let { (text, action) ->
            val button = text.toTextButton()
            ThemeStyles.setPrimary(button, Color.GREEN)
            button.onClick { action() }
            table.add(button).padTop(10f).minWidth(200f)
        }

        art.setOrigin(content.art.width / 2, content.art.height / 2)
        art.setScale(0.6f)
        art.addAction(Actions.sequence(Actions.delay(0.12f), Actions.scaleTo(1f, 1f, 0.35f, Interpolation.swingOut)))
        addAction(object : TemporalAction(unrollSeconds, Interpolation.pow3Out) {
            override fun update(percent: Float) { unrolled = percent }
        })
    }

    private fun String.toText(size: Int, color: Color, isWrapped: Boolean = true) = Label(withTrueIcons(this, color), "".toLabel(Color(1f, 1f, 1f, 1f), size).style).apply {
        setFontColor(Color(1f, 1f, 1f, 1f))
        setFontScale("".toLabel(fontSize = size).fontScaleX)
        setAlignment(Align.center)
        wrap = isWrapped
    }

    /** Icons with names in two columns */
    private fun icons(icons: List<Pair<Actor, String>>): Table {
        val grid = Table()
        val columns = if (icons.size == 1) 1 else 2
        val columnWidth = textWidth / 2 - 12f
        for ((index, entry) in icons.withIndex()) {
            val (icon, name) = entry
            val cell = Table().left()
            cell.add(icon).size(icon.width, icon.height).padRight(8f)
            val label = Label(name, "".toLabel(ink, 18).style)
            label.setFontScale("".toLabel(fontSize = 18).fontScaleX)
            val space = columnWidth - 54f
            label.wrap = label.prefWidth > space
            if (label.wrap) cell.add(label).width(space) else cell.add(label)
            if (columns == 1) grid.add(cell) else grid.add(cell).width(columnWidth).left()
            grid.columnDefaults(index % columns).pad(3f, 4f, 3f, 4f)
            if ((index + 1) % columns == 0) grid.row()
        }
        return grid
    }

    override fun draw(batch: Batch, parentAlpha: Float) {
        validate()
        val shownHeight = height * (0.08f + 0.92f * unrolled)
        val bottom = y + (height - shownHeight) / 2
        batch.setColor(1f, 1f, 1f, parentAlpha)
        paper.draw(batch, x, bottom, width, shownHeight)
        if (unrolled >= 1f) super.draw(batch, parentAlpha)
        else {
            batch.flush() // or the clipping hides what was drawn before
            if (clipBegin(x, bottom, width, shownHeight)) {
                super.draw(batch, parentAlpha)
                batch.flush()
                clipEnd()
            }
        }
        batch.setColor(1f, 1f, 1f, parentAlpha)
        roll.draw(batch, x - 8f, bottom - rollHeight / 2, width + 16f, rollHeight)
        roll.draw(batch, x - 8f, bottom + shownHeight - rollHeight / 2, width + 16f, rollHeight)
    }

    private class CountUp(private val label: Label, private val number: Int, private val unit: String, private val color: Color) :
        TemporalAction(0.7f, Interpolation.pow2Out) {
        override fun update(percent: Float) = label.setText(withTrueIcons("${(number * percent).roundToInt().tr()} $unit", color))
    }

    /** A brass rule with a diamond, growing from the middle */
    private inner class Flourish : Actor() {
        private val brass = strings.getNamedColor("brass-600", Color(0.61f, 0.45f, 0.22f, 1f))
        private val dot = ImageGetter.getWhiteDotDrawable().region
        private var grown = 0f

        init {
            touchable = Touchable.disabled
            addAction(Actions.delay(0.15f, object : TemporalAction(0.4f, Interpolation.pow3Out) {
                override fun update(percent: Float) { grown = percent }
            }))
        }

        override fun draw(batch: Batch, parentAlpha: Float) {
            batch.setColor(brass.r, brass.g, brass.b, parentAlpha)
            val middleX = x + width / 2
            val middleY = y + height / 2
            val length = (width / 2 - 14f) * grown
            batch.draw(dot, middleX - 14f - length, middleY - 1f, length, 2f)
            batch.draw(dot, middleX + 14f, middleY - 1f, length, 2f)
            val size = 9f * grown
            batch.draw(dot, middleX - size / 2, middleY - size / 2, size / 2, size / 2, size, size, 1f, 1f, 45f)
        }
    }
}
