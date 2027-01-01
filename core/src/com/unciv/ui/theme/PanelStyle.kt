package com.unciv.ui.theme

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Group
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.badlogic.gdx.utils.Align
import com.unciv.models.stats.Stat
import com.unciv.models.stats.Stats
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.darken
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toStringSigned
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.fonts.Fonts
import com.unciv.ui.components.widgets.AutoScrollPane
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.images.StatArt
import com.unciv.ui.images.padTopDescent
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.utils.Display
import kotlin.math.roundToInt

/**
 *  Sizes and small building blocks for screens made of panels, like the city and diplomacy screens.
 *  All lengths are stage units. On a phone in landscape 1 unit is about 0.62 pt.
 */
class PanelStyle(val isPortrait: Boolean) {
    val isPhone = Display.isPhoneSized()
    /** @see minTouchSize */
    val touch = minTouchSize
    val gap = 8f
    val body = if (isPhone) 22 else 18
    val small = if (isPhone) 19 else 15
    val value = if (isPhone) 26 else 22
    /** The city's name */
    val title = if (isPhone) 28 else 24
    val icon = if (isPhone) 48f else 40f
    /** For icons that stand in a line of [body] text */
    val inline = if (isPhone) 24f else 20f

    private val skinStrings get() = BaseScreen.skinStrings
    private val base get() = skinStrings.skinConfig.baseColor
    val muted: Color get() = skinStrings.getNamedColor("text-muted", Color.LIGHT_GRAY)
    val accent: Color get() = skinStrings.getNamedColor("brass-400", Color.GOLD)
    val good: Color get() = ThemeStyles.goodColor(Color(0.55f, 0.9f, 0.55f, 1f))
    val bad: Color get() = ThemeStyles.badColor(Color(1f, 0.5f, 0.45f, 1f))
    private val groove: Color get() = skinStrings.getNamedColor("ink-950", ImageGetter.CHARCOAL)

    //region Backgrounds
    fun panel(): Drawable = skinStrings.getUiBackground("General/Panels/Panel",
        skinStrings.roundedEdgeRectangleMidShape, base.darken(0.65f).apply { a = 0.96f })
    fun card(): Drawable = skinStrings.getUiBackground("General/Panels/Card",
        skinStrings.roundedEdgeRectangleMidShape, base.darken(0.65f).apply { a = 0.98f })
    fun chip(): Drawable = skinStrings.getUiBackground("General/Panels/Chip",
        skinStrings.roundedEdgeRectangleSmallShape, base.darken(0.6f).apply { a = 0.95f })
    fun row(): Drawable = skinStrings.getUiBackground("General/Panels/Row", tintColor = base.darken(0.5f))
    fun rowSelected(): Drawable = skinStrings.getUiBackground("General/Panels/RowSelected", tintColor = base)
    fun section(): Drawable = skinStrings.getUiBackground("General/Panels/Section", tintColor = base.darken(0.3f))
    //endregion

    fun text(text: String, size: Int = body, color: Color = Color.WHITE, hideIcons: Boolean = false): Label =
        if (!hideIcons) text.toLabel(color, size)
        // toLabel would still add the icon to the name of a stat
        else "".toLabel(color, size).apply { setText(text.tr(hideIcons = true, hideStats = true)) }

    fun wrapped(text: String, size: Int = body, color: Color = Color.WHITE, hideIcons: Boolean = false): Label =
        text(text, size, color, hideIcons).apply { wrap = true }

    /** Cut off with dots if the cell is too narrow. The cell needs a `minWidth(0f)`. */
    fun ellipsis(text: String, size: Int = body, color: Color = Color.WHITE): Label =
        text(text, size, color, hideIcons = true).apply { setEllipsis(true) }

    /** Shrinks to fit into [width], and only cuts off what is still too long at three quarters of the size */
    fun fitted(text: String, size: Int, width: Float, color: Color = Color.WHITE): Label {
        val label = ellipsis(text, size, color)
        val share = width / text(text, size, hideIcons = true).prefWidth
        if (share < 1f) label.setFontScale(label.fontScaleX * share.coerceAtLeast(0.75f))
        return label
    }

    fun textButton(text: String, isPrimary: Boolean = false, styleName: String? = null): TextButton {
        val style = if (isPrimary) "positive" else styleName ?: "default"
        val button = text.toTextButton(BaseScreen.skin.get(style, TextButton.TextButtonStyle::class.java))
        fitText(button)
        button.labelCell.pad(0f, 6f, 0f, 6f)
        return button
    }

    /** Absolute, because [Label.setFontScale] replaces the scale of the font */
    fun fitText(button: TextButton) = button.label.setFontScale(body / Fonts.ORIGINAL_FONT_SIZE)

    fun iconButton(icon: Actor, iconSize: Float = touch * 0.4f): Button {
        val button = Button(BaseScreen.skin)
        button.clearChildren()
        button.add(icon).size(iconSize)
        button.pad(0f)
        return button
    }

    fun iconButton(imageName: String) = iconButton(ImageGetter.getImage(imageName).apply { color = ThemeStyles.headingColor })

    /** Three dots */
    fun moreButton(): Button {
        val dots = Table()
        repeat(3) { dots.add(ImageGetter.getCircle(ThemeStyles.headingColor, 6f)).size(6f).pad(2.5f) }
        return iconButton(dots, touch * 0.45f)
    }

    fun arrow(align: Int, size: Float): Group {
        val image = ImageGetter.getArrowImage(align).apply { color = ThemeStyles.headingColor }
        image.setSize(size, size)
        image.setOrigin(Align.center)
        // Cells move and stretch a bare image without its origin, which misplaces a rotated one
        return Group().apply { setSize(size, size); addActor(image) }
    }

    /** A button of this [width] with an icon, a label and a small [note] below it. All untranslated. */
    fun actionButton(width: Float, label: String, imageName: String, note: String = "", isDangerous: Boolean = false, isPrimary: Boolean = false): Button {
        val styleName = if (isDangerous) "negative" else if (isPrimary) "positive" else "default"
        val button = Button(BaseScreen.skin.get(styleName, TextButton.TextButtonStyle::class.java))
        val ink = if (isPrimary) skinStrings.getNamedColor("text-on-brass", Color.WHITE) else Color.WHITE
        val icon = StatArt.paintedOr(imageName, if (isPrimary || isDangerous) ink else ThemeStyles.headingColor)
        button.pad(0f, 10f, 0f, 8f)
        button.add(icon).size(inline + 2f).padRight(10f)
        val texts = Table()
        val textWidth = width - inline - 34f
        texts.add(fitted(label, body - 1, textWidth, ink)).minWidth(0f).growX().left()
        if (note.isNotEmpty()) {
            texts.row()
            texts.add(fitted(note, small - 3, textWidth, if (isPrimary) ink else muted)).minWidth(0f).growX().left()
        }
        button.add(texts).growX().minWidth(0f)
        return button
    }

    /** An "i" in a ring. The surrounding cell has to be large enough to tap. */
    fun infoMark(): Actor {
        val size = if (isPhone) 34f else 30f
        val label = "i".toLabel(ThemeStyles.headingColor, if (isPhone) 26 else 24, Align.center, hideIcons = true)
        val inner = label.surroundWithCircle(size - 4f, false, groove)
        return inner.surroundWithCircle(size, false, accent)
    }

    fun tab(content: Actor, isSelected: Boolean): Button {
        val button = Button(BaseScreen.skin)
        button.clearChildren()
        button.add(content)
        if (skinStrings.hasOwnImage("General/Button/Selected")) ThemeStyles.setSelected(button, isSelected, base)
        // Tints only darken, so other skins get the unselected ones darkened
        else if (!isSelected) button.color = Color(0.45f, 0.45f, 0.5f, 1f)
        button.pad(0f)
        return button
    }

    fun bar(width: Float, height: Float, share: Float, color: Color): ImageGetter.ProgressBar =
        ImageGetter.ProgressBar(width, height, false).setBackground(groove).setProgress(color, share)

    fun sectionHeader(title: String): Table {
        val header = Table()
        header.background = section()
        header.add(text(title, small, ThemeStyles.headingColor, hideIcons = true)).expandX().left().pad(5f, 10f, 5f, 10f)
        return header
    }

    fun scroll(content: Table) = AutoScrollPane(content.top()).apply {
        setOverscroll(false, false)
        setScrollingDisabled(true, false)
    }

    /** Icon and signed number for each stat that isn't zero, gains first */
    fun statChanges(stats: Stats, size: Int = small, isSigned: Boolean = true): Table {
        val table = Table()
        for (stat in Stat.entries.sortedBy { stats[it] < 0f }) {
            val amount = stats[stat].roundToInt()
            if (amount == 0) continue
            val color = if (!isSigned) Color.WHITE else if (amount > 0) good else bad
            val number = if (isSigned) amount.toStringSigned() else amount.tr()
            table.add(text(number, size, color)).padTopDescent().padRight(3f)
            table.add(ImageGetter.getStatIcon(stat.name)).size(size * 1.05f).padRight(10f)
        }
        return table
    }

    fun resourceCosts(resources: Map<String, Int>, isMissing: Boolean, size: Int = small): Table {
        val table = Table()
        for ((name, amount) in resources) {
            table.add(text(amount.tr(), size, if (isMissing) bad else Color.WHITE)).padRight(3f)
            table.add(ImageGetter.getResourcePortrait(name, size * 1.1f)).padRight(8f)
        }
        return table
    }

    companion object {
        /** Minimum side of anything that can be tapped: 44 pt on phones */
        val minTouchSize get() = if (Display.isPhoneSized()) 72f else 48f

        /** Keeps taps on a panel from reaching the map */
        fun Table.blocksMap() = apply { touchable = Touchable.enabled }
    }
}
