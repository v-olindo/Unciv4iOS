package com.unciv.ui.theme

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Button
import com.badlogic.gdx.scenes.scene2d.ui.TextButton
import com.unciv.models.stats.Stat
import com.unciv.ui.components.fonts.FontRulesetIcons
import com.unciv.ui.screens.basescreen.BaseScreen

/** A [TextButton] that doesn't tint icons within its text with the font color, which would hide them where that color is dark. */
class TrueIconTextButton : TextButton("", BaseScreen.skin) {
    private var plainText = ""

    override fun setText(text: String?) {
        plainText = text.orEmpty()
        updateText()
    }

    override fun setStyle(style: Button.ButtonStyle?) {
        super.setStyle(style)
        @Suppress("SENSELESS_COMPARISON") // The super constructor gets here before our fields are initialized
        if (plainText != null) updateText()
    }

    /** The color is part of the text instead */
    override fun getFontColor(): Color = Color.WHITE

    private fun updateText() {
        super.setText(withTrueIcons(plainText, super.getFontColor() ?: Color.WHITE))
    }
}

/** [text] as markup in [textColor], except for icons, which keep their own colors. For labels whose font color is white. */
fun withTrueIcons(text: String, textColor: Color): String {
    val markup = "[#" + textColor.toString().substring(0, 6) + "]"
    return buildString {
        var isColored = false
        for (char in text) {
            val isIcon = char in FontRulesetIcons.charToRulesetImageActor || char in Stat.fontChars
            if (isIcon == isColored) {
                append(if (isColored) "[]" else markup)
                isColored = !isColored
            }
            append(char)
        }
        if (isColored) append("[]")
    }
}
