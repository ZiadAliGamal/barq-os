package org.barqos.systemui;

import com.android.wm.shell.windowdecor.viewholder.AppHeaderViewHolder;

/** Colors that belong to the window they are drawn on. */
public final class Colors {
    private Colors() {}

    /**
     * A window's title bar takes the colors its app asks for. "Override force-dark" and "Make more apps dark" turned the
     * dark buttons that a light app asks for white again, on its white bar.
     */
    public static void keep(AppHeaderViewHolder header) {
        header.getRootView().setForceDarkAllowed(false);
    }
}
