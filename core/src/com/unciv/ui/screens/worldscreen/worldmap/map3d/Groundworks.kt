package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** What people have changed about the shape of the land. Asked by [TerrainField] for every point near it, after nature has had its say. */
interface Groundworks {
    fun isNear(tile: Int): Boolean
    /** Where a point of the ground's mesh had better lie, so that the foot and the rim of a cut are clean lines, as a shift in [out]. Never more than [most]. */
    fun nudge(tile: Int, localX: Float, localZ: Float, natural: Float, most: Float, out: FloatArray)
    /** Changes what is in [out], for a place relative to the middle of [tile]; both tiles must get the same on their common edge */
    fun shape(tile: Int, localX: Float, localZ: Float, out: TerrainField.Sample, heightOnly: Boolean)
}
