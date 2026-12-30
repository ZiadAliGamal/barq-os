package org.barqos.launcher;

import android.app.ActivityThread;
import android.content.Context;
import android.content.pm.PackageManager;
import android.content.res.Resources;
import android.os.Handler;
import android.os.Looper;
import android.text.format.Formatter;
import android.util.Log;
import android.widget.Toast;

import java.io.File;
import java.nio.file.Files;

/** packages/apps/Launcher3 0010: what does not fit on the disk is not begun on the desktop either. It filled the disk, and then went away without a word. */
public final class Room {
    /** The system itself needs some of its disk. */
    private static final long RESERVE = 200L << 20;

    private Room() {
    }

    /** Whether FILE, or a folder with all that is in it, is too large for the disk of the desktop. */
    public static boolean isShort(File file) {
        try {
            final Context context = ActivityThread.currentApplication();
            long needed = size(file), free = Math.max(0, context.getDataDir().getUsableSpace() - RESERVE);
            if (needed <= free) return false;
            final String text = reason(context) + "\n" + Formatter.formatFileSize(context, free) + " < " + Formatter.formatFileSize(context, needed);
            new Handler(Looper.getMainLooper()).post(new Runnable() {
                @Override
                public void run() {
                    Toast.makeText(context, text, Toast.LENGTH_LONG).show();
                }
            });
            return true;
        } catch (RuntimeException e) {
            Log.w("BarqSpace", "not known", e);
            return false;
        }
    }

    private static long size(File file) {
        if (Files.isSymbolicLink(file.toPath())) return 0;
        if (!file.isDirectory()) return file.length();
        long sum = 0;
        File[] inside = file.listFiles();
        if (inside != null) for (File each : inside) sum += size(each);
        return sum;
    }

    /** The App center has this sentence in all languages. */
    private static String reason(Context context) {
        try {
            Resources there = context.getPackageManager().getResourcesForApplication("org.barqos.apps");
            return there.getString(there.getIdentifier("failure_space", "string", "org.barqos.apps"));
        } catch (PackageManager.NameNotFoundException | RuntimeException e) {
            return "There is not enough free space on the disk.";
        }
    }
}
