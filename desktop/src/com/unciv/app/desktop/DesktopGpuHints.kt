package com.unciv.app.desktop

import com.unciv.utils.GpuHints
import com.unciv.utils.Log
import org.lwjgl.opengl.GL
import org.lwjgl.opengl.GL15
import org.lwjgl.opengl.GL30
import org.lwjgl.opengl.GL33

/** The same functions as on iOS, so that what the phone does can be tested here. `-Dunciv.gpuHints=false` does without. */
internal class DesktopGpuHints : GpuHints {
    // A desktop GPU has no use for it. A trace wants to know.
    override fun dropDepth() { GlTrace.current?.depthDropped() }

    override val hasVertexArrays = true
    override fun createVertexArray(): Int { note("glGenVertexArrays"); return GL30.glGenVertexArrays() }
    override fun bindVertexArray(array: Int) { note("glBindVertexArray"); GL30.glBindVertexArray(array) }
    override fun deleteVertexArray(array: Int) { note("glDeleteVertexArrays"); GL30.glDeleteVertexArrays(array) }

    override val hasTimer by lazy { GL.getCapabilities().OpenGL33 && System.getProperty("unciv.gpuTimer") != "false" }
    override fun createTimer() = GL15.glGenQueries()
    override fun beginTimer(timer: Int) = GL15.glBeginQuery(GL33.GL_TIME_ELAPSED, timer)
    override fun endTimer() = GL15.glEndQuery(GL33.GL_TIME_ELAPSED)
    override fun timerNanos(timer: Int) =
        if (GL15.glGetQueryObjecti(timer, GL15.GL_QUERY_RESULT_AVAILABLE) == 0) -1L else GL33.glGetQueryObjecti64(timer, GL15.GL_QUERY_RESULT)
    override fun deleteTimer(timer: Int) = GL15.glDeleteQueries(timer)

    private fun note(name: String) { GlTrace.current?.note(name) }

    companion object {
        fun install() {
            if (System.getProperty("unciv.gpuHints") == "false") return
            try {
                if (GL.getCapabilities().OpenGL30) GpuHints.current = DesktopGpuHints()
            } catch (ex: Throwable) {
                Log.error("Doing without GpuHints", ex)
            }
        }
    }
}
