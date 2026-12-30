package org.barqos.launcher;

import android.app.ActivityThread;
import android.content.Context;
import android.content.pm.LauncherApps;
import android.content.pm.LauncherApps.ShortcutQuery;
import android.content.pm.PackageItemInfo;
import android.content.pm.PackageManager;
import android.content.pm.ShortcutInfo;
import android.database.sqlite.SQLiteDatabase;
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
    private static final String STAND_IN = "org.barqos.browser", CHROMIUM = "org.chromium.chrome";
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

    /**
     * A desktop from before had Chromium in its place: its icons there and in the taskbar are now those of the browser. Called before the
     * launcher reads them, for it takes out the icons of apps that are gone. A Chromium that somebody installed themselves stays.
     */
    public static void takeOver() {
        Context context = ActivityThread.currentApplication();
        if (context == null || !isInstalled(context, STAND_IN) || isInstalled(context, CHROMIUM)) return;
        for (String name : context.databaseList()) {
            if (!name.startsWith("launcher") || !name.endsWith(".db")) continue;
            try (SQLiteDatabase base = SQLiteDatabase.openDatabase(context.getDatabasePath(name).getPath(), null, SQLiteDatabase.OPEN_READWRITE)) {
                base.execSQL("UPDATE favorites SET intent = substr(intent, 1, instr(intent, ?1) - 1) || ?2 || "
                        + "substr(substr(intent, instr(intent, ?1)), instr(substr(intent, instr(intent, ?1)), ';')) WHERE itemType = 0 AND instr(intent, ?1) > 0",
                        new Object[] {"component=" + CHROMIUM + "/", "component=" + STAND_IN + "/.PageActivity"});
            } catch (RuntimeException e) {
                Log.w(TAG, name, e);
            }
        }
    }

    private static boolean isInstalled(Context context, String app) {
        try {
            context.getPackageManager().getApplicationInfo(app, 0);
            return true;
        } catch (PackageManager.NameNotFoundException e) {
            return false;
        }
    }

    private static boolean isChrome(String program) {
        return ITSELF.matcher(program).matches();
    }
}
