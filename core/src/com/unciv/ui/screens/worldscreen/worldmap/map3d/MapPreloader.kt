package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.glutils.FileTextureData
import com.unciv.UncivGame
import com.unciv.logic.GameInfo
import com.unciv.models.metadata.GameSettings
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Materials
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefabs
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModelNames
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.utils.Log
import java.util.concurrent.FutureTask
import kotlin.concurrent.thread

/**
 *  Reads what the 3D map needs whatever the game while the save is still being read, on a thread of its own: large pictures, and the shapes of buildings.
 *  Nothing here touches the GPU. Without it everything is read when it is needed, only later.
 */
object MapPreloader {
    private val models = HashMap<String, FutureTask<ModelData?>>()
    private val pictures = HashMap<String, FutureTask<Pixmap?>>()

    /** Call as soon as it is clear that the world will be shown, from any thread. Does nothing if the 3D map is there already or is not wanted. */
    @Synchronized
    fun start() {
        val settings = UncivGame.Current.settings
        if (!settings.map3d || Map3DScene.isThere || pictures.isNotEmpty()) return
        val names = ArrayList<String>()
        if (settings.map3dQuality != GameSettings.Map3DQuality.Economy) names.addAll(listOf(GROUND, WATER))
        names.addAll(listOf(TREES, "${UnitModels.FOLDER}/Surface.png"))
        // Else its place is taken by the materials, or if the device refuses those it is read when it is needed
        if (!settings.map3dMaterials || settings.map3dQuality == GameSettings.Map3DQuality.Economy) names.add(BuildingShader.ATLAS)
        for (name in names) pictures[name] = FutureTask {
            try {
                Gdx.files.internal(name).takeIf { it.exists() }?.let { Pixmap(it) }
            } catch (ex: Throwable) {
                Log.error("Cannot read $name ahead of time", ex)
                null
            }
        }
        val tasks = pictures.values.toList()
        thread(isDaemon = true, name = "3D map preloader") {
            for (task in tasks) task.run()
            try {
                Prefabs.load()
                Materials.load()
            } catch (ex: Throwable) {
                Log.error("Cannot read the buildings ahead of time", ex)
            }
        }
    }

    /**
     *  The models of the units where the game will open, as soon as it has been read. A thread for each half of them, while the render thread makes the screen.
     */
    fun startModels(gameInfo: GameInfo) {
        if (!UncivGame.Current.settings.map3d || Map3DScene.isThere) return
        val files = try {
            filesNearStart(gameInfo)
        } catch (ex: Throwable) {
            return Log.error("Cannot tell which models will be needed", ex)
        }
        val tasks = files.map { file ->
            FutureTask {
                try {
                    PackedModel.load(file)
                } catch (_: Throwable) {
                    null // Who needs it will try again, and report it
                }
            }.also { task -> synchronized(this) { models[file.path()] = task } }
        }
        for (half in 0 until 2) thread(isDaemon = true, name = "3D model preloader") {
            for (i in half until tasks.size step 2) tasks[i].run()
        }
    }

    private fun filesNearStart(gameInfo: GameInfo): List<FileHandle> {
        val viewer = gameInfo.getPlayerToViewAs()
        val start = viewer.units.getDueUnits().firstOrNull()?.currentTile ?: viewer.getCapital()?.getCenterTile() ?: return emptyList()
        val names = UnitModelNames()
        return start.getTilesInDistance(MODEL_RANGE).filter { viewer.viewableTiles.contains(it) }.flatMap { it.getUnits() }.mapNotNull {
            names.find(it.name, it.baseUnit.replaces, it.civ.civName, it.civ.nation.style, it.civ.getEraNumber(), it.isEmbarked(), it.isCivilian())
        }.distinct().map { UnitModelNames.fileOf(it) }.toList()
    }

    /** `null` if it was not read ahead */
    internal fun takeModel(file: FileHandle): ModelData? = synchronized(this) { models.remove(file.path()) }?.let {
        it.run() // Does nothing if it has been done, or is being done
        it.get()
    }

    /** The texture of a file, from memory if it has been read already. Waits if that is just happening. Render thread only. */
    internal fun texture(name: String): Texture {
        val file = Gdx.files.internal(name)
        val picture = synchronized(this) { pictures.remove(name) }?.get()
        return if (picture == null) Texture(file, true) else Texture(FileTextureData(file, picture, null, true))
    }

    /** What was not asked for after all, for instance because the quality has been changed. Until a world is shown it is kept. */
    @Synchronized
    internal fun forget() {
        for (task in pictures.values) if (!task.cancel(false)) task.get()?.dispose()
        pictures.clear()
        models.clear()
    }

    /** In tiles. About as far as one can see. */
    private const val MODEL_RANGE = 14
    internal const val GROUND = "Terrain3D/Ground.png"
    internal const val WATER = "Terrain3D/Water.png"
    internal const val TREES = "Terrain3D/Trees.png"
}
