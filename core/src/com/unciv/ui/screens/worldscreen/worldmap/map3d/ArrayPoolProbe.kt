package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** For tests, which are another module: writes a number of vertices of one float each and tells which array they are in */
class ArrayPoolProbe {
    private val writer = MeshWriter(1)

    fun write(count: Int, value: Float) { for (i in 0 until count) writer.put(value) }
    fun fingerprint() = writer.fingerprint()
    val size get() = writer.vertexCount
    /** The array itself, to be compared only */
    val array: Any get() = writer.reserve(0)
    fun release() = writer.release()

    companion object {
        fun clear() = ArrayPool.clear()
    }
}
