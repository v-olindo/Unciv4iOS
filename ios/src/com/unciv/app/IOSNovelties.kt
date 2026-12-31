package com.unciv.app

import com.unciv.utils.NoveltyGuard
import java.io.File

/** The [NoveltyGuard] of an iPhone. The first question comes before libGDX is there, so this reads and writes its note without it. */
object IOSNovelties {
    private val file = File(System.getenv("HOME"), "Library/Novelties.txt")

    @JvmField
    val guard = NoveltyGuard(
        read = {
            try {
                if (file.exists()) file.readText() else ""
            } catch (ex: Throwable) {
                ""
            }
        },
        write = { note ->
            try {
                file.writeText(note)
            } catch (ex: Throwable) { // A full disk must not end the game
                System.err.println("Cannot note what is being tried: $ex")
            }
        }
    ).also { NoveltyGuard.current = it }
}
