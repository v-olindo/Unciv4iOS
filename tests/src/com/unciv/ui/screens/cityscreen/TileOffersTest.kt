package com.unciv.ui.screens.cityscreen

import com.unciv.ui.screens.cityscreen.phone.TileOffer
import com.unciv.ui.screens.cityscreen.phone.TileOffers
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TileOffersTest {
    private fun offers(gold: Int, vararg tiles: Triple<String, Int, Float>) =
        TileOffers(tiles.map { TileOffer(it.first, it.second, it.third) }, gold)

    @Test
    fun aLittleBetterIsNotWorthMuchMoreGold() =
        assertEquals("near", offers(500, Triple("near", 60, 2f), Triple("far", 100, 2.5f)).best?.tile)

    @Test
    fun aResourceIsWorthMoreGold() =
        assertEquals("iron", offers(500, Triple("near", 60, 2f), Triple("iron", 90, 5f)).best?.tile)

    @Test
    fun whatCannotBePaidForIsNotRecommended() =
        assertEquals("near", offers(70, Triple("near", 60, 2f), Triple("iron", 90, 5f)).best?.tile)

    @Test
    fun withTooLittleGoldThereIsStillSomethingToSaveFor() =
        assertEquals("near", offers(10, Triple("near", 60, 2f), Triple("far", 90, 2f)).best?.tile)

    @Test
    fun onlyAFewPricesAndAlwaysThatOfTheBest() {
        val many = (1..15).map { Triple("tile$it", if (it <= 8) 60 else 90, it.toFloat() / 10) } + Triple("iron", 90, 9f)
        val offers = offers(500, *many.toTypedArray())
        assertEquals(TileOffers.MOST_PRICES, offers.priced.size)
        assertTrue("iron" in offers.priced)
        assertTrue("tile8" in offers.priced)
        assertTrue("tile15" !in offers.priced)
    }

    @Test
    fun nothingToBuy() {
        val offers = offers(500)
        assertNull(offers.best)
        assertTrue(offers.priced.isEmpty())
    }
}
