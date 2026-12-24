package com.unciv.ui.screens.worldscreen.worldmap.map3d

/**
 *  Whether so many flags are in view that all are drawn smaller.
 *
 *  How many are counted may depend on their size, as with any rule about where they end up. So everything is laid out twice at most:
 *  whatever comes of the second time stands until the next frame. Asking again until both agree would never end where they cannot.
 */
class FlagCrowd {
    var isCrowded = false
        private set

    /** @param layOut Places everything with small flags or usual ones, and tells how many are in view */
    fun settle(layOut: (isCrowded: Boolean) -> Int) {
        // Two limits, or it would flicker between the two
        val isNow = layOut(isCrowded) > if (isCrowded) FEW_FLAGS else MANY_FLAGS
        if (isNow == isCrowded) return
        isCrowded = isNow
        layOut(isNow)
    }

    companion object {
        /** With more than [MANY_FLAGS] in view they are drawn smaller, until there are [FEW_FLAGS] or less */
        const val MANY_FLAGS = 16
        const val FEW_FLAGS = 12
        /** How far beyond the edge of the view a flag still counts, in view units */
        private const val MARGIN = 60f

        /**
         *  Whether a flag over the place [x], [y] is in view. In units of the view, not of the layer it is in: these change with its size.
         *  From close by, what stands beside the camera is projected thousands of units away.
         */
        fun isInView(x: Float, y: Float, width: Float, height: Float) = x > -MARGIN && x < width + MARGIN && y > -MARGIN && y < height + MARGIN
    }
}
