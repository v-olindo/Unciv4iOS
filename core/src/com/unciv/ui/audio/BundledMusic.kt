package com.unciv.ui.audio

import com.badlogic.gdx.Gdx
import com.badlogic.gdx.files.FileHandle
import java.util.EnumSet

/**
 *  Music that comes with the app, for whenever the player's own music and mods have nothing that fits.
 *
 *  The tracks are the files in `android/assets/bundledMusic`, named "Title - Mood.mp3". To swap one, swap the file.
 *  Unlike other music they belong to a [mood][MusicMood] only, never to a nation or wonder. See docs/ios-port/Sound-sources.md.
 *
 *  Listing files does not work from within a jar, so a packaged desktop version has no such music.
 */
class BundledMusic(private val folder: () -> FileHandle? = { Gdx.files?.internal(folderName) }) {
    companion object {
        const val folderName = "bundledMusic"

        /** Moods the calm tracks fit. While one of these plays, asking for another one changes nothing. */
        private val calm = setOf(MusicMood.Ambient, MusicMood.Peace)
        /** These celebrate something and may play to their end while everything is peaceful */
        private val festive = setOf(MusicMood.Golden, MusicMood.Wonder)

        private fun moodOf(name: String) = name.substringAfterLast(" - ", "")
        fun isBundled(path: String) = path.startsWith("$folderName/")
        private fun moodOfPath(path: String) = moodOf(path.substringAfterLast('/').substringBeforeLast('.'))
    }

    fun getFiles(): List<FileHandle> = try {
        folder()?.list(".mp3")?.sortedBy { it.name() }.orEmpty()
    } catch (_: Exception) {
        emptyList()
    }

    /**
     *  @param mood see [MusicController.chooseTrack], where this is the `suffix`
     *  @param history paths of recent tracks, the current one last
     *  @return `null` to leave everything as it is
     */
    fun choose(mood: String, flags: EnumSet<MusicTrackChooserFlags>, history: List<String>): FileHandle? {
        val files = getFiles()
        val matches = files.filter { fits(moodOf(it.nameWithoutExtension()), mood) }
        val last = history.lastOrNull().orEmpty()

        // A request for a nation or wonder comes from an event in the game, others from the end of a track or from the player
        val isEvent = MusicTrackChooserFlags.PrefixMustMatch in flags
        if (isEvent && isBundled(last)) {
            val lastMood = moodOfPath(last)
            if (fits(lastMood, mood) || mood in calm && lastMood in festive) return null
        }

        val mayBeAny = MusicTrackChooserFlags.PrefixMustMatch !in flags && MusicTrackChooserFlags.SuffixMustMatch !in flags
        val candidates = if (matches.isEmpty() && mayBeAny) files else matches
        return candidates.shuffled().minByOrNull { history.lastIndexOf(it.path()) }
    }

    private fun fits(trackMood: String, mood: String) = trackMood == mood || trackMood in calm && mood in calm
}
