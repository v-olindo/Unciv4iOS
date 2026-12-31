package com.unciv.app.desktop

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import java.io.File
import java.lang.reflect.InvocationTargetException
import java.lang.reflect.Proxy
import java.util.TreeMap

/**
 *  Writes what each frame asks of OpenGL, for judging what it costs a phone, whose GPU works tile by tile: with `-Dunciv.traceGl=<file>`.
 *
 *  One line per frame: calls by name, then its render passes in order. A pass begins with the first clear or draw after a framebuffer was bound.
 *  `LOAD` marks what was not cleared at the start of a pass: a phone then reads all of that buffer from memory first.
 *  `STORE depth` marks a depth buffer that is written back to memory at the end although nobody will read it.
 *  Slows the game down, so nothing timed at the same time means anything.
 *
 *  With `-Dunciv.traceGlPixels=true` also how many pixels each shader has painted, in screens: more than one in all is overdraw. What was painted over later counts,
 *  what a shader left out by `discard` does not.
 */
internal class GlTrace private constructor(private val gl: GL20, private val file: File) {
    private val countsPixels = System.getProperty("unciv.traceGlPixels") == "true"
    private val calls = TreeMap<String, Int>()
    private val passes = ArrayList<Pass>()
    private var framebuffer = 0
    private var pass: Pass? = null
    private var viewport = ""

    private class Pass(val framebuffer: Int, val viewport: String) {
        var cleared = 0
        var draws = 0
        var isColorLoaded = false
        var isDepthLoaded = false
        var isDepthStored = true
        override fun toString() = "[fb$framebuffer $viewport $draws draws" + (if (isColorLoaded) " LOAD color" else "") +
            (if (isDepthLoaded) " LOAD depth" else "") + (if (isDepthStored) " STORE depth" else "") + "]"
    }

    private fun currentPass() = pass ?: Pass(framebuffer, viewport).also { pass = it; passes.add(it) }

    fun note(name: String, args: Array<Any?> = emptyArray()) {
        calls.merge(name, 1, Int::plus)
        when (name) {
            "glBindFramebuffer" -> if (framebuffer != args[1] as Int) { framebuffer = args[1] as Int; pass = null }
            "glViewport" -> viewport = "${args[2]}x${args[3]}"
            "glClear" -> currentPass().apply { if (draws == 0) cleared = cleared or args[0] as Int }
            "glShaderSource" -> sources[args[0] as Int] = args[1] as String
            "glAttachShader" -> sources[args[1] as Int]?.let { if ("gl_FragColor" in it) names[args[0] as Int] = nameOf(it) }
            "glUseProgram" -> program = args[0] as Int
            "glDrawElements", "glDrawArrays" -> currentPass().apply {
                if (draws++ == 0) {
                    isColorLoaded = cleared and GL20.GL_COLOR_BUFFER_BIT == 0
                    isDepthLoaded = cleared and GL20.GL_DEPTH_BUFFER_BIT == 0
                }
            }
        }
    }

    private var program = 0
    private val sources = HashMap<Int, String>()
    private val names = HashMap<Int, String>()

    /** By what only this one has, as nobody else knows what a program is called */
    private fun nameOf(source: String): String {
        val defines = Regex("^#define (HAS_\\w+|FADING|GROUND|CROWD)", RegexOption.MULTILINE).findAll(source.substringBefore("precision")).map { it.groupValues[1].removePrefix("HAS_") }.joinToString("+")
        return defines + when {
            "u_ground;" in source -> " terrain"
            "u_land;" in source -> "backdrop"
            "v_leafy" in source -> "props"
            "u_shading" in source -> "decals"
            "u_atlas" in source -> " buildings"
            "u_dash" in source -> "range"
            "u_pixel" in source -> "smoothing"
            "u_surface" in source || "v_surface" in source -> " units"
            "u_alpha" in source -> "billboards"
            else -> "interface"
        }
    }
    private val pixels = TreeMap<String, Long>()
    private val query by lazy { org.lwjgl.opengl.GL15.glGenQueries() }

    private fun countPixels(draw: () -> Any?): Any? {
        org.lwjgl.opengl.GL15.glBeginQuery(org.lwjgl.opengl.GL15.GL_SAMPLES_PASSED, query)
        val result = draw()
        org.lwjgl.opengl.GL15.glEndQuery(org.lwjgl.opengl.GL15.GL_SAMPLES_PASSED)
        pixels.merge(names[program] ?: "?", org.lwjgl.opengl.GL15.glGetQueryObjecti(query, org.lwjgl.opengl.GL15.GL_QUERY_RESULT).toLong(), Long::plus)
        return result
    }

    fun afterFrame() {
        val screen = Gdx.graphics.backBufferWidth * Gdx.graphics.backBufferHeight.toFloat()
        if (pixels.isNotEmpty()) file.appendText("${Gdx.graphics.frameId} screens painted: ${"%.2f".format(pixels.values.sum() / screen)} by program ${pixels.mapValues { "%.3f".format(it.value / screen) }}\n")
        pixels.clear()
        if (calls.isNotEmpty()) file.appendText("${Gdx.graphics.frameId} calls=${calls.values.sum()} passes=${passes.size} ${passes.joinToString(" ")} $calls\n")
        calls.clear()
        passes.clear()
        pass = null
    }

    private fun proxy() = Proxy.newProxyInstance(javaClass.classLoader, arrayOf(GL20::class.java)) { _, method, args ->
        note(method.name, args ?: emptyArray())
        fun call(): Any? = if (args == null) method.invoke(gl) else method.invoke(gl, *args)
        try { if (countsPixels && method.name.startsWith("glDraw")) countPixels(::call) else call() } catch (ex: InvocationTargetException) { throw ex.targetException }
    } as GL20

    /** For what is not part of [GL20]: see [com.unciv.utils.GpuHints] */
    fun depthDropped() {
        calls.merge("(depth dropped)", 1, Int::plus)
        pass?.isDepthStored = false
    }

    companion object {
        var current: GlTrace? = null
            private set

        fun installIfAsked() {
            val file = File(System.getProperty("unciv.traceGl") ?: return)
            file.delete()
            val trace = GlTrace(Gdx.gl20, file)
            val proxy = trace.proxy()
            Gdx.graphics.gL20 = proxy
            Gdx.gl20 = proxy
            Gdx.gl = proxy
            current = trace
        }
    }
}

/**
 *  Everything but drawing: with `-Dunciv.skipDraws=true` nothing is painted, so what a frame takes is the processor's part of it. Software rendering
 *  hides that otherwise, as it takes a hundred times as long.
 */
internal class NoDraws private constructor(private val gl: GL20) : GL20 by gl {
    override fun glDrawElements(mode: Int, count: Int, type: Int, indices: Int) {}
    override fun glDrawElements(mode: Int, count: Int, type: Int, indices: java.nio.Buffer) {}
    override fun glDrawArrays(mode: Int, first: Int, count: Int) {}
    override fun glClear(mask: Int) {}

    companion object {
        fun installIfAsked() {
            if (System.getProperty("unciv.skipDraws") != "true") return
            val gl = NoDraws(Gdx.gl20)
            Gdx.graphics.gL20 = gl
            Gdx.gl20 = gl
            Gdx.gl = gl
        }
    }
}
