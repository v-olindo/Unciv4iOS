package com.unciv.ui.screens.worldscreen

import com.unciv.ui.screens.basescreen.TutorialCard
import org.junit.Assert.assertEquals
import org.junit.Test

class TutorialHeadlineTest {
    @Test fun anAbbreviationDoesNotEndTheSentence() {
        assertEquals("Natural wonders, such as the Mt. Fuji, give bonuses.",
            TutorialCard.firstSentence("Natural wonders, such as the Mt. Fuji, give bonuses. Look for them."))
        assertEquals("One sentence without a stop", TutorialCard.firstSentence("One sentence without a stop"))
        assertEquals("Ready?", TutorialCard.firstSentence("Ready? Go."))
    }
}
