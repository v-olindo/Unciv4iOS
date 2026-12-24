package com.unciv.ui.screens.worldscreen

/** In which order the other players' attacks are shown at the start of a turn */
object ReplayOrder {
    /**
     *  As they happened, but what cost the player a city comes at the end: the card about it follows at once, and the view stays there.
     *  Attacks by or on units that fight again elsewhere later keep their place, or those would be seen in two places.
     *  @param placeOf where the target was
     *  @param unitsOf everyone who took part
     */
    fun <T> lossesLast(attacks: List<T>, isLoss: (T) -> Boolean, placeOf: (T) -> Any, unitsOf: (T) -> List<Any>): List<T> {
        var order = attacks
        for (place in attacks.filter(isLoss).map(placeOf).distinct()) {
            val there = order.filter { placeOf(it) == place }
            val first = order.indexOf(there.first())
            val others = order.drop(first).filter { placeOf(it) != place }
            val units = there.flatMapTo(HashSet(), unitsOf)
            if (others.any { other -> unitsOf(other).any { it in units } }) continue
            order = order.filter { placeOf(it) != place } + there
        }
        return order
    }

    /**
     *  Where the defender of [attack] went when it withdrew: where it is attacked next, or else [now], where it has ended up.
     *  @param attacks all of the turn, as they happened
     */
    fun <T, P> refugeOf(attack: T, attacks: List<T>, defenderOf: (T) -> Any?, placeOf: (T) -> P, now: P): P {
        val unit = defenderOf(attack)
        return attacks.drop(attacks.indexOf(attack) + 1).firstOrNull { defenderOf(it) === unit }?.let(placeOf) ?: now
    }
}
