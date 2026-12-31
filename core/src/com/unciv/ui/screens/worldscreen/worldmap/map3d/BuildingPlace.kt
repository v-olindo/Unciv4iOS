package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.math.Intersector
import com.badlogic.gdx.math.Rectangle
import com.badlogic.gdx.math.Vector3
import com.unciv.ui.screens.worldscreen.worldmap.map3d.buildings.Prefab
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/** From world coordinates to those of a view. z of the result: the smaller, the nearer. */
fun interface Projection { operator fun invoke(x: Float, y: Float, z: Float, out: Vector3) }

/** Where a building that has a model of its own stands in the world. [x] and [z] are those of its middle, [roof] and [ground] the height of both. */
class BuildingPlace internal constructor(val x: Float, val roof: Float, val z: Float, val ground: Float, private val parts: List<Part>) {
    /** A model as it was put into the mesh of the city, see `BuildingBatch.add` */
    internal class Part(val prefab: Prefab, val x: Float, val y: Float, val z: Float, val turn: Float, val scaleX: Float, val scaleY: Float, val scaleZ: Float) {
        val height get() = prefab.height * scaleY
        val halfWidth get() = max(prefab.width * scaleX, prefab.depth * scaleZ) / 2

        fun project(localX: Float, localY: Float, localZ: Float, projection: Projection, out: Vector3) {
            val alongX = localX * scaleX
            val alongZ = localZ * scaleZ
            projection(x + alongX * cos(turn) + alongZ * sin(turn), y + localY * scaleY, z - alongX * sin(turn) + alongZ * cos(turn), out)
        }
    }

    /** Whether the same model stands for both */
    fun isSame(other: BuildingPlace) = x == other.x && z == other.z

    /** The part of the view it fills, or a little more */
    fun boundsIn(projection: Projection, out: Rectangle) = boundsOf(parts, projection, out)

    private val around = Rectangle()
    private fun boundsOf(part: Part, projection: Projection) = boundsOf(listOf(part), projection, around)
    private fun boundsOf(parts: List<Part>, projection: Projection, out: Rectangle): Rectangle {
        var left = Float.MAX_VALUE
        var right = -Float.MAX_VALUE
        var low = Float.MAX_VALUE
        var high = -Float.MAX_VALUE
        for (part in parts) for (corner in 0 until 8) {
            val prefab = part.prefab
            part.project(if (corner and 1 == 0) prefab.minX else prefab.maxX, if (corner and 2 == 0) 0f else prefab.height, if (corner and 4 == 0) prefab.minZ else prefab.maxZ, projection, a)
            left = min(left, a.x)
            right = max(right, a.x)
            low = min(low, a.y)
            high = max(high, a.y)
        }
        return out.set(left, low, right - left, high - low)
    }

    /**
     *  What a finger meets, by the faces of the model as they are drawn.
     *  @param reach How far beside the building it may be
     *  @return how far it is from the building in view units, 0 if on it, and how deep in the view that is; nothing if there is none within [reach]
     */
    fun touch(viewX: Float, viewY: Float, reach: Float, projection: Projection): Touch? {
        var distance = Float.MAX_VALUE
        var depth = Float.MAX_VALUE
        for (part in parts) {
            val around = boundsOf(part, projection)
            if (viewX < around.x - reach || viewX > around.x + around.width + reach || viewY < around.y - reach || viewY > around.y + around.height + reach) continue
            val shape = part.prefab.near
            val corners = FloatArray(shape.x.size * 3)
            for (i in shape.x.indices) {
                part.project(shape.x[i] * Prefab.UNIT, shape.y[i] * Prefab.UNIT, shape.z[i] * Prefab.UNIT, projection, a)
                corners[i * 3] = a.x
                corners[i * 3 + 1] = a.y
                corners[i * 3 + 2] = a.z
            }
            fun corner(at: Int, out: Vector3) = (shape.indices[at].toInt() and 0xFFFF).let { out.set(corners[it * 3], corners[it * 3 + 1], corners[it * 3 + 2]) }
            for (face in shape.indices.indices step 3) {
                corner(face, a)
                corner(face + 1, b)
                corner(face + 2, c)
                val area = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y)
                if (area == 0f) continue
                val shareB = ((viewX - a.x) * (c.y - a.y) - (c.x - a.x) * (viewY - a.y)) / area
                val shareC = ((b.x - a.x) * (viewY - a.y) - (viewX - a.x) * (b.y - a.y)) / area
                if (shareB >= 0f && shareC >= 0f && shareB + shareC <= 1f) {
                    distance = 0f
                    depth = min(depth, a.z + shareB * (b.z - a.z) + shareC * (c.z - a.z))
                } else if (distance > 0f) {
                    distance = min(distance, Intersector.distanceSegmentPoint(a.x, a.y, b.x, b.y, viewX, viewY))
                    distance = min(distance, Intersector.distanceSegmentPoint(b.x, b.y, c.x, c.y, viewX, viewY))
                    distance = min(distance, Intersector.distanceSegmentPoint(c.x, c.y, a.x, a.y, viewX, viewY))
                }
            }
        }
        return if (distance > reach) null else Touch(distance, depth)
    }

    class Touch(val distance: Float, val depth: Float)

    private companion object {
        val a = Vector3()
        val b = Vector3()
        val c = Vector3()
    }
}
