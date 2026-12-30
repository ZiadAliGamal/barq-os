package org.barqos.launcher;

import android.content.Context;
import android.content.pm.LauncherApps;
import android.content.pm.LauncherApps.ShortcutQuery;
import android.content.pm.PackageItemInfo;
import android.content.pm.ShortcutInfo;
import android.graphics.drawable.Drawable;
import android.os.Process;
import android.util.Log;

import java.util.Collections;
import java.util.List;
import java.util.regex.Pattern;

/**
 * packages/apps/Launcher3 0009: Google Chrome of the Ubuntu part is the browser of the system. An Android app stands for it (BarqBrowser),
 * with an icon from the first start on, since Chrome itself comes over the internet. The two are one here: one entry in the start menu, one
 * icon in the taskbar, and Google's picture, which the App center has: pale until Chrome can open.
 */
public final class Chrome {
    private static final String TAG = "BarqChrome";
    private static final String STAND_IN = "org.barqos.browser";
    private static final String APP_CENTER = "org.barqos.apps", SHORTCUT = "browser";
    /** The program's place in the start menu, as the Linux part names it: that of Chrome for Linux, not of one for Windows. */
    private static final Pattern ITSELF = Pattern.compile("(^|.*[^A-Za-z0-9.-])(google-chrome|com\\.google\\.Chrome)(-stable)?(\\.desktop)?");

    private Chrome() {
    }

    /** Google's picture for the stand-in; null for all others, and before there is one. */
    public static Drawable icon(Context context, PackageItemInfo app, int density) {
        if (app == null || !STAND_IN.equals(app.packageName)) return null;
        try {
            LauncherApps apps = context.getSystemService(LauncherApps.class);
            ShortcutQuery query = new ShortcutQuery().setPackage(APP_CENTER).setShortcutIds(Collections.singletonList(SHORTCUT))
                    .setQueryFlags(ShortcutQuery.FLAG_MATCH_DYNAMIC);
            List<ShortcutInfo> found = apps.getShortcuts(query, Process.myUserHandle());
            return found == null || found.isEmpty() ? null : apps.getShortcutIconDrawable(found.get(0), density);
        } catch (RuntimeException e) {
            Log.w(TAG, "no picture", e);
            return null;
        }
    }

    /** What the start menu has of the Linux part. */
    public static boolean isListed(ShortcutInfo program) {
        return program.isEnabled() && !isChrome(program.getId());
    }

    /** By this the taskbar knows that a window belongs to an icon. */
    public static String keyOf(String key) {
        return isChrome(key) ? STAND_IN : key;
    }

    private static boolean isChrome(String program) {
        return ITSELF.matcher(program).matches();
    }
}
