package com.unciv.ui.screens.modmanager

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Label
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.unciv.ui.components.extensions.setFontSize
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen

/** Shared presentation for the Mod list, details and controls. */
internal object ModManagementStyle {
    // The theme's colors where the UI skin names them, else the navy look of this screen
    private fun named(name: String, default: String) =
        BaseScreen.skinStrings.getNamedColor(name, Color.valueOf(default))

    val background get() = named("ink-900", "101b2b")
    val surface get() = named("ink-800", "172538")
    val raised get() = named("ink-700", "203249")
    val selected get() = named("teal-600", "343a3b")
    val text get() = named("text", "edf1f6")
    val muted get() = named("text-muted", "adbdce")
    val accent get() = named("brass-400", "e1bd78")
    val line get() = named("brass-800", "33465b")
    val danger get() = named("bad", "f1a8a2")
    private val isThemed get() = BaseScreen.skinStrings.hasOwnImage("General/Button/Up")

    fun fill(color: Color) = ImageGetter.getWhiteDotDrawable().tint(color)

    fun rounded(color: Color) = BaseScreen.skinStrings.getUiBackground(
        "ModManagementScreen/Control",
        BaseScreen.skinStrings.roundedEdgeRectangleSmallShape,
        tintColor = color
    )

    fun label(value: String, size: Int = 22, color: Color = text): Label =
        value.toLabel(color, fontSize = size).apply { wrap = true }

    fun button(value: String, primary: Boolean = false): TextButton =
        value.toTextButton().also { styleButton(it, primary) }

    fun styleButton(button: TextButton, primary: Boolean = false) {
        if (isThemed) {
            // The skin's own buttons: brass for the main action
            button.style = TextButton.TextButtonStyle(
                BaseScreen.skin.get(if (primary) "positive" else "default", TextButton.TextButtonStyle::class.java)
            ).apply {
                disabled = BaseScreen.skinStrings.getUiBackground("General/Button/Disabled")
                disabledFontColor = muted
            }
        } else button.style = TextButton.TextButtonStyle(button.style).apply {
            up = rounded(if (primary) accent else raised)
            down = rounded(selected)
            over = rounded(selected)
            disabled = rounded(raised)
            fontColor = if (primary) background else text
            downFontColor = text
            overFontColor = text
            disabledFontColor = muted
        }
        button.label.setFontSize(22)
        button.label.wrap = true
        button.labelCell.minWidth(0f).growX()
        button.pad(13f, 18f, 13f, 18f)
    }
}
