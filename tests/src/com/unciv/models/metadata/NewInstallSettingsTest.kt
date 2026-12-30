package com.unciv.models.metadata

import com.badlogic.gdx.Application.ApplicationType
import com.unciv.utils.ScreenOrientation
import org.junit.Assert.assertEquals
import org.junit.Test

class NewInstallSettingsTest {
    @Test
    fun `a new install on iOS follows the device, elsewhere the default stays`() {
        assertEquals(ScreenOrientation.Auto, GameSettings.forNewInstall(ApplicationType.iOS).displayOrientation)
        assertEquals(ScreenOrientation.Landscape, GameSettings.forNewInstall(ApplicationType.Android).displayOrientation)
        assertEquals(ScreenOrientation.Landscape, GameSettings.forNewInstall(null).displayOrientation)
    }
}
