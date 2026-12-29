package org.barqos.wayland;

import android.app.Activity;
import android.os.Handler;
import android.os.Looper;
import android.os.OutcomeReceiver;
import android.util.Log;

import org.lineageos.pcwayland.WindowActivity;

import java.util.Map;
import java.util.WeakHashMap;

/**
 * packages/apps/PcWayland 0018: a program that starts in full screen gets it. The system says no to a window that is not in front yet, and a
 * game asks while its window is only just opening; it was asked once and never again, so the window stayed as large as a maximized one, with
 * the taskbar under it. Now it is asked again for some seconds, and once more when the window comes to the front.
 */
public final class Full {
    private static final int TRIES = 20;
    private static final long EVERY_MS = 250;
    private static final Map<Activity, Integer> waiting = new WeakHashMap<>();
    private static final Handler main = new Handler(Looper.getMainLooper());

    private Full() {
    }

    /** The system said no. False when it is time to give up. */
    public static boolean again(WindowActivity window, OutcomeReceiver<Void, Throwable> answer, Throwable why) {
        int tries = waiting.getOrDefault(window, 0) + 1;
        if (window.isFinishing() || window.isDestroyed() || tries > TRIES) {
            waiting.remove(window);
            Log.w("PcWayland", "full screen: " + why.getMessage());
            return false;
        }
        waiting.put(window, tries);
        later(window, answer);
        return true;
    }

    /** The program changed its mind, or has what it wanted. */
    public static void done(Activity window) {
        waiting.remove(window);
    }

    private static void later(WindowActivity window, OutcomeReceiver<Void, Throwable> answer) {
        main.postDelayed(new Runnable() {
            @Override
            public void run() {
                ask(window, answer);
            }
        }, EVERY_MS);
    }

    private static void ask(WindowActivity window, OutcomeReceiver<Void, Throwable> answer) {
        if (!waiting.containsKey(window) || window.isFinishing() || window.isDestroyed()) return;
        // Behind another window it would be refused anyway; that does not count.
        if (!window.hasWindowFocus()) {
            later(window, answer);
            return;
        }
        window.requestFullscreenMode(Activity.FULLSCREEN_MODE_REQUEST_ENTER, answer);
    }
}
