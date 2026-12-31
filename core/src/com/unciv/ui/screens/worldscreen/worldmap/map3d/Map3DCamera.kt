package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.graphics.PerspectiveCamera
import com.badlogic.gdx.math.Vector2
import com.badlogic.gdx.math.Vector3
import com.unciv.utils.DebugUtils
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin
import kotlin.math.tan

/**
 *  Perspective camera looking north and down at a point on the ground.
 *
 *  Screen positions are in "view units": the pixels of the [WorldMapHolder][com.unciv.ui.screens.worldscreen.worldmap.WorldMapHolder]
 *  in stage coordinates, with the origin at its lower left. At the centre of the view one world unit covers exactly as many view units as
 *  it would in the 2D map at the same zoom, so zoom levels and scroll positions mean the same in both.
 */
class Map3DCamera {
    val gdxCamera = PerspectiveCamera()
    var targetX = 0f
        private set
    var targetZ = 0f
        private set
    private var viewWidth = 1f
    private var viewHeight = 1f
    private var distance = 1f
    private var forward = 0f
    /** Angle below the horizon, in radians */
    var pitch = 0f
        private set

    /** Corners of the visible ground, as extents around the target */
    var groundNear = 0f
        private set
    var groundFar = 0f
        private set
    var groundHalfWidthNear = 0f
        private set
    /** Like [groundFar] and the depth of all visible ground, but no matter which way the camera looks: for deciding how much detail is worth it */
    var detailFar = 0f
        private set
    var detailDepth = 0f
        private set
    /** How large a world unit looks, on average over the ground in view, in points of a phone. It does not depend on how many pixels a point has, so
     *  that a phone shows what has been looked at and measured in the sim. */
    var pointsPerUnit = 0f
        private set
    var groundHalfWidthFar = 0f
        private set

    private val tmp = Vector3()
    private val enlarging = com.badlogic.gdx.math.Matrix4()

    /**
     *  @param unitsToView View units per world unit at the centre of the view
     *  @param closeUp 0 for the usual view, 1 to look at the target from low down
     *  @param overview 1 to look down more steeply, so that little hides behind other things
     *  @param yaw Radians the camera has gone around the target. Only for show: picking and dragging assume 0.
     */
    fun update(targetX: Float, targetZ: Float, viewWidth: Float, viewHeight: Float, unitsToView: Float, closeUp: Float = 0f, yaw: Float = 0f, overview: Float = 0f) {
        this.targetX = targetX
        this.targetZ = targetZ
        this.viewWidth = viewWidth
        this.viewHeight = viewHeight

        // Closer in, look more along the ground; further out, look down for an overview
        val visibleHeight = viewHeight / unitsToView
        val usual = mix(44f, 62f, smoothStep(6f, 30f, visibleHeight))
        pitch = Math.toRadians(mix(mix(usual, CLOSE_UP_PITCH, closeUp), OVERVIEW_PITCH, overview).toDouble()).toFloat()

        val halfFov = Math.toRadians(FIELD_OF_VIEW / 2.0).toFloat()
        distance = visibleHeight / 2 / tan(halfFov)
        val down = sin(pitch)
        forward = cos(pitch)

        // Where the lower and upper view edges meet the ground
        val height = distance * down
        groundNear = distance * forward - height / tan(pitch + halfFov)
        groundFar = height / tan(pitch - halfFov) - distance * forward
        peakReach = min(MAX_TERRAIN_HEIGHT, TALLEST / tan(pitch + halfFov))
        detailFar = groundFar
        detailDepth = groundFar + groundNear
        pointsPerUnit = POINTS_ACROSS * viewHeight / min(viewWidth, viewHeight) / detailDepth
        val halfWidthAtTarget = viewWidth / unitsToView / 2
        groundHalfWidthNear = halfWidthAtTarget * depthAt(-groundNear, distance, forward) / distance
        groundHalfWidthFar = halfWidthAtTarget * depthAt(groundFar, distance, forward) / distance

        gdxCamera.apply {
            viewportWidth = viewWidth
            viewportHeight = viewHeight
            fieldOfView = FIELD_OF_VIEW
            // Tight planes: iOS gives us a 16 bit depth buffer
            near = max(0.5f, depthAt(-groundNear, distance, forward) - MAX_TERRAIN_HEIGHT)
            far = depthAt(groundFar, distance, forward) + 1f
            val s = sin(yaw)
            val c = cos(yaw)
            position.set(targetX + distance * forward * s, height, targetZ + distance * forward * c)
            direction.set(-forward * s, -down, -forward * c)
            up.set(-down * s, forward, -down * c)
            update()
            // Part of the picture made larger, for films: the same frame as on a screen with more pixels
            val lens = DebugUtils.MAP_LENS
            if (lens != 1f) {
                combined.mulLeft(enlarging.setToTranslation(-DebugUtils.MAP_LENS_X * lens, -DebugUtils.MAP_LENS_Y * lens, 0f).scale(lens, lens, 1f))
                invProjectionView.set(combined).inv()
                frustum.update(invProjectionView)
            }
        }
        if (yaw == 0f) return
        // The visible ground lies askew now. Take in all of it, whichever way the camera looks.
        val reach = max(hypot(groundFar, groundHalfWidthFar), hypot(groundNear, groundHalfWidthNear))
        val turn = min(1f, abs(yaw) / 0.3f)
        groundFar = mix(groundFar, reach, turn)
        groundHalfWidthFar = mix(groundHalfWidthFar, reach, turn)
        groundHalfWidthNear = mix(groundHalfWidthNear, reach, turn)
        groundNear = mix(groundNear, reach, turn)
    }

    /** How large things on the ground at [z] look, compared to those at the centre of the view. Assumes that the camera looks north. */
    fun sizeAt(z: Float) = distance / max(0.1f, depthAt(targetZ - z, distance, forward))

    /** Distance along the view axis of the ground point [north] of the target */
    private fun depthAt(north: Float, distance: Float, forward: Float) = distance + north * forward

    /** World position to view units. Points behind the camera do not occur for anything on the visible ground. */
    fun project(x: Float, y: Float, z: Float, out: Vector2): Vector2 {
        tmp.set(x, y, z).prj(gdxCamera.combined)
        return out.set((tmp.x + 1) / 2 * viewWidth, (tmp.y + 1) / 2 * viewHeight)
    }

    /** As above, with the depth as z: the smaller, the nearer */
    fun project(x: Float, y: Float, z: Float, out: Vector3): Vector3 {
        out.set(x, y, z).prj(gdxCamera.combined)
        return out.set((out.x + 1) / 2 * viewWidth, (out.y + 1) / 2 * viewHeight, out.z)
    }

    private val rayStart = Vector3()
    private val rayEnd = Vector3()

    /** First point where the ray through a view position meets the land given by [heightAt] (world x, world z) */
    inline fun pick(viewX: Float, viewY: Float, out: Vector3, heightAt: (Float, Float) -> Float): Vector3 {
        pointAtHeight(viewX, viewY, MAX_TERRAIN_HEIGHT, out)
        val topX = out.x
        val topZ = out.z
        pointAtHeight(viewX, viewY, 0f, out)
        val bottomX = out.x
        val bottomZ = out.z
        for (step in 0..PICK_STEPS) {
            val t = step / PICK_STEPS.toFloat()
            val height = MAX_TERRAIN_HEIGHT * (1 - t)
            out.set(topX + (bottomX - topX) * t, height, topZ + (bottomZ - topZ) * t)
            if (heightAt(out.x, out.z) >= height) break
        }
        return out
    }

    /** Where the ray through a view position crosses the horizontal plane at [height] */
    fun pointAtHeight(viewX: Float, viewY: Float, height: Float, out: Vector3): Vector3 {
        val ndcX = viewX / viewWidth * 2 - 1
        val ndcY = viewY / viewHeight * 2 - 1
        rayStart.set(ndcX, ndcY, -1f).prj(gdxCamera.invProjectionView)
        rayEnd.set(ndcX, ndcY, 1f).prj(gdxCamera.invProjectionView)
        val t = (height - rayStart.y) / (rayEnd.y - rayStart.y)
        return out.set(rayStart).lerp(rayEnd, t)
    }

    /** How far below the lower edge of the view the tallest thing can stand and still reach into it, along the line of sight there */
    private var peakReach = MAX_TERRAIN_HEIGHT

    /** Whether any of a rectangle on the ground, given by its centre and half its size, can be seen */
    fun isVisible(x: Float, z: Float, halfWidth: Float, halfDepth: Float = halfWidth): Boolean {
        val north = targetZ - z
        // Peaks reach into view from below the lower edge
        if (north + halfDepth < -groundNear - peakReach || north - halfDepth > groundFar) return false
        // The view is widest at the rectangle's far side
        val t = ((north + halfDepth + groundNear) / (groundNear + groundFar)).coerceIn(0f, 1f)
        return abs(x - targetX) <= mix(groundHalfWidthNear, groundHalfWidthFar, t) + halfWidth
    }

    /** Whether any part of the land between two meridians may be in view */
    fun isAnyInView(fromX: Float, toX: Float) = targetX + groundHalfWidthFar > fromX && targetX - groundHalfWidthFar < toX

    companion object {
        const val CLOSE_UP_PITCH = 34f
        const val OVERVIEW_PITCH = 64f
        const val FIELD_OF_VIEW = 32f
        const val MAX_TERRAIN_HEIGHT = 2.7f
        const val PICK_STEPS = 59
        /** Of what stands on the ground or flies low over it: towers, smoke, aircraft */
        private const val TALLEST = 3.6f
        /** Shorter side of the screen of an iPhone 16. Others have 375 to 440. */
        private const val POINTS_ACROSS = 393f

        /** Width of the widest window, compared with its height */
        private const val WIDEST = 2.6f
        private val HALF_VIEW = tan(Math.toRadians(FIELD_OF_VIEW / 2.0)).toFloat()
        /** Upwards and southwards parts of the ways to the camera from the upper edge of the flattest view and from the lower edge of the steepest. All others are between them. */
        private val FLATTEST = Math.toRadians(CLOSE_UP_PITCH.toDouble()).let { floatArrayOf((sin(it) - HALF_VIEW * cos(it)).toFloat(), (cos(it) + HALF_VIEW * sin(it)).toFloat()) }
        private val STEEPEST = Math.toRadians(OVERVIEW_PITCH.toDouble()).let { floatArrayOf((sin(it) + HALF_VIEW * cos(it)).toFloat(), (cos(it) - HALF_VIEW * sin(it)).toFloat()) }

        /** Whether a face looking in this direction can be seen from anywhere, as long as the camera has not gone around anything: it always looks north then */
        fun canSee(east: Float, up: Float, south: Float): Boolean {
            val aside = abs(east) * HALF_VIEW * WIDEST
            return aside + up * FLATTEST[0] + south * FLATTEST[1] > 0f || aside + up * STEEPEST[0] + south * STEEPEST[1] > 0f
        }
    }
}
