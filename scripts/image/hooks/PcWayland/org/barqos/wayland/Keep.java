package org.barqos.wayland;

import android.app.ActivityManager;
import android.os.Binder;
import android.os.IBinder;
import android.os.Process;
import android.util.Log;

/**
 * packages/apps/PcWayland 0013: all programs for Ubuntu, Windows and Mac draw through this process, and end with it. With all of their
 * windows minimized it was one of those that Android ends first when a game or a browser wants the memory. And sound comes before the
 * other work of the processor.
 */
public final class Keep {
    private static final IBinder TOKEN = new Binder();

    private Keep() {
    }

    public static void important() {
        try {
            ActivityManager.getService().setProcessImportant(TOKEN, Process.myPid(), true, "Windows of Linux programs");
        } catch (Exception | LinkageError e) {
            Log.w("PcWayland", "stays an ordinary process: " + e);
        }
    }

    public static void sound() {
        Process.setThreadPriority(Process.THREAD_PRIORITY_AUDIO);
    }
}
