package org.barqos.launcher;

import android.app.ActivityManager;
import android.app.ActivityManager.RunningTaskInfo;
import android.content.Context;
import android.content.Intent;
import android.content.pm.LauncherApps;
import android.content.pm.LauncherApps.ShortcutQuery;
import android.content.pm.ShortcutInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.os.UserHandle;
import android.util.Log;

import com.android.systemui.shared.recents.model.Task.TaskKey;

import java.util.Collections;
import java.util.List;

/**
 * packages/apps/Launcher3 0002: the icon of a Linux or Windows program's window that opened a moment ago and has not told its icon
 * yet. The taskbar would keep the picture that all of these programs share.
 */
public final class WindowIcons {
    private static final String TAG = "WindowIcons";
    private static final String PACKAGE = "org.lineageos.pcwayland";
    /** Then the program's place in the start menu, in the identifier of the window's intent (LinuxApps). */
    private static final String PROGRAM = PACKAGE + ".app:";
    private static final int SIZE = 192, UIDS_OF_A_USER = 100_000;
    private static final int LOOKS = 12, BETWEEN_LOOKS_MS = 150, MOST_WINDOWS = 100;

    private WindowIcons() {
    }

    /** Called on the thread that loads icons, when the window has none; null for windows of other apps. */
    public static Bitmap of(Context context, TaskKey window) {
        Intent intent = window.baseIntent;
        if (intent == null || intent.getComponent() == null || !PACKAGE.equals(intent.getComponent().getPackageName())) return null;
        try {
            String program = intent.getIdentifier();
            Bitmap icon = program != null && program.startsWith(PROGRAM) ? inStartMenu(context, program.substring(PROGRAM.length()), window.userId) : null;
            return icon != null ? icon : fromWindow(context, window.id);
        } catch (RuntimeException e) {
            Log.w(TAG, "no icon for a window", e);
            return null;
        }
    }

    private static Bitmap inStartMenu(Context context, String program, int user) {
        LauncherApps apps = context.getSystemService(LauncherApps.class);
        ShortcutQuery query = new ShortcutQuery().setPackage(PACKAGE).setShortcutIds(Collections.singletonList(program))
                .setQueryFlags(ShortcutQuery.FLAG_MATCH_DYNAMIC | ShortcutQuery.FLAG_MATCH_PINNED);
        List<ShortcutInfo> found = apps.getShortcuts(query, UserHandle.getUserHandleForUid(user * UIDS_OF_A_USER));
        if (found == null || found.isEmpty()) return null;
        Drawable icon = apps.getShortcutIconDrawable(found.get(0), 0);
        if (icon == null) return null;
        Bitmap picture = Bitmap.createBitmap(SIZE, SIZE, Bitmap.Config.ARGB_8888);
        icon.setBounds(0, 0, SIZE, SIZE);
        icon.draw(new Canvas(picture));
        return picture;
    }

    /** A program without a place in the start menu, such as an installer: its window tells a moment after it opens. */
    private static Bitmap fromWindow(Context context, int id) {
        ActivityManager windows = context.getSystemService(ActivityManager.class);
        for (int look = 0; look < LOOKS; look++) {
            SystemClock.sleep(BETWEEN_LOOKS_MS);
            for (RunningTaskInfo window : windows.getRunningTasks(MOST_WINDOWS)) {
                Bitmap icon = window.taskId == id && window.taskDescription != null ? window.taskDescription.getIcon() : null;
                if (icon != null) return icon;
            }
        }
        return null;
    }
}
