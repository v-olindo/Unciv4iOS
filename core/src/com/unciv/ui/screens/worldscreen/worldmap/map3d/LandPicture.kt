package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Texture.TextureFilter
import com.badlogic.gdx.graphics.Texture.TextureWrap
import com.unciv.Constants

/**
 *  The whole land as a small picture lying on the paper under the map. Wherever the ground has not been built yet this can be seen, so that land the
 *  player knows is never blank, however quickly the view gets there. Made when it is needed for the first time.
 *
 *  Red, green and blue: the colour of the ground, or how the sea looks. Alpha: 1 for land, 0 for water.
 *  Covers the same area as [FogTexture], which tells what of it may be shown.
 */
internal class LandPicture(private val field: TerrainField, private val grid: HexGrid3D, private val fog: FogTexture) :
    LiveTexture(fog.columns / STEP, fog.rows / STEP, TextureFilter.Linear, if (grid.wrapWidth > 0f) TextureWrap.Repeat else TextureWrap.ClampToEdge) {
    private val colors = IntArray(grid.size)
    private val sample = TerrainField.Sample()
    /** Set when the land has changed */
    var isStale = true

    fun refresh() {
        if (!isStale) return
        isStale = false
        for (tile in colors.indices) colors[tile] = colorOf(tile)
        fog.mix(colors, STEP, pixels)
        upload()
    }

    private fun colorOf(tile: Int): Int {
        field.sampleNature(tile, grid.x[tile], grid.z[tile], sample)
        if (sample.height < -0.02f) {
            // As the ground's shader shows it: turquoise over sand, dark over the depths
            val deep = smoothStep(0.06f, 0.34f, -sample.height)
            return pack(mix(0.21f, 0.10f, deep), mix(0.49f, 0.24f, deep), mix(0.55f, 0.37f, deep), 0)
        }
        // Seen from above, woods are darker than the ground they stand on
        val shade = if (grid.tileMap.tileList[tile].terrainFeatures.any { it == Constants.forest || it == Constants.jungle }) 0.62f else 0.94f
        return pack(sample.r * shade, sample.g * shade * (if (shade < 0.9f) 1.06f else 1f), sample.b * shade, 255)
    }

    private fun pack(r: Float, g: Float, b: Float, a: Int) = (byte(r) shl 24) or (byte(g) shl 16) or (byte(b) shl 8) or a
    private fun byte(value: Float) = (value * 255).toInt().coerceIn(0, 255)

    companion object {
        /** Texels of [FogTexture] for one of these, each way */
        private const val STEP = 2
    }
}
