package com.unciv.ui.screens.cityscreen.phone

import com.unciv.logic.automation.Automation
import com.unciv.logic.map.tile.Tile
import com.unciv.view.CityView

/** What a tile would cost and how much it is worth */
class TileOffer<T>(val tile: T, val price: Int, val worth: Float)

/**
 *  Which of the tiles a city could buy are shown with their price. Fifteen prices at once were more than anybody could read.
 *  All others can be bought just the same and tell their price when tapped.
 */
class TileOffers<T>(val all: List<TileOffer<T>>, gold: Int) {
    val cheapest: Int? = all.minOfOrNull { it.price }
    /** Worth the most for its price, among what can be paid for if anything can. Half as dear again has to yield one more. */
    val best: TileOffer<T>? = all.filter { it.price <= gold }.ifEmpty { all }.let { offers ->
        val least = offers.minOfOrNull { it.price }?.coerceAtLeast(1) ?: 1
        offers.sortedWith(compareByDescending<TileOffer<T>> { it.worth - 2f * (it.price - least) / least }.thenBy { it.price }).firstOrNull()
    }
    /** The [best], and the best of the cheapest ones */
    val priced: Set<T> = (listOfNotNull(best) + all.filter { it.price == cheapest }.sortedByDescending { it.worth }).take(MOST_PRICES).map { it.tile }.toSet()

    companion object {
        const val MOST_PRICES = 5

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
