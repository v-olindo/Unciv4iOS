package com.unciv.app

import com.unciv.utils.Dispatcher
import com.unciv.utils.MemoryCare
import org.robovm.apple.foundation.NSProcessInfo
import org.robovm.apple.uikit.UIApplication

/**
 *  When to collect on iOS. RoboVM 2.3.26 has the Boehm collector 7.5.0, whose System.gc() is a full collection that also returns whole free pages to the
 *  system. Its settings can be tried without building anew, as it reads them from the environment itself, e.g. GC_FREE_SPACE_DIVISOR and GC_PRINT_STATS;
 *  see docs/ios-port/Benchmark.md.
 */
internal object IOSMemoryCare {
    /** Held, or the system would stop telling */
    private var warnings: Any? = null

    fun install() {
        // To compare with and without
        if (NSProcessInfo.getSharedProcessInfo().environment["UNCIV_COLLECT"]?.toString() == "0") return
        MemoryCare.collector = { System.gc() }
        Dispatcher.setIdleSeconds(MemoryCare.IDLE_SECONDS)
        warnings = UIApplication.Notifications.observeDidReceiveMemoryWarning(MemoryCare::memoryIsShort)
    }
}
