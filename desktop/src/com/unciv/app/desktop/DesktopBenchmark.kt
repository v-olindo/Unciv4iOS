package com.unciv.app.desktop

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.GL20
import com.unciv.ui.screens.benchmark.BenchmarkProbe
import java.io.File

/**
 *  Runs the benchmark right after the start, with `--benchmark` or `--benchmark=<options>` on the command line, or `-Dunciv.benchmark=<options>`.
 *  See scripts/benchmark.sh, which also sets the other properties.
 */
internal class DesktopBenchmark(arguments: Array<String>) : BenchmarkProbe() {
    private val request = arguments.firstOrNull { it == "--benchmark" || it.startsWith("--benchmark=") }?.substringAfter('=', "")
        ?: System.getProperty("unciv.benchmark")

    init {
        // Desktop does not need it, but this way the results show that it is asked for
        if (request != null) com.unciv.utils.MemoryCare.collector = { System.gc() }
    }

    override fun launchRequest() = request
    override val commit: String? = System.getProperty("unciv.commit")
    override val buildDate: String? = System.getProperty("unciv.buildDate")

    override fun device() = mapOf(
        "java" to "${System.getProperty("java.version")}, ${System.getProperty("java.vm.name")}",
        "processors" to Runtime.getRuntime().availableProcessors().toString()
    )

    /** On Linux: what is in memory. The software renderer's textures are in it, too. */
    override fun footprintBytes(): Long? = File("/proc/self/status").takeIf { it.exists() }?.useLines { lines ->
        lines.firstOrNull { it.startsWith("RssAnon:") }?.filter { it.isDigit() }?.toLong()?.times(1024)
    }

    /** Counts from the start. Garbage is what a collector that does not move anything suffers from, so it is worth knowing how much there is. */
    override fun collector(): Map<String, Number> {
        val threads = java.lang.management.ManagementFactory.getThreadMXBean() as? com.sun.management.ThreadMXBean ?: return emptyMap()
        return mapOf("allocatedMB" to threads.totalThreadAllocatedBytes / 1048576)
    }

    private val threads = java.lang.management.ManagementFactory.getThreadMXBean() as? com.sun.management.ThreadMXBean
    override fun allocatedBytes() = threads?.getThreadAllocatedBytes(Thread.currentThread().id)

    override fun folder(): FileHandle = System.getProperty("unciv.benchmarkFolder")?.let { FileHandle(File(it)) } ?: super.folder()
}

/** Writes the source of every shader that is compiled, of ours and of libGDX, for `scripts/check-shaders.py`. With `-Dunciv.dumpShaders=<folder>`. */
internal class ShaderDump private constructor(private val gl: GL20, private val folder: File) : GL20 by gl {
    private val sources = HashMap<Int, String>()
    private val types = HashMap<Int, Int>()
    private val programs = HashMap<Int, MutableList<Int>>()

    override fun glCreateShader(type: Int) = gl.glCreateShader(type).also { types[it] = type }

    override fun glShaderSource(shader: Int, string: String) {
        sources[shader] = string
        gl.glShaderSource(shader, string)
    }

    override fun glAttachShader(program: Int, shader: Int) {
        programs.getOrPut(program) { ArrayList() }.add(shader)
        gl.glAttachShader(program, shader)
    }

    /** As pairs, as what one hands to the other has to match */
    override fun glLinkProgram(program: Int) {
        val shaders = programs.remove(program).orEmpty()
        val vertex = shaders.firstOrNull { types[it] == GL20.GL_VERTEX_SHADER }?.let { sources[it] }
        val fragment = shaders.firstOrNull { types[it] == GL20.GL_FRAGMENT_SHADER }?.let { sources[it] }
        if (vertex != null && fragment != null) {
            val name = "%08x".format((vertex + "\u0000" + fragment).hashCode())
            File(folder, "$name.vert").writeText(vertex)
            File(folder, "$name.frag").writeText(fragment)
        }
        gl.glLinkProgram(program)
    }

    companion object {
        fun installIfAsked() {
            val folder = File(System.getProperty("unciv.dumpShaders") ?: return)
            folder.mkdirs()
            val dump = ShaderDump(Gdx.gl20, folder)
            // The first is where the profiler takes it from, the others are what everybody uses
            Gdx.graphics.gL20 = dump
            Gdx.gl20 = dump
            Gdx.gl = dump
        }
    }
}
