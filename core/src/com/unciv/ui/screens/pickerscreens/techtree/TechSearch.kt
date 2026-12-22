package com.unciv.ui.screens.pickerscreens.techtree

import java.text.Normalizer
import java.util.Locale

/** Finds techs by their own name or by the name of something they unlock */
class TechSearch<T>(private val entries: List<Entry<T>>) {

    /** @property terms what can be typed to find this: names in the player's language and in English, names of replaced units
     *  @property isTech breaks ties in favor of the tech itself */
    class Entry<T>(val item: T, val tech: String, val isTech: Boolean, terms: Collection<String>) {
        internal val terms = terms.map(::simplify).filter { it.isNotEmpty() }.distinct()
    }

    /** Best matches first: whole names, then beginnings, then beginnings of a word, then the rest */
    fun find(query: String): List<Entry<T>> {
        val wanted = simplify(query)
        if (wanted.isEmpty()) return emptyList()
        return entries.mapNotNull { entry ->
            val rank = entry.terms.minOfOrNull { rank(it, wanted) } ?: noMatch
            if (rank == noMatch) null else rank to entry
        }.sortedWith(compareBy({ it.first }, { !it.second.isTech }, { it.second.terms.first() })).map { it.second }
    }

    companion object {
        private const val noMatch = 4

        private fun rank(term: String, wanted: String) = when {
            term == wanted -> 0
            term.startsWith(wanted) -> 1
            " $wanted" in term || "-$wanted" in term -> 2
            wanted in term -> 3
            else -> noMatch
        }

        private val accents = Regex("\\p{Mn}+")

        /** Lower case without accents, so "etat" finds "État" */
        internal fun simplify(text: String) = Normalizer.normalize(text.trim(), Normalizer.Form.NFD)
            .replace(accents, "").lowercase(Locale.ROOT)
    }
}
