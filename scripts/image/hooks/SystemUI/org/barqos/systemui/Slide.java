package org.barqos.systemui;

import android.app.ActivityManager.RunningTaskInfo;
import android.app.ActivityThread;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Point;
import android.graphics.Rect;
import android.os.Binder;
import android.os.Bundle;
import android.os.IBinder;
import android.os.Parcel;
import android.util.Log;
import android.util.SparseArray;
import android.view.SurfaceControl;
import android.window.TransitionInfo;
import android.window.TransitionRequestInfo;

import com.android.wm.shell.transition.Transitions.TransitionFinishCallback;

import java.util.ArrayDeque;

/**
 * frameworks/base 0017: windows that say themselves where they want to be, because they draw their own title bar. What they ask for shows
 * at once: it was played as an animation of a third of a second, for every step of a window that follows the pointer. And between the
 * first and the last step the window only slides, which its app says through this binder (hooks/PcWayland, Slider).
 */
public final class Slide extends Binder {
    private static final String TAG = "Slide", ACTION = "org.barqos.systemui.action.SLIDE", KEY = "slide";
    /** Only the system's own apps have it. */
    private static final String PERMISSION = "android.permission.INTERNAL_SYSTEM_WINDOW";
    private static final int SLIDE = FIRST_CALL_TRANSACTION, TRANSIT_CHANGE = 6, KNOWN = 24;
    private static final int UIDS_OF_A_USER = 100000, SYSTEM = 1000;
    private static final ArrayDeque<IBinder> REQUESTS = new ArrayDeque<>();
    private static final Slide INSTANCE = new Slide();
    /** The app of Linux, Windows and Mac programs. */
    private static final String PROGRAMS = "org.lineageos.pcwayland";
    private static boolean sIsOpen;
    private static Rect sAsked;

    /** A window that asked for a place before. */
    private static final class Window {
        SurfaceControl surface;
        /** Of its parent on the screen. */
        int left, top;
    }

    private final SparseArray<Window> windows = new SparseArray<>();

    private Slide() {
    }

    /** A window asks for a place. Runs on the shell's main thread, as play. */
    public static void expect(IBinder transition, TransitionRequestInfo request) {
        sAsked = request.getRequestedLocation().getBounds();
        REQUESTS.add(transition);
        if (REQUESTS.size() > KNOWN) REQUESTS.poll();
        if (sIsOpen) return;
        sIsOpen = true;
        ActivityThread.currentApplication().registerReceiver(new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                Bundle answer = new Bundle();
                answer.putBinder(KEY, INSTANCE);
                setResultExtras(answer);
            }
        }, new IntentFilter(ACTION), PERMISSION, null, Context.RECEIVER_EXPORTED);
    }

    /** Where a window goes: the desktop puts it wholly on the screen, but one that is moved over the edge stays there. */
    public static Rect place(Rect decided, RunningTaskInfo task) {
        Rect asked = sAsked;
        sAsked = null;
        boolean isProgram = task.baseActivity != null && PROGRAMS.equals(task.baseActivity.getPackageName());
        if (asked == null || !isProgram) return decided;
        Rect now = task.configuration.windowConfiguration.getBounds();
        return asked.width() == now.width() && asked.height() == now.height() ? new Rect(asked) : decided;
    }

    /** Shows the change at once, when it is one that a window asked for and nothing else changes with it. */
    public static boolean play(IBinder transition, TransitionInfo info, SurfaceControl.Transaction start, SurfaceControl.Transaction finish, TransitionFinishCallback callback) {
        if (!REQUESTS.remove(transition)) return false;
        for (TransitionInfo.Change change : info.getChanges()) {
            if (change.getMode() != TRANSIT_CHANGE) return false;
        }
        for (TransitionInfo.Change change : info.getChanges()) {
            SurfaceControl leash = change.getLeash();
            Rect bounds = change.getEndAbsBounds();
            Point place = change.getEndRelOffset();
            for (SurfaceControl.Transaction transaction : new SurfaceControl.Transaction[] {start, finish}) {
                transaction.setWindowCrop(leash, bounds.width(), bounds.height());
                transaction.setPosition(leash, place.x, place.y);
            }
            RunningTaskInfo task = change.getTaskInfo();
            if (task != null) INSTANCE.remember(task.taskId, leash, bounds, place);
        }
        start.apply();
        callback.onTransitionFinished(null);
        return true;
    }

    private synchronized void remember(int task, SurfaceControl leash, Rect bounds, Point place) {
        Window window = new Window();
        window.surface = new SurfaceControl(leash, TAG);
        window.left = bounds.left - place.x;
        window.top = bounds.top - place.y;
        forget(windows.get(task));
        windows.put(task, window);
        while (windows.size() > KNOWN) {
            int first = windows.keyAt(0) == task ? 1 : 0;
            forget(windows.valueAt(first));
            windows.removeAt(first);
        }
    }

    private static void forget(Window window) {
        if (window != null) window.surface.release();
    }

    @Override
    protected boolean onTransact(int code, Parcel data, Parcel reply, int flags) {
        if (code != SLIDE || getCallingUid() % UIDS_OF_A_USER != SYSTEM) return false;
        int task = data.readInt(), left = data.readInt(), top = data.readInt();
        synchronized (this) {
            Window window = windows.get(task);
            if (window == null || !window.surface.isValid()) {
                Log.w(TAG, "no window " + task);
                return true;
            }
            SurfaceControl.Transaction transaction = new SurfaceControl.Transaction();
            transaction.setPosition(window.surface, left - window.left, top - window.top);
            transaction.apply();
            transaction.close();
        }
        return true;
    }
}
