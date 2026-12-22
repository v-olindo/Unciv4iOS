package com.unciv.ui.screens.worldscreen

/**
 *  How much longer an announced text stays up. Its time only counts while nothing covers the world
 *  screen: it starts over when a popup or another screen goes away.
 */
class AnnouncementClock(private val duration: Long) {
    private var covered = false
    private var uncoveredSince = 0L

    /** Call whenever it can be told whether the texts are [isCovered] */
    fun observe(isCovered: Boolean, now: Long) {
        if (covered && !isCovered) uncoveredSince = now
        covered = isCovered
    }

    /** Milliseconds left for a text announced at [announcedAt], 0 or less when it's time to close it */
    fun millisLeft(announcedAt: Long, now: Long): Long =
        if (covered) duration else maxOf(announcedAt, uncoveredSince) + duration - now
}
