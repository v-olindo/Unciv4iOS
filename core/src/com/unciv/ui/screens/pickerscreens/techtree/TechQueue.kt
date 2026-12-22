package com.unciv.ui.screens.pickerscreens.techtree

/** Changes to a research queue. All return a new list and leave [queue][com.unciv.logic.civilization.managers.TechManager.techsToResearch] alone. */
object TechQueue {
    /** Adds what is missing of [path], which must be in research order */
    fun append(queue: List<String>, path: List<String>): List<String> =
        queue + path.filterNot { it in queue }.distinct()

    /** Removes [tech] and everything in the [queue] that needs it, directly or not */
    fun remove(queue: List<String>, tech: String, prerequisitesOf: (String) -> Collection<String>): List<String> {
        val removed = hashSetOf(tech)
        do {
            val more = queue.filter { it !in removed && prerequisitesOf(it).any(removed::contains) }
        } while (removed.addAll(more))
        return queue.filterNot(removed::contains)
    }

    /** 1-based position of every tech in the [queue] */
    fun order(queue: List<String>): Map<String, Int> =
        queue.withIndex().associate { (index, tech) -> tech to index + 1 }
}
