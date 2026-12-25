package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.unciv.logic.GameInfo

/** Lets tests make a scene and free it, to see whether something of it is left */
object SceneProbe {
    fun make(gameInfo: GameInfo) { Map3DScene.obtain(gameInfo) }
    fun release() = Map3DScene.release()
}
