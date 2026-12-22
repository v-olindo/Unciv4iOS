package com.unciv.logic.lens

import com.badlogic.gdx.graphics.Color
import com.unciv.models.ImmutableColor
import com.unciv.models.ruleset.tile.ResourceType

/** Suggested tints. Alphas are deliberately low - a lens must not mask the map.
 *  Hues are picked to stay apart for red-green colour blind players (teal / amber / vermilion). */
object LensColors {
    private const val fillAlpha = 0.42f

    private fun color(rgb: Int, alpha: Float = fillAlpha) =
        ImmutableColor(Color((rgb shl 8) or 0xFF).apply { a = alpha })

    private val good = color(0x12C98E)
    private val okay = color(0xFFB81C)
    private val poor = color(0xE2502F)
    private val blocked = color(0x23262D, 0.5f)

    fun ofBand(band: LensBand) = when (band) {
        LensBand.Good -> good
        LensBand.Okay -> okay
        LensBand.Poor -> poor
        LensBand.Blocked -> blocked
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
        0x9BD14B, 0xB5764B, 0x40D0C8, 0xF28CB1
    ).map { color(it, 0.4f) }

    /** @param index a stable number for the religion, e.g. its founding order */
    fun ofReligion(index: Int) = religions[index.coerceAtLeast(0) % religions.size]
}
