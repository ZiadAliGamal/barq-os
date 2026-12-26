package org.barqos.wayland;

import android.app.ActivityManager.TaskDescription;
import android.content.Context;
import android.content.res.Configuration;

/** packages/apps/PcWayland 0005: the title bar of a Linux or Windows program is light or dark as those of all other apps are; it was always dark. */
public final class TitleBar {
    private static final int LIGHT = 0xFFF8FAFC, DARK = 0xFF0F172A;

    private TitleBar() {
    }

    /** The system makes the title bar fit the window's color that the app tells. */
    public static void follow(Context context, TaskDescription window) {
        int night = context.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        window.setBackgroundColor(night == Configuration.UI_MODE_NIGHT_YES ? DARK : LIGHT);
    }
}
