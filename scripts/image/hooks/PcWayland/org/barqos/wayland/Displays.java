package org.barqos.wayland;

import java.util.HashMap;
import java.util.Map;

import org.lineageos.pcwayland.NativeCompositor;

/**
 * packages/apps/PcWayland 0012: Android tells of a screen again and again, also when only its brightness has changed, and each time every
 * window was told its size anew. Now only what is new goes there. On the main thread.
 */
public final class Displays {
    private static final Map<Integer, String> SENT = new HashMap<>();

    private Displays() {
    }

    public static void set(int id, int width, int height, float density, int refresh, int x, int y, int workWidth, int workHeight) {
        String now = width + " " + height + " " + density + " " + refresh + " " + x + " " + y + " " + workWidth + " " + workHeight;
        if (now.equals(SENT.put(id, now))) return;
        NativeCompositor.nativeSetDisplay(id, width, height, density, refresh, x, y, workWidth, workHeight);
    }

    public static void remove(int id) {
        SENT.remove(id);
        NativeCompositor.nativeRemoveDisplay(id);
    }
}
