package org.barqos.systemui;

import android.app.ActivityManager.RunningTaskInfo;
import android.graphics.PointF;
import android.util.SparseIntArray;

import com.android.wm.shell.common.DisplayLayout;
import com.android.wm.shell.desktopmode.DesktopTasksController;
import com.android.wm.shell.windowdecor.MultiDisplayVeiledResizeTaskPositioner;

/** Windows on more than one display. Everything here runs on the shell's main thread. */
public final class Displays {
    private static final SparseIntArray sDisplayOfTask = new SparseIntArray();

    private Displays() {}

    /**
     * A drag starts on the window's display, even when the pointer took the part that hangs over to the next one: the
     * window's bounds are in its own display's coordinates, and mixing both threw the window off the screen. Returns
     * where the drag starts, in those coordinates; a resize keeps comparing with the pointer's own.
     */
    public static PointF startDrag(MultiDisplayVeiledResizeTaskPositioner drag, float x, float y, int pointerDisplay) {
        int display = drag.windowDecoration.getTaskInfo().displayId;
        drag.startDisplayId = display;
        PointF point = new PointF(x, y);
        if (drag.ctrlType != 0 || pointerDisplay == display) return point;
        DisplayLayout from = drag.displayController.getDisplayLayout(pointerDisplay);
        DisplayLayout to = drag.displayController.getDisplayLayout(display);
        if (from == null || to == null) return point;
        PointF global = from.localPxToGlobalDp(x, y);
        return to.globalDpToLocalPx(global.x, global.y);
    }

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
