package org.barqos.systemui;

import android.app.ActivityThread;
import android.app.Application;
import android.view.Gravity;
import android.view.View;

/**
 * Left and right where the language decides which of them is the start.
 *
 * The window manager takes the "end" of the screen for its right edge in every language. The notifications that come up as
 * cards belong to the end of the bar, which is at the left in Arabic, Hebrew, Persian and Urdu.
 */
public final class Sides {
    private Sides() {}

    private static int direction() {
        Application app = ActivityThread.currentApplication();
        return app == null ? View.LAYOUT_DIRECTION_LTR : app.getResources().getConfiguration().getLayoutDirection();
    }

    /** The same place, as the window manager understands it. */
    public static int of(int gravity) {
        return Gravity.getAbsoluteGravity(gravity, direction());
    }

    /** What is left and right of something on the screen, as margins at the start and at the end of a layout. */
    public static int start(int left, int right) {
        return direction() == View.LAYOUT_DIRECTION_RTL ? right : left;
    }

    public static int end(int left, int right) {
        return start(right, left);
    }

    /** How far a card is from its place when it comes from the edge and when it goes there. */
    public static float slide(float distance) {
        return direction() == View.LAYOUT_DIRECTION_RTL ? -distance : distance;
    }
}
