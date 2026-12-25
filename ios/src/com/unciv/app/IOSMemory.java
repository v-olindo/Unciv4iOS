package com.unciv.app;

import org.robovm.rt.bro.Bro;
import org.robovm.rt.bro.annotation.Bridge;
import org.robovm.rt.bro.annotation.GlobalValue;
import org.robovm.rt.bro.annotation.Library;
import org.robovm.rt.bro.annotation.MachineSizedUInt;
import org.robovm.rt.bro.ptr.IntPtr;
import org.robovm.rt.bro.Struct;

/**
 * How much memory the system counts against the app. RoboVM has no binding for this, so these are our own, made like libGDX's HWMachine.
 * Only the benchmark asks, and it can do without an answer. The footprint is confirmed on a simulator; never tried on a phone.
 */
@Library("c")
public final class IOSMemory {
    static { Bro.bind(IOSMemory.class); }

    private static final int TASK_VM_INFO = 22;
    /** The part of struct task_vm_info up to phys_footprint, counted in 32 bit words: TASK_VM_INFO_REV1_COUNT of mach/task_info.h */
    private static final int WORDS = 38;
    private static final int FOOTPRINT_WORD = 36;

    private IOSMemory() {}

    @GlobalValue(symbol = "mach_task_self_") public static native int taskSelf();
    @Bridge(symbol = "task_info") public static native int taskInfo(int task, int flavor, IntPtr info, IntPtr count);
    @Bridge(symbol = "os_proc_available_memory") public static native @MachineSizedUInt long availableMemory();

    /** The figure Xcode shows and the system judges by, in bytes; -1 if it does not say */
    static long footprint() {
        IntPtr info = Struct.allocate(IntPtr.class, WORDS);
        IntPtr count = new IntPtr(WORDS);
        if (taskInfo(taskSelf(), TASK_VM_INFO, info, count) != 0 || count.get() < WORDS) return -1;
        int[] words = info.toIntArray(WORDS);
        return (words[FOOTPRINT_WORD] & 0xFFFFFFFFL) | ((long) words[FOOTPRINT_WORD + 1] << 32);
    }

    /** How much more the app may take before the system ends it, in bytes. 0 in the simulator. */
    static long available() { return availableMemory(); }
}
