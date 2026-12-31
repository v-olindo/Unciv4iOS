package com.unciv.ui.screens.worldscreen.moments

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.math.Interpolation
import com.badlogic.gdx.math.MathUtils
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
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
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
    override val easesIn get() = false
    private companion object {
        /** Taps right after the card appears were meant for what was there before */
        const val ignoreTapsMillis = 250L
        /** What an upright screen keeps free at its top: the safe area and some air */
        const val TOP_BAR_ROOM = 90f
        val closeUpKinds = setOf(MomentKind.WonderBuilt, MomentKind.NaturalWonderFound, MomentKind.CityFounded, MomentKind.CityCaptured,
            MomentKind.CityLiberated, MomentKind.CityLost, MomentKind.CivilianLost,
            MomentKind.CityRazed)
    }

    private var shownAt = 0L
    /** Where the player was looking before the cards took the camera to their places */
    private val viewBefore = worldScreen.mapHolder.run { if (map3d == null) null else scrollX to scrollY }
    /** After the loss of a city the camera stays there, that is where the player is needed */
    private var isStayingThere = false
    private var lastSound = UncivSound.Silent
    private val scrim = background
    /** What was hidden so that only the map is behind the card: buttons, banners, lens legends, toasts */
    private val hiddenHud = HashSet<Actor>()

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
            restoreHud()
            worldScreen.lensController.isPaused = false
            worldScreen.shouldUpdate = true
            worldScreen.mapHolder.map3d?.endCloseUp()
            if (viewBefore != null && !isStayingThere) worldScreen.mapHolder.run {
                scrollX = viewBefore.first
                scrollY = viewBefore.second
                updateVisualScroll()
            }
        }
        worldScreen.lensController.isPaused = true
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
        if (moment.kind == MomentKind.CityLost || moment.kind == MomentKind.CivilianLost) {
            isStayingThere = true
            UncivGame.Current.returnView.forget()
            moment.location?.let(worldScreen::stayAt)
        }
        val content = MomentContent.of(moment, civ, worldScreen, ::skipAll)
        shownAt = System.currentTimeMillis()

        innerTable.clearChildren()
        val stage = worldScreen.stage
        // In 3D the place itself is the best picture. The card moves aside, as the camera puts the place in the middle.
        val place = if (worldScreen.mapHolder.map3d != null) moment.location else null
        hideHud()
        background = if (place == null) scrim else null
        val isPortrait = stage.height > stage.width
        val cell = getCell(innerTable).expand().center()
        if (place != null) { if (isPortrait) cell.bottom() else cell.right() }
        cell.padRight(if (place != null && !isPortrait) 20f else 0f)
        val width = if (place != null && !isPortrait) min(620f, stage.width / 2 - 130f) else min(620f, stage.width - 32f)
        innerTable.add(MomentCard(content, !queue.hasNext, width)).row()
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

        // The last card's fanfare may still be playing
        if (lastSound != UncivSound.Silent) SoundPlayer.get(lastSound)?.resource?.stop()
        lastSound = content.sound
        SoundPlayer.play(content.sound)
        when (moment.kind) {
            MomentKind.Victory, MomentKind.CityCaptured, MomentKind.CityLiberated, MomentKind.WonderBuilt,
            MomentKind.EraEntered, MomentKind.GoldenAgeBegun -> Haptics.celebrate()
            MomentKind.Defeat, MomentKind.CityLost, MomentKind.CivilianLost, MomentKind.WarDeclared -> Haptics.heavy()
            else -> Haptics.light()
        }
        val music = UncivGame.Current.musicController
        content.music?.let { (prefix, moods) -> music.chooseTrack(prefix, moods, MusicTrackChooserFlags.setSpecific) }
        content.voice?.let { music.playVoice(it) }
        // On the 3D map the camera goes low and close to what can be seen there
        val map3d = worldScreen.mapHolder.map3d
        // Only the view moves: a tile selected by it would make a battle forecast from whatever unit is selected
        if (place != null) worldScreen.mapHolder.panTo(place, immediately = false)
        val tile = place?.let { location -> worldScreen.mapHolder.tileGroups.keys.firstOrNull { it.position() == location } }
        // Upright the card lies below, and the place belongs in the middle of what is left above it
        val cardTop = innerTable.prefHeight + worldScreen.safeAreaBoundsInWorld().y
        val raise = if (isPortrait) (cardTop + (stage.height - cardTop - TOP_BAR_ROOM) / 2) / stage.height - 0.5f else 0f
        // Beside it otherwise, in the middle of what is left of the screen
        val aside = if (isPortrait) 0f else worldScreen.safeAreaBoundsInWorld().let { it.x + it.x + it.width - 20f - innerTable.prefWidth } / 2 / stage.width - 0.5f
        if (map3d != null && tile != null && moment.kind in closeUpKinds) map3d.startCloseUp(tile, wonder = moment.subject, raise = raise, aside = aside)
        else map3d?.endCloseUp()
    }

    private fun hideHud() {
        for (actor in worldScreen.stage.actors) {
            // Fading would be nicer, but some parts of the HUD draw without regard to their opacity
            if (actor === worldScreen.mapHolder || actor is Popup || !actor.isVisible) continue
            hiddenHud += actor
            actor.isVisible = false
        }
    }

    /** The world screen may show parts of its HUD again when it updates */
    override fun act(delta: Float) {
        super.act(delta)
        hideHud()
    }

    private fun restoreHud() {
        for (actor in hiddenHud) actor.isVisible = true
        hiddenHud.clear()
    }
}

/** A parchment that unrolls to show one moment. Its animations end by themselves, so that rendering can go idle. */
internal class MomentCard(content: MomentContent, showButton: Boolean, cardWidth: Float) : Container<Table>() {
    private companion object {
        const val unrollSeconds = 0.35f
        const val rollHeight = 16f
        const val bannerHeight = 168f
        const val rayCount = 18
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

        if (content.bannerColor == null) table.add(content.kicker.toText(18, fadedInk)).width(textWidth).padBottom(6f).row()
        val art = Container(content.art).size(content.art.width, content.art.height)
        art.isTransform = true
        if (content.bannerColor == null) table.add(art).padBottom(8f).row()
        else {
            // The picture comes first, right below the roll
            padTop(12f)
            table.add(Banner(art, content.bannerColor, content.picture)).size(cardWidth - 24f, bannerHeight).padBottom(8f).row()
            table.add(content.kicker.toText(18, fadedInk)).width(textWidth).padBottom(8f).row()
        }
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

    /** Emblem in front of the sun's rays in the era's color, or a picture instead */
    private inner class Banner(emblem: Actor, eraColor: Color, private val picture: Drawable?) : Table() {
        private val brass = strings.getNamedColor("brass-200", Color.GOLD)
        private val rule = strings.getNamedColor("brass-600", Color.BROWN)
        private val ground = eraColor.cpy().lerp(strings.getNamedColor("ink-900", Color.BLACK), 0.5f)
        private val texture = ImageGetter.getWhiteDotDrawable().region
        private val vertices = FloatArray(20)
        private var opened = 0f

        init {
            touchable = Touchable.disabled
            if (picture == null) add(emblem)
            addAction(object : TemporalAction(0.7f, Interpolation.pow3Out) {
                override fun update(percent: Float) { opened = percent }
            })
        }

        override fun draw(batch: Batch, parentAlpha: Float) {
            validate()
            batch.setColor(ground.r, ground.g, ground.b, parentAlpha)
            batch.draw(texture, x, y, width, height)
            batch.flush()
            if (clipBegin(x, y, width, height)) {
                if (picture == null) drawRays(batch, parentAlpha) else drawPicture(batch, parentAlpha)
                batch.flush()
                clipEnd()
            }
            batch.setColor(rule.r, rule.g, rule.b, parentAlpha)
            batch.draw(texture, x, y, width, 2f)
            batch.draw(texture, x, y + height - 2f, width, 2f)
            super.draw(batch, parentAlpha)
        }

        /** Fills the banner and keeps the proportions, moving a little closer while it opens */
        private fun drawPicture(batch: Batch, parentAlpha: Float) {
            val image = picture!!
            val scale = max(width / image.minWidth, height / image.minHeight) * (1.08f - 0.08f * opened)
            val w = image.minWidth * scale
            val h = image.minHeight * scale
            batch.setColor(1f, 1f, 1f, parentAlpha)
            image.draw(batch, x + (width - w) / 2, y + (height - h) / 2, w, h)
        }

        private fun drawRays(batch: Batch, parentAlpha: Float) {
            val centerX = x + width / 2
            val centerY = y + height / 2
            val length = width * 0.6f * opened
            val step = MathUtils.PI2 / rayCount
            val inside = Color.toFloatBits(brass.r, brass.g, brass.b, 0.34f * parentAlpha)
            val outside = Color.toFloatBits(brass.r, brass.g, brass.b, 0.04f * parentAlpha)
            val u = (texture.u + texture.u2) / 2
            val v = (texture.v + texture.v2) / 2
            fun vertex(index: Int, vertexX: Float, vertexY: Float, color: Float) {
                vertices[index * 5] = vertexX
                vertices[index * 5 + 1] = vertexY
                vertices[index * 5 + 2] = color
                vertices[index * 5 + 3] = u
                vertices[index * 5 + 4] = v
            }
            for (ray in 0 until rayCount) {
                val from = (ray + 0.35f * opened) * step
                val to = from + step / 2
                // A triangle: two corners of the quad are the same
                vertex(0, centerX, centerY, inside)
                vertex(1, centerX + MathUtils.cos(from) * length, centerY + MathUtils.sin(from) * length, outside)
                vertex(2, centerX + MathUtils.cos(to) * length, centerY + MathUtils.sin(to) * length, outside)
                vertex(3, centerX, centerY, inside)
                batch.draw(texture.texture, vertices, 0, vertices.size)
            }
        }
    }

    private class CountUp(private val label: Label, private val number: Int, private val unit: String, private val color: Color) :
        TemporalAction(0.7f, Interpolation.pow2Out) {
        override fun update(percent: Float) {
            label.setText(withTrueIcons("${(number * percent).roundToInt().tr()} $unit", color))
            // Now, not while drawing: new glyphs change textures the batch is using
            label.validate()
        }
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
