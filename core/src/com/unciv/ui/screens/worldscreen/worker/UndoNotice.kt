package com.unciv.ui.screens.worldscreen.worker

import com.badlogic.gdx.scenes.scene2d.Touchable
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.models.translations.tr
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.feel.Appear
import com.unciv.ui.components.input.onClick
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.canUndo
import com.unciv.ui.screens.worldscreen.UndoHandler.Companion.restoreUndoCheckpoint
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.theme.PanelStyle
import com.unciv.utils.Concurrency
import com.unciv.utils.launchOnGLThread
import kotlinx.coroutines.delay

/** What has just been ordered, with a way to take it back, for a few seconds. It does not get in the way of anything else. */
internal class UndoNotice private constructor(worldScreen: WorldScreen, message: String, offerUndo: Boolean) : Table() {
    companion object {
        private const val TIME = 6000L

        /** @param message Already translated */
        fun show(worldScreen: WorldScreen, message: String, offerUndo: Boolean) {
            worldScreen.stage.actors.filterIsInstance<UndoNotice>().forEach { it.remove() }
            val notice = UndoNotice(worldScreen, message, offerUndo)
            worldScreen.stage.addActor(notice)
            Appear.play(notice)
            Concurrency.run("UndoNotice") {
                delay(TIME)
                launchOnGLThread { notice.remove() }
            }
        }
    }

    init {
        val style = PanelStyle(worldScreen.stage.height > worldScreen.stage.width)
        background = style.panel()
        touchable = Touchable.enabled // a tap on it must not fall through to the map
        pad(6f, 16f, 6f, 6f)
        val button = if (offerUndo && worldScreen.canUndo()) "Undo".toTextButton() else null
        val room = worldScreen.safeAreaBoundsInWorld().width * 0.9f - 140f
        val label = style.wrapped(message, style.small)
        val width = minOf(label.run { wrap = false; prefWidth }, minOf(room, 460f))
        label.wrap = true
        add(label).width(width + 2f).padRight(12f)
        if (button == null) pad(10f, 16f, 10f, 16f)
        else {
            button.onClick {
                remove()
                if (worldScreen.canUndo()) worldScreen.restoreUndoCheckpoint()
            }
            add(button).height(style.touch).minWidth(style.touch * 1.3f)
        }
        pack()
        val position = worldScreen.getToastPosition(this.width, this.height)
        setPosition(position.x, position.y)
    }
}
