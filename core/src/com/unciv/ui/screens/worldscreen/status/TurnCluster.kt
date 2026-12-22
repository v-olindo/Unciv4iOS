package com.unciv.ui.screens.worldscreen.status

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Image
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.ui.components.extensions.surroundWithCircle
import com.unciv.ui.components.input.onClick
import com.unciv.ui.images.ImageGetter
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.ui.screens.worldscreen.WorldScreen

/**
 *  Bottom right corner on touch devices: the one turn button, with a row of badges above it
 *  for everything else that is waiting for the player.
 */
class TurnCluster(private val worldScreen: WorldScreen) : Table() {
    companion object {
        /** Fixed, so that the button and whatever sits beside it don't move when the text changes */
        const val width = 230f
        private const val badgeSize = 72f // 44pt
        private const val badgesPerRow = 3
    }

    fun update() {
        val button = worldScreen.nextTurnButton
        clearChildren()
        val badges = button.badges
        if (badges.isNotEmpty()) {
            val badgeTable = Table()
            for (row in badges.chunked(badgesPerRow).asReversed()) {
                val rowTable = Table()
                for (action in row) rowTable.add(getBadge(action)).padLeft(4f)
                badgeTable.add(rowTable).right().padBottom(4f).row()
            }
            add(badgeTable).right().row()
        }
        add(button).width(Companion.width).minHeight(90f)
        pack()
        val safeArea = worldScreen.safeAreaBoundsInWorld()
        setPosition(safeArea.x + safeArea.width - getWidth() - 4f, safeArea.y + 4f)
    }

    /** The action's icon in its own color, for use on a dark circle */
    fun getIcon(action: NextTurnAction, size: Float): Image {
        val name = action.icon?.takeIf { ImageGetter.imageExists(it) } ?: "OtherIcons/ArrowRight"
        return ImageGetter.getImage(name).apply {
            color = action.color
            setSize(size, size)
        }
    }

    private fun getBadge(action: NextTurnAction): Table {
        val background = BaseScreen.skinStrings.getNamedColor("teal-600", Color.DARK_GRAY)
        val rim = BaseScreen.skinStrings.getNamedColor("brass-400", Color.WHITE)
        val badge = getIcon(action, badgeSize - 36f)
            .surroundWithCircle(badgeSize - 24f, false, background)
            .surroundWithCircle(badgeSize - 18f, false, rim)
        return Table().apply {
            add(badge).size(badgeSize - 18f).pad(9f)
            touchable = Touchable.enabled
            onClick {
                if (worldScreen.canChangeState) action.action(worldScreen)
            }
        }
    }
}
