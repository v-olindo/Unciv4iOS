package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.g3d.model.data.ModelData
import com.badlogic.gdx.graphics.g3d.model.data.ModelMesh
import com.badlogic.gdx.graphics.g3d.model.data.ModelNode
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Quaternion
import com.badlogic.gdx.math.Vector3
import com.unciv.models.metadata.BaseRuleset
import com.unciv.models.ruleset.RulesetCache
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FarShape
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.FlagColors
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.awt.Color
import java.awt.Font
import java.awt.RenderingHints
import java.awt.image.BufferedImage
import java.io.File
import javax.imageio.ImageIO
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.pow

/**
 *  Not a test: draws all unit models as they are in the assets, each with all outfits, on sheets by era, to be looked at. Without a GPU, and without the patterns of materials.
 *
 *  `SHEETS_OUT=/absolute/folder [SHEETS_ONLY=part,of,names] [SHEETS_CLIP=walk:0.2] [SHEETS_SIZE=columns,rows,width,height] ./gradlew :tests:test --tests '*ModelSheetMaker*'`
 *
 *  With `SHEETS_TURN=24` it writes that many pictures of each model instead, turned all the way round, as `name-turn-00.png` and so on.
 */
@RunWith(GdxTestRunner::class)
class ModelSheetMaker {
    private val sun = Vector3(-0.45f, 0.75f, 0.65f).nor()

    /** Whose colours a model is shown in. Without [name] a pair that belongs to nobody, for models that several nations share. */
    private class Owner(val name: String?, val outer: FloatArray, val inner: FloatArray, private val field: FloatArray = outer, private val ink: FloatArray = inner) {
        private val emblem = name?.let { File("../../android/Images.NationIcons/NationIcons/$it.png") }?.takeIf { it.exists() }?.let(ImageIO::read)

        /** The same as FlagTexture draws. [u]: away from the pole, [v]: down, both 0 to 1 */
        fun flagAt(u: Float, v: Float): FloatArray {
            val x = u * 94
            val y = v * 62
            if (x < 4 || x > 90 || y < 4 || y > 58) return ink
            val left = (x - 20) / 54
            val top = (y - 4) / 54
            if (emblem == null || left !in 0f..0.999f || top !in 0f..0.999f) return field
            val share = (emblem.getRGB((left * emblem.width).toInt(), (top * emblem.height).toInt()) ushr 24) / 255f
            return FloatArray(3) { field[it] + (ink[it] - field[it]) * share }
        }
    }
    private val nobody = Owner(null, floatArrayOf(0.36f, 0.42f, 0.50f), floatArrayOf(0.90f, 0.85f, 0.70f))

    @Test
    fun make() {
        val out = System.getenv("SHEETS_OUT")
        assumeTrue(out != null)
        val folder = File(out!!).apply { mkdirs() }
        val only = System.getenv("SHEETS_ONLY")?.split(',')
        val (columns, rows, width, height) = (System.getenv("SHEETS_SIZE") ?: "8,6,240,230").split(',').map { it.toInt() }
        val clip = (System.getenv("SHEETS_CLIP") ?: "idle:0").split(':')
        RulesetCache.loadRulesets(noMods = true)
        val ruleset = RulesetCache[BaseRuleset.Civ_V_GnK.fullName]!!
        val eras = ruleset.eras.keys.toList()
        fun eraOf(name: String): Int {
            val parts = name.split('-')
            if ("Medieval" in parts) return 2
            if ("Powder" in parts || "Renaissance" in parts) return 3
            if ("Industrial" in parts) return 4
            if ("Modern" in parts) return 5
            val unit = ruleset.units[name] ?: (parts.size - 1 downTo 1).firstNotNullOfOrNull { ruleset.units[parts.take(it).joinToString("-")] }
            return unit?.requiredTech?.let { ruleset.technologies[it] }?.column?.era?.let(eras::indexOf) ?: 0
        }
        val files = Gdx.files.internal("Models3D/Units").list(PackedModel.EXTENSION)
            .filter { file -> only == null || only.any { it in file.nameWithoutExtension() } }
        val owners = HashMap<String, Owner>()
        fun ownerOf(name: String): Owner {
            val nation = name.substringAfterLast('-', "").takeIf { it in ruleset.nations } ?: ruleset.units[name.substringBefore('-')]?.uniqueTo?.takeIf { it in ruleset.nations } ?: return nobody
            fun rgb(color: com.badlogic.gdx.graphics.Color) = floatArrayOf(color.r, color.g, color.b)
            return owners.getOrPut(nation) { ruleset.nations[nation]!!.let { 
                val flag = FlagColors.of(it.getOuterColor(), it.getInnerColor())
                Owner(nation, rgb(it.getOuterColor()), rgb(it.getInnerColor()), rgb(flag.first), rgb(flag.second))
            } }
        }
        System.getenv("SHEETS_TURN")?.toInt()?.let { steps ->
            files.parallelStream().forEach { file ->
                val name = file.nameWithoutExtension()
                for (i in 0 until steps) ImageIO.write(draw(file, clip[0], clip[1].toFloat(), width, height, synchronized(owners) { ownerOf(name) }, 360f * i / steps), "png", File(folder, "$name-turn-%02d.png".format(i)))
            }
            return
        }
        for ((era, all) in files.groupBy { eraOf(it.nameWithoutExtension()) }.toSortedMap()) for ((page, some) in all.sortedBy { it.nameWithoutExtension() }.chunked(columns * rows).withIndex()) {
            val sheet = BufferedImage(columns * width, ceil(some.size / columns.toFloat()).toInt() * height + CAPTION, BufferedImage.TYPE_INT_RGB)
            val graphics = sheet.createGraphics()
            graphics.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR)
            graphics.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON)
            graphics.font = Font(Font.SANS_SERIF, Font.PLAIN, 12)
            for ((i, file) in some.withIndex()) {
                val x = i % columns * width
                val y = i / columns * height
                graphics.drawImage(draw(file, clip[0], clip[1].toFloat(), width * 2, height * 2, ownerOf(file.nameWithoutExtension())), x, y, width, height, null)
                graphics.color = Color.WHITE
                graphics.drawString(file.nameWithoutExtension(), x + 5, y + height - 6)
            }
            graphics.color = Color.WHITE
            graphics.font = Font(Font.SANS_SERIF, Font.PLAIN, 13)
            graphics.drawString("Models made for one nation are shown in its colours and under its flag. Grey-blue and cream: shared by several; in the game they wear the colours and the flag of whoever owns them.", 8, sheet.height - 9)
            graphics.dispose()
            ImageIO.write(sheet, "png", File(folder, "${era}-${eras[era].substringBefore(' ')}-${page + 1}.png"))
        }
    }

    private class Point(val x: Float, val y: Float, val z: Float, val r: Float, val g: Float, val b: Float, /** On a flag, or negative */ val u: Float = -1f, val v: Float = 0f)

    private fun draw(file: FileHandle, clip: String, seconds: Float, width: Int, height: Int, owner: Owner, turn: Float? = null): BufferedImage {
        val data = PackedModel.load(file)
        val mesh = if (PackedModel.hasDetail(file)) PackedModel.loadDetail(file) else data.meshes[0]
        val bones = pose(data, clip, seconds)
        val names = data.nodes.first { it.id == "figure" }.parts[0].bones.let { map -> List(map.size) { map.getKeyAt(it) } }
        val masks = HashSet<Int>()
        forEachVertex(mesh) { _, packed -> masks.add((packed ushr 24 and 0xFF) shr 3) }
        val outfits = if (masks.any { it != 0 && it != 7 }) listOf(1, 2, 4) else listOf(1)
        val isLong = data.nodes.any { it.id == "broadside" }
        val view = Matrix4().rotate(Vector3.X, 18f).rotate(Vector3.Y, (if (isLong) -62f else -24f) + (turn ?: 0f))

        val triangles = ArrayList<Array<Point>>()
        var offset = 0f
        // Each turns on the spot then, and nothing may change its size meanwhile
        val reach = if (turn == null) 0f else (0 until mesh.vertices.size / 7).filter { boneName(mesh, it, names) !in HIDDEN }.maxOf { hypot(mesh.vertices[it * 7], mesh.vertices[it * 7 + 2]) }.coerceAtMost(if (isLong) 9f else 0.42f)
        for (outfit in outfits) {
            val points = arrayOfNulls<Point>(mesh.vertices.size / 7)
            val at = Vector3()
            val other = Vector3()
            val normal = Vector3()
            var left = Float.MAX_VALUE
            var right = -Float.MAX_VALUE
            forEachVertex(mesh) { i, packed ->
                val mask = (packed ushr 24 and 0xFF) shr 3
                val first = packed and 0xFF
                if (mask != 0 && mask and outfit == 0 || names[first] in HIDDEN) return@forEachVertex
                val second = packed ushr 8 and 0xFF
                val weight = (packed ushr 16 and 0xFF) / 255f
                val v = mesh.vertices
                at.set(v[i * 7], v[i * 7 + 1], v[i * 7 + 2]).mul(bones[first])
                other.set(v[i * 7], v[i * 7 + 1], v[i * 7 + 2]).mul(bones[second])
                at.lerp(other, 1 - weight).mul(view)
                val n = java.lang.Float.floatToRawIntBits(v[i * 7 + 3])
                normal.set(n.toByte() / 127f, (n shr 8).toByte() / 127f, (n shr 16).toByte() / 127f)
                other.set(normal).rot(bones[second])
                normal.rot(bones[first]).lerp(other, 1 - weight).nor()
                val c = java.lang.Float.floatToRawIntBits(v[i * 7 + 4])
                val team = (c ushr 24 and 0xFF) / 255f
                val dye = if (team > 0.75f) floatArrayOf(1f, 1f, 1f) else if (team > 0.25f) owner.outer else owner.inner
                val light = 0.34f + 0.16f * (normal.y + 1) / 2 + 0.72f * max(0f, normal.dot(sun))
                fun shade(k: Int) = ((c ushr 8 * k and 0xFF) / 255f * dye[k]).pow(2.2f) * light
                points[i] = if ((packed ushr 24) and 7 == FarShape.FLAG) Point(at.x, at.y, at.z, light, light, light, (c and 0xFF) / 252f, (c ushr 8 and 0xFF) / 252f)
                    else Point(at.x, at.y, at.z, shade(0), shade(1), shade(2))
                left = min(left, at.x)
                right = max(right, at.x)
            }
            val indices = mesh.parts[0].indices
            val shift = if (turn != null) outfits.indexOf(outfit) * 2 * reach else if (outfit == 1) 0f else offset - left
            for (t in indices.indices step 3) {
                val corners = Array(3) { points[indices[t + it].toInt() and 0xFFFF] }
                if (corners.any { it == null }) continue
                triangles.add(Array(3) { k -> corners[k]!!.run { Point(x + shift, y, z, r, g, b, u, v) } })
            }
            offset = right + shift + 0.03f
        }
        return rasterize(triangles, width, height, owner, if (turn == null) null else -reach to (outfits.size * 2 - 1) * reach)
    }

    private inline fun forEachVertex(mesh: ModelMesh, action: (index: Int, packed: Int) -> Unit) {
        for (i in 0 until mesh.vertices.size / 7) action(i, java.lang.Float.floatToRawIntBits(mesh.vertices[i * 7 + 5]))
    }

    /** Of each bone, how it moves what was modelled at rest */
    private fun pose(data: ModelData, clip: String, seconds: Float): List<Matrix4> {
        val animation = data.animations.firstOrNull { it.id == clip } ?: data.animations.first()
        val placed = HashMap<String, Matrix4>()
        fun visit(node: ModelNode, above: Matrix4?) {
            val track = animation.nodeAnimations.firstOrNull { it.nodeId == node.id }
            val turn = track?.rotation?.let { keys ->
                val next = keys.firstOrNull { it.keytime >= seconds } ?: keys.last()
                val last = keys.lastOrNull { it.keytime <= seconds } ?: keys.first()
                val t = if (next.keytime > last.keytime) (seconds - last.keytime) / (next.keytime - last.keytime) else 0f
                Quaternion(last.value).slerp(next.value, t)
            } ?: Quaternion()
            val move = track?.translation?.let { keys -> keys.lastOrNull { it.keytime <= seconds } ?: keys.first() }?.value ?: node.translation ?: Vector3()
            val local = Matrix4(move, turn, Vector3(1f, 1f, 1f))
            val here = if (above == null) local else Matrix4(above).mul(local)
            placed[node.id] = here
            node.children?.forEach { visit(it, here) }
        }
        data.nodes.forEach { visit(it, null) }
        return data.nodes.first { it.id == "figure" }.parts[0].bones.let { map -> List(map.size) { Matrix4(placed[map.getKeyAt(it)]!!).mul(Matrix4(map.getValueAt(it)).inv()) } }
    }

    private fun rasterize(triangles: List<Array<Point>>, width: Int, height: Int, owner: Owner, across: Pair<Float, Float>? = null): BufferedImage {
        val image = BufferedImage(width, height, BufferedImage.TYPE_INT_RGB)
        val pixels = IntArray(width * height) { 0x6F8566 }
        val depth = FloatArray(width * height) { -Float.MAX_VALUE }
        val left = across?.first ?: triangles.minOf { t -> t.minOf { it.x } }
        val right = across?.second ?: triangles.maxOf { t -> t.maxOf { it.x } }
        val low = triangles.minOf { t -> t.minOf { it.y } }
        val high = triangles.maxOf { t -> t.maxOf { it.y } }
        val scale = min(width * 0.94f / (right - left), (height - 44) * 0.96f / (high - low))
        val dx = width / 2f - (left + right) / 2 * scale
        val dy = (height - 34) / 2f + (low + high) / 2 * scale
        for ((a, b, c) in triangles) {
            val ax = a.x * scale + dx
            val ay = dy - a.y * scale
            val bx = b.x * scale + dx
            val by = dy - b.y * scale
            val cx = c.x * scale + dx
            val cy = dy - c.y * scale
            val area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if (abs(area) < 1e-6f) continue
            for (y in max(0, floor(min(ay, min(by, cy))).toInt())..min(height - 1, ceil(max(ay, max(by, cy))).toInt()))
                for (x in max(0, floor(min(ax, min(bx, cx))).toInt())..min(width - 1, ceil(max(ax, max(bx, cx))).toInt())) {
                    val px = x + 0.5f
                    val py = y + 0.5f
                    val u = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / area
                    val v = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / area
                    val w = 1 - u - v
                    if (u < 0 || v < 0 || w < 0) continue
                    val z = u * a.z + v * b.z + w * c.z
                    val at = y * width + x
                    if (z <= depth[at]) continue
                    depth[at] = z
                    fun channel(p: Float, q: Float, r: Float) = ((u * p + v * q + w * r).coerceIn(0f, 1f).pow(1 / 2.2f) * 255).toInt()
                    if (a.u >= 0) {
                        val cloth = owner.flagAt(u * a.u + v * b.u + w * c.u, u * a.v + v * b.v + w * c.v)
                        fun lit(k: Int) = ((cloth[k].pow(2.2f) * (u * a.r + v * b.r + w * c.r)).coerceIn(0f, 1f).pow(1 / 2.2f) * 255).toInt()
                        pixels[at] = lit(0) shl 16 or (lit(1) shl 8) or lit(2)
                        continue
                    }
                    pixels[at] = channel(a.r, b.r, c.r) shl 16 or (channel(a.g, b.g, c.g) shl 8) or channel(a.b, b.b, c.b)
                }
        }
        image.setRGB(0, 0, width, height, pixels, 0, width)
        return image
    }

    private fun boneName(mesh: ModelMesh, i: Int, names: List<String>) = names[java.lang.Float.floatToRawIntBits(mesh.vertices[i * 7 + 5]) and 0xFF]

    private companion object {
        const val CAPTION = 28
        val HIDDEN = setOf("flash", "smoke", "shot")
    }
}
