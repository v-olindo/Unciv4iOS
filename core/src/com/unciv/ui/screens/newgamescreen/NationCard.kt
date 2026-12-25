package com.unciv.ui.screens.newgamescreen

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.utils.Align
import com.unciv.Constants
import com.unciv.models.ruleset.Ruleset
import com.unciv.models.ruleset.nation.Nation
import com.unciv.models.ruleset.unique.Unique
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.diplomacyscreen.scene.LeaderFigure
import kotlin.math.pow

/**
 *  One civilization of the [QuickSetupScreen]: who leads it and what makes it special.
 *
 *  @param nation `null` for the "Random" card
 */
internal class NationCard(
    val nation: Nation?,
    private val ruleset: Ruleset,
    private val cardWidth: Float,
    /** Smaller picture and less room around it, so that the text below is in view */
    private val isShort: Boolean = false,
) : Table() {
    private companion object {
        const val emblemSize = 84f
        /** Just small enough for [LeaderFigure] to show a face, not a painting */
        const val faceSize = 108f
        const val shortFaceSize = 72f
        const val badgeSize = 38f
        const val iconSize = 44f
        const val inner = 12f
        /** Keeps the card's frame visible around the header */
        const val framePad = 8f
        const val tickSize = 34f
        const val randomEmblemSize = 46f
        /** WCAG AA for normal text */
        const val minContrast = 4.5f
    }

    private val textWidth = cardWidth - 2 * (inner + framePad)

    /** A tick in the corner and a brass frame mark the chosen card */
    private val tick = ImageGetter.getImage("OtherIcons/Checkmark").apply {
        color = BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD)
        touchable = Touchable.disabled
        setSize(tickSize, tickSize)
    }

    var isSelected = false
        set(value) {
            field = value
            tick.isVisible = value
            setSelectedBackground()
        }

    init {
        touchable = Touchable.enabled
        top()
        pad(framePad)
        setSelectedBackground()
        add(header()).growX().row()
        if (nation == null) addRandomContent()
        else {
            addAbility(nation)
            addUniques(nation)
        }
        tick.isVisible = false
        addActor(tick)
    }

    private fun setSelectedBackground() {
        // Two calls with literal paths, or UiElementDocsWriter does not list them
        val skinStrings = BaseScreen.skinStrings
        background =
            if (isSelected) skinStrings.getUiBackground("NewGameScreen/QuickSetup/CardSelected", tintColor = Color(0.25f, 0.5f, 0.55f, 1f))
            else skinStrings.getUiBackground("NewGameScreen/QuickSetup/Card", tintColor = Color(0.1f, 0.16f, 0.2f, 1f))
    }

    override fun layout() {
        super.layout()
        tick.setPosition(width - framePad - tickSize - 4f, height - framePad - tickSize - 4f)
        tick.toFront()
    }

    /** A handful of the emblems it could be */
    private fun addRandomContent() {
        addText("A civilization is picked for you when the game starts.".tr(), Color.LIGHT_GRAY)
        val emblems = Table().apply { defaults().pad(4f) }
        val nations = ruleset.nations.values.filter { it.isMajorCiv }
        val step = (nations.size / 9).coerceAtLeast(1)
        for ((index, other) in nations.filterIndexed { i, _ -> i % step == 0 }.take(9).withIndex()) {
            emblems.add(ImageGetter.getNationPortrait(other, randomEmblemSize)).size(randomEmblemSize)
            if (index % 3 == 2) emblems.row()
        }
        add(emblems).padTop(10f).row()
    }

    /** The nation's own text color where it can be read on its color, else parchment or ink */
    private fun readableOn(background: Color, wanted: Color): Color {
        fun luminance(color: Color): Float {
            fun channel(value: Float) =
                if (value <= 0.03928f) value / 12.92f else ((value + 0.055f) / 1.055f).pow(2.4f)
            return 0.2126f * channel(color.r) + 0.7152f * channel(color.g) + 0.0722f * channel(color.b)
        }
        fun contrast(a: Color, b: Color): Float {
            val x = luminance(a)
            val y = luminance(b)
            return (maxOf(x, y) + 0.05f) / (minOf(x, y) + 0.05f)
        }
        if (contrast(wanted, background) >= minContrast) return wanted
        val parchment = BaseScreen.skinStrings.getNamedColor("text", Color.WHITE)
        val ink = BaseScreen.skinStrings.getNamedColor("text-on-paper", Color.BLACK)
        return if (contrast(parchment, background) >= contrast(ink, background)) parchment else ink
    }

    /**
     *  The picture identifying the civilization: the leader's face with the emblem in the corner, or only the emblem
     */
    private fun leaderArt(): Actor {
        if (nation == null) return ImageGetter.getRandomNationPortrait(emblemSize)
        if (!LeaderFigure.hasFace(nation)) return ImageGetter.getNationPortrait(nation, emblemSize)
        val group = Group()
        val size = if (isShort) shortFaceSize else faceSize
        group.setSize(size, size)
        group.addActor(LeaderFigure(nation, size))
        val emblem = ImageGetter.getNationPortrait(nation, badgeSize)
        emblem.setPosition(size + badgeSize * 0.25f, 0f, Align.bottomRight)
        group.addActor(emblem)
        return group
    }

    private fun header(): Table {
        val header = Table()
        val outer = nation?.getOuterColor()?.cpy() ?: Color(0.2f, 0.2f, 0.25f, 1f)
        val textColor = readableOn(outer, nation?.getInnerColor()?.cpy() ?: Color.WHITE)
        header.background = ImageGetter.getWhiteDotDrawable().tint(outer)
        header.pad(if (isShort) 4f else inner)
        val art = leaderArt()
        header.add(art).size(art.width, art.height).padBottom(if (isShort) 0f else 6f).row()
        val title = if (nation == null) Constants.random.tr() else nation.leaderName.tr(hideIcons = true)
        header.add(title.toLabel(textColor, 26, Align.center, true).apply { wrap = true }).width(textWidth).row()
        if (nation != null)
            header.add(nation.name.toLabel(textColor, 18, Align.center, true)).row()
        return header
    }

    private fun addText(text: String, color: Color = Color.WHITE, fontSize: Int = 18) {
        val label = text.toLabel(color, fontSize, Align.center)
        label.wrap = true
        add(label).width(textWidth).pad(6f, inner, 2f, inner).row()
    }

    private fun addAbility(nation: Nation) {
        if (nation.uniqueName.isNotEmpty())
            addText(nation.uniqueName.tr(), BaseScreen.skinStrings.getNamedColor("brass-200", Color.GOLD), 22)
        val text = if (nation.uniqueText.isNotEmpty()) nation.uniqueText.tr()
            else nation.uniqueObjects.filterNot(Unique::isHiddenToUsers).joinToString("\n") { it.getDisplayText().tr() }
        if (text.isNotEmpty()) addText(text)
    }

    private fun addUniques(nation: Nation) {
        fun isOwn(uniqueTo: String?) = uniqueTo != null && nation.matchesFilter(uniqueTo)
        for (unit in ruleset.units.values.filter { isOwn(it.uniqueTo) })
            addUnique(ImageGetter.getConstructionPortrait(unit.name, iconSize), unit.name, unit.replaces)
        for (building in ruleset.buildings.values.filter { isOwn(it.uniqueTo) })
            addUnique(ImageGetter.getConstructionPortrait(building.name, iconSize), building.name, building.replaces)
        for (improvement in ruleset.tileImprovements.values.filter { isOwn(it.uniqueTo) })
            addUnique(ImageGetter.getImprovementPortrait(improvement.name, iconSize), improvement.name, null)
    }

    private fun addUnique(icon: Actor, name: String, replaces: String?) {
        val names = Table().apply { defaults().left() }
        val nameWidth = textWidth - iconSize - 8f
        names.add(name.toLabel(fontSize = 20, hideIcons = true).apply { wrap = true }).width(nameWidth).row()
        if (replaces != null)
            names.add("Replaces [$replaces]".toLabel(Color.LIGHT_GRAY, 16, hideIcons = true)
                .apply { wrap = true }).width(nameWidth)
        val row = Table()
        row.add(icon).size(iconSize).padRight(8f)
        row.add(names)
        add(row).left().pad(if (isShort) 2f else 6f, inner, 2f, inner).row()
    }
}
