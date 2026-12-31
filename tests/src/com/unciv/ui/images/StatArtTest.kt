package com.unciv.ui.images

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import javax.imageio.ImageIO

/** The pictures written by tools/staticons/build.py fit together with what [StatArt] looks for */
class StatArtTest {
    private val images = generateSequence(File("").absoluteFile) { it.parentFile }.map { File(it, "android") }.first { File(it, "Images.Icons").exists() }
    private val art = File(images, "Images.StatArtIcons")

    private fun names(folder: File) = folder.listFiles()!!.map { it.nameWithoutExtension }.toSet()

    @Test
    fun everyIconHasAllItsSizes() {
        val names = names(File(art, "StatArt"))
        val large = names.filter { name -> !name.endsWith(" 72") && !name.endsWith(" 44") }
        assertTrue(large.size >= 20)
        for (name in large) for ((suffix, size) in listOf("" to 144, " 72" to 72, " 44" to 44)) {
            val image = ImageIO.read(File(art, "StatArt/$name$suffix.png"))
            assertEquals("$name$suffix", size, image.width)
            assertEquals("$name$suffix", size, image.height)
        }
        assertEquals(large.size * 3, names.size)
    }

    @Test
    fun picturesInTextStandForSomethingUpstreamHas() {
        val upstream = names(File(images, "Images.Icons/EmojiIcons")) + names(File(images, "Images.Icons/StatIcons"))
        for (name in names(File(art, "TextArt"))) assertTrue(name, name in upstream)
    }

    @Test
    fun allYieldsHaveAMarkerForTheMap() {
        val markers = names(File(images, "Images.MapMarkers/MapMarkers"))
        for (marker in markers) if (marker.startsWith("Yield ")) assertTrue(marker, "Art $marker" in markers)
    }
}
