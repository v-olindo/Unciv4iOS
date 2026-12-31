package com.unciv.app;

import com.badlogic.gdx.backends.iosrobovm.IOSApplication;
import com.badlogic.gdx.backends.iosrobovm.IOSApplicationConfiguration;
import com.badlogic.gdx.backends.iosrobovm.bindings.metalangle.MGLDrawableDepthFormat;
import com.badlogic.gdx.graphics.glutils.HdpiMode;
import com.unciv.utils.NoveltyGuard;
import org.robovm.apple.foundation.NSAutoreleasePool;
import org.robovm.apple.uikit.UIApplication;

public final class IOSLauncher extends IOSApplication.Delegate {
    /**
     * What the display of an iPhone Pro can do; others and Low Power Mode stop at 60. More than 60 takes CADisableMinimumFrameDurationOnPhone in
     * Info.plist.xml, too. Frames are only drawn when something moves, see FramePacing.
     */
    static final int FRAMES_PER_SECOND = 120;
    static final int SAFE_FRAMES_PER_SECOND = 60;
    /** Whether this session runs with that and without a depth buffer. What the player decides meanwhile is for the next start. */
    static boolean isScreenNew = false;

    @Override
    protected IOSApplication createApplication() {
        IOSPlatform.configure();
        return new UncivIOSApplication(new IOSGame(), createConfiguration());
    }

    public static IOSApplicationConfiguration createConfiguration() {
        IOSApplicationConfiguration config = new IOSApplicationConfiguration();
        config.preventScreenDimming = true;
        config.orientationLandscape = true;
        config.orientationPortrait = true;
        // Never seen on a phone before it gets there: if the game ends during its first frames, the next start is without these
        if (!IOSNovelties.guard.isOff(NoveltyGuard.Novelty.Screen)) {
            IOSNovelties.guard.beginTry(NoveltyGuard.Novelty.Screen);
            isScreenNew = true;
            config.preferredFramesPerSecond = FRAMES_PER_SECOND;
            // Nothing is drawn to the screen itself that needs depth: the 3D map has a buffer of its own
            config.depthFormat = MGLDrawableDepthFormat.None;
        } else {
            // libGDX would ask for all the display can do
            config.preferredFramesPerSecond = SAFE_FRAMES_PER_SECOND;
        }
        config.useAccelerometer = false;
        config.useCompass = false;
        config.useAudio = true;
        config.useHaptics = true;
        config.allowIpod = true;
        config.overrideRingerSwitch = false;
        config.statusBarVisible = false;
        config.hideHomeIndicator = true;
        config.hdpiMode = HdpiMode.Logical;
        return config;
    }

    public static void main(String[] argv) {
        NSAutoreleasePool pool = new NSAutoreleasePool();
        UIApplication.main(argv, null, IOSLauncher.class);
        pool.close();
    }
}
