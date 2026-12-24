package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** How long the last picture stays when the map goes to where little has been built yet. What is bare is a share of the view, see [Map3DScene.bareness]. */
object HeldPicture {
    private const val USUAL_NANOS = 500_000_000L
    /** While much of it is still bare */
    private const val MOST_NANOS = 900_000_000L
    private const val MUCH = 0.2f

    fun isWorthIt(bare: Float) = bare >= MUCH

    fun isHeld(bare: Float, nanos: Long) = bare > 0f && nanos < (if (bare >= MUCH) MOST_NANOS else USUAL_NANOS)
}
