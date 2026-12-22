package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.Texture.TextureWrap
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels

/** What people have built in one chunk
 *  @param near,far The same buildings in two levels of detail
 *  @param ground Pavements, roads and fields */
internal class BuiltScenery(val near: List<Mesh>, val far: List<Mesh>, val ground: Mesh?) {
    fun dispose() {
        for (mesh in near + far) mesh.dispose()
        ground?.dispose()
    }

    companion object {
        /** The materials of everything built, see tools/buildings3d/textures.py */
        fun loadAtlas() = Texture(Gdx.files.internal("${UnitModels.FOLDER}/Buildings.png"), true).apply {
            setFilter(TextureFilter.MipMapLinearLinear, TextureFilter.Linear)
            setWrap(TextureWrap.Repeat, TextureWrap.ClampToEdge)
        }
    }
}
