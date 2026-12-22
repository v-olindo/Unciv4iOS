package com.unciv.ui.screens.worldscreen

import com.badlogic.gdx.scenes.scene2d.Actor
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.models.UnitAction
import com.unciv.models.UnitActionType
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.images.IconTextButton
import com.unciv.ui.images.ImageGetter

/**
 * Some tutorial task pictures are desktop screenshots with keyboard badges and old button texts.
 * On touch devices we show the real buttons instead, so they always match what the player sees.
 */
object TouchTutorialArt {
    /** @return the widgets replacing the picture [extraImage], or `null` to keep the picture */
    fun forImage(extraImage: String): Actor? {
        fun action(type: UnitActionType) = IconTextButton(type.value, UnitAction(type, 0f).getIcon())
        val buttons: List<Actor> = when (extraImage) {
            "Tutorials/Found city" -> listOf(action(UnitActionType.FoundCity))
            "Tutorials/Construct an improvement" -> listOf(action(UnitActionType.ConstructImprovement))
            "Tutorials/Create a trade route" -> listOf(action(UnitActionType.ConnectRoad))
            "Tutorials/Pass a turn" -> listOf(
                IconTextButton("Skip", ImageGetter.getImage("OtherIcons/Skip")),
                IconTextButton("Next turn", ImageGetter.getImage("OtherIcons/Checkmark"))
            )
            "Tutorials/Open the options table" -> listOf("Options".toTextButton())
            "Tutorials/See your stats breakdown" -> listOf("Overview".toTextButton(), "Stats".toTextButton())
            "Tutorials/Pick technology" -> emptyList() // shows a "Pick a tech!" button, which touch devices don't have
            "Tutorials/Enter city screen" -> emptyList() // shows the banner moving, which it doesn't on touch
            else -> return null
        }
        return Table().apply {
            defaults().pad(3f)
            for (button in buttons) add(button)
            touchable = Touchable.disabled // they only illustrate, taps go to the banner
        }
    }
}
