package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.utils.Disposable

/**
 *  How far something reaches, as a soft line on the land like that of a border. Colouring every tile, as the flat map does, would hide half the world
 *  once a bomber is selected.
 */
internal class RangeRings(private val grid: HexGrid3D, private val field: TerrainField) : Disposable {
    enum class Kind(val color: Color) {
        /** Where it can strike */
        Strike(Color(0.96f, 0.30f, 0.20f, 1f)),
        /** Where it can go */
        Rebase(Color(0.90f, 0.95f, 1.0f, 1f))
    }

    private val tiles = Kind.entries.map { BooleanArray(grid.size) }
    private val lines = Kind.entries.map { kind -> Borders(grid, field) { if (tiles[kind.ordinal][it]) "in" else "" } }
    private var hasAny = false
    private var isStale = false
    private var built: Mesh? = null
    /** `null` if there is nothing to show */
    val mesh: Mesh? get() {
        if (isStale) build()
        return built
    }

    fun clear() {
        if (!hasAny) return
        for (kind in tiles) kind.fill(false)
        hasAny = false
        isStale = true
    }

    fun add(kind: Kind, tile: Int) {
        tiles[kind.ordinal][tile] = true
        hasAny = true
        isStale = true
    }

    private fun build() {
        isStale = false
        built?.dispose()
        built = null
        if (!hasAny) return
        val decals = DecalBuilder(field, grid)
        for (kind in Kind.entries) for (tile in 0 until grid.size)
            if (tiles[kind.ordinal][tile]) lines[kind.ordinal].add(tile, kind.color, SHADE, decals)
        built = decals.toMesh()
    }

    override fun dispose() {
        built?.dispose()
        built = null
    }

    private companion object {
        val SHADE = Color(0.10f, 0.08f, 0.08f, 1f)
    }
}
