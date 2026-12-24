package com.unciv.ui.popups

import com.unciv.Constants
import com.unciv.ui.screens.LoadingScreen
import com.unciv.ui.screens.basescreen.BaseScreen


/**
 *  Mini popup just displays "Loading..." and opens itself.
 *
 *  Not to be confused with [LoadingScreen], which tries to preserve background as screenshot.
 *  That screen will use this once the screenshot is on-screen, though.
 *  @param isAtOnce There may be only one frame to show it in, so it does not take its time to appear */
class LoadingPopup(screen: BaseScreen, private val isAtOnce: Boolean = false) : Popup(screen, Scrollability.None) {
    override val easesIn get() = !isAtOnce

    init {
        addGoodSizedLabel(Constants.loading)
        open(true)
    }
}
