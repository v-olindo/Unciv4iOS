package com.unciv.app.desktop

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.Graphics
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.utils.BufferUtils
import com.unciv.utils.DebugUtils
import java.io.File
import java.io.FileOutputStream
import java.lang.reflect.InvocationTargetException
import java.lang.reflect.Proxy
import java.nio.channels.FileChannel

/**
 *  Records what the window shows for `scripts/ui-sim.sh record`. While it does, every frame lasts exactly [STEP] seconds for the game,
 *  so the recording has the right speed however long the machine needs for a frame.
 *
 *  An order is a file at [path] with one line: number of frames to draw, how many of them to skip for each one kept,
 *  x, y, width, height of the part to keep (from the top left), and the file to write raw RGBA frames to, bottom row first.
 *  The order is deleted when the recording is complete.
 */
class Recorder(path: String) {
    private val order = File(path)
    private var realGraphics: Graphics? = null
    private var output: FileChannel? = null
    private var framesLeft = 0
    private var keepEvery = 1
    private var area = IntArray(4)
    private var pixels = BufferUtils.newByteBuffer(0)

    fun beforeFrame() {
        if (output != null || !order.exists()) return
        val words = order.readText().trim().split(' ', limit = 7)
        if (words.size < 7) return // still being written
        framesLeft = words[0].toInt()
        keepEvery = words[1].toInt()
        area = IntArray(4) { words[it + 2].toInt() }
        pixels = BufferUtils.newByteBuffer(area[2] * area[3] * 4)
        output = FileOutputStream(words[6]).channel
        val real = Gdx.graphics
        realGraphics = real
        Gdx.graphics = Proxy.newProxyInstance(javaClass.classLoader, arrayOf(Graphics::class.java)) { _, method, arguments ->
            if (method.name == "getDeltaTime") STEP
            else try {
                method.invoke(real, *(arguments ?: emptyArray()))
            } catch (exception: InvocationTargetException) {
                throw exception.targetException
            }
        } as Graphics
        DebugUtils.KEEP_MAP_ALIVE = true
    }

    fun afterFrame() {
        val output = output ?: return
        framesLeft--
        if (framesLeft % keepEvery == 0) {
            pixels.clear()
            Gdx.gl.glPixelStorei(GL20.GL_PACK_ALIGNMENT, 1)
            Gdx.gl.glReadPixels(area[0], Gdx.graphics.backBufferHeight - area[1] - area[3], area[2], area[3], GL20.GL_RGBA, GL20.GL_UNSIGNED_BYTE, pixels)
            while (pixels.hasRemaining()) output.write(pixels)
        }
        if (framesLeft > 0) return Gdx.graphics.requestRendering()
        output.close()
        this.output = null
        Gdx.graphics = realGraphics
        DebugUtils.KEEP_MAP_ALIVE = false
        order.delete()
    }

    private companion object {
        /** Half of that for films in slow motion */
        val STEP = System.getProperty("unciv.recordStep")?.toFloatOrNull() ?: 0.04f
    }
}
