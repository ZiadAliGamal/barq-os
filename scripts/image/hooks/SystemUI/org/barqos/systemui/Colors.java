package org.barqos.systemui;

import android.app.WallpaperColors;
import android.app.WallpaperManager;

import com.android.systemui.theme.ThemeOverlayController;
import com.android.wm.shell.windowdecor.viewholder.AppHeaderViewHolder;

/** Colors that belong to the person who is signed in, and to the window they are drawn on. */
public final class Colors {
    private Colors() {}

    /**
     * The wallpaper colors to start with. SystemUI starts as user 0 (the sign-in screen) and reads that one's colors; by
     * the time they are used, a person may be signed in already, whose own colors they then replaced: the system went
     * back to its default colors at every start.
     */
    public static WallpaperColors atStart(ThemeOverlayController controller, WallpaperColors ofUser0, int user) {
        if (user == 0) return ofUser0;
        WallpaperColors own = controller.mWallpaperManager.getWallpaperColors(WallpaperManager.FLAG_SYSTEM, user);
        if (own == null) controller.mAcceptColorEvents = true;
        return own;
    }

    /**
     * A window's title bar takes the colors its app asks for. "Override force-dark" and "Make more apps dark" turned the
     * dark buttons that a light app asks for white again, on its white bar.
     */
    public static void keep(AppHeaderViewHolder header) {
        header.getRootView().setForceDarkAllowed(false);
    }
}
