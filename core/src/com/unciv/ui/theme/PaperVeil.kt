package com.unciv.ui.theme

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.g2d.Batch
import com.badlogic.gdx.graphics.g2d.SpriteBatch
import com.badlogic.gdx.graphics.glutils.HdpiUtils
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.utils.viewport.Viewport
import com.unciv.ui.screens.basescreen.BaseScreen
import com.unciv.utils.Log

/**
 *  Covers a 2D map with the skin's paper wherever a mask says it is unknown, with a ragged inked edge,
 *  and turns places seen before into a drawing on that paper. The 2D counterpart of what the 3D map's shaders do.
 *
 *  One quad with five texture reads per pixel, whatever the size of the map.
 */
object PaperVeil {
    /** Size of one repeat of the paper, in map units */
    private const val paperSize = 512f

    /** For the art under the "seen before" part of the veil, so that it looks drawn in brown ink */
    val memoryTint = Color(0.62f, 0.47f, 0.28f, 1f)

    private var shader: ShaderProgram? = null
    private var isBroken = false
    private var ownBatch: SpriteBatch? = null
    private val windowProjection = Matrix4()
    private val identity = Matrix4()

    /** @return whether [draw] will work: the skin has a paper texture and the graphics driver takes our shader */
    fun isAvailable() = getPaper() != null && getShader() != null

    private fun getPaper() = ThemeTextures.getTiled(BaseScreen.skinStrings.skinConfig.mapPaper)

    private fun getShader(): ShaderProgram? {
        if (shader == null && !isBroken) {
            val candidate = ShaderProgram(VERTEX, FRAGMENT)
            if (candidate.isCompiled) shader = candidate
            else {
                isBroken = true
                Log.error("Cannot draw parchment over the map, using plain fog: %s", candidate.log)
                candidate.dispose()
            }
        }
        return shader
    }

    /**
     *  Draws the rectangle [x], [y], [width], [height] of the veil.
     *  @param mask Red: known, green: in view now. Covers [maskX], [maskY], [maskWidth], [maskHeight]; its first row is at the bottom.
     *              Everything outside of it is unknown.
     *  @param wraps Whether the mask repeats horizontally
     */
    fun draw(
        batch: Batch, parentAlpha: Float, x: Float, y: Float, width: Float, height: Float,
        mask: Texture, maskX: Float, maskY: Float, maskWidth: Float, maskHeight: Float, wraps: Boolean
    ) {
        if (!isAvailable()) return
        // The stage's batch may be one that puts several textures into one draw call, and that needs a shader of its own
        batch.end()
        draw(batch.projectionMatrix, batch.transformMatrix, parentAlpha, x, y, width, height, mask, maskX, maskY, maskWidth, maskHeight, wraps)
        batch.begin()
    }

    /**
     *  Draws the veil over the whole window, including unsafe areas that [viewport] leaves out.
     *  The mask is placed in stage coordinates.
     */
    fun drawOverWindow(batch: Batch, parentAlpha: Float, viewport: Viewport, mask: Texture, maskX: Float, maskY: Float, maskWidth: Float, maskHeight: Float) {
        if (!isAvailable() || viewport.screenWidth <= 0) return
        batch.end()
        val camera = viewport.camera
        val unitsPerPixel = camera.viewportWidth / viewport.screenWidth
        val x = camera.position.x - camera.viewportWidth / 2 - viewport.screenX * unitsPerPixel
        val y = camera.position.y - camera.viewportHeight / 2 - viewport.screenY * unitsPerPixel
        val width = Gdx.graphics.width * unitsPerPixel
        val height = Gdx.graphics.height * unitsPerPixel
        HdpiUtils.glViewport(0, 0, Gdx.graphics.width, Gdx.graphics.height)
        windowProjection.setToOrtho2D(x, y, width, height)
        draw(windowProjection, identity, parentAlpha, x, y, width, height, mask, maskX, maskY, maskWidth, maskHeight, false)
        HdpiUtils.glViewport(viewport.screenX, viewport.screenY, viewport.screenWidth, viewport.screenHeight)
        batch.begin()
    }

    private fun draw(
        projection: Matrix4, transform: Matrix4, alpha: Float, x: Float, y: Float, width: Float, height: Float,
        mask: Texture, maskX: Float, maskY: Float, maskWidth: Float, maskHeight: Float, wraps: Boolean
    ) {
        val paper = getPaper()!!
        val shader = getShader()!!
        val ownBatch = ownBatch ?: SpriteBatch(1, shader).also { ownBatch = it }
        ownBatch.projectionMatrix = projection
        ownBatch.transformMatrix = transform
        ownBatch.begin()
        mask.bind(1)
        Gdx.gl.glActiveTexture(GL20.GL_TEXTURE0)
        shader.setUniformi("u_mask", 1)
        shader.setUniformf("u_maskRect", maskX / paperSize, maskY / paperSize, paperSize / maskWidth, paperSize / maskHeight)
        shader.setUniformf("u_wraps", if (wraps) 1f else 0f)
        ownBatch.setColor(1f, 1f, 1f, alpha)
        ownBatch.draw(paper, x, y, width, height, x / paperSize, y / paperSize, (x + width) / paperSize, (y + height) / paperSize)
        ownBatch.end()
    }

    private const val VERTEX = """
attribute vec4 a_position;
attribute vec4 a_color;
attribute vec2 a_texCoord0;
uniform mat4 u_projTrans;
varying vec4 v_color;
varying vec2 v_at;

void main() {
    v_color = a_color;
    v_color.a = v_color.a * (255.0 / 254.0);
    v_at = a_texCoord0;
    gl_Position = u_projTrans * a_position;
}
"""

    private const val FRAGMENT = """
#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
precision mediump sampler2D;
#endif
uniform sampler2D u_texture;
uniform sampler2D u_mask;
uniform vec4 u_maskRect;
uniform float u_wraps;
varying vec4 v_color;
varying vec2 v_at;

void main() {
    // Two sizes of the same paper hide the repetition
    vec3 paper = texture2D(u_texture, v_at).rgb * 0.55 + texture2D(u_texture, v_at.yx * 0.31 + 0.2).rgb * 0.45;
    float rough = (texture2D(u_texture, v_at * 2.3 + 0.13).g - 0.735) * 4.0
                + (texture2D(u_texture, v_at.yx * 6.1).g - 0.735) * 2.0;
    rough = clamp(rough, -0.5, 0.5);

    vec2 at = (v_at - u_maskRect.xy) * u_maskRect.zw;
    at.x = mix(at.x, fract(at.x), u_wraps);
    vec2 inside = step(vec2(0.0), at) * step(at, vec2(1.0));
    vec2 mask = texture2D(u_mask, at).rg * inside.x * inside.y;

    // Tiles are only drawn where the mask is above one half, so the paper has to reach at least that far
    float known = mask.r + rough * 0.16;
    float cover = 1.0 - smoothstep(0.60, 0.65, known);
    float ink = smoothstep(0.58, 0.63, known) * (1.0 - smoothstep(0.63, 0.90, known));
    float memory = 1.0 - smoothstep(0.30, 0.62, mask.g + rough * 0.10);

    // The sheet darkens towards the drawn part
    paper *= mix(1.0, 0.86, smoothstep(0.15, 0.60, mask.r));

    vec3 ground = vec3(0.17, 0.12, 0.07);
    float groundAlpha = ink * 0.60;
    float memoryAlpha = memory * 0.56 * (1.0 - groundAlpha);
    float alpha = groundAlpha + memoryAlpha;
    vec3 color = (ground * groundAlpha + paper * 0.93 * memoryAlpha) / max(alpha, 0.001);
    color = mix(color, paper, cover);
    alpha = mix(alpha, 1.0, cover);
    gl_FragColor = vec4(color, alpha * v_color.a);
}
"""
}
