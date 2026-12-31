package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.g3d.Model
import com.badlogic.gdx.graphics.g3d.ModelInstance
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector3
import com.unciv.testing.GdxTestRunner
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Bearing
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Gaits
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.Step
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.awt.Color
import java.awt.image.BufferedImage
import java.io.File
import javax.imageio.ImageIO
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/**
 *  Not a test: draws models on the move from the side, moment by moment over one cycle of their legs, for looking at gaits without the game.
 *  The marks on the ground stay where they are on the land: a foot that is down must keep its place among them.
 *
 *  `GAITS_OUT=/folder GAITS="Warrior:Warband:4.5:0,Cannon:Crew:2.5:0.4" ./gradlew :tests:test --tests '*GaitSheetMaker*'`
 *  (model, [Bearing], speed in lengths of the leg per second, slope, and as an option seconds since it has stopped and how weary it is)
 */
@RunWith(GdxTestRunner::class)
class GaitSheetMaker {
    @Test
    fun make() {
        val out = System.getenv("GAITS_OUT")
        assumeTrue(out != null)
        File(out!!).mkdirs()
        for (order in System.getenv("GAITS")!!.split(',')) {
            val words = order.split(':')
            draw(words[0], Bearing.valueOf(words[1]), words[2].toFloat(), words[3].toFloat(), words.getOrNull(4)?.toFloat(), File(out, "${order.replace(':', '_')}.png"))
        }
    }

    private fun draw(name: String, bearing: Bearing, speed: Float, grade: Float, weary: Float?, file: File) {
        val data = PackedModel.load(Gdx.files.internal("Models3D/Units/$name.${PackedModel.EXTENSION}"))
        // Internal to another module
        val finder = Class.forName("com.unciv.ui.screens.worldscreen.worldmap.map3d.models.EngineParts").getField("Companion").get(null)
        val parts = finder.javaClass.getMethod("addTo", data.javaClass).invoke(finder, data)
        fun has(name: String) = parts?.let { it.javaClass.getMethod("getHas$name").invoke(it) } == true
        fun grip(axis: String) = parts?.let { it.javaClass.getMethod("getGrip$axis").invoke(it) as Float } ?: 0f
        val hasWheels = finder.javaClass.getMethod("hasWheel", data.javaClass, String::class.java).invoke(finder, data, "axleF") as Boolean
        val hasBag = finder.javaClass.getMethod("hasBag", data.javaClass).invoke(finder, data) as Boolean
        val instance = ModelInstance(Model(data))
        val part = instance.nodes.first { it.id == "figure" }.parts.first()
        val gaits = Gaits(part, instance.animations, has("Stores"), hasWheels, has("Carriage"), grip("Y"), grip("Z"), hasBag)
        val mesh = data.meshes[0]
        val bones = FloatArray(gaits.skeleton.count * 16)
        val matrices = List(gaits.skeleton.count) { Matrix4() }
        val step = Step()
        step.bearing = bearing
        step.speed = speed
        step.grade = grade
        step.strain = (max(0f, grade) * 1.5f).coerceAtMost(1f)
        step.stride = if (bearing == Bearing.Ship) 0.62f else gaits.leg * Gaits.strideAt(speed, bearing, grade, step.strain)
        val image = BufferedImage(COLUMNS * WIDTH, ROWS * HEIGHT, BufferedImage.TYPE_INT_RGB)
        val depth = FloatArray(image.width * image.height) { -Float.MAX_VALUE }
        val graphics = image.createGraphics()
        graphics.color = Color(0x9FB08A)
        graphics.fillRect(0, 0, image.width, image.height)
        val frames = COLUMNS * ROWS
        for (frame in 0 until frames) {
            val share = frame / (frames - 1f) * 1.05f
            step.phase = share
            step.travelled = share * step.stride
            step.time = share * step.stride / max(speed * gaits.leg, 0.01f)
            if (weary != null) {
                step.halted = share * Gaits.REST_SECONDS
                step.weariness = weary
                step.phase = 0f
            }
            gaits.pose(step, bones, 1f)
            for ((i, matrix) in matrices.withIndex()) System.arraycopy(bones, i * 16, matrix.`val`, 0, 16)
            val left = frame % COLUMNS * WIDTH
            val top = frame / COLUMNS * HEIGHT
            // Seen from its left side, a little from above and from ahead
            val view = Matrix4().rotate(Vector3.X, 9f).rotate(Vector3.Y, -78f)
            if (bearing.isLong) view.rotate(Vector3.X, -Math.toDegrees(kotlin.math.atan(grade.toDouble())).toFloat())
            val middle = left + WIDTH / 2f
            val ground = top + HEIGHT * 0.86f
            val size = SCALE * if (bearing.isLong || bearing == Bearing.Ship) 0.62f else 1f
            graphics.color = Color(0x5F7050)
            val slope = if (bearing.isLong) 0f else grade
            for (k in -12..12) {
                val z = k * 0.1f - (step.travelled % 0.1f)
                val a = Vector3(-0.25f, z * slope, z).mul(view)
                val b = Vector3(0.25f, z * slope, z).mul(view)
                graphics.color = if (((k + floor(step.travelled / 0.1f).toInt()) % 5) == 0) Color(0x303828) else Color(0x7A8C68)
                graphics.drawLine((middle + a.x * size).toInt().coerceIn(left, left + WIDTH - 1), (ground - a.y * size).toInt(), (middle + b.x * size).toInt().coerceIn(left, left + WIDTH - 1), (ground - b.y * size).toInt())
            }
            val v = mesh.vertices
            val points = arrayOfNulls<FloatArray>(v.size / 7)
            val at = Vector3()
            val other = Vector3()
            for (i in points.indices) {
                val packed = java.lang.Float.floatToRawIntBits(v[i * 7 + 5])
                val mask = (packed ushr 24) shr 3
                if (mask != 0 && mask and 1 == 0) continue
                val first = packed and 0xFF
                val id = part.invBoneBindTransforms.getKeyAt(first).id
                if (id == "flash" || id == "smoke") continue
                at.set(v[i * 7], v[i * 7 + 1], v[i * 7 + 2]).mul(matrices[first])
                other.set(v[i * 7], v[i * 7 + 1], v[i * 7 + 2]).mul(matrices[packed ushr 8 and 0xFF])
                at.lerp(other, 1 - (packed ushr 16 and 0xFF) / 255f).mul(view)
                val c = java.lang.Float.floatToRawIntBits(v[i * 7 + 4])
                points[i] = floatArrayOf(middle + at.x * size, ground - at.y * size, at.z, (c and 0xFF) / 255f, (c ushr 8 and 0xFF) / 255f, (c ushr 16 and 0xFF) / 255f)
            }
            val indices = mesh.parts[0].indices
            for (t in indices.indices step 3) {
                val a = points[indices[t].toInt() and 0xFFFF] ?: continue
                val b = points[indices[t + 1].toInt() and 0xFFFF] ?: continue
                val c = points[indices[t + 2].toInt() and 0xFFFF] ?: continue
                val area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if (abs(area) < 1e-5f) continue
                val normal = Vector3(b[0] - a[0], a[1] - b[1], (b[2] - a[2]) * size).crs(c[0] - a[0], a[1] - c[1], (c[2] - a[2]) * size).nor()
                val light = 0.55f + 0.45f * max(0f, normal.dot(-0.4f, 0.7f, 0.6f))
                for (y in max(top, floor(min(a[1], min(b[1], c[1]))).toInt())..min(top + HEIGHT - 1, ceil(max(a[1], max(b[1], c[1]))).toInt()))
                    for (x in max(left, floor(min(a[0], min(b[0], c[0]))).toInt())..min(left + WIDTH - 1, ceil(max(a[0], max(b[0], c[0]))).toInt())) {
                        val px = x + 0.5f
                        val py = y + 0.5f
                        val u = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / area
                        val w = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / area
                        val q = 1 - u - w
                        if (u < 0 || w < 0 || q < 0) continue
                        val z = u * a[2] + w * b[2] + q * c[2]
                        val index = y * image.width + x
                        if (z <= depth[index]) continue
                        depth[index] = z
                        fun channel(k: Int) = ((u * a[k] + w * b[k] + q * c[k]) * light * 255).toInt().coerceIn(0, 255)
                        image.setRGB(x, y, channel(3) shl 16 or (channel(4) shl 8) or channel(5))
                    }
            }
        }
        graphics.dispose()
        ImageIO.write(image, "png", file)
    }

    private companion object {
        const val COLUMNS = 6
        const val ROWS = 2
        const val WIDTH = 300
        const val HEIGHT = 330
        const val SCALE = 235f
    }
}
