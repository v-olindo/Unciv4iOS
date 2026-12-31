package com.unciv.app;

import com.badlogic.gdx.Gdx;
import com.badlogic.gdx.graphics.GL20;
import com.unciv.utils.GpuHints;
import com.unciv.utils.NoveltyGuard;
import org.robovm.apple.foundation.NSBundle;
import org.robovm.rt.bro.Bro;
import org.robovm.rt.bro.annotation.Bridge;
import org.robovm.rt.bro.annotation.Library;
import org.robovm.rt.bro.ptr.IntPtr;
import org.robovm.rt.bro.ptr.LongPtr;

/**
 * Two old extensions of OpenGL ES 2 that MetalANGLE has and libGDX does not hand out: EXT_discard_framebuffer and OES_vertex_array_object.
 * The functions are exported by the libGLESv2.framework inside the backend, for device and simulator (checked with llvm-nm). Never run on a phone:
 * each is tried once at the start, and what does not work is not used. If the game ends while they are tried, or in the first frames that use them,
 * it does without from the next start on, see {@link NoveltyGuard}.
 */
@Library("libGLESv2")
public final class IOSGpuHints implements GpuHints {
    private static final int GL_VERTEX_ARRAY_BINDING_OES = 0x85B5;

    @Bridge(symbol = "glDiscardFramebufferEXT") private static native void discardFramebuffer(int target, int count, IntPtr attachments);
    @Bridge(symbol = "glGenVertexArraysOES") private static native void genVertexArrays(int count, IntPtr arrays);
    @Bridge(symbol = "glBindVertexArrayOES") private static native void bindArray(int array);
    @Bridge(symbol = "glDeleteVertexArraysOES") private static native void deleteVertexArrays(int count, IntPtr arrays);

    // EXT_disjoint_timer_query, only for measuring. MetalANGLE adds up the times Metal has for its command buffers.
    private static final int GL_TIME_ELAPSED_EXT = 0x88BF;
    private static final int GL_QUERY_RESULT_EXT = 0x8866;
    private static final int GL_QUERY_RESULT_AVAILABLE_EXT = 0x8867;
    @Bridge(symbol = "glGenQueriesEXT") private static native void genQueries(int count, IntPtr queries);
    @Bridge(symbol = "glDeleteQueriesEXT") private static native void deleteQueries(int count, IntPtr queries);
    @Bridge(symbol = "glBeginQueryEXT") private static native void beginQuery(int target, int query);
    @Bridge(symbol = "glEndQueryEXT") private static native void endQuery(int target);
    @Bridge(symbol = "glGetQueryObjectuivEXT") private static native void getQueryInt(int query, int name, IntPtr result);
    @Bridge(symbol = "glGetQueryObjecti64vEXT") private static native void getQueryLong(int query, int name, LongPtr result);

    private final IntPtr depth = new IntPtr(GL20.GL_DEPTH_ATTACHMENT);
    private final IntPtr name = new IntPtr();
    private final boolean canDiscard;
    private final boolean canTime;
    private final boolean hasVertexArrays;

    private IOSGpuHints(boolean canDiscard, boolean hasVertexArrays, boolean canTime) {
        this.canDiscard = canDiscard;
        this.canTime = canTime;
        this.hasVertexArrays = hasVertexArrays;
    }

    /** With the GL context current */
    static void install() {
        if (IOSNovelties.guard.isOff(NoveltyGuard.Novelty.GpuHints)) {
            Gdx.app.log("GpuHints", "Off, as the game has ended with them once");
            return;
        }
        IOSNovelties.guard.beginTry(NoveltyGuard.Novelty.GpuHints);
        try {
            // Not in a static block: an error there would come before this try, and end the app at the start.
            // Where the app's own frameworks are. By name and not from everything loaded, as Apple's old OpenGLES has functions of the same names.
            org.robovm.rt.bro.Runtime.addSearchPath(NSBundle.getMainBundle().getBundlePath() + "/Frameworks");
            Bro.bind(IOSGpuHints.class);
            String extensions = " " + Gdx.gl.glGetString(GL20.GL_EXTENSIONS) + " ";
            boolean canDiscard = extensions.contains(" GL_EXT_discard_framebuffer ");
            boolean hasArrays = extensions.contains(" GL_OES_vertex_array_object ") && tryVertexArrays();
            boolean canTime = extensions.contains(" GL_EXT_disjoint_timer_query ");
            GpuHints.Companion.setCurrent(new IOSGpuHints(canDiscard, hasArrays, canTime));
            Gdx.app.log("GpuHints", "discard " + canDiscard + ", vertex arrays " + hasArrays + ", timer " + canTime);
        } catch (Throwable ex) {
            Gdx.app.error("GpuHints", "Doing without", ex);
        }
        // Until something is drawn with them, it is the screen that is new
        if (IOSLauncher.isScreenNew) IOSNovelties.guard.beginTry(NoveltyGuard.Novelty.Screen);
        else IOSNovelties.guard.endTry();
    }

    private boolean isUsed = false;

    /** The first real use, with the 3D map: what the driver makes of it shows in the next few frames */
    private void use() {
        if (isUsed) return;
        isUsed = true;
        IOSNovelties.guard.beginTry(NoveltyGuard.Novelty.GpuHints);
    }

    private static boolean tryVertexArrays() {
        IntPtr made = new IntPtr();
        genVertexArrays(1, made);
        if (made.get() == 0) return false;
        bindArray(made.get());
        java.nio.IntBuffer bound = com.badlogic.gdx.utils.BufferUtils.newIntBuffer(16);
        Gdx.gl.glGetIntegerv(GL_VERTEX_ARRAY_BINDING_OES, bound);
        boolean works = bound.get(0) == made.get();
        bindArray(0);
        deleteVertexArrays(1, made);
        return works && Gdx.gl.glGetError() == GL20.GL_NO_ERROR;
    }

    @Override public void dropDepth() {
        if (!canDiscard) return;
        use();
        discardFramebuffer(GL20.GL_FRAMEBUFFER, 1, depth);
    }

    @Override public boolean getHasVertexArrays() { return hasVertexArrays; }

    @Override public int createVertexArray() {
        use();
        genVertexArrays(1, name);
        return name.get();
    }

    @Override public void bindVertexArray(int array) { bindArray(array); }

    @Override public void deleteVertexArray(int array) {
        name.set(array);
        deleteVertexArrays(1, name);
    }

    private final IntPtr answer = new IntPtr();
    private final LongPtr nanos = new LongPtr();

    @Override public boolean getHasTimer() { return canTime && !IOSNovelties.guard.isOff(NoveltyGuard.Novelty.Timer); }

    @Override public int createTimer() {
        IOSNovelties.guard.beginTry(NoveltyGuard.Novelty.Timer);
        genQueries(1, name);
        return name.get();
    }

    @Override public void beginTimer(int timer) { beginQuery(GL_TIME_ELAPSED_EXT, timer); }

    @Override public void endTimer() { endQuery(GL_TIME_ELAPSED_EXT); }

    @Override public long timerNanos(int timer) {
        getQueryInt(timer, GL_QUERY_RESULT_AVAILABLE_EXT, answer);
        if (answer.get() == 0) return -1;
        getQueryLong(timer, GL_QUERY_RESULT_EXT, nanos);
        return nanos.get();
    }

    @Override public void deleteTimer(int timer) {
        name.set(timer);
        deleteQueries(1, name);
    }
}
