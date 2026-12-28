package org.barqos.wayland;

import android.app.ActivityManager.TaskDescription;
import android.content.Context;
import android.content.res.Configuration;

import java.util.Map;
import java.util.WeakHashMap;

/** packages/apps/PcWayland 0005: the title bar of a Linux or Windows program is light or dark as those of all other apps are; it was always dark. */
public final class TitleBar {
    private static final int LIGHT = 0xFFF8FAFC, DARK = 0xFF0F172A;
    /** Which windows have the dark one. Only the main thread comes here. */
    private static final Map<Context, Boolean> DARK_ONES = new WeakHashMap<>();

    private TitleBar() {
    }

    /** The system makes the title bar fit the window's color that the app tells. */
    public static void follow(Context context, TaskDescription window) {
        boolean isDark = isDark(context.getResources().getConfiguration());
        DARK_ONES.put(context, isDark);
        window.setBackgroundColor(isDark ? DARK : LIGHT);
    }

    /** Whether a change of the configuration is one for the title bar. A window that is being resized gets many every second. */
    public static boolean needs(Context context, Configuration now) {
        Boolean isDark = DARK_ONES.get(context);
        return isDark == null || isDark != isDark(now);
    }

    private static boolean isDark(Configuration now) {
        return (now.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }
}
