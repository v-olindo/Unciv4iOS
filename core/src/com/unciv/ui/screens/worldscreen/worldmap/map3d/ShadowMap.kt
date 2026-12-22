package com.unciv.ui.screens.worldscreen.worldmap.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.OrthographicCamera
import com.badlogic.gdx.graphics.Pixmap
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.glutils.FrameBuffer
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.math.Vector3
import com.badlogic.gdx.utils.Disposable
import com.unciv.utils.Log
import kotlin.math.ceil
import kotlin.math.floor
import kotlin.math.max
import kotlin.math.min

/**
 *  The visible land as the sun sees it: how far away the nearest thing is in every direction. Whatever is farther than that is in shadow.
 *
 *  Distances are packed into the colour of an ordinary RGBA texture, which works without depth textures. The map is only drawn again when something
 *  in it changed, so a resting view costs nothing extra.
 */
internal class ShadowMap private constructor(private val buffer: FrameBuffer) : Disposable {
    private val camera = OrthographicCamera()
    private val point = Vector3()
    private val lastDrawn = Matrix4()
    private var isDrawn = false
    val view: Matrix4 get() = camera.combined
    val texture: Texture get() = buffer.colorBufferTexture
    val width get() = buffer.width.toFloat()
    val height get() = buffer.height.toFloat()

    /** Something in it looks different now */
    fun invalidate() { isDrawn = false }

    /** Covers the ground in view, and what stands on it. @return whether it has to be drawn again */
    fun fit(eye: Map3DCamera): Boolean {
        camera.direction.set(-ShadowCasters.SUN_X, -ShadowCasters.SUN_Y, -ShadowCasters.SUN_Z).nor()
        camera.up.set(0f, 0f, -1f)
        camera.normalizeUp()
        camera.position.setZero()
        camera.viewportWidth = 2f
        camera.viewportHeight = 2f
        camera.near = 0f
        camera.far = 1f
        camera.update()

        var left = Float.MAX_VALUE
        var right = -Float.MAX_VALUE
        var bottom = Float.MAX_VALUE
        var top = -Float.MAX_VALUE
        for (isFar in booleanArrayOf(false, true)) for (side in intArrayOf(-1, 1)) for (y in floatArrayOf(0f, Map3DCamera.MAX_TERRAIN_HEIGHT)) {
            val halfWidth = if (isFar) eye.groundHalfWidthFar else eye.groundHalfWidthNear
            point.set(eye.targetX + side * halfWidth, y, if (isFar) eye.targetZ - eye.groundFar else eye.targetZ + eye.groundNear).mul(camera.view)
            left = min(left, point.x)
            right = max(right, point.x)
            bottom = min(bottom, point.y)
            top = max(top, point.y)
        }
        // Whole steps in size, and the centre on whole texels: otherwise the edges of shadows would crawl while scrolling
        camera.viewportWidth = ceil((right - left) + 0.5f)
        camera.viewportHeight = ceil((top - bottom) + 0.5f)
        val texelX = camera.viewportWidth / buffer.width
        val texelY = camera.viewportHeight / buffer.height
        val centreX = floor((left + right) / 2 / texelX) * texelX
        val centreY = floor((bottom + top) / 2 / texelY) * texelY
        // From the light's coordinates back to the world's
        val across = point.set(camera.direction).crs(camera.up)
        camera.position.set(across).scl(centreX).mulAdd(camera.up, centreY)
        // The visible part of that plane through the origin may be far from the ground along the light
        val depth = camera.direction.x * eye.targetX + camera.direction.z * eye.targetZ
        val reach = max(eye.groundHalfWidthFar, eye.groundFar) + 4f
        camera.position.mulAdd(camera.direction, depth - reach)
        camera.near = 0f
        camera.far = 2 * reach
        camera.update()
        return !isDrawn || !lastDrawn.`val`.contentEquals(camera.combined.`val`)
    }

    /** Between this and [end], draw with a shader that packs the depth */
    fun begin() {
        buffer.begin()
        val gl = Gdx.gl
        gl.glDisable(GL20.GL_BLEND)
        gl.glDisable(GL20.GL_CULL_FACE)
        gl.glEnable(GL20.GL_DEPTH_TEST)
        gl.glDepthFunc(GL20.GL_LEQUAL)
        gl.glDepthMask(true)
        gl.glClearDepthf(1f)
        gl.glClearColor(1f, 1f, 1f, 1f)
        gl.glClear(GL20.GL_COLOR_BUFFER_BIT or GL20.GL_DEPTH_BUFFER_BIT)
    }

    fun end() {
        buffer.end()
        lastDrawn.set(camera.combined)
        isDrawn = true
    }

    override fun dispose() = buffer.dispose()

    companion object {
        private const val WIDTH = 2048
        private const val HEIGHT = 1536

        /** `null` where the device cannot make one; the baked [ShadowMask] is used then */
        fun createOrNull(): ShadowMap? = try {
            ShadowMap(FrameBuffer(Pixmap.Format.RGBA8888, WIDTH, HEIGHT, true).apply {
                colorBufferTexture.setFilter(Texture.TextureFilter.Nearest, Texture.TextureFilter.Nearest)
                colorBufferTexture.setWrap(Texture.TextureWrap.ClampToEdge, Texture.TextureWrap.ClampToEdge)
            })
        } catch (ex: IllegalStateException) {
            Log.error("No shadow map on this device", ex)
            null
        }
    }
}
