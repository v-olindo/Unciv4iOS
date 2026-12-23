package com.unciv.logic.files

import com.badlogic.gdx.Gdx
import com.unciv.UncivGame
import com.unciv.testing.BaseTestRunner
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith
import java.nio.file.Files
import kotlin.concurrent.thread

@RunWith(BaseTestRunner::class)
class SettingsFileTest {
    private val directory = Files.createTempDirectory("settings").toFile()

    @After
    fun tearDown() {
        directory.deleteRecursively()
        UncivGame.Current = UncivGame()
    }

    /** An autosave reading the settings while they were being written got an empty file */
    @Test fun settingsReadDuringAWriteAreNeverLost() {
        UncivGame.Current = UncivGame()
        val files = UncivFiles(Gdx.files, directory.absolutePath)
        val settings = files.getGeneralSettings().apply { language = "Deutsch" }
        files.setGeneralSettings(settings)

        val writer = thread { repeat(200) { files.setGeneralSettings(settings) } }
        var lost = 0
        while (writer.isAlive) if (files.getGeneralSettings().language != "Deutsch") lost++
        writer.join()

        assertEquals(0, lost)
    }
}
