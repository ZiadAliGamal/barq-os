package org.barqos.server;

import android.os.IBinder;

import com.android.internal.policy.KeyInterceptionInfo;
import com.android.server.LocalServices;
import com.android.server.wm.WindowManagerInternal;

/** frameworks/base 0019: F11 in a window of a program for Windows, Linux or Mac is for the program. The system took it and made only the window
 * larger, which the program never heard of: a browser kept its tabs, and the taskbar stayed over the page. */
public final class FullScreen {
    private static final String PROGRAMS = "org.lineageos.pcwayland/";

    private FullScreen() {
    }

    /** Whether the window with the keyboard shows such a program. */
    public static boolean isOfProgram(IBinder window) {
        KeyInterceptionInfo info = LocalServices.getService(WindowManagerInternal.class).getKeyInterceptionInfoFromToken(window);
        return info != null && info.windowTitle != null && info.windowTitle.startsWith(PROGRAMS);
    }
}
