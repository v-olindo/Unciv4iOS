package com.unciv.ui.theme

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.graphics.Mesh
import com.badlogic.gdx.graphics.Texture
import com.badlogic.gdx.graphics.VertexAttribute
import com.badlogic.gdx.graphics.VertexAttributes
import com.badlogic.gdx.graphics.glutils.ShaderProgram
import com.badlogic.gdx.math.Matrix4
import com.badlogic.gdx.utils.Disposable
import com.unciv.ui.images.ImageGetter
import com.unciv.utils.Log

/**
 *  The files and the shader for living portraits, see docs/ios-port/Leader-animation.md.
 *
 *  A sheet of pieces is about 760 x 580 pixels: 1.8 MB on the graphics card, 2.4 MB with its smaller copies. At most [capacity] are
 *  loaded, and each only for as long as a figure on a stage uses it. Like [LeaderPortraits], **load only while acting, never while drawing.**
 */
object LeaderAnimations {
    private const val folder = "LeaderAnim"
    /** The diplomacy screen, and a popup above it */
    private const val capacity = 2

    class Sheet internal constructor(val leaderName: String, val data: LeaderAnimData, val texture: Texture) {
        internal var users = 0
        internal var lastDrawn = 0L
        /** Its place was needed for another: whoever still has it must let go of it */
        var isDisposed = false
            internal set

        fun markDrawn() { lastDrawn = Gdx.graphics.frameId }
    }

    private val sheets = ArrayList<Sheet>()
    private var shader: ShaderProgram? = null
    /** Then all portraits are still */
    var isBroken = false
        private set

    val loadedCount get() = sheets.size

    /**
     *  Call [release] for what this returns.
     *  @return `null` if this leader has no such files, they are no good, or too many others are on screen
     */
    fun acquire(leaderName: String): Sheet? {
        if (isBroken) return null
        sheets.firstOrNull { it.leaderName == leaderName }?.let {
            it.users++
            return it
        }
        // Mods come first, so that a mod's leader of the same name does not move like ours
        val motion = ImageGetter.findExternalImage("$folder/$leaderName.anim") ?: return null
        val picture = ImageGetter.findExternalImage("$folder/$leaderName.jpg") ?: return null
        if (motion.parent().path() != picture.parent().path()) return null
        if (sheets.size >= capacity && !makeRoom()) return null
        val sheet = try {
            val data = LeaderAnimData.parse(motion.readBytes())
            if (data == null) {
                Log.error("Leader animation %s %s", motion.path(), LeaderAnimData.lastError)
                return null
            }
            val texture = Texture(picture, true)
            // As the painting, so that both are equally sharp
            texture.setFilter(Texture.TextureFilter.MipMapLinearLinear, Texture.TextureFilter.Linear)
            if (texture.width != data.sheetWidth || texture.height != data.sheetHeight) {
                Log.error("Leader animation %s is for a sheet of another size", motion.path())
                texture.dispose()
                return null
            }
            Sheet(leaderName, data, texture)
        } catch (ex: Exception) {
            Log.error("Cannot load the leader animation ${motion.path()}", ex)
            return null
        }
        sheet.users = 1
        sheets += sheet
        return sheet
    }

    /** Only what has not been drawn lately goes: something forgotten on a screen that is gone, not what is on screen now */
    private fun makeRoom(): Boolean {
        val oldest = sheets.minByOrNull { it.lastDrawn } ?: return true
        if (Gdx.graphics.frameId - oldest.lastDrawn < 30) return false
        dispose(oldest)
        return true
    }

    fun release(sheet: Sheet) {
        if (sheet.isDisposed) return
        if (--sheet.users <= 0) dispose(sheet)
    }

    private fun dispose(sheet: Sheet) {
        sheets.remove(sheet)
        sheet.isDisposed = true
        sheet.texture.dispose()
    }

    internal fun getShader(): ShaderProgram? {
        if (shader == null && !isBroken) {
            val candidate = ShaderProgram(VERTEX, FRAGMENT)
            if (candidate.isCompiled) shader = candidate
            else {
                fail("Cannot draw living leader portraits, they stay still: ${candidate.log}", null)
                candidate.dispose()
            }
        }
        return shader
    }

    /** Says so once, and from then on the paintings are still */
    internal fun fail(message: String, cause: Throwable?) {
        if (isBroken) return
        isBroken = true
        if (cause == null) Log.error("%s", message) else Log.error(message, cause)
    }

    private const val VERTEX = """
attribute vec2 a_position;
attribute vec2 a_texCoord0;
attribute float a_alpha;
uniform mat4 u_projTrans;
uniform vec4 u_frame;
varying vec2 v_at;
varying float v_alpha;

void main() {
    v_at = a_texCoord0;
    v_alpha = a_alpha;
    // From pixels of the painting, y downwards, to where the painting is on the stage
    gl_Position = u_projTrans * vec4(u_frame.xy + a_position * u_frame.zw, 0.0, 1.0);
}
"""

    private const val FRAGMENT = """
#ifdef GL_ES
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
#endif
uniform sampler2D u_texture;
uniform vec4 u_color;
varying vec2 v_at;
varying float v_alpha;

void main() {
    vec4 paint = texture2D(u_texture, v_at);
    gl_FragColor = vec4(paint.rgb * u_color.rgb, paint.a * u_color.a * v_alpha);
}
"""
}

/**
 *  The net of one figure, and on the same crossings the pieces that can be laid over it.
 *
 *  The net is one mesh of 129 x 129 corners whose places are computed here and sent anew for each [update]; where the painting is
 *  read never changes. A piece is a mesh of its own, only updated and drawn while it shows. That makes one draw call for the painting
 *  and one for each visible piece: up to three, as a mood, its closed lids and the mood before it.
 */
class LeaderAnimMesh(private val data: LeaderAnimData) : Disposable {
    private val netVertices = FloatArray(data.side * data.side * STRIDE)
    private val net = createMesh(data.side, data.side, netVertices) { i, j, vertex ->
        vertex[2] = i / data.nodes.toFloat()
        vertex[3] = j / data.nodes.toFloat()
        vertex[4] = 1f
    }

    private inner class PieceMesh(val index: Int) : Disposable {
        val piece = data.pieces[index]
        val vertices = FloatArray(piece.columns * piece.rows * STRIDE)
        val mesh = createMesh(piece.columns, piece.rows, vertices) { column, row, vertex ->
            val i = piece.x0 + column
            val j = piece.y0 + row
            // In the piece everything is where its fields put it
            var x = piece.sheetX + column * data.cell
            var y = piece.sheetY + row * data.cell
            for (field in piece.made) {
                x += data.fields[field].dx(i, j)
                y += data.fields[field].dy(i, j)
            }
            vertex[2] = x / data.sheetWidth
            vertex[3] = y / data.sheetHeight
            val fromEdge = minOf(column, row, piece.columns - 1 - column, piece.rows - 1 - row)
            vertex[4] = (fromEdge / FEATHER_CROSSINGS.toFloat()).coerceAtMost(1f)
        }
        var opacity = 0f

        fun update(positions: FloatArray) {
            var to = 0
            for (row in 0 until piece.rows) {
                var from = ((piece.y0 + row) * data.side + piece.x0) * 2
                for (column in 0 until piece.columns) {
                    vertices[to] = positions[from++]
                    vertices[to + 1] = positions[from++]
                    to += STRIDE
                }
            }
            mesh.setVertices(vertices)
        }

        override fun dispose() = mesh.dispose()
    }

    // The large ones below, so that closed lids lie on the face they belong to
    private val pieces = data.pieces.indices.map { PieceMesh(it) }.sortedByDescending { it.piece.columns * it.piece.rows }
    private val combined = Matrix4()

    /** Corners sent to the graphics card by the last [update] */
    var lastVertexCount = 0
        private set
    /** Draw calls of the last [draw] */
    var lastDrawCalls = 0
        private set

    private fun createMesh(columns: Int, rows: Int, vertices: FloatArray, fill: (column: Int, row: Int, vertex: FloatArray) -> Unit): Mesh {
        val vertex = FloatArray(STRIDE)
        for (row in 0 until rows) for (column in 0 until columns) {
            fill(column, row, vertex)
            vertex.copyInto(vertices, (row * columns + column) * STRIDE)
        }
        val indices = ShortArray((columns - 1) * (rows - 1) * 6)
        var at = 0
        for (row in 0 until rows - 1) for (column in 0 until columns - 1) {
            val corner = row * columns + column
            indices[at++] = corner.toShort()
            indices[at++] = (corner + columns).toShort()
            indices[at++] = (corner + columns + 1).toShort()
            indices[at++] = corner.toShort()
            indices[at++] = (corner + columns + 1).toShort()
            indices[at++] = (corner + 1).toShort()
        }
        val mesh = Mesh(false, columns * rows, indices.size,
            VertexAttribute(VertexAttributes.Usage.Position, 2, "a_position"),
            VertexAttribute(VertexAttributes.Usage.TextureCoordinates, 2, "a_texCoord0"),
            VertexAttribute(VertexAttributes.Usage.Generic, 1, "a_alpha"))
        mesh.setIndices(indices)
        mesh.setVertices(vertices)
        return mesh
    }

    /** Takes over a [pose] whose positions are computed. Does not draw, and may be called less often than [draw]. */
    fun update(pose: LeaderAnimPose) {
        var from = 0
        var to = 0
        while (to < netVertices.size) {
            netVertices[to] = pose.positions[from++]
            netVertices[to + 1] = pose.positions[from++]
            to += STRIDE
        }
        net.setVertices(netVertices)
        lastVertexCount = data.side * data.side
        for (each in pieces) {
            each.opacity = pose.pieceOpacity[each.index]
            if (each.opacity < MIN_OPACITY) continue
            each.update(pose.positions)
            lastVertexCount += each.piece.columns * each.piece.rows
        }
    }

    /**
     *  Draws the painting into [x], [y], [width], [height]. No batch may be drawing: end it before and begin it after.
     *  Both textures must be loaded already. @return `false` if nothing was drawn
     */
    fun draw(projection: Matrix4, transform: Matrix4, painting: Texture, sheet: Texture,
             x: Float, y: Float, width: Float, height: Float, tint: Color, alpha: Float): Boolean {
        val shader = LeaderAnimations.getShader() ?: return false
        val gl = Gdx.gl
        // A batch that has ended leaves blending off, and sets its own again when it begins
        gl.glEnable(GL20.GL_BLEND)
        gl.glBlendFuncSeparate(GL20.GL_SRC_ALPHA, GL20.GL_ONE_MINUS_SRC_ALPHA, GL20.GL_ONE, GL20.GL_ONE_MINUS_SRC_ALPHA)
        gl.glDisable(GL20.GL_CULL_FACE)
        gl.glDisable(GL20.GL_DEPTH_TEST)
        gl.glDepthMask(false)
        shader.bind()
        shader.setUniformMatrix("u_projTrans", combined.set(projection).mul(transform))
        shader.setUniformf("u_frame", x, y + height, width / data.size, -height / data.size)
        shader.setUniformi("u_texture", 0)
        shader.setUniformf("u_color", tint.r, tint.g, tint.b, alpha)
        painting.bind(0)
        net.render(shader, GL20.GL_TRIANGLES)
        lastDrawCalls = 1
        var isSheetBound = false
        for (each in pieces) {
            if (each.opacity < MIN_OPACITY) continue
            if (!isSheetBound) sheet.bind(0)
            isSheetBound = true
            shader.setUniformf("u_color", tint.r, tint.g, tint.b, alpha * each.opacity)
            each.mesh.render(shader, GL20.GL_TRIANGLES)
            lastDrawCalls++
        }
        gl.glDisable(GL20.GL_BLEND)
        return true
    }

    override fun dispose() {
        net.dispose()
        for (each in pieces) each.dispose()
    }

    companion object {
        /** x, y in the painting; where in the texture; opacity */
        private const val STRIDE = 5
        /** A piece fades out over this many crossings at its edge */
        private const val FEATHER_CROSSINGS = 3
        private const val MIN_OPACITY = 1f / 255
    }
}
