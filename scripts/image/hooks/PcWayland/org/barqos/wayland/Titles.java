package org.barqos.wayland;

import android.os.Handler;
import android.os.Looper;

import java.util.HashSet;
import java.util.Set;

import org.lineageos.pcwayland.WindowActivity;
import org.lineageos.pcwayland.WindowHub;

/**
 * packages/apps/PcWayland 0011: some programs change the title of their window with every step of their work, and players with every
 * second. Each time the list of all programs was read and the picture of the window made anew, on the thread that brings the mouse and
 * the keys to all windows. Now a title that stays the same costs nothing, and the others are shown four times in a second at most.
 */
public final class Titles {
    private static final long BETWEEN_MS = 250;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static final Set<WindowActivity> WAITING = new HashSet<>();

    private Titles() {
    }

    public static boolean isSame(WindowHub.Record record, String title, String appId) {
        return title.equals(record.getTitle()) && appId.equals(record.getAppId());
    }

    public static void changed(final WindowActivity window) {
        if (!WAITING.add(window)) return;
        MAIN.postDelayed(new Runnable() {
            @Override
            public void run() {
                WAITING.remove(window);
                if (!window.isDestroyed()) window.updateTaskDescription();
            }
        }, BETWEEN_MS);
    }
}
