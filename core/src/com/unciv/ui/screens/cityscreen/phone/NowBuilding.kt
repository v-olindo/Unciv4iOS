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

/**
 *  What the city is making, unmistakably: the words "Now building", its name, how much is done and how many turns are left, and
 *  a ring around the picture. What comes after it is numbered. With nothing in production it is gold and asks for a choice.
 */
internal class NowBuilding(private val cityScreen: CityScreen, private val style: PanelStyle) {
    private val cityView get() = cityScreen.cityView
    private val skin get() = BaseScreen.skinStrings

    fun getTitle(state: ConstructionState) = when {
        cityView.isPuppet() -> "Puppet is building"
        !state.hasEnd -> "Now producing"
        state.construction is BaseUnit -> "Now training"
        else -> "Now building"
    }

    fun ringIcon(state: ConstructionState, size: Float): Actor {
        val icon = ImageGetter.getConstructionPortrait(state.name!!, size - 16f)
        if (!state.hasEnd) return icon.apply { setSize(size - 16f, size - 16f) }
        return ProgressRing.around(icon, size - 16f, size, state.share, state.nextShare, style.accent, 6f)
    }

    /** Label, name, bar and words. [width] is what they may take. */
    fun texts(state: ConstructionState, width: Float, hasBar: Boolean = true) = Table().left().apply {
        add(style.text(getTitle(state), style.small - 2, style.accent)).left().row()
        add(style.fitted(state.name!!, style.body + 3, width)).minWidth(0f).maxWidth(width).left().row()
        if (!state.hasEnd) {
            val rate = (state.construction as? PerpetualConstruction)?.let { cityView.getProductionTooltip(it).trim() }.orEmpty()
            add(style.text(rate, style.small)).left()
            return@apply
        }
        if (hasBar) add(style.bar(width, 9f, state.share, style.accent)).size(width, 9f).left().padTop(3f).row()
        val words = turnsLeft(state.turns!!) + "  ·  " + "${state.workDone.tr()}/${state.cost.tr()}${Fonts.production}"
        add(style.fitted(words, style.small, width)).minWidth(0f).maxWidth(width).left().padTop(1f)
    }

    /** 1, 2, 3 and so on in the corner of what comes next */
    fun nextChips(state: ConstructionState, most: Int, size: Float) = Table().apply {
        for ((index, name) in state.waiting.take(most).withIndex()) add(numbered(name, index + 2, size)).size(size + 6f).padLeft(4f)
        val rest = state.waiting.size - most
        if (rest > 0) add(style.text("+" + rest.tr(), style.small, style.muted)).padLeft(6f)
    }

    fun numbered(name: String, number: Int, size: Float) = Group().apply {
        touchable = Touchable.disabled
        setSize(size + 6f, size + 6f)
        addActor(ImageGetter.getConstructionPortrait(name, size).apply { setPosition(3f, 3f) })
        val badge = Table()
        badge.background = skin.getUiBackground("WorldScreen/HudIcon/Mark", skin.roundedEdgeRectangleSmallShape, ImageGetter.CHARCOAL)
        val label = style.text(number.tr(), 15, style.accent)
        if (label.prefHeight > 20f) label.setFontScale(label.fontScaleX * 20f / label.prefHeight)
        badge.add(label).pad(0f, 5f, 0f, 5f)
        badge.pack()
        badge.setSize(badge.width.coerceAtLeast(20f), 19f)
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
            card.background = if (cityScreen.canCityBeChanged()) callingBackground() else style.card()
            fillNothing(card, maxWidth)
        } else {
            card.background = style.card()
            // The rest: picture, arrow, frame, and what comes next
            val width = (maxWidth - 172f - state.waiting.size.coerceAtMost(3) * 54f).coerceIn(190f, if (style.isPortrait) 400f else 250f)
            card.add(ringIcon(state, 84f)).size(84f).pad(4f, 6f, 4f, 10f)
            card.add(texts(state, width)).width(width)
            if (state.waiting.isNotEmpty()) {
                val next = Table()
                next.add(style.text("Next", style.small - 2, style.muted)).left().row()
                next.add(nextChips(state, 2, 42f))
                card.add(next).padLeft(12f)
            }
            card.add(style.arrow(Align.top, 20f)).pad(0f, 12f, 0f, 10f)
        }
        card.pack()
        return card
    }

    fun callingBackground() = skin.getUiBackground("MainMenuScreen/MenuButtonPrimary", skin.roundedEdgeRectangleMidShape, skin.getNamedColor("brass-200", Color.GOLD))

    private fun fillNothing(card: Table, maxWidth: Float) {
        val ink = skin.getNamedColor("text-on-brass", Color.BLACK)
        val mark = ImageGetter.getImage("OtherIcons/ExclamationMark").apply { color = ink }
        card.add(mark).size(44f).pad(8f, 14f, 8f, 12f)
        val texts = Table()
        val width = (maxWidth - 150f).coerceAtMost(300f)
        texts.add(style.fitted("Nothing is being built", style.body + 3, width, ink)).minWidth(0f).left().row()
        texts.add(style.fitted("Tap to choose", style.small, width, ink)).minWidth(0f).left()
        card.add(texts).width(width)
        card.add(style.arrow(Align.top, 22f).apply { children.first().color = ink }).pad(0f, 10f, 0f, 14f)
    }
}
