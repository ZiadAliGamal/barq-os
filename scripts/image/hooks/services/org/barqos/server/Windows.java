package org.barqos.server;

import android.graphics.Rect;

/**
 * frameworks/base 0018: a window that draws its own title bar may be moved partly over the edge of the screen, as all others. Its app
 * asks for the place, and the system took only places that are wholly on the screen.
 */
public final class Windows {
    private static final int UIDS_OF_A_USER = 100000, SYSTEM = 1000;
    /** What has to stay on the screen, in pixels. */
    private static final int KEPT = 32;

    private Windows() {
    }

    public static boolean fits(Rect screen, Rect window, int uid) {
        if (screen.contains(window)) return true;
        return uid % UIDS_OF_A_USER == SYSTEM && window.top >= screen.top && window.top <= screen.bottom - KEPT
                && window.left <= screen.right - KEPT && window.right >= screen.left + KEPT;
    }
}
