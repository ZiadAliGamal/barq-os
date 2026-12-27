package org.barqos.systemui;

import android.app.ActivityManager.RunningTaskInfo;
import android.util.SparseIntArray;

import com.android.wm.shell.desktopmode.DesktopTasksController;

/** Windows on more than one display. Everything here runs on the shell's main thread. */
public final class Displays {
    private static final SparseIntArray sDisplayOfTask = new SparseIntArray();

    private Displays() {}

    /**
     * An app that starts again because its window moved to another display asks for the whole screen again, as if it
     * were opening. Forgetting what was known of the window lets that count as an opening one, which keeps the window.
     */
    @SuppressWarnings("SuspiciousMethodCalls")
    public static void onRequest(DesktopTasksController controller, RunningTaskInfo task) {
        int before = sDisplayOfTask.get(task.taskId, task.displayId);
        sDisplayOfTask.put(task.taskId, task.displayId);
        if (before == task.displayId) return;
        controller.firstRequestSeen.remove(task.taskId);
        controller.topActivitySince.remove(task.taskId);
    }
}
