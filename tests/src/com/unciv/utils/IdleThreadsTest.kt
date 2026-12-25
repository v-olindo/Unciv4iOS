package com.unciv.utils

import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

class IdleThreadsTest {
    @After fun restore() = Dispatcher.setIdleSeconds(60)

    private fun workers() = Thread.getAllStackTraces().keys.filter { it.name.startsWith("threadpool-daemon-") && it.isAlive }.toSet()

    /** On iOS a waiting thread keeps the last game it has worked on in memory */
    @Test
    fun `threads without work end soon when told to`() {
        Dispatcher.setIdleSeconds(1)
        val started = CountDownLatch(3)
        val finish = CountDownLatch(1)
        val before = workers()
        repeat(3) { Concurrency.run { started.countDown(); finish.await() } }
        assertTrue(started.await(5, TimeUnit.SECONDS))
        val mine = workers() - before
        finish.countDown()
        Thread.sleep(3000)
        assertEquals(emptySet<Thread>(), mine.filter { it.isAlive }.toSet())
        // And there are new ones when they are needed
        val again = CountDownLatch(1)
        Concurrency.run { again.countDown() }
        assertTrue(again.await(5, TimeUnit.SECONDS))
    }
}
