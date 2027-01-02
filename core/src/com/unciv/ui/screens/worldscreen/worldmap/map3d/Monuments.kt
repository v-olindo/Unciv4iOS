package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.TextureData
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes.Usage
import com.badlogic.gdx.utils.BufferUtils
import com.badlogic.gdx.utils.Disposable
import java.io.BufferedInputStream
import java.io.ByteArrayInputStream
import java.io.DataInputStream
import java.nio.ByteBuffer
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.zip.InflaterInputStream
import kotlin.concurrent.thread
import kotlin.math.max

/**
 *  A world wonder modelled in Blender by tools/wonders3d, with the maps baked from its fine model. Positions are relative to the middle of its foot.
 *  Simpler versions without maps are among the other buildings, as "wonder/Name": for the view from afar, while it is being built, and where there are no such textures.
 */
internal class Monument private constructor(val name: String) {
    /** One level of detail. See `pack_level` in tools/wonders3d/export.py. */
    class Level(val x: ShortArray, val y: ShortArray, val z: ShortArray, val u: ShortArray, val v: ShortArray, val normals: Array<ByteArray>, val metal: ByteArray,
        /** 255 for what is built, less where the ground of the wonder runs out into that of the city */
        val solid: ByteArray, val indices: ShortArray, val parts: List<Part>)

    /** Triangles that are there from one stage to another: 1 to 4 while it is being built, [DONE] when it is finished */
    class Part(val from: Int, val to: Int, val first: Int, val count: Int)

    fun level(level: Int) = DataInputStream(BufferedInputStream(InflaterInputStream(ByteArrayInputStream(packed(level))), 16384)).use {
        val vertices = it.readUnsignedShort()
        val triangles = it.readUnsignedShort()
        fun differences(count: Int): ShortArray {
            var last = 0
            return ShortArray(count) { _ -> last += it.readShort(); last.toShort() }
        }
        fun bytes() = ByteArray(vertices).also { bytes -> it.readFully(bytes) }
        Level(differences(vertices), differences(vertices), differences(vertices), differences(vertices), differences(vertices), Array(3) { bytes() }, bytes(), bytes(), differences(triangles * 3),
            List(it.readUnsignedByte()) { _ -> Part(it.readUnsignedByte(), it.readUnsignedByte(), it.readUnsignedShort(), it.readUnsignedShort()) })
    }

    /** Read whenever it is needed: it is seldom, and there are forty wonders */
    private fun packed(level: Int): ByteArray = DataInputStream(BufferedInputStream(Gdx.files.internal("$FOLDER/$name.bin").read(), 16384)).use {
        require(it.readInt() == MAGIC) { "Not a wonder" }
        for (i in 0 until 6) it.readFloat() // its bounds, which those among the buildings have as well
        require(level < it.readUnsignedByte()) { "$name has no level $level" }
        for (i in 0 until level) {
            var left = it.readInt()
            while (left > 0) left -= it.skipBytes(left).also { done -> check(done > 0) { "$name.bin ends too soon" } }
        }
        ByteArray(it.readInt()).also { bytes -> it.readFully(bytes) }
    }

    /** Its two pictures, from the largest copy that is no larger than [side] on */
    fun pictures(side: Int): List<Picture> {
        DataInputStream(BufferedInputStream(Gdx.files.internal("$FOLDER/$name.tex").read(), 16384)).use {
            require(it.readInt() == MAGIC) { "Not pictures of a wonder" }
            val largest = it.readUnsignedShort()
            return List(it.readUnsignedByte()) { _ ->
                val levels = ArrayList<ByteBuffer>()
                var at = largest
                while (true) {
                    val size = blocks(at) * blocks(at) * 16
                    if (at > side) {
                        var left = size
                        while (left > 0) left -= it.skipBytes(left).also { done -> check(done > 0) { "$name.tex ends too soon" } }
                    } else {
                        val bytes = ByteArray(size).also { bytes -> it.readFully(bytes) }
                        levels.add(BufferUtils.newByteBuffer(size).also { buffer -> buffer.put(bytes); (buffer as java.nio.Buffer).flip() })
                    }
                    if (at == 1) break
                    at /= 2
                }
                Picture(minOf(side, largest), levels)
            }
        }
    }

    /** All copies of a picture, as the GPU takes them */
    class Picture(private val side: Int, private val levels: List<ByteBuffer>) : TextureData {
        val bytes = levels.sumOf { it.capacity().toLong() }
        override fun getType() = TextureData.TextureDataType.Custom
        override fun isPrepared() = true
        override fun prepare() {}
        override fun consumePixmap(): Pixmap = throw UnsupportedOperationException()
        override fun disposePixmap() = false
        override fun consumeCustomData(target: Int) {
            var at = side
            for ((i, level) in levels.withIndex()) {
                Gdx.gl.glCompressedTexImage2D(target, i, ASTC_6X6, at, at, 0, level.capacity(), level)
                at = max(1, at / 2)
            }
        }
        override fun getWidth() = side
        override fun getHeight() = side
        override fun getFormat() = Pixmap.Format.RGBA8888
        override fun useMipMaps() = true
        override fun isManaged() = false
    }

    companion object {
        const val FOLDER = "Models3D/Wonders"
        const val LEVELS = 2
        const val DONE = 5
        const val UNIT = 1 / 20000f
        private const val MAGIC = 0x574E4431 // "WND1"
        private const val ASTC_6X6 = 0x93B4
        private const val EXTENSION = "GL_KHR_texture_compression_astc_ldr"
        private val known = HashMap<String, Monument?>()
        private fun blocks(side: Int) = (side + 5) / 6

        /** Whether its model comes from there, whatever this device can draw */
        fun exists(name: String) = of(name) != null

        /** `null` for those that have none, like all of mods */
        @Synchronized
        fun of(name: String): Monument? = known.getOrPut(name) {
            if (Gdx.files.internal("$FOLDER/$name.bin").exists() && Gdx.files.internal("$FOLDER/$name.tex").exists()) Monument(name) else null
        }

        /** Set once the 3D map is there: whether to draw them with their pictures. Else those among the buildings are shown from near as well. */
        @Volatile
        var isOn = false
            private set
        fun switch(isWanted: Boolean) { isOn = isWanted && Gdx.graphics?.supportsExtension(EXTENSION) == true }
    }
}

/** Where a [Monument] stands. Belongs to the city, and is gone with it. */
internal class MonumentSite(
    val monument: Monument, val stage: Int, val x: Float, val y: Float, val z: Float, val scale: Float, val scaleY: Float,
    /** How far its ground goes to each side, at most */
    private val reach: Float,
    /** Of the land around it, by place relative to its middle */
    groundAt: AmountAt
) {
    /** In rows, relative to its foot */
    private val land = FloatArray(LAND * LAND) { i -> groundAt((i % LAND / (LAND - 1f) * 2 - 1) * reach, (i / LAND / (LAND - 1f) * 2 - 1) * reach) - y }

    fun landAt(localX: Float, localZ: Float): Float {
        val column = ((localX / reach + 1) / 2 * (LAND - 1)).coerceIn(0f, LAND - 1.001f)
        val row = ((localZ / reach + 1) / 2 * (LAND - 1)).coerceIn(0f, LAND - 1.001f)
        val c = column.toInt()
        val r = row.toInt()
        return mix(mix(land[r * LAND + c], land[r * LAND + c + 1], column - c), mix(land[(r + 1) * LAND + c], land[(r + 1) * LAND + c + 1], column - c), row - r)
    }

    private companion object {
        const val LAND = 13
    }
}

/**
 *  World wonders: all there is for close views, else a simpler mesh with smaller pictures, kept for as long as they are looked at.
 *  Each site has meshes of its own, as they bend to its land. Pictures are shared: a wonder stands only once in a world, but several cities may be building it.
 */
internal class Monuments : Disposable {
    private class Shown(val site: MonumentSite) {
        val meshes = arrayOfNulls<MapMesh>(Monument.LEVELS)
        /** Of each mesh, what there is at this stage: first index and how many, in turn */
        val parts = Array(Monument.LEVELS) { IntArray(0) }
        val meshesSoon = arrayOfNulls<Future<Monument.Level>>(Monument.LEVELS)
        val lastUsed = LongArray(Monument.LEVELS)
    }

    private class Painted(val monument: Monument) {
        /** By [SIDES] */
        val pictures = arrayOfNulls<List<Texture>>(SIDES.size)
        val picturesSoon = arrayOfNulls<Future<List<Monument.Picture>>>(SIDES.size)
        val bytes = LongArray(SIDES.size)
        val lastUsed = LongArray(SIDES.size)
    }

    private val shown = ArrayList<Shown>()
    private val painted = ArrayList<Painted>()
    private var frame = 0L
    val meshBytes get() = shown.sumOf { it.meshes.sumOf { mesh -> mesh?.bytes ?: 0L } }
    val textureBytes get() = painted.sumOf { it.bytes.sum() }

    /** Once a frame: gives up what has not been looked at for a while */
    fun tidy() {
        frame++
        val sites = shown.iterator()
        while (sites.hasNext()) {
            val it = sites.next()
            for (level in it.meshes.indices) if (frame - it.lastUsed[level] > KEPT_FRAMES) release(it, level)
            if (it.meshes.all { mesh -> mesh == null } && it.meshesSoon.all { soon -> soon == null }) sites.remove()
        }
        val wonders = painted.iterator()
        while (wonders.hasNext()) {
            val it = wonders.next()
            for (size in SIDES.indices) if (frame - it.lastUsed[size] > KEPT_FRAMES) release(it, size)
            if (it.pictures.all { pictures -> pictures == null } && it.picturesSoon.all { soon -> soon == null }) wonders.remove()
        }
    }

    private fun release(it: Shown, level: Int) {
        it.meshes[level]?.dispose()
        it.meshes[level] = null
        it.meshesSoon[level] = null
    }

    private fun release(it: Painted, size: Int) {
        it.pictures[size]?.forEach { texture -> texture.dispose() }
        it.pictures[size] = null
        it.bytes[size] = 0L
        it.picturesSoon[size] = null
    }

    private fun of(site: MonumentSite): Shown {
        shown.firstOrNull { it.site === site }?.let { return it }
        // When a city has been built anew, its wonder has a new site, and nobody looks at the old one any more
        for (i in shown.indices.reversed()) {
            val old = shown[i]
            if (old.site.monument !== site.monument || old.lastUsed.any { frame - it <= 1 }) continue
            for (level in old.meshes.indices) release(old, level)
            shown.removeAt(i)
        }
        return Shown(site).also { shown.add(it) }
    }

    private fun of(monument: Monument) = painted.firstOrNull { it.monument === monument } ?: Painted(monument).also { painted.add(it) }

    /** Read one after the other, beside the game */
    private fun <T> soon(make: () -> T): Future<T> = WORKER.submit(Callable { make().also { Gdx.app.postRunnable { Gdx.graphics.requestRendering() } } })

    /** @return that mesh, or `null` while it is being read */
    private fun mesh(it: Shown, level: Int): MapMesh? {
        it.lastUsed[level] = frame
        it.meshes[level]?.let { mesh -> return mesh }
        val soon = it.meshesSoon[level] ?: soon { it.site.monument.level(level) }.also { task -> it.meshesSoon[level] = task }
        if (!soon.isDone) return null
        it.meshesSoon[level] = null
        return make(it, level, soon.get())
    }

    private fun pictures(it: Painted, size: Int): List<Texture>? {
        it.lastUsed[size] = frame
        it.pictures[size]?.let { pictures -> return pictures }
        val soon = it.picturesSoon[size] ?: soon { it.monument.pictures(SIDES[size]) }.also { task -> it.picturesSoon[size] = task }
        if (!soon.isDone) return null
        it.picturesSoon[size] = null
        return load(it, size, soon.get())
    }

    /** What is wanted, or while that is being read whatever there is */
    private fun <T> best(wanted: Int, all: Array<T?>, get: (Int) -> T?): T? {
        get(wanted)?.let { return it }
        for (i in all.indices) if (i != wanted && all[i] != null) return get(i)
        return null
    }

    private fun load(it: Painted, size: Int, pictures: List<Monument.Picture>): List<Texture> {
        it.bytes[size] = pictures.sumOf { picture -> picture.bytes }
        return pictures.map { picture ->
            Texture(picture).apply {
                setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
                setWrap(Texture.TextureWrap.ClampToEdge, Texture.TextureWrap.ClampToEdge)
            }
        }.also { textures -> it.pictures[size] = textures }
    }

    /**
     *  @param points How large a world unit is on the screen, in points
     *  @param render What there is of it: mesh, first index, count. Few pieces, one when it is finished; none while it is being read
     */
    fun forEachPart(site: MonumentSite, points: Float, render: (MapMesh, Int, Int) -> Unit) {
        val it = of(site)
        val mesh = best(if (points >= CLOSE_POINTS) 0 else 1, it.meshes) { level -> mesh(it, level) } ?: return
        val parts = it.parts[if (it.meshes[0] === mesh) 0 else 1]
        for (i in parts.indices step 2) render(mesh, parts[i], parts[i + 1])
    }

    /** Binds its pictures, before [forEachPart] with [shader]. @return `false` while there are none yet */
    fun prepare(shader: com.badlogic.gdx.graphics.glutils.ShaderProgram, site: MonumentSite, points: Float): Boolean {
        val it = of(site.monument)
        val chosen = best(if (points >= CLOSE_POINTS) 0 else if (points >= USUAL_POINTS) 1 else 2, it.pictures) { size -> pictures(it, size) } ?: return false
        chosen[0].bind(PICTURE_UNIT)
        chosen[1].bind(SURFACE_UNIT)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        shader.set("u_picture", PICTURE_UNIT)
        shader.set("u_surface", SURFACE_UNIT)
        return true
    }

    private fun make(at: Shown, level: Int, shape: Monument.Level): MapMesh {
        val site = at.site
        val parts = ArrayList<Int>()
        for (part in shape.parts) {
            if (site.stage !in part.from..part.to) continue
            // Mostly they follow each other
            if (parts.isNotEmpty() && parts[parts.size - 2] + parts.last() == part.first * 3) parts[parts.size - 1] += part.count * 3
            else {
                parts.add(part.first * 3)
                parts.add(part.count * 3)
            }
        }
        at.parts[level] = parts.toIntArray()
        val count = shape.x.size
        val vertices = FloatArray(count * FLOATS_PER_VERTEX)
        var to = 0
        for (i in 0 until count) {
            val x = shape.x[i] * Monument.UNIT * site.scale
            val z = shape.z[i] * Monument.UNIT * site.scale
            val solid = (shape.solid[i].toInt() and 0xFF) / 255f
            vertices[to++] = site.x + x
            // Buildings stand level. The ground around them bends to the land, and lies just above it where it ends.
            vertices[to++] = site.y + shape.y[i] * Monument.UNIT * site.scaleY + (if (solid < 1f) (site.landAt(x, z) + LIFT) * (1 - solid) else 0f)
            vertices[to++] = site.z + z
            vertices[to++] = MeshWriter.packBytes(shape.normals[0][i] / 254f + 0.5f, shape.normals[1][i] / 254f + 0.5f, shape.normals[2][i] / 254f + 0.5f, 0f)
            vertices[to++] = (shape.u[i].toInt() and 0xFFFF) / 65535f
            vertices[to++] = (shape.v[i].toInt() and 0xFFFF) / 65535f
            vertices[to++] = MeshWriter.packBytes((shape.metal[i].toInt() and 0xFF) / 255f, solid, 0f, 0f)
        }
        val mesh = MapMesh(count, shape.indices.size, *attributes())
        mesh.setVertices(vertices)
        mesh.setIndices(shape.indices)
        at.meshes[level] = mesh
        return mesh
    }

    /** They are loaded again when next seen */
    fun trim() {
        for (it in shown) for (level in it.meshes.indices) release(it, level)
        for (it in painted) for (size in SIDES.indices) release(it, size)
        shown.clear()
        painted.clear()
    }

    override fun dispose() = trim()

    companion object {
        private const val FLOATS_PER_VERTEX = 7
        /** From how many points per world unit on everything is shown. The usual view (zoom 1) lies between 11 and 20, the card that tells of a new wonder above 100. */
        private const val CLOSE_POINTS = 45f
        private const val KEPT_FRAMES = 600
        private const val LIFT = 0.012f
        /** From here on up half of the picture is enough, below it a quarter: the usual view */
        private const val USUAL_POINTS = 24f
        private val SIDES = intArrayOf(1024, 512, 256)
        private val WORKER = Executors.newSingleThreadExecutor { thread(name = "Monuments", isDaemon = true, start = false, block = it::run) }
        /** Those of the atlas of buildings and of the trees, which are bound anew before each use */
        private const val PICTURE_UNIT = 5
        private const val SURFACE_UNIT = 7
        fun attributes() = arrayOf(MeshWriter.position(), MeshWriter.bytes("a_normal"), VertexAttribute(Usage.Generic, 2, "a_texCoord0"), MeshWriter.bytes("a_matter"))
    }
}
