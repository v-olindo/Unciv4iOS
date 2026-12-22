package com.unciv.logic.lens

import org.junit.Assert.assertEquals
import org.junit.Test

class LensSelectionTest {
    private var automatic = true
    private val selection = LensSelection { automatic }

    @Test
    fun `settler lens follows settler selection`() {
        selection.onSettlerSelected(1)
        assertEquals(MapLens.Settler, selection.active)
        selection.onSettlerSelected(null)
        assertEquals(MapLens.None, selection.active)
    }

    @Test
    fun `setting disables automatic lens but not manual use`() {
        automatic = false
        selection.onSettlerSelected(1)
        assertEquals(MapLens.None, selection.active)
        selection.toggle(MapLens.Settler)
        assertEquals(MapLens.Settler, selection.active)
        selection.onSettlerSelected(null)
        assertEquals(MapLens.None, selection.active)
    }

    @Test
    fun `turning the lens off lasts until another settler is selected`() {
        selection.onSettlerSelected(1)
        selection.toggle(MapLens.Settler)
        assertEquals(MapLens.None, selection.active)
        selection.onSettlerSelected(1)
        assertEquals(MapLens.None, selection.active)
        selection.onSettlerSelected(2)
        assertEquals(MapLens.Settler, selection.active)
    }

    @Test
    fun `previous choice returns after settler is deselected`() {
        selection.toggle(MapLens.Yields)
        selection.onSettlerSelected(1)
        assertEquals(MapLens.Settler, selection.active)
        selection.toggle(MapLens.Settler)
        assertEquals(MapLens.None, selection.active)
        selection.onSettlerSelected(null)
        assertEquals(MapLens.Yields, selection.active)
    }

    @Test
    fun `lens chosen while settler is selected wins and stays`() {
        selection.onSettlerSelected(1)
        selection.toggle(MapLens.Religion)
        assertEquals(MapLens.Religion, selection.active)
        selection.onSettlerSelected(null)
        assertEquals(MapLens.Religion, selection.active)
        selection.toggle(MapLens.Religion)
        assertEquals(MapLens.None, selection.active)
    }

    @Test
    fun `turning off a manually chosen settler lens turns it off for good`() {
        selection.toggle(MapLens.Settler)
        selection.onSettlerSelected(1)
        selection.toggle(MapLens.Settler)
        selection.onSettlerSelected(null)
        assertEquals(MapLens.None, selection.active)
    }
}
