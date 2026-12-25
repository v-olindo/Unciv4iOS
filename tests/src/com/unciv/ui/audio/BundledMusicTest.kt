package com.unciv.ui.audio

import com.badlogic.gdx.Application
import com.badlogic.gdx.Audio
import com.badlogic.gdx.Files
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.audio.Music
import com.badlogic.gdx.files.FileHandle
import com.unciv.UncivGame
import com.unciv.logic.files.UncivFiles
import com.unciv.models.metadata.GameSettings
import com.unciv.utils.PlatformCapabilities
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.mockito.ArgumentMatchers.any
import org.mockito.ArgumentMatchers.anyString
import org.mockito.Mockito.mock
import org.mockito.Mockito.`when`
import java.io.File
import java.util.EnumSet
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.ScheduledThreadPoolExecutor
import java.util.concurrent.TimeUnit

/** Which track plays, with music from the app, the player and mods. The controller runs in its iOS variant. */
class BundledMusicTest {
    @get:Rule val directory = TemporaryFolder()

    private val previousApp = Gdx.app
    private val previousAudio = Gdx.audio
    private val previousGame = if (UncivGame.isCurrentInitialized()) UncivGame.Current else UncivGame()
    private val settings = GameSettings()
    private val executor = ScheduledThreadPoolExecutor(1)
    private val loaded = ArrayList<String>()
    private val loadedFiles = LinkedBlockingQueue<String>()
    private lateinit var controller: MusicController

    @Before
    fun setUp() {
        val app = mock(Application::class.java)
        `when`(app.type).thenReturn(Application.ApplicationType.iOS)
        Gdx.app = app
        val files = mock(UncivFiles::class.java)
        `when`(files.getLocalFile(anyString())).thenAnswer { FileHandle(File(directory.root, "local/" + it.getArgument(0))) }
        val capabilities = mock(PlatformCapabilities::class.java)
        val game = mock(UncivGame::class.java)
        `when`(game.files).thenReturn(files)
        `when`(game.settings).thenReturn(settings)
        `when`(game.platformCapabilities).thenReturn(capabilities)
        UncivGame.Current = game
        val audio = mock(Audio::class.java)
        `when`(audio.newMusic(any())).thenAnswer {
            loaded += (it.getArgument<FileHandle>(0)).nameWithoutExtension()
            loadedFiles.offer(it.getArgument<FileHandle>(0).name())
            mock(Music::class.java).also { music -> `when`(music.isPlaying).thenReturn(true) }
        }
        Gdx.audio = audio

        for (track in listOf("Meadow - Ambient", "River - Peace", "Gates - Menu", "March - War", "Feast - Golden", "Crown - Victory", "Ashes - Defeat"))
            file("app/bundledMusic/$track.mp3")
        // Internal, so only visible from Java
        val nanoTime: () -> Long = System::nanoTime
        controller = MusicController::class.java.getDeclaredConstructor(ScheduledThreadPoolExecutor::class.java, Function0::class.java)
            .newInstance(executor, nanoTime)
        // Relative like the path of a real internal file
        val folder = mock(FileHandle::class.java)
        `when`(folder.list(".mp3")).thenAnswer {
            FileHandle(File(directory.root, "app/bundledMusic")).list(".mp3").map { file ->
                object : FileHandle(file.file()) {
                    override fun path() = "bundledMusic/" + name()
                }
            }.toTypedArray<FileHandle>()
        }
        controller.bundledMusic = BundledMusic { folder }
    }

    @After
    fun tearDown() {
        executor.shutdownNow()
        UncivGame.Current = previousGame
        Gdx.app = previousApp
        Gdx.audio = previousAudio
    }

    private fun file(path: String) = File(directory.root, path).apply { parentFile.mkdirs(); writeText("music") }
    private val calm = setOf("Meadow - Ambient", "River - Peace")
    private fun nextTurn(mood: String) = controller.chooseTrack("Rome", mood, MusicTrackChooserFlags.setNextTurn)

    @Test
    fun moodDecides() {
        controller.chooseTrack(suffixes = listOf(MusicMood.Menu, MusicMood.Ambient), flags = EnumSet.of(MusicTrackChooserFlags.SuffixMustMatch))
        assertEquals("Gates - Menu", loaded.last())
        controller.chooseTrack()
        assertTrue(loaded.last() in calm)
        nextTurn(MusicMood.War)
        assertEquals("March - War", loaded.last())
        controller.chooseTrack("Rome", MusicMood.Golden, MusicTrackChooserFlags.setSpecific)
        assertEquals("Feast - Golden", loaded.last())
        controller.chooseTrack("Scientific", MusicMood.Victory, MusicTrackChooserFlags.setSpecific)
        assertEquals("Crown - Victory", loaded.last())
    }

    @Test
    fun turnsDoNotRestartOrReplaceWhatFits() {
        controller.chooseTrack()
        assertFalse(nextTurn(MusicMood.Peace))
        assertEquals(1, loaded.size)
        nextTurn(MusicMood.War)
        nextTurn(MusicMood.War)
        assertEquals(2, loaded.size)
        nextTurn(MusicMood.Peace)
        assertTrue("Peace again", loaded.last() in calm)
        controller.chooseTrack("Rome", MusicMood.Golden, MusicTrackChooserFlags.setSpecific)
        assertFalse("A golden age may play to its end", nextTurn(MusicMood.Peace))
    }

    @Test
    fun calmTracksAlternate() {
        repeat(4) { controller.chooseTrack() }
        assertEquals(calm, loaded.takeLast(2).toSet())
        assertEquals(calm, loaded.take(2).toSet())
    }

    @Test
    fun moodWithoutATrackStaysSilent() {
        assertFalse(controller.chooseTrack("Writing", MusicMood.Researched, MusicTrackChooserFlags.setSpecific))
        assertFalse(controller.chooseTrack("Rome", MusicMood.Theme, MusicTrackChooserFlags.setSpecific))
        assertTrue(loaded.isEmpty())
    }

    @Test
    fun playersAndModsMusicComesFirst() {
        file("local/music/Mine - Ambient.mp3")
        file("local/mods/Tunes/music/Rome - War.mp3")
        repeat(3) { controller.chooseTrack() }
        assertEquals(setOf("Mine - Ambient"), loaded.toSet())
        nextTurn(MusicMood.War)
        assertEquals("The mod is not active", "March - War", loaded.last())

        controller.setModList(hashSetOf("Tunes"))
        nextTurn(MusicMood.War)
        assertEquals("Rome - War", loaded.last())
        controller.chooseTrack("Greece", MusicMood.War, MusicTrackChooserFlags.setNextTurn)
        assertEquals("Other nations get the built-in one", "March - War", loaded.last())
    }

    @Test
    fun noMusicLoadsNothing() {
        controller.setVolume(0f)
        assertFalse(controller.chooseTrack())
        assertFalse(nextTurn(MusicMood.War))
        assertTrue(loaded.isEmpty())
    }

    @Test
    fun tracksCanBePickedFromTheList() {
        val info = controller.getAllMusicFileInfo().first { it.track == "March - War" }
        assertEquals("March - War", info.toString())
        assertTrue(controller.startTrack(info))
        assertEquals("March - War", loaded.last())
        assertEquals(info, controller.getHistory().last())
    }

    @Test
    fun missingFolderIsNoProblem() {
        val none = BundledMusic { null }
        assertTrue(none.getFiles().isEmpty())
        assertNull(none.choose(MusicMood.Ambient, MusicTrackChooserFlags.default, emptyList()))
        assertTrue(BundledMusic { FileHandle(File(directory.root, "nowhere")) }.getFiles().isEmpty())
    }

    /** The real files: every mood the game asks for in general, and not too large for the app */
    @Test
    fun shippedTracks() {
        val folder = listOf("bundledMusic", "../../android/assets/bundledMusic", "android/assets/bundledMusic").map(::File).first { it.isDirectory }
        val tracks = folder.listFiles()!!.filter { it.extension == "mp3" }
        val moods = tracks.map { it.nameWithoutExtension.substringAfterLast(" - ", "") }.toSet()
        assertTrue("$moods", moods.containsAll(listOf(MusicMood.Menu, MusicMood.Ambient, MusicMood.War, MusicMood.Golden, MusicMood.Victory, MusicMood.Defeat)))
        assertTrue("Below 15 MB", tracks.sumOf { it.length() } < 15_000_000)
    }

    /** iOS cannot decode ogg. The sound of a city must not end in an error there, and not be another than before elsewhere. */
    @Test
    fun cityAmbienceIsInAFormatThePlatformPlays() {
        val previousFiles = Gdx.files
        val files = mock(Files::class.java)
        `when`(files.internal("sounds")).thenReturn(FileHandle(File(directory.root, "app/sounds")))
        Gdx.files = files
        try {
            file("app/sounds/cityAncient.ogg")
            file("app/sounds/cityAncient.mp3")
            file("app/sounds/onlyOgg.ogg")
            assertFalse(UncivGame.Current.platformCapabilities.oggAudio)
            controller.playOverlay("onlyOgg", volume = 1f)
            controller.playOverlay("cityAncient", volume = 1f)
            assertEquals("cityAncient.mp3", loadedFiles.poll(10, TimeUnit.SECONDS))
            assertNull(loadedFiles.poll(200, TimeUnit.MILLISECONDS))
            `when`(UncivGame.Current.platformCapabilities.oggAudio).thenReturn(true)
            controller.playOverlay("cityAncient", volume = 1f)
            assertEquals("cityAncient.ogg", loadedFiles.poll(10, TimeUnit.SECONDS))
        } finally {
            Gdx.files = previousFiles
        }
    }

    /** See tools/build_ios_sounds.sh */
    @Test
    fun everyShippedOggHasAnMp3() {
        val folder = listOf("sounds", "../../android/assets/sounds", "android/assets/sounds").map(::File).first { it.isDirectory }
        val names = folder.list()!!.toSet()
        assertEquals(emptyList<String>(), names.filter { it.endsWith(".ogg") && it.replace(".ogg", ".mp3") !in names })
    }
}
