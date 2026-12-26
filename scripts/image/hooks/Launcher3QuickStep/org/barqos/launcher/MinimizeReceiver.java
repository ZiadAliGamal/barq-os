package org.barqos.launcher;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;

import com.android.quickstep.SystemUiProxy;

/**
 * packages/apps/Launcher3 0004: the part of the system that manages the windows takes the word to put one away from the taskbar only. The
 * App center asks the taskbar for that, for the apps that start in the background with the computer.
 */
public final class MinimizeReceiver extends BroadcastReceiver {
    private static final String MINIMIZE = "org.barqos.launcher.action.MINIMIZE";
    private static final String TASK = "org.barqos.launcher.extra.TASK";
    /** Only the system's own apps have it. */
    private static final String SENDER = "android.permission.MANAGE_ACTIVITY_TASKS";
    private static boolean isListening;

    /** Called when the desktop is there. */
    public static void listen(Context desktop) {
        if (isListening) return;
        isListening = true;
        desktop.getApplicationContext().registerReceiver(new MinimizeReceiver(), new IntentFilter(MINIMIZE), SENDER, null, Context.RECEIVER_EXPORTED);
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        int task = intent.getIntExtra(TASK, -1);
        if (task >= 0) ((SystemUiProxy) SystemUiProxy.INSTANCE.get(context)).minimizeDesktopApp(task);
    }
}
