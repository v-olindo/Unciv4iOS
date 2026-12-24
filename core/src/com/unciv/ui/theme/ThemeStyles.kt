package com.unciv.ui.theme

import com.badlogic.gdx.graphics.Color
import com.unciv.utils.Display
import com.badlogic.gdx.scenes.scene2d.utils.NinePatchDrawable
import com.badlogic.gdx.scenes.scene2d.utils.BaseDrawable
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.CheckBox
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.List
import com.badlogic.gdx.scenes.scene2d.ui.SelectBox
import com.badlogic.gdx.scenes.scene2d.ui.Skin
import com.badlogic.gdx.scenes.scene2d.ui.Slider
import com.badlogic.gdx.scenes.scene2d.ui.SplitPane
import com.badlogic.gdx.scenes.scene2d.ui.ScrollPane
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.badlogic.gdx.scenes.scene2d.ui.TextField
import com.badlogic.gdx.scenes.scene2d.utils.Drawable
import com.unciv.models.skins.SkinStrings
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.pickerscreens.PromotionScreenColors

/**
 *  Lets a UI skin restyle the Scene2D widgets, which Skin.json alone can only tint.
 *
 *  Works only with what the skin brings: named colors from its config and images for the `General/...` paths below.
 *  A skin without them, like Minimal, keeps the look of Skin.json. See docs/ios-port/Design-system.md.
 */
object ThemeStyles {
    /** What marks a city the selected aircraft can move to: stands out from the red of targets */
    val rebaseColor: Color = Color(0.45f, 0.95f, 1f, 1f)

    private val strings get() = BaseScreen.skinStrings

    /** Default color of large text */
    val headingColor get() = strings.getNamedColor("brass-200", Color.WHITE)
    /** For good news on dark backgrounds: differs from [badColor] in lightness and on the blue-orange axis */
    fun goodColor(default: Color = Color.GREEN) = strings.getNamedColor("good", default)
    fun badColor(default: Color = Color.RED) = strings.getNamedColor("bad", default)

    /** Borders and separators are white unless they have a meaning. A skin may prefer another neutral color. */
    fun lineColor(color: Color): Color = if (color === Color.WHITE) strings.getNamedColor("line", color) else color

    /** Thin lines directly on the map, which a skin may have made light */
    fun inkOnMap(): Color = strings.getNamedColor("text-on-paper", Color.WHITE)

    /** Maps the generic [Color] constants to the skin's versions of them. Other colors carry a meaning of their own. */
    fun textColor(color: Color, isHeading: Boolean = false): Color = when {
        color === Color.WHITE -> if (isHeading) headingColor else strings.getNamedColor("text", color)
        color === Color.RED -> badColor(color)
        color === Color.GREEN -> goodColor(color)
        else -> color
    }

    /** Text color for elements whose background may be light in one skin and dark in another */
    fun textColorOn(path: String, default: Color = Color.WHITE): Color = strings.getUIFontColor(path) ?: default

    /** Changes the named colors and the default styles of [skin] to what the active UI skin wants */
    fun apply(skin: Skin, strings: SkinStrings) {
        for ((name, color) in strings.skinConfig.colors) {
            // Change the instance, others may already hold it
            if (skin.has(name, Color::class.java)) skin.getColor(name).set(color)
            else skin.add(name, Color(color), Color::class.java)
        }
        if (strings.hasOwnImage("General/Button/Up")) applyButtons(skin, strings)
        applyInputs(skin, strings)
    }

    private fun applyButtons(skin: Skin, strings: SkinStrings) {
        val text = strings.getNamedColor("text", Color.WHITE)

        fun Button.ButtonStyle.setImages(up: Drawable, down: Drawable, over: Drawable) {
            this.up = up
            this.down = down
            this.over = over
        }
        fun textButton(name: String, textColor: Color?, up: Drawable, down: Drawable, over: Drawable) =
            skin.get(name, TextButton.TextButtonStyle::class.java).apply {
                setImages(up, down, over)
                fontColor = textColor ?: text
                downFontColor = fontColor
                overFontColor = fontColor
            }
        // UiElementDocsWriter reads the source, so these paths are written out
        val up = strings.getUiBackground("General/Button/Up")
        val down = strings.getUiBackground("General/Button/Down")
        val over = strings.getUiBackground("General/Button/Over")
        skin.get(Button.ButtonStyle::class.java).setImages(up, down, over)
        textButton("default", strings.getUIFontColor("General/Button/Up"), up, down, over)
        textButton("positive", strings.getUIFontColor("General/Button/PositiveUp"),
            strings.getUiBackground("General/Button/PositiveUp"),
            strings.getUiBackground("General/Button/PositiveDown"),
            strings.getUiBackground("General/Button/PositiveOver"))
        textButton("negative", strings.getUIFontColor("General/Button/NegativeUp"),
            strings.getUiBackground("General/Button/NegativeUp"),
            strings.getUiBackground("General/Button/NegativeDown"),
            strings.getUiBackground("General/Button/NegativeOver"))
        skin.get("disabled", TextButton.TextButtonStyle::class.java).apply {
            strings.getUiBackground("General/Button/Disabled").let { setImages(it, it, it) }
            fontColor = strings.getUIFontColor("General/Button/Disabled") ?: text
            downFontColor = fontColor
            overFontColor = fontColor
        }
    }

    private fun applyInputs(skin: Skin, strings: SkinStrings) {
        if (strings.skinConfig.colors.isEmpty()) return
        val text = strings.getNamedColor("text", Color.WHITE)
        val brass = strings.getNamedColor("brass-400", Color.WHITE)
        val brassDark = strings.getNamedColor("brass-600", Color.WHITE)
        val groove = strings.getNamedColor("ink-950", Color.BLACK)
        val selection = strings.getNamedColor("teal-500", Color.WHITE)

        skin.optional("default", PromotionScreenColors::class.java)?.apply {
            default = strings.getNamedColor("ink-800", default)
            selected = strings.getNamedColor("promotion-selected", selected)
            pathToSelection = strings.getNamedColor("promotion-path", pathToSelection)
            promoted = strings.getNamedColor("brass-400", promoted)
            promotedText = strings.getNamedColor("text-on-brass", promotedText)
            pickable = strings.getNamedColor("teal-600", pickable)
            prerequisite = strings.getNamedColor("brass-800", prerequisite)
            groupLines = strings.getNamedColor("line", groupLines)
        }

        skin.get(Label.LabelStyle::class.java).fontColor = text
        skin.get(CheckBox.CheckBoxStyle::class.java).apply {
            fontColor = text
            downFontColor = brass
            overFontColor = text
            // The images are complete, don't tint them
            checkboxOn = strings.getUiBackground("", strings.checkboxPressedShape)
            checkboxOff = strings.getUiBackground("", strings.checkboxShape)
        }
        skin.get(SelectBox.SelectBoxStyle::class.java).apply {
            fontColor = text
            background = strings.getUiBackground("", strings.selectBoxShape)
            backgroundOver = background
            backgroundOpen = strings.getUiBackground("", strings.selectBoxPressedShape)
        }
        skin.get(List.ListStyle::class.java).apply {
            fontColorSelected = text
            fontColorUnselected = text
            this.selection = dot(selection)
            background = strings.getUiBackground("General/List")
        }
        skin.get(TextField.TextFieldStyle::class.java).apply {
            fontColor = text
            background = strings.getUiBackground("General/TextField")
            // As wide as the dot it covers the character behind it
            cursor = dot(brass).also { it.minWidth = 2f }
            this.selection = dot(selection)
        }
        val scrollKnob = dot(brassDark).also { it.minWidth = 6f; it.minHeight = 6f }
        for (name in arrayOf("default", "select-box-scroll", "mods-scroll"))
            skin.get(name, ScrollPane.ScrollPaneStyle::class.java).apply {
                hScrollKnob = scrollKnob
                vScrollKnob = scrollKnob
            }
        for (name in arrayOf("default-horizontal", "default-vertical")) {
            skin.get(name, Slider.SliderStyle::class.java).apply {
                background = dot(groove).sized(6f)
                knobBefore = dot(selection).sized(6f)
                knob = ImageGetter.getCircleDrawable().tint(brass).sized(24f)
                knobOver = knob
                knobDown = ImageGetter.getCircleDrawable().tint(strings.getNamedColor("brass-200", Color.WHITE)).sized(24f)
            }
            skin.get(name, SplitPane.SplitPaneStyle::class.java).handle = dot(brassDark).sized(2f)
        }
    }

    /** Skin name of the "disabled" style as it was before [applyTouchSizes], where that changed it */
    const val plainDisabledStyle = "disabled-plain"

    /** 44pt in stage units on a landscape phone */
    private const val touchSize = 72f

    /**
     *  Makes text buttons, closed dropdowns and checkbox rows 44pt high on phones, whatever the skin.
     *
     *  Heights come from the drawables, so this changes copies of them: others may hold the originals.
     *  Plain [Button]s, like the unit actions and other icon buttons, keep their size.
     */
    fun applyTouchSizes(skin: Skin) {
        if (!Display.isPhoneSized()) return
        // disable() also puts this style on icon buttons, which must not grow
        skin.optional("disabled", TextButton.TextButtonStyle::class.java)?.let {
            skin.add(plainDisabledStyle, TextButton.TextButtonStyle(it), TextButton.TextButtonStyle::class.java)
        }
        for (name in arrayOf("default", "positive", "negative", "disabled"))
            skin.optional(name, TextButton.TextButtonStyle::class.java)?.apply {
                up = up?.touchSized()
                down = down?.touchSized()
                over = over?.touchSized()
            }
        skin.get(SelectBox.SelectBoxStyle::class.java).apply {
            background = background?.touchSized()
            backgroundOver = backgroundOver?.touchSized()
            backgroundOpen = backgroundOpen?.touchSized()
        }
        skin.get(CheckBox.CheckBoxStyle::class.java).up = BaseDrawable().apply { minHeight = touchSize }
    }

    private fun Drawable.touchSized(): Drawable {
        val source = this
        // NinePatchDrawables must stay that type: SmallButtonStyle reshapes them, which also undoes this
        val copy = if (source is NinePatchDrawable) NinePatchDrawable(source) else object : BaseDrawable(source) {
            override fun draw(batch: Batch, x: Float, y: Float, width: Float, height: Float) =
                source.draw(batch, x, y, width, height)
        }
        copy.minHeight = maxOf(source.minHeight, touchSize)
        return copy
    }

    /** Gives a button its own background in skins that have one for [path], in all its states */
    fun setBackground(button: Button, path: String) {
        if (!strings.hasOwnImage(path)) return
        // A TextButton accepts only its own kind of style
        val style = (button.style as? TextButton.TextButtonStyle)?.let { TextButton.TextButtonStyle(it) }
            ?: Button.ButtonStyle(button.style)
        // Tab headers need the touch size too, other custom buttons are shaped by their call sites
        val isTab = Display.isPhoneSized() && path.startsWith("General/Button/")
        fun background(name: String) = strings.getUiBackground(name).let { if (isTab) it.touchSized() else it }
        style.up = background(path)
        if (strings.hasOwnImage(path + "Down")) style.down = background(path + "Down")
        if (strings.hasOwnImage(path + "Over")) style.over = background(path + "Over")
        // A finger has no hover, and a drag that starts on the button would leave it lit
        else if (Display.isPhoneSized()) style.over = null
        button.style = style
    }

    /** Removes the hover look, which stays stuck after a tap where a background has none of its own */
    fun removeHover(button: Button) {
        button.style = Button.ButtonStyle(button.style).apply { over = null }
    }

    /** Marks one of several buttons, like the header of the open tab.
     *  @param tint For skins without images for this */
    fun setSelected(button: Button, isSelected: Boolean, tint: Color) {
        if (strings.hasOwnImage("General/Button/Selected"))
            setBackground(button, if (isSelected) "General/Button/Selected" else "General/Button/Unselected")
        else button.color = if (isSelected) tint else Color.WHITE
    }

    /** Marks the main action of a screen.
     *  @param tint For skins without images for this */
    fun setPrimary(button: TextButton, tint: Color? = null) {
        if (strings.hasOwnImage("General/Button/PositiveUp"))
            button.style = TextButton.TextButtonStyle(BaseScreen.skin.get("positive", TextButton.TextButtonStyle::class.java))
        else if (tint != null) button.color = tint
    }

    /** For [SmallButtonStyle][com.unciv.ui.components.SmallButtonStyle], which would tint an already colored image */
    fun applyToSmallButton(style: TextButton.TextButtonStyle) {
        if (!strings.hasOwnImage("General/Button/Up")) return
        style.up = strings.getUiBackground("AnimatedMenu/Button")
        style.down = strings.getUiBackground("General/Button/Down")
        style.over = strings.getUiBackground("General/Button/Over")
        style.disabled = strings.getUiBackground("General/Button/Disabled")
        style.disabledFontColor = strings.getUIFontColor("General/Button/Disabled") ?: style.disabledFontColor
    }

    private fun dot(color: Color): Drawable = ImageGetter.getWhiteDotDrawable().tint(color)
    private fun Drawable.sized(size: Float) = apply { minWidth = size; minHeight = size }
}
