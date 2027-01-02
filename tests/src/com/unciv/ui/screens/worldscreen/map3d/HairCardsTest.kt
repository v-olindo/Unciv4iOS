package com.unciv.ui.screens.worldscreen.map3d

import com.unciv.ui.screens.worldscreen.worldmap.map3d.models.PackedModel
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

/** Cards of hair are drawn by themselves after the body, so they have to lie at the end of what belongs to a person */
class HairCardsTest {
    /** One triangle each, whose three corners are vertices of their own. [cards]: which of them are hair, [outfits]: 1, 2 or 4 for each */
    private fun vertices(cards: List<Boolean>, outfits: List<Int>) = FloatArray(cards.size * 3 * 7).also {
        for (t in cards.indices) for (k in 0..2) {
            it[(t * 3 + k) * 7 + 3] = Float.fromBits((6 + if (cards[t]) PackedModel.CARD else 0) shl 24)
            it[(t * 3 + k) * 7 + 5] = Float.fromBits((4 + 8 * outfits[t]) shl 24)
        }
    }
    private fun indices(count: Int) = ShortArray(count * 3) { it.toShort() }
    private fun triangles(indices: ShortArray) = indices.toList().chunked(3) { it[0] / 3 }

    @Test
    fun `cards come last within each person and keep their order`() {
        val vertices = vertices(listOf(true, false, true, false, false, true, false, true, true), listOf(1, 1, 1, 2, 2, 2, 4, 4, 4))
        val indices = indices(9)
        val stretches = PackedModel.stretches(vertices, indices)!!
        assertArrayEquals(intArrayOf(3, 15, 21), PackedModel.cardsLast(vertices, indices, stretches))
        assertEquals(listOf(1, 0, 2, 3, 4, 5, 6, 7, 8), triangles(indices))
        assertArrayEquals("Nobody's triangles have moved to somebody else", stretches, PackedModel.stretches(vertices, indices))
    }

    @Test
    fun `a person without hair beside one with it`() {
        val vertices = vertices(listOf(true, false, false, false), listOf(1, 1, 2, 4))
        val indices = indices(4)
        assertArrayEquals(intArrayOf(3, 9, 12), PackedModel.cardsLast(vertices, indices, PackedModel.stretches(vertices, indices)))
    }

    @Test
    fun `models without cards stay as they are`() {
        val vertices = vertices(listOf(false, false), listOf(0, 0))
        val indices = indices(2)
        assertNull(PackedModel.cardsLast(vertices, indices, null))
        assertEquals(listOf(0, 1), triangles(indices))
    }
}
