package com.unciv.ui.screens.worldscreen.moments

import com.unciv.models.UncivSound
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class MomentSoundsTest {
    /** A missing sound is only logged, so nobody would notice */
    @Test
    fun soundsExistAndStaySmall() {
        val folder = listOf("sounds", "../../android/assets/sounds", "android/assets/sounds").map(::File).first { it.isDirectory }
        for (sound in listOf(UncivSound.MomentEra, UncivSound.MomentWonder, UncivSound.MomentVictory, UncivSound.MomentDefeat,
            UncivSound.MomentWar, UncivSound.MomentCityCaptured, UncivSound.MomentCityFounded, UncivSound.MomentGoldenAge,
            UncivSound.MomentGoldenAgeEnd, UncivSound.MomentWonderLost)) {
            val file = File(folder, sound.fileName + ".mp3")
            assertTrue("$file exists", file.exists())
            assertTrue("$file is below 150 KB", file.length() in 1..150_000)
        }
    }
}
