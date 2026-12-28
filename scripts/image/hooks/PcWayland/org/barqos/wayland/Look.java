package org.barqos.wayland;

import android.app.ActivityThread;
import android.app.LocaleManager;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.icu.text.NumberingSystem;
import android.icu.util.ULocale;
import android.os.LocaleList;

import java.util.Locale;
import java.util.Map;

/**
 * packages/apps/PcWayland 0006: dark or light, the color, the scale and the digits of the system for Windows and Mac programs as well.
 * This part of the system sees every change of them, and starts the programs of the start menu. barq-windows and barq-mac of the App
 * center know what to do with it.
 */
public final class Look {
    private static String told;

    private Look() {
    }

    /** For a program that starts now. */
    public static void add(Map<String, String> environment) {
        Context context = ActivityThread.currentApplication();
        if (context == null) return;
        Configuration now = context.getResources().getConfiguration();
        environment.put("BARQ_LOOK", String.format(Locale.ROOT, "system-scale=%d system-dark=%d system-accent=%06x system-digits=%s",
                Math.max(75, Math.min(400, now.densityDpi * 100 / 160)), isDark(now) ? 1 : 0, accent(context) & 0xffffff, digits(context)));
    }

    /** For those that are open: the App center tells them. Most changes of the configuration are only a window's new size. */
    public static void changed(Context context) {
        Configuration now = context.getResources().getConfiguration();
        String look = isDark(now) + " " + now.densityDpi + " " + accent(context);
        if (look.equals(told)) return;
        told = look;
        context.sendBroadcast(new Intent("org.barqos.apps.action.LOOK").setPackage("org.barqos.apps")
                .putExtra("dark", isDark(now)).putExtra("density", now.densityDpi).putExtra("accent", accent(context)));
    }

    private static boolean isDark(Configuration now) {
        return (now.uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    private static int accent(Context context) {
        return context.getColor(android.R.color.system_accent1_600);
    }

    private static String digits(Context context) {
        LocaleList languages = context.getSystemService(LocaleManager.class).getSystemLocales();
        return NumberingSystem.getInstance(ULocale.forLocale(languages.isEmpty() ? Locale.getDefault() : languages.get(0))).getName();
    }
}
