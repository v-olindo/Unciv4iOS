package com.unciv.models.translations

import org.junit.Assert.assertEquals
import org.junit.Test

class EnglishArticleTest {
    @Test
    fun anBeforeNumbersSaidWithAVowel() {
        assertEquals("an 8-turn Golden Age", "a 8-turn Golden Age".fixEnglishArticle())
        assertEquals("An 11th and an 80th", "A 11 and a 80".fixEnglishArticle().replace("11 ", "11th ").replace("80", "80th"))
        assertEquals("a 10-turn, a 180", "a 10-turn, a 180".fixEnglishArticle())
        assertEquals("Visa 8", "Visa 8".fixEnglishArticle())
    }
}
