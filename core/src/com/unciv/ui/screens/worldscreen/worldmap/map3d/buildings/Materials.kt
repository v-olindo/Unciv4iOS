package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.glutils.KTXTextureData
import com.unciv.UncivGame
import com.unciv.models.metadata.GameSettings
import com.unciv.ui.screens.worldscreen.worldmap.map3d.MaterialShader
import com.unciv.ui.screens.worldscreen.worldmap.map3d.Paint
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.UnitModels
import com.unciv.utils.Log

/**
 *  The physical materials of buildings, streets and rails: where they are in the two textures, and who builds with what from which era on.
 *  Written by tools/materials3d. While they are not [isOn], everything looks as it did before there were any.
 */
internal object Materials {
    private class Material(val name: String, val strip: Prefabs.Strip, val eras: IntRange) {
        /** Factors on its colour, of which each house takes one */
        var palette = emptyList<Paint>()
        fun shaded(factor: Float) = Material(name, Prefabs.Strip(strip.top, strip.bottom, strip.tint?.shade(factor), strip.matter), eras).also { it.palette = palette }
    }

    private var height = 1f
    /** Strips of the old atlas, which these textures have as well */
    private val strips = HashMap<String, Prefabs.Strip>()
    private val materials = HashMap<String, Material>()
    /** By "culture role": from which era on which one */
    private val uses = HashMap<String, ArrayList<Pair<Int, Material>>>()
    private val isThere by lazy { listOf(TABLE, MaterialShader.COLORS, MaterialShader.RELIEF).all { Gdx.files.internal(it).exists() } }
    /** Whether the textures could be loaded, once that has been tried */
    private var isRefused = false

    /** Whether the meshes of buildings are made for them now. Changes only by [update]. */
    var isOn = false
        private set

    private fun isWanted(): Boolean {
        val settings = UncivGame.Current.settings
        return settings.map3dMaterials && settings.map3dQuality != GameSettings.Map3DQuality.Economy && !isRefused && isThere && isSupported()
    }

    /** @return whether it has changed, so that all buildings have to be made anew */
    fun update(): Boolean {
        val isWanted = isWanted()
        if (isWanted == isOn) return false
        if (isWanted) load()
        isOn = isWanted
        Prefabs.forget()
        return true
    }
    fun isChanging() = isWanted() != isOn

    private fun isSupported() = Gdx.graphics?.supportsExtension("GL_KHR_texture_compression_astc_ldr") == true && largestTexture() >= LARGEST_SIDE

    private fun largestTexture() = com.badlogic.gdx.utils.BufferUtils.newIntBuffer(16).also { Gdx.gl.glGetIntegerv(com.badlogic.gdx.graphics.GL20.GL_MAX_TEXTURE_SIZE, it) }.get(0)

    /** Base colours and relief. Render thread only. @return `null` if this device does not take them after all */
    fun loadTextures(): List<Texture>? {
        val textures = ArrayList<Texture>()
        try {
            while (Gdx.gl.glGetError() != 0) { /* not ours */ }
            for (name in listOf(MaterialShader.COLORS, MaterialShader.RELIEF)) textures.add(Texture(KTXTextureData(Gdx.files.internal(name), false)).apply {
                setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
                setWrap(Texture.TextureWrap.Repeat, Texture.TextureWrap.ClampToEdge)
                // Roofs and streets are seen at a slant
                setAnisotropicFilter(4f)
            })
            val error = Gdx.gl.glGetError()
            if (error == 0) return textures
            Log.error("This device refuses the materials of buildings: %s", error)
        } catch (ex: Throwable) {
            Log.error("Cannot load the materials of buildings", ex)
        }
        for (texture in textures) texture.dispose()
        isRefused = true
        return null
    }

    fun strip(name: String) = strips[name]

    /** What people of a [culture] make something of, or `null` to leave it as it is */
    fun of(culture: String, era: Int, role: String): Prefabs.Strip? = find(culture, era, role)?.strip
    /** As it is called in tools/materials3d/library */
    fun nameOf(culture: String, era: Int, role: String): String? = find(culture, era, role)?.name

    private fun find(culture: String, era: Int, role: String): Material? {
        if (!isOn) return null
        for (who in arrayOf(culture, "common")) {
            val found = uses["$who $role"]?.lastOrNull { it.first <= era }?.second ?: continue
            return if (era in found.eras) found else null
        }
        return null
    }

    /**
     *  One of the colours that [role] of a house comes in, as a factor on the usual one, or `null` if there is only that one
     *  @param model Its name, such as America/house@4: what it is made of was decided when it was built, and not by the age it stands in now
     *  @param chance Any number that stays the same for this house
     */
    fun colorOf(model: String, role: String, chance: Int): Paint? {
        if (!isOn) return null
        val era = model.substringAfter('@', "1").toIntOrNull() ?: 1
        val palette = uses["${model.substringBefore('/')} $role"]?.lastOrNull { it.first <= era }?.second?.takeIf { era in it.eras }?.palette ?: return null
        if (palette.isEmpty()) return null
        // The first is the most common one
        return palette.getOrElse(chance.mod(palette.size + 1)) { palette[0] }
    }

    @Synchronized
    fun load() {
        if (materials.isNotEmpty() || !isThere) return
        fun strip(top: Float, rows: Float, tint: Paint?, matter: Int) = Prefabs.Strip((top + 0.75f) / height, (top + rows - 0.75f) / height, tint, matter)
        for (line in Gdx.files.internal(TABLE).readString("UTF-8").lineSequence()) {
            val words = line.split(' ')
            when (words[0]) {
                "height" -> height = words[1].toFloat()
                "strip" -> strips[words[1]] = strip(words[2].toFloat(), words[3].toFloat(), null, 0)
                "material" -> materials[words[1]] =
                    Material(words[1], strip(words[2].toFloat(), words[3].toFloat(), Paint(words[4].toFloat(), words[5].toFloat(), words[6].toFloat()), words[7].toInt()), words[8].toInt()..words[9].toInt())
                "palette" -> materials[words[1]]?.palette = words.drop(2).chunked(3) { (r, g, b) -> Paint(r.toFloat(), g.toFloat(), b.toFloat()) }
                "use" -> materials[words[4]]?.let {
                    val list = uses.getOrPut("${words[1]} ${words[3]}") { ArrayList() }
                    val era = words[2].toInt()
                    val factor = words.getOrNull(5)?.toFloat()
                    // Streets come twice, the second time as bright as legibility.py wants them in that age
                    if (factor != null) list.removeAll { (from, _) -> from == era }
                    list.add(era to if (factor == null) it else it.shaded(factor))
                }
            }
        }
        for (list in uses.values) list.sortBy { it.first }
    }

    /** As they are in their files, so they are on the GPU */
    val bytes by lazy { listOf(MaterialShader.COLORS, MaterialShader.RELIEF).sumOf { Gdx.files.internal(it).length() } }

    /** Any iPhone since the A9 takes 16384 */
    private const val LARGEST_SIDE = 8192
    private const val TABLE = "${UnitModels.FOLDER}/Materials.txt"
}
