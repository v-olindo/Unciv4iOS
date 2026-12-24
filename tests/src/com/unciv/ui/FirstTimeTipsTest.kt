package com.unciv.ui

import com.unciv.models.TutorialTrigger
import com.unciv.ui.screens.worldscreen.FirstTimeTips
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class FirstTimeTipsTest {
    @Test
    fun inALateGameOnlyWhatBecomesTrueIsNews() {
        val wonders = TutorialTrigger.NaturalWonders
        val injured = TutorialTrigger.InjuredUnits
        assertFalse(FirstTimeTips.isNews("late", 281, wonders) { true })
        assertTrue(FirstTimeTips.isNews("late", 281, injured) { false })
        assertTrue("Becomes true later", FirstTimeTips.isNews("late", 285, injured) { true })
        assertFalse("Still old", FirstTimeTips.isNews("late", 285, wonders) { true })
    }

    @Test
    fun aNewGameTellsEverythingEvenWhenItRunsLong() {
        val wonders = TutorialTrigger.NaturalWonders
        assertTrue(FirstTimeTips.isNews("new", 0, wonders) { true })
        assertTrue(FirstTimeTips.isNews("new", 200, wonders) { true })
    }
}
