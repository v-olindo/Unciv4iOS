package com.unciv.ui.popups

import com.badlogic.gdx.math.Rectangle
import org.junit.Assert.assertEquals
import org.junit.Test

class PopupSafeAreaTest {
    // A portrait phone with a Dynamic Island, in stage units
    private val visible = Rectangle(0f, 52f, 600f, 1158f)

    /** Padding on a popup the size of its text emptied its box: every toast on the world screen */
    @Test fun aPopupAsLargeAsItsContentGetsNoPadding() {
        assertEquals(Rectangle(), Popup.safeAreaPadding(false, visible, 600f, 1300f))
    }

    @Test fun aPopupFillingTheScreenIsPaddedByWhatIsHidden() {
        assertEquals(Rectangle(0f, 52f, 0f, 90f), Popup.safeAreaPadding(true, visible, 600f, 1300f))
    }
}
