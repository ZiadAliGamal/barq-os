package org.barqos.systemui;

import android.window.DisplayAreaInfo;

import com.android.wm.shell.RootTaskDisplayAreaOrganizer.RootTaskDisplayAreaListener;
import com.android.wm.shell.desktopmode.desktopfirst.DesktopDisplayModeController;

/**
 * Keeps the desktop on the computer's screen. Signing in makes the window manager apply the display settings of who
 * signs in; with none saved, the screen went back to the tablet's layout, and the controller had looked just before.
 * This one follows the screen's own mode, and has it put back when it moves away.
 */
public final class DisplayModeKeeper implements RootTaskDisplayAreaListener {
    private static final int DEFAULT_DISPLAY = 0;

    private final DesktopDisplayModeController mController;

    private DisplayModeKeeper(DesktopDisplayModeController controller) {
        mController = controller;
    }

    public static void watch(DesktopDisplayModeController controller) {
        controller.rootTaskDisplayAreaOrganizer.registerListener(DEFAULT_DISPLAY, new DisplayModeKeeper(controller));
    }

    @Override
    public void onDisplayAreaInfoChanged(DisplayAreaInfo info) {
        int mode = info.configuration.windowConfiguration.getWindowingMode();
        if (mode != mController.getTargetWindowingModeForDefaultDisplay()) {
            mController.updateDefaultDisplayWindowingMode();
        }
    }
}
