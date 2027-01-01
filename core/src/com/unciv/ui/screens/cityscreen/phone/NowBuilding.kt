package com.unciv.ui.screens.cityscreen.phone

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.models.ruleset.PerpetualConstruction
import com.unciv.models.ruleset.unit.BaseUnit
import com.unciv.models.translations.tr
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.cityscreen.CityScreen
import com.unciv.ui.theme.PanelStyle
import com.unciv.ui.theme.PanelStyle.Companion.blocksMap
import com.unciv.ui.theme.ThemeStyles

/**
 *  What the city is making, unmistakably: the words "Now building", its name, how much is done and how many turns are left, and
 *  a ring around the picture. What comes after it is numbered. With nothing in production it is gold and asks for a choice.
 */
internal class NowBuilding(private val cityScreen: CityScreen, private val style: PanelStyle) {
    private val cityView get() = cityScreen.cityView
    private val skin get() = BaseScreen.skinStrings
    val ringSize = style.touch * 1.25f
    /** Of the block with the turns */
    val turnsWidth = style.touch * 1.3f

    private fun getTitle(state: ConstructionState) = when {
        cityView.isPuppet() -> "The puppet is building"
        !state.hasEnd -> "Now producing"
        state.construction is BaseUnit -> "Now training"
        else -> "Now building"
    }

    fun ringIcon(state: ConstructionState, size: Float = ringSize): Actor {
        val icon = ImageGetter.getConstructionPortrait(state.name!!, size - 20f)
        if (!state.hasEnd) return Group().apply { setSize(size, size); addActor(icon); icon.setPosition(size / 2, size / 2, Align.center) }
        return ProgressRing.around(icon, size - 20f, size, state.share, state.nextShare, style.accent, 8f)
    }

    /** Label, name, bar and how much is done. [width] is what they may take. */
    fun texts(state: ConstructionState, width: Float) = Table().left().apply {
        add(style.shrunk(getTitle(state), style.small, width, style.accent)).left().row()
        add(style.fitted(state.name!!, style.body + 3, width)).minWidth(0f).maxWidth(width).left().row()
        if (!state.hasEnd) {
            val rate = (state.construction as? PerpetualConstruction)?.let { cityView.getProductionTooltip(it).trim() }.orEmpty()
            add(style.fitted(rate, style.body, width)).minWidth(0f).left()
            return@apply
        }
        val done = style.text("${state.workDone.tr()}/${state.cost.tr()}${Fonts.production}", style.small)
        val line = Table()
        val barWidth = (width - done.prefWidth - 14f).coerceAtLeast(30f)
        line.add(style.bar(barWidth, 13f, state.share, style.accent)).size(barWidth, 13f).padRight(8f)
        line.add(done)
        add(line).left().padTop(3f)
    }

    /** The number large, what it counts below it, as on the worker's sheet. `null` for what has no end. */
    fun turnsLeft(state: ConstructionState): Table? {
        val turns = state.turns?.coerceAtLeast(1) ?: return null
        return turnsBlock(turns, if (turns == 1) "turn left" else "turns left", turnsWidth, 44)
    }

    fun turnsBlock(turns: Int, word: String, width: Float, size: Int) = Table().apply {
        val scale = if (style.isPhone) 1f else 0.8f
        add(style.fitted(turns.tr(), (size * scale).toInt(), width, ThemeStyles.headingColor)).row()
        // In two lines rather than too small to read
        val translated = word.tr()
        val isLong = style.text(translated, style.small - 1).prefWidth > width * 1.15f
        for (line in if (isLong) translated.split(' ', limit = 2) else listOf(translated))
            add(style.shrunk(line, style.small - 1, width, style.muted)).padTop(if (isLong) -5f else 0f).row()
    }

    /** 2, 3 and so on in the corner of what comes next */
    fun nextChips(state: ConstructionState, most: Int, size: Float) = Table().apply {
        val shown = if (state.waiting.size == most + 1) most + 1 else most // "+1" would take as much room
        for ((index, name) in state.waiting.take(shown).withIndex()) add(numbered(name, index + 2, size)).size(size + 6f).padLeft(4f)
        val rest = state.waiting.size - shown
        if (rest > 0) add(style.text("+" + rest.tr(), style.small, style.muted)).padLeft(6f)
    }

    fun numbered(name: String, number: Int, size: Float) = Group().apply {
        touchable = Touchable.disabled
        setSize(size + 6f, size + 6f)
        addActor(ImageGetter.getConstructionPortrait(name, size).apply { setPosition(3f, 3f) })
        val badge = Table()
        badge.background = skin.getUiBackground("WorldScreen/HudIcon/Mark", skin.roundedEdgeRectangleSmallShape, ImageGetter.CHARCOAL)
        // At every font size, and on the smaller icons of a tablet, most of the icon stays in view
        val height = (size * 0.46f).coerceAtMost(20f)
        val label = style.text(number.tr(), 16, style.accent)
        if (label.prefHeight > height + 1f) label.setFontScale(label.fontScaleX * (height + 1f) / label.prefHeight)
        badge.add(label).pad(0f, 4f, 0f, 4f)
        badge.pack()
        badge.setSize(badge.width.coerceAtLeast(height), height)
        badge.setPosition(width, 0f, Align.bottomRight)
        addActor(badge)
    }

    /** The card in the corner. Opens the choices. */
    fun card(maxWidth: Float, onTap: () -> Unit): Table {
        val state = ConstructionState(cityView)
        val card = Table().blocksMap()
        card.touchable = Touchable.enabled
        card.onClick { onTap() }
        if (state.name == null) {
            // On gold only if the player is the one to choose
            card.background = if (cityScreen.canCityBeChanged()) callingBackground() else style.card()
            fillNothing(card, maxWidth)
        } else {
            card.background = style.card()
            val turns = turnsLeft(state)
            val mostChips = if (style.isPortrait) 1 else 2
            val waiting = state.waiting.size.coerceAtMost(mostChips + 1)
            val chipSize = style.touch * 0.58f
            val others = ringSize + 24f + (if (turns != null) turnsWidth + 6f else 0f) + 42f + if (waiting > 0) waiting * (chipSize + 12f) + 12f else 0f
            val width = (maxWidth - others - card.padLeft - card.padRight).coerceIn(style.touch * 2f, if (style.isPortrait) 400f else style.touch * 2.9f)
            card.add(ringIcon(state)).size(ringSize).pad(5f, 8f, 5f, 12f)
            card.add(texts(state, width)).width(width)
            if (turns != null) card.add(turns).width(turnsWidth).padLeft(6f)
            if (waiting > 0) {
                val next = Table()
                next.add(style.shrunk("Next", style.small - 2, chipSize * 2, style.muted)).left().padLeft(4f).row()
                next.add(nextChips(state, mostChips, chipSize))
                card.add(next).padLeft(8f)
            }
            card.add(style.arrow(Align.top, 20f)).pad(0f, 10f, 0f, 12f)
        }
        card.pack()
        return card
    }

    fun callingBackground() = skin.getUiBackground("MainMenuScreen/MenuButtonPrimary", skin.roundedEdgeRectangleMidShape, skin.getNamedColor("brass-200", Color.GOLD))

    private fun fillNothing(card: Table, maxWidth: Float) {
        val isCalling = cityScreen.canCityBeChanged()
        val ink = if (isCalling) skin.getNamedColor("text-on-brass", Color.BLACK) else Color.WHITE
        card.add(ImageGetter.getImage("OtherIcons/ExclamationMark").apply { color = ink }).size(style.touch * 0.7f).pad(14f, 16f, 14f, 14f)
        val texts = Table()
        val width = (maxWidth - 170f).coerceAtMost(style.touch * 4.6f)
        texts.add(style.shrunk("Nothing is being built", style.title, width, ink)).left().row()
        if (isCalling) texts.add(style.fitted("Tap to choose", style.body, width, ink)).minWidth(0f).left()
        card.add(texts).minWidth(0f).expandX().left()
        card.add(style.arrow(Align.top, 24f).apply { children.first().color = ink }).pad(0f, 16f, 0f, 16f)
    }
}
