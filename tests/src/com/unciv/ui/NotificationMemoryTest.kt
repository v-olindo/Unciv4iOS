package com.unciv.ui

import com.unciv.logic.civilization.Notification
import com.unciv.logic.civilization.NotificationCategory
import com.unciv.ui.screens.worldscreen.NotificationMemory
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class NotificationMemoryTest {
    private fun notification(text: String) =
        Notification(text, emptyArray(), emptyList(), NotificationCategory.General)

    @Test
    fun copiesOfTheSameListGetTheSameKeys() {
        val memory = NotificationMemory()
        val first = listOf(notification("a"), notification("b"), notification("a"))
        val copy = listOf(notification("a"), notification("b"), notification("a"))
        assertEquals(first.map { memory.keysOf(first)[it] }, copy.map { memory.keysOf(copy)[it] })
    }

    @Test
    fun equalTextsAreToldApart() {
        val list = listOf(notification("a"), notification("a"))
        val keys = NotificationMemory().keysOf(list)
        assertNotEquals(keys[list[0]], keys[list[1]])
    }

    @Test
    fun forgetsOnlyOnANewTurn() {
        val memory = NotificationMemory()
        memory.startTurn("game/1")
        memory.dismissed.add(NotificationMemory.Key("a", 0))
        memory.startTurn("game/1")
        assertEquals(1, memory.dismissed.size)
        memory.startTurn("game/2")
        assertTrue(memory.dismissed.isEmpty())
    }
}
