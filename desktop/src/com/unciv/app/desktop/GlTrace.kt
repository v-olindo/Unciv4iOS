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
 */
internal class GlTrace private constructor(private val gl: GL20, private val file: File) {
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
            "glDrawElements", "glDrawArrays" -> currentPass().apply {
                if (draws++ == 0) {
                    isColorLoaded = cleared and GL20.GL_COLOR_BUFFER_BIT == 0
                    isDepthLoaded = cleared and GL20.GL_DEPTH_BUFFER_BIT == 0
                }
            }
        }
    }

    fun afterFrame() {
        if (calls.isNotEmpty()) file.appendText("${Gdx.graphics.frameId} calls=${calls.values.sum()} passes=${passes.size} ${passes.joinToString(" ")} $calls\n")
        calls.clear()
        passes.clear()
        pass = null
    }

    private fun proxy() = Proxy.newProxyInstance(javaClass.classLoader, arrayOf(GL20::class.java)) { _, method, args ->
        note(method.name, args ?: emptyArray())
        try { if (args == null) method.invoke(gl) else method.invoke(gl, *args) } catch (ex: InvocationTargetException) { throw ex.targetException }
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
