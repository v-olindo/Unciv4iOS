package com.unciv.ui.popups.options

import com.badlogic.gdx.Application
import com.badlogic.gdx.Gdx
import com.badlogic.gdx.graphics.Color
import com.badlogic.gdx.scenes.scene2d.ui.Table
import com.unciv.GUI
import com.unciv.ui.audio.MusicTrackChooserFlags
import com.unciv.ui.components.extensions.MusicControls
import com.unciv.ui.components.extensions.disable
import com.unciv.ui.components.extensions.toLabel
import com.unciv.ui.components.extensions.toTextButton
import com.unciv.ui.components.input.onClick
import com.unciv.ui.screens.worldscreen.WorldScreen
import com.unciv.ui.screens.worldscreen.mainmenu.WorldScreenMusicPopup
import com.unciv.utils.Concurrency
import com.unciv.utils.DEFAULT_MUSIC_DOWNLOAD_UNAVAILABLE
import com.unciv.utils.launchOnGLThread

internal class SoundTab(
    optionsPopup: OptionsPopup
) : OptionsPopupTab(optionsPopup), MusicControls {
    override fun lateInitialize() {
        val music = game.musicController

        // Sliders need room for a finger each, and their value tips
        if (GUI.isTouchPlatform) defaults().minHeight(72f).padBottom(6f)

        addSoundEffectsVolumeSlider(settings)
        addCitySoundsVolumeSlider(settings)

        if (Gdx.app.type == Application.ApplicationType.iOS)
            addCheckbox("Vibration", settings::haptics)

        if (music.isVoicesAvailable())
            addVoicesVolumeSlider(settings, music)

        if (music.isMusicAvailable()) {
            addMusicControls(settings, music)
            addMusicListLink()
        }

        // With the bundled tracks there is nothing that needs downloading
        if (!music.isDefaultFileAvailable() && !music.bundledMusic.getFiles().any()) {
            if (game.platformCapabilities.defaultMusicDownload)
                addDownloadMusic()
            else
                add(DEFAULT_MUSIC_DOWNLOAD_UNAVAILABLE.toLabel(Color.GRAY))
                    .colspan(2).padTop(20f).row()
        }

        super.lateInitialize()
    }

    /** The list of tracks is in the world screen's menu, this gets there from here */
    private fun addMusicListLink() {
        val worldScreen = game.screen as? WorldScreen ?: return
        val button = "Music".toTextButton()
        button.onClick { WorldScreenMusicPopup(worldScreen).open(force = true) }
        add(button).colspan(2).padTop(10f).row()
    }

    private fun addDownloadMusic() {
        val downloadMusicButton = "Download music".toTextButton()
        add(downloadMusicButton).colspan(2).padTop(20f).row()
        val errorTable = Table()
        add(errorTable).colspan(2).row()

        downloadMusicButton.onClick {
            downloadMusicButton.disable()
            errorTable.clear()
            errorTable.add("Downloading...".toLabel())

            // So the whole game doesn't get stuck while downloading the file
            Concurrency.run("MusicDownload") {
                try {
                    game.musicController.downloadDefaultFile()
                    launchOnGLThread {
                        replacePage { optionsPopup -> SoundTab(optionsPopup) }
                        game.musicController.chooseTrack(flags = MusicTrackChooserFlags.setPlayDefault)
                    }
                } catch (_: Exception) {
                    launchOnGLThread {
                        errorTable.clear()
                        errorTable.add("Could not download music!".toLabel(Color.RED))
                    }
                }
            }
        }
    }
}
