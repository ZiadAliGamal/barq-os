package org.barqos.wayland;

import android.app.Activity;

/**
 * packages/apps/PcWayland 0008: a program that asks for the focus gets it. Windows programs ask again with every menu and every part of
 * their window, also when they have it, and each time the whole desktop was arranged anew.
 */
public final class Front {
    private Front() {
    }

    public static boolean has(Activity window) {
        return window.hasWindowFocus();
    }
}
