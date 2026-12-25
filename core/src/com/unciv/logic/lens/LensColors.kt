package com.unciv.logic.lens

import com.badlogic.gdx.graphics.Color
import com.unciv.models.ImmutableColor
import com.unciv.models.ruleset.tile.ResourceType

/** Suggested tints. Alphas are deliberately low - a lens must not mask the map.
 */
object LensColors {
    private const val fillAlpha = 0.42f

    private fun color(rgb: Int, alpha: Float = fillAlpha) =
        ImmutableColor(Color((rgb shl 8) or 0xFF).apply { a = alpha })

    // No terrain is close to these hues, and each differs in lightness too.
    // Outlines are opaque, as fills alone get lost on terrain of a similar color or in the fog of war.
    private const val goodRgb = 0x00D17A
    private const val okayRgb = 0xFFE23D
    private const val poorRgb = 0xF0307A
    private const val blockedRgb = 0x1B1E26

    private val good = color(goodRgb, 0.4f)
    private val okay = color(okayRgb, 0.3f)
    private val poor = color(poorRgb, 0.36f)
    private val blocked = color(blockedRgb, 0.12f)
    private val goodOutline = color(goodRgb, 1f)
    private val okayOutline = color(okayRgb, 1f)
    private val poorOutline = color(poorRgb, 1f)
    private val blockedOutline = color(blockedRgb, 0.62f)

    fun ofBand(band: LensBand) = when (band) {
        LensBand.Good -> good
        LensBand.Okay -> okay
        LensBand.Poor -> poor
        LensBand.Blocked -> blocked
    }

    fun outlineOfBand(band: LensBand) = when (band) {
        LensBand.Good -> goodOutline
        LensBand.Okay -> okayOutline
        LensBand.Poor -> poorOutline
        LensBand.Blocked -> blockedOutline
    }

    private val luxury = color(0xF7C325, 0.42f)
    private val strategic = color(0xE2502F, 0.42f)
    private val bonus = color(0x5FB8F0, 0.42f)

    fun ofResource(type: ResourceType) = when (type) {
        ResourceType.Luxury -> luxury
        ResourceType.Strategic -> strategic
        ResourceType.Bonus -> bonus
    }

    fun ofTerritory(nationColor: Color) = ImmutableColor(nationColor.cpy().apply { a = fillAlpha })

    val connected = color(0x12C98E, 0.55f)
    val disconnected = color(0xFFB81C, 0.55f)
    val pillaged = color(0xE2502F, 0.55f)
    /** Territory of a (dis)connected city, as background to its roads */
    val connectedTerritory = color(0x12C98E, 0.22f)
    val disconnectedTerritory = color(0xFFB81C, 0.22f)

    val noReligion = color(0x9AA0AA, 0.3f)
    private val religions = listOf(
        0xE69F00, 0x56B4E9, 0x009E73, 0xF0E442, 0x3E6FD8, 0xD55E00, 0xCC79A7, 0x8C5FD0,
        0x9BD14B, 0xB5764B, 0x40D0C8, 0x8E1B3A // Wine red: a second pink could not be told from the first
    ).map { color(it, 0.4f) }

    /** @param index a stable number for the religion, e.g. its founding order */
    fun ofReligion(index: Int) = religions[index.coerceAtLeast(0) % religions.size]
}
