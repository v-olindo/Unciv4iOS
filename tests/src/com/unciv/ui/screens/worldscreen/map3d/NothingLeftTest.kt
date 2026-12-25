package com.unciv.ui.screens.worldscreen.map3d

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.GL20
import com.badlogic.gdx.utils.BufferUtils
import com.unciv.models.metadata.GameSettings.Map3DQuality
import com.unciv.testing.GdxTestRunner
import com.unciv.testing.TestGame
import com.unciv.UncivGame
import com.unciv.ui.screens.worldscreen.worldmap.map3d.SceneProbe
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.lang.reflect.Proxy
import java.nio.IntBuffer

/** Whatever the 3D map makes outside of Java's memory has to be freed by itself: neither libGDX nor iOS does it */
@RunWith(GdxTestRunner::class)
class NothingLeftTest {
    private val alive = HashMap<String, MutableSet<Int>>()
    private var last = 0
    private val realGl = Gdx.gl
    private val realGl20 = Gdx.gl20

    /** Compiles everything, draws nothing, and keeps account of what has been made */
    @Before
    fun countObjects() {
        val gl = Proxy.newProxyInstance(javaClass.classLoader, arrayOf(GL20::class.java)) { _, method, arguments ->
            val name = method.name
            when {
                name in MAKERS -> (++last).also { alive.getOrPut(name.removePrefix("glGen").removePrefix("glCreate")) { HashSet() }.add(it) }
                name.startsWith("glDelete") && arguments?.size == 1 -> {
                    alive[name.removePrefix("glDelete")]?.remove(arguments[0])
                    null
                }
                name == "glGetShaderiv" || name == "glGetProgramiv" -> {
                    val isLength = arguments[1] in listOf(GL20.GL_ACTIVE_UNIFORMS, GL20.GL_ACTIVE_ATTRIBUTES)
                    (arguments[2] as IntBuffer).put(0, if (isLength) 0 else 1)
                    null
                }
                name == "glGetIntegerv" -> { // more than enough of everything
                    (arguments[1] as IntBuffer).put(0, 8192)
                    null
                }
                name == "glGetShaderPrecisionFormat" -> {
                    (arguments[2] as IntBuffer).put(0, 127).put(1, 127)
                    (arguments[3] as IntBuffer).put(0, 23)
                    null
                }
                name == "glCheckFramebufferStatus" -> GL20.GL_FRAMEBUFFER_COMPLETE
                method.returnType == Integer.TYPE -> 0
                method.returnType == java.lang.Boolean.TYPE -> false
                method.returnType == String::class.java -> ""
                else -> null
            }
        } as GL20
        Gdx.gl = gl
        Gdx.gl20 = gl
    }

    @After
    fun restore() {
        SceneProbe.release()
        Gdx.gl = realGl
        Gdx.gl20 = realGl20
    }

    private fun counts() = alive.filterValues { it.isNotEmpty() }.mapValues { it.value.size }

    @Test
    fun `nothing of the 3D map is left on the GPU or in native memory once it is released`() {
        val game = TestGame().apply { makeHexagonalMap(6) }
        val before = BufferUtils.getAllocatedBytesUnsafe()
        for (quality in Map3DQuality.entries) {
            UncivGame.Current.settings.map3dQuality = quality
            SceneProbe.make(game.gameInfo)
            assertTrue("Otherwise this test shows nothing: ${counts()}", counts().getOrDefault("Texture", 0) > 3 && counts().getOrDefault("Program", 0) > 3 && counts().getOrDefault("Buffer", 0) > 3)
            SceneProbe.release()
            assertEquals("$quality", emptyMap<String, Int>(), counts())
            assertEquals("$quality, bytes", before, BufferUtils.getAllocatedBytesUnsafe())
        }
    }

    private companion object {
        val MAKERS = setOf("glGenTexture", "glGenBuffer", "glGenFramebuffer", "glGenRenderbuffer", "glCreateProgram", "glCreateShader")
    }
}
