package com.unciv.ui.screens.cityscreen.phone

import com.unciv.logic.automation.Automation
import com.unciv.logic.map.tile.Tile
import com.unciv.view.CityView

/** What a tile would cost and how much it is worth */
internal class TileOffer<T>(val tile: T, val price: Int, val worth: Float)

/**
 *  Which of the tiles a city could buy are shown with their price. Fifteen prices at once were more than anybody could read.
 *  All others can be bought just the same and tell their price when tapped.
 */
internal class TileOffers<T>(val all: List<TileOffer<T>>, gold: Int) {
    val cheapest: Int? = all.minOfOrNull { it.price }
    /** The best of those that do not cost much more than the cheapest, among what can be paid for if anything can */
    val best: TileOffer<T>? = all.filter { it.price <= gold }.ifEmpty { all }.let { offers ->
        val limit = (offers.minOfOrNull { it.price } ?: 0) * DEARER
        offers.filter { it.price <= limit }.sortedWith(compareByDescending<TileOffer<T>> { it.worth }.thenBy { it.price }).firstOrNull()
    }
    /** The [best], and the best of the cheapest ones */
    val priced: Set<T> = (listOfNotNull(best) + all.filter { it.price == cheapest }.sortedByDescending { it.worth }).take(MOST_PRICES).map { it.tile }.toSet()

    companion object {
        const val MOST_PRICES = 5
        private const val DEARER = 1.6f

        /** @param next Comes by itself, so buying it is a waste if it comes soon */
        fun of(cityView: CityView, next: Tile?, turnsToNext: Int?): TileOffers<Tile> {
            val city = cityView.getCity()
            val offers = city.tilesInRange.filter { city.expansion.canBuyTile(it) }.map {
                var worth = Automation.rankTile(it, city.civ)
                if (it == next && turnsToNext != null && turnsToNext <= 5) worth -= 100f
                TileOffer(it, city.expansion.getGoldCostOfTile(it), worth)
            }
            return TileOffers(offers.toList(), city.civ.gold)
        }
    }
}
