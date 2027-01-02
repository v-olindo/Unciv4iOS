package com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings

import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.screens.worldscreen.worldmap.map3d.bytes
import kotlin.math.min

/**
 *  The modelled railways and roads of the few tiles that are near enough for them, see [TrackModel]. They are made when somebody comes close, a tile at a time and in what
 *  a frame has to spare, come in over the flat ones, and are given up when they have not been seen for a while.
 *  @param keyOf Changes with everything that a tile's ways look like, or 0 if it has none
 *  @param build Pieces to be filled, and the steps that do it. The tile's middle is their origin. Null if it cannot be done now.
 */
internal class CloseWays(private val keyOf: (tile: Int) -> Int, private val build: (tile: Int, isSimple: Boolean) -> Pair<WayPieces, Sequence<Unit>>?) : Disposable {
    class Near(val tile: Int) {
        var meshes: List<Mesh> = emptyList()
        /** Of its [meshes] */
        var key = 0
        var isSimple = false
        /** 0 to 1 */
        var shown = 0f
        var lastWanted = 0L
        var offset = 0f
        val bytes get() = meshes.sumOf { it.bytes }
        val triangles get() = meshes.sumOf { it.numIndices } / 3
    }

    private val known = HashMap<Int, Near>()
    /** What is to be drawn in this frame, nearest first */
    val visible = ArrayList<Near>()
    val bytes get() = known.values.sumOf { it.bytes }
    private var frame = 0L

    private class Job(val near: Near, val key: Int, val isSimple: Boolean, val pieces: WayPieces, val steps: Iterator<Unit>)
    private var job: Job? = null
    private val keys = HashMap<Int, Int>()

    /** Something on the map may have changed */
    fun refresh() {
        keys.clear()
        abandon()
    }

    private fun abandon() {
        job?.pieces?.release()
        job = null
    }

    /** To be called for each frame, before all [want] */
    fun begin() {
        frame++
        visible.clear()
    }

    private val wanted = ArrayList<Near>()
    /**
     *  Nearest first.
     *  @param offset Of the copy of the map that is seen
     *  @param isFarther Not near enough for bevels and bolts
     *  @param left Triangles that may still be drawn. Before they run out the tiles become simpler, as one without any of this beside one that has it would be seen.
     *  @return how many it takes
     */
    fun want(tile: Int, offset: Float, isFarther: Boolean, left: Int): Int {
        val key = keys.getOrPut(tile) { keyOf(tile) }
        if (key == 0) return 0
        val near = known.getOrPut(tile) { Near(tile) }
        near.lastWanted = frame
        near.offset = offset
        val isThere = near.meshes.isNotEmpty()
        // With some room to spare, or it would change to and fro
        val isShort = left < if (isThere && near.isSimple) PLENTY else SCARCE
        val isSimple = isShort || isFarther && !(isThere && !near.isSimple)
        if (near.key != key || near.isSimple != isSimple) wanted.add(near.also { wishes[tile] = isSimple })
        if (!isThere || left <= 0) return 0
        visible.add(near)
        return near.triangles
    }
    private val wishes = HashMap<Int, Boolean>()

    /** Builds for as long as there is time. @return whether there is more to do, or something is still coming in */
    fun update(deadline: Long, delta: Float): Boolean {
        if (job?.near?.lastWanted != frame) abandon()
        while (System.nanoTime() < deadline) {
            val job = job ?: wanted.firstNotNullOfOrNull { near ->
                val isSimple = wishes[near.tile] == true
                build(near.tile, isSimple)?.let { (pieces, steps) -> Job(near, keys[near.tile]!!, isSimple, pieces, steps.iterator()) }.also { if (it == null) wanted.remove(near) }
            }?.also { job = it; wanted.remove(it.near) } ?: break
            if (job.steps.hasNext()) { job.steps.next(); continue }
            for (mesh in job.near.meshes) mesh.dispose()
            job.near.meshes = job.pieces.toMeshes()
            job.near.key = job.key
            job.near.isSimple = job.isSimple
            this.job = null
        }
        val isBusy = job != null || wanted.isNotEmpty()
        wanted.clear()
        var isFading = false
        for (near in visible) if (near.shown < 1f) { near.shown = min(1f, near.shown + delta.coerceAtMost(0.05f) / FADE_SECONDS); isFading = true }
        // Those out of view, the longest unseen first
        var total = bytes
        if (total > MOST_BYTES || known.size > MOST_TILES) for (near in known.values.filter { it.lastWanted < frame }.sortedBy { it.lastWanted }) {
            if (total <= MOST_BYTES && known.size <= MOST_TILES) break
            total -= near.bytes
            free(near)
        }
        return isBusy || isFading
    }

    /** Nobody is near any more */
    fun clear() {
        abandon()
        for (near in known.values.toList()) free(near)
    }

    private fun free(near: Near) {
        for (mesh in near.meshes) mesh.dispose()
        known.remove(near.tile)
    }

    override fun dispose() = clear()

    companion object {
        private const val FADE_SECONDS = 0.25f
        private const val SCARCE = 60_000
        private const val PLENTY = 90_000
        private const val MOST_BYTES = 8L * 1024 * 1024
        private const val MOST_TILES = 40
    }
}
