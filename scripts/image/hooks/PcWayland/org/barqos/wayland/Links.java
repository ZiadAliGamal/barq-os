package org.barqos.wayland;

import android.app.Application;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.net.Uri;
import android.util.Log;

import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * packages/apps/PcWayland 0019: the browser is one for Linux, and an app that signs in with it waits for a link of its own (myapp://...) at
 * the end. Such a link opens as from any browser on Android: only where an app says that pages may open it, and only what other apps may
 * open too, since this one runs as the system.
 */
public final class Links {
    private static final Set<String> NEVER = Set.of("file", "content", "intent", "android-app", "javascript", "data", "about", "blob", "package",
        "http", "https", "mailto", "android.resource", "chrome", "view-source", "filesystem");

    private Links() {
    }

    /** LINE is that of a request: the home of who asks, a tab, the link. False when it is not for an app. */
    public static boolean open(String line) {
        int tab = line.indexOf('\t');
        Uri link = Uri.parse(line.substring(tab + 1));
        String scheme = link.getScheme();
        if (tab < 0 || scheme == null || NEVER.contains(scheme.toLowerCase(Locale.ROOT))) return false;
        try {
            Context context = (Application) Class.forName("android.app.ActivityThread").getMethod("currentApplication").invoke(null);
            Intent open = new Intent(Intent.ACTION_VIEW, link).addCategory(Intent.CATEGORY_BROWSABLE).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            List<ResolveInfo> apps = context.getPackageManager().queryIntentActivities(open, PackageManager.MATCH_DEFAULT_ONLY);
            // Several: the first is the one that Android itself would take.
            for (ResolveInfo app : apps) {
                if (!app.activityInfo.exported || app.activityInfo.permission != null) continue;
                open.setClassName(app.activityInfo.packageName, app.activityInfo.name);
                context.startActivity(open);
                return true;
            }
            return false;
        } catch (ReflectiveOperationException | RuntimeException e) {
            Log.w("PcWayland", "open: " + scheme + ": " + e.getMessage());
            return false;
        }
    }
}
