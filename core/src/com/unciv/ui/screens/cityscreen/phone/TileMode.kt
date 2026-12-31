package com.unciv.ui.screens.cityscreen.phone

/** What the tiles around the city are shown for. Each shows only the markers it needs. */
enum class TileMode {
    /** For looking at. Only who works where, if it is the flat map */
    None,
    /** Who works where and what that yields. No prices. */
    Citizens,
    /** What can be bought and for how much */
    Buy
}
